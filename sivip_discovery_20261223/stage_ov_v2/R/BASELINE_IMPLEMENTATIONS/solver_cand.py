"""
Stage K Candidate K-MRDS Solver (K-MRDS-Cand: v1 + Candidate A [Exact Rail-Band & Pseudo-Obs RHS]
+ Candidate B [Physical 15 ms Contiguous Saturation Duration Gate]).

Preserves original kmrds/solver.py 100% untouched.
Candidate C (raw repeated-value freeze detector) was explicitly REJECTED in Phase 2 due to
100% false-positive rate on 12-bit quantized stationary IMUs, 0% recall on 1%-noise near-constant
freezes, and cross-triggering on flat-topped rail saturation.
Candidate D (Student-t normalization) was verified algebraically equivalent to scaling q by nu/(nu+1).
"""
from dataclasses import dataclass
from typing import Optional, Dict, Any
import numpy as np
from scipy import signal, sparse
from scipy.sparse.linalg import spsolve

from kmrds.solver import (
    KMRDSConfig,
    build_diff_matrices,
    build_async_obs_matrix,
    robust_mad_diff2,
    _m_estimator_weight,
    _coverage_mask,
    _hampel_safe_lp,
    _detect_step_faults_2imu,
    solve_kmrds_1d,
)


@dataclass
class KMRDSCandidateConfig(KMRDSConfig):
    """Extends frozen KMRDSConfig with Candidate A+B saturation parameters (zero retuning of v1 params)."""
    fix_rail_rhs_and_band: bool = True
    min_sat_dur_s: float = 0.015  # 15 ms physical duration (3 samples @ 200 Hz, 2 samples @ 100 Hz)


def filter_min_physical_duration(t_obs: np.ndarray, mask: np.ndarray, min_dur_s: float) -> np.ndarray:
    """Keep contiguous rail runs whose physical time span >= min_dur_s (rate-invariant across IMU fs)."""
    if min_dur_s <= 0.0 or not np.any(mask) or len(t_obs) < 2:
        return mask.copy()
    dt_nom = float(np.median(np.diff(t_obs)))
    out = np.zeros_like(mask, dtype=bool)
    padded = np.concatenate([[False], mask, [False]])
    starts = np.where(padded[1:] & ~padded[:-1])[0]
    ends = np.where(~padded[1:] & padded[:-1])[0]
    for s, e in zip(starts, ends):
        sub_t = t_obs[s:e]
        if len(sub_t) == 1:
            if dt_nom >= min_dur_s:
                out[s:e] = True
            continue
        breaks = np.where(np.diff(sub_t) > max(3.0 * dt_nom, 0.025))[0]
        seg_starts = np.concatenate([[0], breaks + 1])
        seg_ends = np.concatenate([breaks + 1, [len(sub_t)]])
        for ss, se in zip(seg_starts, seg_ends):
            dur = float(sub_t[se - 1] - sub_t[ss]) + dt_nom
            if dur >= min_dur_s:
                out[s + ss : s + se] = True
    return out


