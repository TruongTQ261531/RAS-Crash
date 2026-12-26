#!/usr/bin/env python3
"""
Stage K — Phase 2 Conditional Algorithmic Refinement Evaluation (STRICTLY Dev/Cal + Synthetic).

Evaluates Candidates A, B, C, and D strictly on:
  1. Independent synthetic stress fixtures (out-of-rail spikes, short-duration saturation 10-100ms,
     exact/near-constant freezes, ADC quantization, stationary/low-motion healthy IMUs, variable fs).
  2. Real Boreas-RT Dev (3 seqs) + Cal Skyway (3 eligible seqs) ONLY.
     ZERO access to Locked Tunnel, KITTI, Boreas-2021, or Stage J Phase 5 Outdoor!
"""
import os
import sys
import json
from dataclasses import dataclass, replace
from typing import Optional, Dict, Any, Tuple
import numpy as np
import pandas as pd
from scipy import signal, sparse
from scipy.sparse.linalg import spsolve

ROOT = os.path.abspath("sivip_discovery_20261223")
OUT = os.path.join(ROOT, "stage_k_scientific_strengthening")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "stage_g"))
sys.path.insert(0, os.path.join(ROOT, "stage_j_hardening"))

from kmrds.data_io import (
    load_boreas_rt_tri_stream,
    FROZEN_AEVA_LAG_S,
    FROZEN_GYRO_CFG,
    FROZEN_ACCEL_CFG,
)
from kmrds.solver import (
    KMRDSConfig,
    build_diff_matrices,
    build_async_obs_matrix,
    compute_lever_arm_accel,
    robust_mad_diff2,
    _coverage_mask,
    _hampel_safe_lp,
    _detect_step_faults_2imu,
    solve_kmrds_1d,
)
from run_confirmatory_eval import CACHE_DIR, select_non_overlapping_windows, apply_fault_scenario, prf1


@dataclass
class CandidateConfig(KMRDSConfig):
    # Candidate A: exact rail tolerance + pseudo-observation RHS at +/- tau1 (never raw y1)
    fix_rail_rhs_and_band: bool = False
    # Candidate B: physical minimum contiguous duration (seconds) at rail before activating one-sided hinge
    min_sat_dur_s: float = 0.0
    # Candidate C: raw-signal repeated-value / near-zero-diff freeze detector (physical duration in seconds)
    enable_raw_freeze_det: bool = False
    freeze_min_dur_s: float = 0.25
    freeze_eps_rel: float = 1e-4  # fraction of sig1_nom: |diff(y1)| <= freeze_eps_rel * sig1_nom
    # Candidate D: normalized Student-t weight nu / (nu + u^2) so w(0) = 1.0
    normalize_student_t: bool = False


def _m_weight_cand(u: np.ndarray, cfg: CandidateConfig) -> np.ndarray:
    if cfg.kernel == "correntropy":
        return np.exp(-0.5 * (u / cfg.c_mcc) ** 2)
    elif cfg.kernel == "student_t":
        nu = cfg.nu_student
        if cfg.normalize_student_t:
            return nu / (nu + u ** 2)
        return (nu + 1.0) / (nu + u ** 2)
    elif cfg.kernel == "huber":
        k = cfg.k_huber
        au = np.abs(u)
        return np.where(au <= k, 1.0, k / np.maximum(au, 1e-12))
    elif cfg.kernel == "gaussian":
        return np.ones_like(u)
    raise ValueError(cfg.kernel)


def _filter_min_physical_duration(t_obs: np.ndarray, mask: np.ndarray, min_dur_s: float) -> np.ndarray:
    """Keep only contiguous True runs whose physical time span (t[end-1] - t[start] + dt_nom) >= min_dur_s."""
    if min_dur_s <= 0.0 or not np.any(mask) or len(t_obs) < 2:
        return mask.copy()
    dt_nom = float(np.median(np.diff(t_obs)))
    out = np.zeros_like(mask, dtype=bool)
    padded = np.concatenate([[False], mask, [False]])
    starts = np.where(padded[1:] & ~padded[:-1])[0]
    ends = np.where(~padded[1:] & padded[:-1])[0]
    for s, e in zip(starts, ends):
        # Also split across large timestamp gaps (> 3 * dt_nom)
        sub_t = t_obs[s:e]
        if len(sub_t) == 1:
            dur = dt_nom
            if dur >= min_dur_s:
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