def solve_kmrds_cand_1d(
    t_grid: np.ndarray,
    t1: np.ndarray,
    y1: np.ndarray,
    t2: np.ndarray,
    y2: np.ndarray,
    cfg: KMRDSCandidateConfig,
    tau1: Optional[float] = None,
    tau2: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Solve 1D asynchronous heterogeneous-grade dual-IMU restoration and fault isolation via K-MRDS-Cand.
    Identical to v1 whenever tau1 is None and tau2 is None; fixes v1's out-of-rail RHS bug, unclipped
    excursion misclassification, and isolated rail-clipped spike pull when hardware rail limits are supplied.
    """
    n = len(t_grid)
    m1_n, m2_n = len(t1), len(t2)
    D1, D2 = build_diff_matrices(n)

    if m1_n == 0 and m2_n == 0:
        return {
            "x": np.zeros(n), "b": np.zeros(n),
            "w1": np.zeros(0), "w2": np.zeros(0),
            "fault1_flag": np.zeros(0, dtype=bool), "fault2_flag": np.zeros(0, dtype=bool),
            "n_iter_used": 0,
        }

    if cfg.kernel == "gaussian":
        return solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg, tau1=tau1, tau2=tau2)

    H1 = build_async_obs_matrix(t1, t_grid, exact_linear=cfg.enable_exact_async)
    H2 = build_async_obs_matrix(t2, t_grid, exact_linear=cfg.enable_exact_async)

    # Candidate A+B: Hardware-clipping rail band |y - (+/-tau)| <= tol + physical duration gate
    sat1_pos = np.zeros(m1_n, dtype=bool); sat1_neg = np.zeros(m1_n, dtype=bool)
    sat2_pos = np.zeros(m2_n, dtype=bool); sat2_neg = np.zeros(m2_n, dtype=bool)
    if cfg.enable_sat and tau1 is not None and m1_n > 0:
        tol1 = 1e-5 * tau1
        if cfg.fix_rail_rhs_and_band:
            sat1_pos = np.abs(y1 - tau1) <= tol1
            sat1_neg = np.abs(y1 + tau1) <= tol1
        else:
            sat1_pos = y1 >= tau1 - tol1
            sat1_neg = y1 <= -tau1 + tol1
        if cfg.min_sat_dur_s > 0.0:
            sat1_pos = filter_min_physical_duration(t1, sat1_pos, cfg.min_sat_dur_s)
            sat1_neg = filter_min_physical_duration(t1, sat1_neg, cfg.min_sat_dur_s)
    if cfg.enable_sat and tau2 is not None and m2_n > 0:
        tol2 = 1e-5 * tau2
        if cfg.fix_rail_rhs_and_band:
            sat2_pos = np.abs(y2 - tau2) <= tol2
            sat2_neg = np.abs(y2 + tau2) <= tol2
        else:
            sat2_pos = y2 >= tau2 - tol2
            sat2_neg = y2 <= -tau2 + tol2
        if cfg.min_sat_dur_s > 0.0:
            sat2_pos = filter_min_physical_duration(t2, sat2_pos, cfg.min_sat_dur_s)
            sat2_neg = filter_min_physical_duration(t2, sat2_neg, cfg.min_sat_dur_s)
    sat1 = sat1_pos | sat1_neg
    sat2 = sat2_pos | sat2_neg

    # Hampel-safe out-of-band vibration suppression for secondary MEMS accelerometer
    y2_use = y2.copy()
    sig2_eff = cfg.sig2_nom
    if cfg.enable_mems_vib_lp and cfg.is_accel and m2_n >= 25:
        y2_use, _ = _hampel_safe_lp(t2, y2, cfg.vib_lp_hz)
        sig2_eff = max(0.55 * cfg.sig2_nom, 0.15)

    alpha = (cfg.sig1_nom / max(sig2_eff, 1e-9)) ** 2
    sig1_rob = max(cfg.sig1_nom, 3.0 * robust_mad_diff2(y1[~sat1])) if np.sum(~sat1) > 10 else cfg.sig1_nom
    sig2_rob = max(sig2_eff, 2.5 * robust_mad_diff2(y2_use[~sat2])) if np.sum(~sat2) > 10 else sig2_eff
    Pb = cfg.q_b * (D1.T @ D1) + 1e-8 * sparse.eye(n, format="csc")

    cov1 = _coverage_mask(t1[~sat1], t_grid, max_gap_s=0.015)
    cov2 = _coverage_mask(t2[~sat2], t_grid, max_gap_s=0.025)
    y1_g = np.interp(t_grid, t1[~sat1], y1[~sat1]) if np.any(~sat1) else np.zeros(n)
    y2_g = np.interp(t_grid, t2[~sat2], y2_use[~sat2]) if np.any(~sat2) else np.zeros(n)

    both_cov = cov1 & cov2
    b0 = float(np.median(y2_g[both_cov] - y1_g[both_cov])) if (cfg.enable_bias_track and np.sum(both_cov) >= 5) else 0.0

    y1_med = signal.medfilt(y1_g, kernel_size=9) if n >= 9 else y1_g.copy()
    y2_med = signal.medfilt(y2_g - b0, kernel_size=9) if n >= 9 else (y2_g - b0).copy()
    f1_grid, f2_grid = _detect_step_faults_2imu(t_grid, y1_med, y2_med, cov1, cov2, cfg.sig1_nom, sig2_eff, cfg)
    f1_obs = (H1 @ f1_grid.astype(float)) > 0.5 if m1_n > 0 else np.zeros(0, dtype=bool)
    f2_obs = (H2 @ f2_grid.astype(float)) > 0.5 if m2_n > 0 else np.zeros(0, dtype=bool)

    both_clean = both_cov & (~f1_grid) & (~f2_grid)
    if cfg.enable_bias_track and np.sum(both_clean) >= 5:
        b0 = float(np.median(y2_g[both_clean] - y1_g[both_clean]))
        y2_med = signal.medfilt(y2_g - b0, kernel_size=9) if n >= 9 else (y2_g - b0).copy()

    y1_hampel = np.where(np.abs(y1_g - y1_med) > 4.0 * sig1_rob, y1_med, y1_g)
    if m1_n > 0 and m2_n > 0:
        x = np.where(cov1 & (~f1_grid), y1_hampel, y2_med)
    elif m1_n > 0:
        x = y1_hampel.copy()
    else:
        x = y2_med.copy()
    b = np.full(n, b0 if cfg.enable_bias_track else 0.0)

    d2_primary_missing = (~cov1[1:-1]) | f1_grid[1:-1]
    q_d2_vec = np.where(d2_primary_missing, cfg.q_d2_gap, cfg.q_d2_obs)
    Px = D2.T @ sparse.diags(q_d2_vec, 0, shape=(n - 2, n - 2), format="csc") @ D2

    sig_lf = float(np.sqrt(cfg.sig1_nom ** 2 + sig2_eff ** 2))
    sig1_vec = np.where(f1_obs, min(sig1_rob, sig_lf), sig1_rob) if m1_n > 0 else np.zeros(0)
    sig2_vec = np.where(f2_obs, min(sig2_rob, sig_lf), sig2_rob) if m2_n > 0 else np.zeros(0)

    # Candidate A: exact pseudo-observation RHS vectors (+/- tau at active rail indices!)
    y1_rhs = y1.copy()
    y2_rhs = y2_use.copy()
    if cfg.fix_rail_rhs_and_band:
        if tau1 is not None and m1_n > 0:
            y1_rhs = np.where(sat1_pos, float(tau1), np.where(sat1_neg, float(-tau1), y1))
        if tau2 is not None and m2_n > 0:
            y2_rhs = np.where(sat2_pos, float(tau2), np.where(sat2_neg, float(-tau2), y2_use))

    w1 = np.ones(m1_n)
    w2 = np.full(m2_n, alpha)
    n_used = 0
    for it in range(cfg.n_iter):
        n_used = it + 1
        x_prev = x.copy()
        x1_pred = H1 @ x if m1_n > 0 else np.zeros(0)
        x2_pred = H2 @ (x + b) if m2_n > 0 else np.zeros(0)

        if m1_n > 0:
            u1 = (y1 - x1_pred) / sig1_vec
            m1_w = _m_estimator_weight(u1, cfg)
            w1 = np.where(~sat1, m1_w, 0.0)
            if it < 4 and np.any(f1_obs):
                w1[f1_obs] *= 1e-5
            if cfg.enable_sat and tau1 is not None and np.any(sat1):
                v1_p = np.maximum(0.0, tau1 - x1_pred)
                v1_n = np.maximum(0.0, x1_pred - (-tau1))
                sat_sc1 = max(0.20 * tau1, 3.0 * sig1_rob)
                w1 += np.where(sat1_pos & (v1_p > 0), _m_estimator_weight(v1_p / sat_sc1, cfg), 0.0)
                w1 += np.where(sat1_neg & (v1_n > 0), _m_estimator_weight(v1_n / sat_sc1, cfg), 0.0)
            w1 = np.maximum(w1, 0.0)

        if m2_n > 0:
            u2 = (y2_use - x2_pred) / sig2_vec
            m2_w = _m_estimator_weight(u2, cfg)
            w2 = np.where(~sat2, alpha * m2_w, 0.0)
            if it < 4 and np.any(f2_obs):
                w2[f2_obs] *= 1e-5
            if cfg.enable_sat and tau2 is not None and np.any(sat2):
                v2_p = np.maximum(0.0, tau2 - x2_pred)
                v2_n = np.maximum(0.0, x2_pred - (-tau2))
                sat_sc2 = max(0.20 * tau2, 3.0 * sig2_rob)
                w2 += np.where(sat2_pos & (v2_p > 0), alpha * _m_estimator_weight(v2_p / sat_sc2, cfg), 0.0)
                w2 += np.where(sat2_neg & (v2_n > 0), alpha * _m_estimator_weight(v2_n / sat_sc2, cfg), 0.0)
            w2 = np.maximum(w2, 0.0)

        W1 = sparse.diags(w1, 0, format="csc")
        W2 = sparse.diags(w2, 0, format="csc")
        H1tW1 = H1.T @ W1
        H2tW2 = H2.T @ W2

        if cfg.enable_bias_track and m2_n > 0:
            A11 = H1tW1 @ H1 + H2tW2 @ H2 + Px + 1e-9 * sparse.eye(n, format="csc")
            A12 = H2tW2 @ H2
            A22 = H2tW2 @ H2 + Pb + 1e-4 * sparse.eye(n, format="csc")
            A = sparse.bmat([[A11, A12], [A12, A22]], format="csc")
            rhs = np.concatenate([H1tW1 @ y1_rhs + H2tW2 @ y2_rhs, H2tW2 @ y2_rhs + 1e-4 * b0])
            sol = spsolve(A, rhs)
            x, b = sol[:n], sol[n:]
        else:
            A = H1tW1 @ H1 + H2tW2 @ H2 + Px + 1e-9 * sparse.eye(n, format="csc")
            x = spsolve(A, H1tW1 @ y1_rhs + H2tW2 @ y2_rhs)
            b = np.zeros(n)

        if it >= 5 and np.linalg.norm(x - x_prev) / (np.linalg.norm(x_prev) + 1e-12) < cfg.tol:
            break

    fault1_flag = ((w1 < 0.15) | sat1) if m1_n > 0 else np.zeros(0, dtype=bool)
    fault2_flag = ((w2 < 0.15 * alpha) | sat2) if m2_n > 0 else np.zeros(0, dtype=bool)
    return {
        "x": x, "b": b,
        "w1": w1, "w2": w2,
        "fault1_flag": fault1_flag, "fault2_flag": fault2_flag,
        "n_iter_used": n_used,
    }