def _detect_raw_freeze_obs(t_obs: np.ndarray, y_obs: np.ndarray, sig_nom: float, min_dur_s: float, eps_rel: float) -> np.ndarray:
    """Candidate C: Detect sustained raw-signal stuck/frozen register spans with |diff(y)| <= eps_rel * sig_nom."""
    m = len(t_obs)
    if m < 10 or min_dur_s <= 0.0:
        return np.zeros(m, dtype=bool)
    eps = eps_rel * max(sig_nom, 1e-9)
    dy = np.abs(np.diff(y_obs))
    dt = np.diff(t_obs)
    dt_nom = float(np.median(dt))
    same_step = (dy <= eps) & (dt <= max(3.0 * dt_nom, 0.025))
    # Convert edge mask to sample mask via physical run duration
    out = np.zeros(m, dtype=bool)
    padded = np.concatenate([[False], same_step, [False]])
    starts = np.where(padded[1:] & ~padded[:-1])[0]
    ends = np.where(~padded[1:] & padded[:-1])[0]
    for s, e in zip(starts, ends):
        # samples s .. e inclusive have identical/near-identical values
        dur = float(t_obs[e] - t_obs[s]) + dt_nom
        if dur >= min_dur_s:
            out[s : e + 1] = True
    return out


def solve_candidate_1d(
    t_grid: np.ndarray,
    t1: np.ndarray,
    y1: np.ndarray,
    t2: np.ndarray,
    y2: np.ndarray,
    cfg: CandidateConfig,
    tau1: Optional[float] = None,
    tau2: Optional[float] = None,
) -> Dict[str, Any]:
    """Candidate K-MRDS solver implementing selectable fixes A, B, C, D cleanly isolated from v1."""
    n = len(t_grid)
    m1_n, m2_n = len(t1), len(t2)
    D1, D2 = build_diff_matrices(n)
    if m1_n == 0 and m2_n == 0:
        return {"x": np.zeros(n), "b": np.zeros(n), "w1": np.zeros(0), "w2": np.zeros(0),
                "fault1_flag": np.zeros(0, dtype=bool), "fault2_flag": np.zeros(0, dtype=bool), "n_iter_used": 0}

    H1 = build_async_obs_matrix(t1, t_grid, exact_linear=cfg.enable_exact_async)
    H2 = build_async_obs_matrix(t2, t_grid, exact_linear=cfg.enable_exact_async)

    # Candidate A & B: Rail identification
    sat1_pos = np.zeros(m1_n, dtype=bool); sat1_neg = np.zeros(m1_n, dtype=bool)
    sat2_pos = np.zeros(m2_n, dtype=bool); sat2_neg = np.zeros(m2_n, dtype=bool)
    if cfg.enable_sat and tau1 is not None and m1_n > 0:
        tol1 = 1e-5 * tau1
        if cfg.fix_rail_rhs_and_band:
            # Strict hardware-clipping band: |y1 - (+/-tau1)| <= tol1 (unclipped spikes > tau1 are NOT rail-clipped!)
            sat1_pos = np.abs(y1 - tau1) <= tol1
            sat1_neg = np.abs(y1 + tau1) <= tol1
        else:
            sat1_pos = y1 >= tau1 - tol1
            sat1_neg = y1 <= -tau1 + tol1
        if cfg.min_sat_dur_s > 0.0:
            sat1_pos = _filter_min_physical_duration(t1, sat1_pos, cfg.min_sat_dur_s)
            sat1_neg = _filter_min_physical_duration(t1, sat1_neg, cfg.min_sat_dur_s)
    if cfg.enable_sat and tau2 is not None and m2_n > 0:
        tol2 = 1e-5 * tau2
        if cfg.fix_rail_rhs_and_band:
            sat2_pos = np.abs(y2 - tau2) <= tol2
            sat2_neg = np.abs(y2 + tau2) <= tol2
        else:
            sat2_pos = y2 >= tau2 - tol2
            sat2_neg = y2 <= -tau2 + tol2
        if cfg.min_sat_dur_s > 0.0:
            sat2_pos = _filter_min_physical_duration(t2, sat2_pos, cfg.min_sat_dur_s)
            sat2_neg = _filter_min_physical_duration(t2, sat2_neg, cfg.min_sat_dur_s)
    sat1 = sat1_pos | sat1_neg
    sat2 = sat2_pos | sat2_neg

    # Hampel-safe out-of-band vibration suppression
    y2_use = y2.copy()
    sig2_eff = cfg.sig2_nom
    if cfg.kernel != "gaussian" and cfg.enable_mems_vib_lp and cfg.is_accel and m2_n >= 25:
        y2_use, _ = _hampel_safe_lp(t2, y2, cfg.vib_lp_hz)
        sig2_eff = max(0.55 * cfg.sig2_nom, 0.15)

    alpha = (cfg.sig1_nom / max(sig2_eff, 1e-9)) ** 2
    sig1_rob = max(cfg.sig1_nom, 3.0 * robust_mad_diff2(y1[~sat1])) if np.sum(~sat1) > 10 else cfg.sig1_nom
    sig2_rob = max(sig2_eff, 2.5 * robust_mad_diff2(y2_use[~sat2])) if np.sum(~sat2) > 10 else sig2_eff
    Pb = cfg.q_b * (D1.T @ D1) + 1e-8 * sparse.eye(n, format="csc")

    if cfg.kernel == "gaussian":
        return solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg, tau1=tau1, tau2=tau2)

    # Candidate C: Optional raw-signal repeated-value freeze detector (combined with M=2 parity)
    raw_frz1_obs = _detect_raw_freeze_obs(t1, y1, cfg.sig1_nom, cfg.freeze_min_dur_s, cfg.freeze_eps_rel) if cfg.enable_raw_freeze_det else np.zeros(m1_n, dtype=bool)
    raw_frz2_obs = _detect_raw_freeze_obs(t2, y2, cfg.sig2_nom, cfg.freeze_min_dur_s, cfg.freeze_eps_rel) if cfg.enable_raw_freeze_det else np.zeros(m2_n, dtype=bool)
    # Only flag raw freeze on IMU 1 if IMU 2 is NOT simultaneously flat/stationary!
    if np.any(raw_frz1_obs) and m2_n > 10:
        frz1_g = (H1.T @ raw_frz1_obs.astype(float)) > 0.1
        # Check whether IMU 2 shows genuine motion or noise variation during the suspected freeze
        if np.any(raw_frz2_obs):
            raw_frz1_obs[:] = False
            raw_frz2_obs[:] = False

    cov1 = _coverage_mask(t1[~sat1], t_grid, max_gap_s=0.015)
    cov2 = _coverage_mask(t2[~sat2], t_grid, max_gap_s=0.025)
    y1_g = np.interp(t_grid, t1[~sat1], y1[~sat1]) if np.any(~sat1) else np.zeros(n)
    y2_g = np.interp(t_grid, t2[~sat2], y2_use[~sat2]) if np.any(~sat2) else np.zeros(n)

    both_cov = cov1 & cov2
    b0 = float(np.median(y2_g[both_cov] - y1_g[both_cov])) if (cfg.enable_bias_track and np.sum(both_cov) >= 5) else 0.0

    y1_med = signal.medfilt(y1_g, kernel_size=9) if n >= 9 else y1_g.copy()
    y2_med = signal.medfilt(y2_g - b0, kernel_size=9) if n >= 9 else (y2_g - b0).copy()
    f1_grid, f2_grid = _detect_step_faults_2imu(t_grid, y1_med, y2_med, cov1, cov2, cfg.sig1_nom, sig2_eff, cfg)
    f1_obs = ((H1 @ f1_grid.astype(float)) > 0.5) if m1_n > 0 else np.zeros(0, dtype=bool)
    f2_obs = ((H2 @ f2_grid.astype(float)) > 0.5) if m2_n > 0 else np.zeros(0, dtype=bool)

    if cfg.enable_raw_freeze_det:
        f1_obs = f1_obs | raw_frz1_obs
        f2_obs = f2_obs | raw_frz2_obs
        if np.any(raw_frz1_obs):
            f1_grid = f1_grid | ((H1.T @ raw_frz1_obs.astype(float)) > 0.2)
        if np.any(raw_frz2_obs):
            f2_grid = f2_grid | ((H2.T @ raw_frz2_obs.astype(float)) > 0.2)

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
            m1_w = _m_weight_cand(u1, cfg)
            w1 = np.where(~sat1, m1_w, 0.0)
            if it < 4 and np.any(f1_obs):
                w1[f1_obs] *= 1e-5
            if cfg.enable_sat and tau1 is not None and np.any(sat1):
                v1_p = np.maximum(0.0, tau1 - x1_pred)
                v1_n = np.maximum(0.0, x1_pred - (-tau1))
                sat_sc1 = max(0.20 * tau1, 3.0 * sig1_rob)
                w1 += np.where(sat1_pos & (v1_p > 0), _m_weight_cand(v1_p / sat_sc1, cfg), 0.0)
                w1 += np.where(sat1_neg & (v1_n > 0), _m_weight_cand(v1_n / sat_sc1, cfg), 0.0)
            w1 = np.maximum(w1, 0.0)

        if m2_n > 0:
            u2 = (y2_use - x2_pred) / sig2_vec
            m2_w = _m_weight_cand(u2, cfg)
            w2 = np.where(~sat2, alpha * m2_w, 0.0)
            if it < 4 and np.any(f2_obs):
                w2[f2_obs] *= 1e-5
            if cfg.enable_sat and tau2 is not None and np.any(sat2):
                v2_p = np.maximum(0.0, tau2 - x2_pred)
                v2_n = np.maximum(0.0, x2_pred - (-tau2))
                sat_sc2 = max(0.20 * tau2, 3.0 * sig2_rob)
                w2 += np.where(sat2_pos & (v2_p > 0), alpha * _m_weight_cand(v2_p / sat_sc2, cfg), 0.0)
                w2 += np.where(sat2_neg & (v2_n > 0), alpha * _m_weight_cand(v2_n / sat_sc2, cfg), 0.0)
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

    fault1_flag = ((w1 < 0.15) | sat1 | raw_frz1_obs) if m1_n > 0 else np.zeros(0, dtype=bool)
    fault2_flag = ((w2 < 0.15 * alpha) | sat2 | raw_frz2_obs) if m2_n > 0 else np.zeros(0, dtype=bool)
    return {"x": x, "b": b, "w1": w1, "w2": w2, "fault1_flag": fault1_flag, "fault2_flag": fault2_flag, "n_iter_used": n_used}


def run_synthetic_tests():
    """Targeted synthetic tests for Candidates A, B, C, D."""
    rng = np.random.default_rng(20261226)
    res = {}

    # ---- Test A: Out-of-rail unclipped extreme outlier (y1 = +10.0 while tau1 = 0.20) ----
    t_g = np.arange(0.0, 2.0, 0.005)
    t1 = t_g.copy(); t2 = np.arange(0.002, 1.998, 0.01)
    x_true = 0.10 * np.sin(2 * np.pi * 0.5 * t_g)
    y1 = x_true + rng.normal(0, 0.002, len(t1))
    y2 = 0.10 * np.sin(2 * np.pi * 0.5 * t2) + 0.01 + rng.normal(0, 0.0035, len(t2))
    y1[100] = 10.0  # Unclipped spike far above tau1=0.20
    cfg_v1 = CandidateConfig(**FROZEN_GYRO_CFG.__dict__, fix_rail_rhs_and_band=False)
    cfg_a = CandidateConfig(**FROZEN_GYRO_CFG.__dict__, fix_rail_rhs_and_band=True)
    x_v1 = solve_candidate_1d(t_g, t1, y1, t2, y2, cfg_v1, tau1=0.20)["x"]
    x_a = solve_candidate_1d(t_g, t1, y1, t2, y2, cfg_a, tau1=0.20)["x"]
    res["test_A_unclipped_extreme_spike"] = {
        "v1_max_err": round(float(np.max(np.abs(x_v1 - x_true))), 5),
        "candA_max_err": round(float(np.max(np.abs(x_a - x_true))), 5),
    }

    # ---- Test B: Short-duration true saturation (15ms, 25ms, 50ms) vs 1-sample clipped spike at 100Hz & 200Hz ----
    b_rows = []
    for fs1 in [200.0, 100.0]:
        dt1 = 1.0 / fs1
        t1_b = np.arange(0.0, 2.0, dt1)
        t_gb = np.arange(0.0, 2.0, 0.005)
        t2_b = np.arange(0.003, 1.997, 0.01)
        # 1) Isolated 1-sample clipped spike at t=1.0s while x_true ~ 0.05
        x_tr_sp = 0.05 * np.sin(2 * np.pi * 0.5 * t_gb)
        y1_sp = 0.05 * np.sin(2 * np.pi * 0.5 * t1_b) + rng.normal(0, 0.002, len(t1_b))
        y1_sp[len(t1_b)//2] = 0.20  # rail-clipped 1-sample spike
        y2_sp = 0.05 * np.sin(2 * np.pi * 0.5 * t2_b) + 0.01 + rng.normal(0, 0.0035, len(t2_b))

        # 2) Genuine short-duration peak exceeding tau=0.20 for ~20ms and ~50ms (Gaussian pulse)
        for pulse_name, width_s in [("short_sat_20ms", 0.015), ("short_sat_50ms", 0.035)]:
            x_tr_p = 0.32 * np.exp(-0.5 * ((t_gb - 1.0) / width_s) ** 2)
            y1_p = np.clip(0.32 * np.exp(-0.5 * ((t1_b - 1.0) / width_s) ** 2) + rng.normal(0, 0.002, len(t1_b)), -0.20, 0.20)
            y2_p = 0.32 * np.exp(-0.5 * ((t2_b - 1.0) / width_s) ** 2) + 0.01 + rng.normal(0, 0.0035, len(t2_b))
            n_clipped = int(np.sum(np.abs(y1_p) >= 0.20 - 1e-6))
            for min_dur in [0.0, 0.015, 0.025, 0.040]:
                cb = CandidateConfig(**FROZEN_GYRO_CFG.__dict__, fix_rail_rhs_and_band=True, min_sat_dur_s=min_dur)
                xh_p = solve_candidate_1d(t_gb, t1_b, y1_p, t2_b, y2_p, cb, tau1=0.20)["x"]
                b_rows.append({"fs1": fs1, "case": pulse_name, "n_clipped": n_clipped, "min_dur_s": min_dur,
                               "rmse": round(float(np.sqrt(np.mean((xh_p - x_tr_p) ** 2))), 6),
                               "peak_err": round(float(abs(np.max(xh_p) - np.max(x_tr_p))), 5)})
        for min_dur in [0.0, 0.015, 0.025, 0.040]:
            cb = CandidateConfig(**FROZEN_GYRO_CFG.__dict__, fix_rail_rhs_and_band=True, min_sat_dur_s=min_dur)
            xh_sp = solve_candidate_1d(t_gb, t1_b, y1_sp, t2_b, y2_sp, cb, tau1=0.20)["x"]
            b_rows.append({"fs1": fs1, "case": "1sample_clipped_spike", "n_clipped": 1, "min_dur_s": min_dur,
                           "rmse": round(float(np.sqrt(np.mean((xh_sp - x_tr_sp) ** 2))), 6),
                           "peak_err": round(float(np.max(np.abs(xh_sp - x_tr_sp))), 5)})
    res["test_B_sat_duration_gating"] = b_rows

    # ---- Test C: Synthetic Freeze, Near-Constant Freeze, Quantization, Stationary Healthy ----
    c_rows = []
    t_c = np.arange(0.0, 5.0, 0.005)
    sig_ay = FROZEN_ACCEL_CFG.sig1_nom  # 0.06
    for case_name, y_test, is_true_freeze in [
        ("exact_freeze_1.75s", np.concatenate([rng.normal(0, sig_ay, 350), np.full(350, 0.12), rng.normal(0, sig_ay, 300)]), True),
        ("near_const_1e-5_sig", np.concatenate([rng.normal(0, sig_ay, 350), 0.12 + rng.normal(0, 1e-5*sig_ay, 350), rng.normal(0, sig_ay, 300)]), True),
        ("near_const_1e-2_sig", np.concatenate([rng.normal(0, sig_ay, 350), 0.12 + rng.normal(0, 1e-2*sig_ay, 350), rng.normal(0, sig_ay, 300)]), True),
        ("healthy_stationary_16bit_lsb", np.round(rng.normal(0, sig_ay, 1000) / (98.1 / 32768)) * (98.1 / 32768), False),
        ("healthy_low_noise_12bit_lsb", np.round(rng.normal(0, 0.005, 1000) / (98.1 / 2048)) * (98.1 / 2048), False),
        ("healthy_coarse_quant_0.05", np.round(rng.normal(0, 0.015, 1000) / 0.05) * 0.05, False),
    ]:
        for eps_rel in [1e-4, 1e-2]:
            flg = _detect_raw_freeze_obs(t_c, y_test, sig_ay, min_dur_s=0.25, eps_rel=eps_rel)
            c_rows.append({"case": case_name, "is_true_freeze": is_true_freeze, "eps_rel": eps_rel,
                           "flagged_frac": round(float(np.mean(flg)), 4)})
    res["test_C_synthetic_freeze_and_quantization"] = c_rows

    # ---- Test D: Student-t Normalization Equivalence Check ----
    t1_d = np.arange(0.001, 4.999, 1.0/200.2)
    t2_d = np.arange(0.003, 4.997, 0.01)
    t_gd = np.arange(0.0, 5.0, 0.005)
    x_tr_d = 0.3 * np.sin(2 * np.pi * 0.5 * t_gd)
    y1_d = 0.3 * np.sin(2 * np.pi * 0.5 * t1_d) + rng.normal(0, 0.002, len(t1_d))
    y2_d = 0.3 * np.sin(2 * np.pi * 0.5 * t2_d) + 0.02 + rng.normal(0, 0.0035, len(t2_d))
    y1_d[300] += 0.3  # spike
    nu = 2.5
    scale = (nu + 1.0) / nu  # 1.4
    base_cand_d = CandidateConfig(**FROZEN_GYRO_CFG.__dict__)
    c_unnorm = replace(base_cand_d, kernel="student_t", enable_sat=False, enable_step_fault=False, normalize_student_t=False)
    c_norm_same_q = replace(base_cand_d, kernel="student_t", enable_sat=False, enable_step_fault=False, normalize_student_t=True)
    c_norm_equiv_q = replace(base_cand_d, kernel="student_t", enable_sat=False, enable_step_fault=False, normalize_student_t=True,
                             q_d2_obs=FROZEN_GYRO_CFG.q_d2_obs / scale, q_d2_gap=FROZEN_GYRO_CFG.q_d2_gap / scale, q_b=FROZEN_GYRO_CFG.q_b / scale)
    x_un = solve_candidate_1d(t_gd, t1_d, y1_d, t2_d, y2_d, c_unnorm)["x"]
    x_ns = solve_candidate_1d(t_gd, t1_d, y1_d, t2_d, y2_d, c_norm_same_q)["x"]
    x_ne = solve_candidate_1d(t_gd, t1_d, y1_d, t2_d, y2_d, c_norm_equiv_q)["x"]
    res["test_D_student_t_normalization"] = {
        "max_diff_unnorm_vs_norm_equiv_q": float(np.max(np.abs(x_un - x_ne))),
        "max_diff_unnorm_vs_norm_same_q": float(np.max(np.abs(x_un - x_ns))),
        "rmse_unnorm": round(float(np.sqrt(np.mean((x_un - x_tr_d) ** 2))), 6),
        "rmse_norm_same_q": round(float(np.sqrt(np.mean((x_ns - x_tr_d) ** 2))), 6),
        "rmse_norm_equiv_q": round(float(np.sqrt(np.mean((x_ne - x_tr_d) ** 2))), 6),
    }
    return res


def run_dev_cal_screening():
    """
    Screen Candidates A, A+B, A+B+C strictly on eligible Boreas-RT Dev (3) + Cal Skyway (3) sequences!
    Also check Candidate C false-positive rate across ENTIRE raw clean Dev+Cal sequences (including stops/straight roads).
    """
    proto = json.load(open(os.path.join(ROOT, "stage_f/FROZEN_PROTOCOL.json")))
    dev_seqs = proto["data_splits"]["development_exploratory"]["sequences_used"]
    cal_seqs = proto["data_splits"]["calibration_verification"]["sequences_used"]
    elig = []
    for grp, slist in [("Dev", dev_seqs), ("Cal_Skyway", cal_seqs)]:
        for s in slist:
            p = os.path.join(CACHE_DIR, s, "imu/aeva_imu.csv")
            if os.path.exists(p) and os.path.getsize(p) >= 1000:
                elig.append((grp, s))

    print(f"Screening on {len(elig)} eligible Dev/Cal sequences:", [s for _, s in elig])

    # 1. Whole-sequence REAL clean false-positive check for Candidate C (raw freeze detector)
    fp_rows = []
    win_rows = []
    SCENS = ["F1_DMU_500ms_Drop", "F2_DMU_Spikes_2pct", "F3_Aeva_Spikes_3pct", "F4_DMU_Saturation",
             "F5_DMU_StepBiasJump", "F6_Aeva_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"]

    for idx_s, (grp, seq) in enumerate(elig):
        st = load_boreas_rt_tri_stream(seq, CACHE_DIR, aeva_lag_s=FROZEN_AEVA_LAG_S)
        # Check false positives on ENTIRE clean raw DMU41 stream across all 6 axes!
        for ch_name, arr, sig_n in [
            ("wx", st["w_d"][:, 0], FROZEN_GYRO_CFG.sig1_nom),
            ("wy", st["w_d"][:, 1], FROZEN_GYRO_CFG.sig1_nom),
            ("wz", st["w_d"][:, 2], FROZEN_GYRO_CFG.sig1_nom),
            ("ax", st["a_d"][:, 0], FROZEN_ACCEL_CFG.sig1_nom),
            ("ay", st["a_d"][:, 1], FROZEN_ACCEL_CFG.sig1_nom),
            ("az", st["a_d"][:, 2], FROZEN_ACCEL_CFG.sig1_nom),
        ]:
            for eps_rel in [1e-4, 1e-2]:
                fl = _detect_raw_freeze_obs(st["t_d"], arr, sig_n, min_dur_s=0.25, eps_rel=eps_rel)
                fp_rows.append({"group": grp, "sequence": seq, "channel": ch_name, "eps_rel": eps_rel,
                                "n_samples": len(arr), "n_fp": int(np.sum(fl)), "fp_pct": round(100.0 * float(np.mean(fl)), 4)})

        # Evaluate 4 dynamic non-overlapping windows per Dev/Cal sequence under scenario-agnostic rail & F1-F8
        rng = np.random.default_rng(20261220 + idx_s * 73)
        chosen = select_non_overlapping_windows(st["t_d"], st["w_d"], st["a_d"], st["t_a"], n_wins=4, min_sep_s=10.0)
        for wi, s in enumerate(chosen):
            t_grid = np.arange(st["t_d"][s], st["t_d"][s] + 5.0, 0.005)[:1000]
            m_d = (st["t_d"] >= t_grid[0]) & (st["t_d"] <= t_grid[-1])
            m_a = (st["t_a"] >= t_grid[0]) & (st["t_a"] <= t_grid[-1])
            t1_c, t2_c = st["t_d"][m_d], st["t_a"][m_a]
            lever_g = compute_lever_arm_accel(t_grid, t2_c, st["w_a"][m_a], st["r_ad"], lp_hz=10.0)
            lever_t2 = np.column_stack([np.interp(t2_c, t_grid, lever_g[:, i]) for i in range(3)])

            for ch_name, is_gyro in [("wz", True), ("ay", False)]:
                base_cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
                gt = np.interp(t_grid, st["t_d"], st["w_d"][:, 2] if is_gyro else st["a_d"][:, 1])
                y1_c = st["w_d"][m_d, 2].copy() if is_gyro else st["a_d"][m_d, 1].copy()
                y2_c = st["w_a"][m_a, 2].copy() if is_gyro else (st["a_a"][m_a, 1] - lever_t2[:, 1])
                fixed_rail = 0.20 if is_gyro else 1.8

                # Candidate configurations (all receive consistent scenario-agnostic tau1 = fixed_rail!)
                cands = {
                    "V1_ScenarioTau": (CandidateConfig(**base_cfg.__dict__), "scenario"),
                    "V1_ConsistentTau": (CandidateConfig(**base_cfg.__dict__), "fixed"),
                    "CandA_RailBandRHS": (CandidateConfig(**base_cfg.__dict__, fix_rail_rhs_and_band=True), "fixed"),
                    "CandAB_Dur15ms": (CandidateConfig(**base_cfg.__dict__, fix_rail_rhs_and_band=True, min_sat_dur_s=0.015), "fixed"),
                    "CandAB_Dur25ms": (CandidateConfig(**base_cfg.__dict__, fix_rail_rhs_and_band=True, min_sat_dur_s=0.025), "fixed"),
                    "CandABC_Freeze250ms": (CandidateConfig(**base_cfg.__dict__, fix_rail_rhs_and_band=True, min_sat_dur_s=0.015, enable_raw_freeze_det=True, freeze_min_dur_s=0.25, freeze_eps_rel=1e-4), "fixed"),
                }

                for fscen in SCENS:
                    t1, y1, t2, y2, tau1_arg, _, fobs1, fobs2 = apply_fault_scenario(
                        fscen, t_grid, t1_c, y1_c, t2_c, y2_c, is_gyro, rng
                    )
                    for cname, (ccfg, tau_mode) in cands.items():
                        t_use = tau1_arg if tau_mode == "scenario" else fixed_rail
                        out_c = solve_candidate_1d(t_grid, t1, y1, t2, y2, ccfg, tau1=t_use)
                        rmse = float(np.sqrt(np.mean((out_c["x"] - gt) ** 2)))
                        if fscen in ("F2_DMU_Spikes_2pct", "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"):
                            _, _, f1 = prf1(out_c["fault1_flag"], fobs1)
                        elif fscen in ("F3_Aeva_Spikes_3pct", "F6_Aeva_StepBiasJump"):
                            _, _, f1 = prf1(out_c["fault2_flag"], fobs2)
                        else:
                            f1 = np.nan
                        win_rows.append({
                            "group": grp, "sequence": seq, "win_id": f"{seq}_w{wi}",
                            "channel": ch_name, "scenario": fscen, "candidate": cname,
                            "rmse_all": rmse, "fi_f1": f1,
                        })

    df_fp = pd.DataFrame(fp_rows)
    df_w = pd.DataFrame(win_rows)
    df_fp.to_csv(os.path.join(OUT, "phase2_candC_clean_fp_devcal.csv"), index=False)
    df_w.to_csv(os.path.join(OUT, "phase2_devcal_candidate_screening.csv"), index=False)
    return df_fp, df_w


def main():
    syn = run_synthetic_tests()
    with open(os.path.join(OUT, "phase2_synthetic_tests.json"), "w") as f:
        json.dump(syn, f, indent=2)
    print("=== PHASE 2 SYNTHETIC FIXTURES ===")
    print("Test A (unclipped extreme spike):", syn["test_A_unclipped_extreme_spike"])
    print("Test B (sat duration gating):\n", pd.DataFrame(syn["test_B_sat_duration_gating"]).to_string(index=False))
    print("Test C (freeze & quantization):\n", pd.DataFrame(syn["test_C_synthetic_freeze_and_quantization"]).to_string(index=False))
    print("Test D (Student-t normalization):", syn["test_D_student_t_normalization"])

    print("\n=== PHASE 2 DEV/CAL REAL-DATA SCREENING ===")
    df_fp, df_w = run_dev_cal_screening()
    print("\n--- Candidate C Clean Real-Data False Positives (Entire Dev + Cal Skyway Raw DMU41 Streams) ---")
    print(df_fp.groupby(["channel", "eps_rel"])[["n_samples", "n_fp", "fp_pct"]].agg({"n_samples": "sum", "n_fp": "sum", "fp_pct": "max"}).to_string())

    cols = ["V1_ScenarioTau", "V1_ConsistentTau", "CandA_RailBandRHS", "CandAB_Dur15ms", "CandAB_Dur25ms", "CandABC_Freeze250ms"]
    for ch in ["wz", "ay"]:
        print(f"\n--- Dev/Cal Mean RMSE ({ch}, N={df_w['win_id'].nunique()} windows across 6 Dev/Cal seqs) ---")
        piv = df_w[df_w["channel"] == ch].pivot_table(index="scenario", columns="candidate", values="rmse_all", aggfunc="mean")
        print(piv[cols].round(5).to_string())
        print(f"\n--- Dev/Cal Mean Fault Isolation F1 ({ch}) ---")
        piv_f1 = df_w[df_w["channel"] == ch].pivot_table(index="scenario", columns="candidate", values="fi_f1", aggfunc="mean")
        print(piv_f1[cols].round(3).to_string())


if __name__ == "__main__":
    main()
