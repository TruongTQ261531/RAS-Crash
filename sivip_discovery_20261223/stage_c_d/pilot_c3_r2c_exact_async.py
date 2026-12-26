#!/usr/bin/env python3
"""
Stage D Final Verification — Candidate C3 (K-MRDS v4):
Fixes the 1-line ratio2 weight-inversion bug from R2b (separating physical sensor weight ratio
(sig1_nom/sig2_eff)^2 from Student-t outlier scale sig1_rob) AND upgrades nearest-bin snapping
to exact sub-millisecond asynchronous sparse linear-interpolation operators H1, H2!
"""
import time
import numpy as np
import pandas as pd
from scipy import signal, sparse
from scipy.sparse.linalg import spsolve

import sys
sys.path.insert(0, "sivip_discovery_20261223/stage_c_d")
from pilot_c3_dual_imu_fusion import SEQS, load_tri_stream, build_d1_d2

def build_async_interp_matrix(t_obs, t_grid):
    """Build exact sparse piecewise-linear observation matrix H (M x N) mapping state x(t_grid) -> x(t_obs)."""
    n = len(t_grid)
    m = len(t_obs)
    if m == 0:
        return sparse.csc_matrix((0, n))
    dt = t_grid[1] - t_grid[0]
    pos = np.clip((t_obs - t_grid[0]) / dt, 0.0, n - 1.0 - 1e-12)
    idx0 = np.floor(pos).astype(int)
    alpha = pos - idx0
    rows = np.concatenate([np.arange(m), np.arange(m)])
    cols = np.concatenate([idx0, idx0 + 1])
    vals = np.concatenate([1.0 - alpha, alpha])
    return sparse.csc_matrix((vals, (rows, cols)), shape=(m, n))

def robust_mad_diff2(vals):
    if len(vals) < 10:
        return 1e-4
    return float(np.median(np.abs(np.diff(vals, n=2))) * 1.4826 / np.sqrt(6.0))

def kmrds_async(
    t_grid,
    t1, y1, sig1_nom,
    t2, y2, sig2_nom,
    tau1=None, tau2=None,
    q_d2_obs=1.5, q_d2_gap=30.0, q_b=2e5,
    is_accel=False,
    robust=True, enable_sat=True, enable_step_fault=True, enable_mems_vib_lp=True,
    nu=2.5, n_iter=12
):
    """
    Exact Asynchronous Multi-Rate K-MRDS (v4):
      - Exact sparse linear observation operators H1 (M1 x N), H2 (M2 x N) — ZERO binning jitter!
      - Clean separation between physical sensor precision ratio w2_0 = (sig1_nom/sig2_eff)^2
        and Student-t tail scale sig1_rob (prevents weight inversion AND prevents over-flagging road bumps!).
      - Out-of-band roof-vibration suppression (Hampel-safe 12 Hz LP on accel MEMS stream).
      - Vibration-immune 6 Hz edge-asymmetry 2-IMU step-jump fault isolation (breaks M=2 parity symmetry!).
      - Outlier-tolerant one-sided saturation likelihood for dual-IMU range extension!
    """
    n = len(t_grid)
    fs = 1.0 / (t_grid[1] - t_grid[0])
    D1, D2 = build_d1_d2(n)
    Pb = q_b * (D1.T @ D1) + 1e-8 * sparse.eye(n, format="csc")

    H1 = build_async_interp_matrix(t1, t_grid)
    H2 = build_async_interp_matrix(t2, t_grid)
    m1_n, m2_n = len(t1), len(t2)

    # Detect saturation flags strictly from sensor datasheet rails
    sat1_pos = np.zeros(m1_n, dtype=bool); sat1_neg = np.zeros(m1_n, dtype=bool)
    sat2_pos = np.zeros(m2_n, dtype=bool); sat2_neg = np.zeros(m2_n, dtype=bool)
    if enable_sat and tau1 is not None and m1_n > 0:
        tol1 = 1e-5 * tau1
        sat1_pos = y1 >= tau1 - tol1
        sat1_neg = y1 <= -tau1 + tol1
    if enable_sat and tau2 is not None and m2_n > 0:
        tol2 = 1e-5 * tau2
        sat2_pos = y2 >= tau2 - tol2
        sat2_neg = y2 <= -tau2 + tol2
    sat1 = sat1_pos | sat1_neg
    sat2 = sat2_pos | sat2_neg

    # Hampel-safe out-of-band vibration suppression on secondary MEMS accel stream
    y2_use = y2.copy()
    sig2_eff = sig2_nom
    if robust and enable_mems_vib_lp and is_accel and m2_n >= 25:
        v2_med = signal.medfilt(y2, kernel_size=7)
        mad2 = np.median(np.abs(y2 - v2_med)) * 1.4826 + 1e-6
        is_sp2 = np.abs(y2 - v2_med) > 4.0 * mad2
        v2_clean = np.where(is_sp2, v2_med, y2)
        b_v, a_v = signal.butter(4, 12.0 / 50.0, btype="low")
        v2_lp = signal.filtfilt(b_v, a_v, v2_clean)
        y2_use = np.where(is_sp2, y2, v2_lp)
        sig2_eff = max(0.55 * sig2_nom, 0.15)

    # PHYSICAL sensor precision ratio (strictly from sensor specs, NEVER inverted by signal roughness!)
    ratio2 = (sig1_nom / sig2_eff) ** 2
    # Student-t tail scales (roughness-aware so genuine sharp road bumps on DMU41 are NEVER rejected!)
    sig1_rob = max(sig1_nom, 3.0 * robust_mad_diff2(y1[~sat1])) if np.sum(~sat1) > 10 else sig1_nom
    sig2_rob = max(sig2_eff, 2.5 * robust_mad_diff2(y2_use[~sat2])) if np.sum(~sat2) > 10 else sig2_eff

    # Plain Gaussian multi-rate baseline
    if not robust:
        Px = q_d2_obs * (D2.T @ D2)
        W1 = sparse.eye(m1_n, format="csc")
        W2 = ratio2 * sparse.eye(m2_n, format="csc")
        H1tW1 = H1.T @ W1; H2tW2 = H2.T @ W2
        A11 = H1tW1 @ H1 + H2tW2 @ H2 + Px
        A12 = H2tW2 @ H2
        A22 = H2tW2 @ H2 + Pb + 1e-6 * sparse.eye(n, format="csc")
        A = sparse.bmat([[A11, A12], [A12, A22]], format="csc")
        rhs = np.concatenate([H1tW1 @ y1 + H2tW2 @ y2, H2tW2 @ y2])
        sol = spsolve(A, rhs)
        return sol[:n], sol[n:], np.zeros(m1_n), np.zeros(m2_n)

    # ---- Step 1: Robust initial relative bias b0 on unsaturated overlap ----
    y1_on_g = np.interp(t_grid, t1[~sat1], y1[~sat1]) if np.any(~sat1) else np.zeros(n)
    y2_on_g = np.interp(t_grid, t2[~sat2], y2_use[~sat2]) if np.any(~sat2) else np.zeros(n)
    # Mark grid bins covered by IMU1 (within 15 ms of an unsaturated IMU1 sample)
    cov1 = np.zeros(n, dtype=bool)
    if np.any(~sat1):
        t1u = t1[~sat1]
        pos1 = np.searchsorted(t1u, t_grid)
        d_left = np.where(pos1 > 0, np.abs(t_grid - t1u[np.clip(pos1 - 1, 0, len(t1u) - 1)]), 1e9)
        d_right = np.where(pos1 < len(t1u), np.abs(t1u[np.clip(pos1, 0, len(t1u) - 1)] - t_grid), 1e9)
        cov1 = np.minimum(d_left, d_right) < 0.015
    cov2 = np.zeros(n, dtype=bool)
    if np.any(~sat2):
        t2u = t2[~sat2]
        pos2 = np.searchsorted(t2u, t_grid)
        d_left = np.where(pos2 > 0, np.abs(t_grid - t2u[np.clip(pos2 - 1, 0, len(t2u) - 1)]), 1e9)
        d_right = np.where(pos2 < len(t2u), np.abs(t2u[np.clip(pos2, 0, len(t2u) - 1)] - t_grid), 1e9)
        cov2 = np.minimum(d_left, d_right) < 0.025

    both_cov = cov1 & cov2
    b0 = float(np.median(y2_on_g[both_cov] - y1_on_g[both_cov])) if np.sum(both_cov) >= 5 else 0.0

    # ---- Step 2: Vibration-Immune 6 Hz Edge-Asymmetry 2-IMU Step-Jump Isolator ----
    y1_med = signal.medfilt(y1_on_g, kernel_size=9)
    y2_med = signal.medfilt(y2_on_g - b0, kernel_size=9)
    f1_grid = np.zeros(n, dtype=bool)
    f2_grid = np.zeros(n, dtype=bool)
    if enable_step_fault:
        b_s, a_s = signal.butter(2, 6.0 / (fs / 2.0), btype="low")
        y1_lp = signal.filtfilt(b_s, a_s, y1_med)
        y2_lp = signal.filtfilt(b_s, a_s, y2_med)
        diff_lp = y1_lp - y2_lp
        base_diff = float(np.median(diff_lp))
        mad_diff = float(np.median(np.abs(diff_lp - base_diff)) * 1.4826)
        sig_diff = max(np.sqrt(sig1_nom**2 + sig2_eff**2), mad_diff)
        disagree = np.abs(diff_lp - base_diff) > max(4.5 * sig_diff, 6.0 * sig1_nom)
        if np.any(disagree):
            k_st = 12
            d_y1 = np.zeros(n); d_y2 = np.zeros(n)
            d_y1[k_st:-k_st] = np.abs(y1_lp[2*k_st:] - y1_lp[:-2*k_st])
            d_y2[k_st:-k_st] = np.abs(y2_lp[2*k_st:] - y2_lp[:-2*k_st])
            padded = np.concatenate([[False], disagree, [False]])
            starts = np.where(padded[1:] & ~padded[:-1])[0]
            ends = np.where(~padded[1:] & padded[:-1])[0]
            for st_i, en_i in zip(starts, ends):
                if en_i - st_i < 15: continue
                s_pad = max(0, st_i - 4); e_pad = min(n, en_i + 4)
                j1_l, j2_l = [], []
                for edge in [st_i, en_i]:
                    if k_st <= edge <= n - k_st - 1:
                        lo, hi = max(k_st, edge - k_st), min(n - k_st - 1, edge + k_st)
                        if hi > lo:
                            j1_l.append(float(np.max(d_y1[lo:hi])))
                            j2_l.append(float(np.max(d_y2[lo:hi])))
                if not j1_l: continue
                j1, j2 = max(j1_l), max(j2_l)
                if j1 > 1.6 * j2 and j1 > 3.5 * sig_diff:
                    f1_grid[s_pad:e_pad] = True
                elif j2 > 1.6 * j1 and j2 > 3.5 * sig_diff:
                    f2_grid[s_pad:e_pad] = True

    # Map grid fault flags onto exact observation indices
    f1_obs = (H1 @ f1_grid.astype(float)) > 0.5
    f2_obs = (H2 @ f2_grid.astype(float)) > 0.5

    # Re-estimate clean b0 excluding isolated step faults
    both_clean = both_cov & (~f1_grid) & (~f2_grid)
    if np.sum(both_clean) >= 5:
        b0 = float(np.median(y2_on_g[both_clean] - y1_on_g[both_clean]))
        y2_med = signal.medfilt(y2_on_g - b0, kernel_size=9)

    # Robust initialization preserving clean tactical IMU1 bandwidth
    y1_hampel = np.where(np.abs(y1_on_g - y1_med) > 4.0 * sig1_rob, y1_med, y1_on_g)
    use1_init = cov1 & (~f1_grid)
    x = np.where(use1_init, y1_hampel, y2_med)
    b = np.full(n, b0)

    # Adaptive smoothness q_d2(t): light when primary IMU1 healthy (ZERO over-smoothing!), stronger in gaps/faults!
    d2_primary_missing = (~cov1[1:-1]) | f1_grid[1:-1]
    q_d2_vec = np.where(d2_primary_missing, q_d2_gap, q_d2_obs)
    Px = D2.T @ sparse.diags(q_d2_vec, 0, shape=(n - 2, n - 2), format="csc") @ D2

    # ---- Step 3: Student-t IRLS + One-Sided Saturation on Exact Asynchronous Operators ----
    for it in range(n_iter):
        x1_pred = H1 @ x
        x2_pred = H2 @ (x + b)
        r1 = y1 - x1_pred
        r2 = y2_use - x2_pred

        m1 = (nu + 1.0) / (nu + (r1 ** 2) / (sig1_rob ** 2))
        m2 = (nu + 1.0) / (nu + (r2 ** 2) / (sig2_rob ** 2))

        w1 = np.where(~sat1, m1, 0.0)
        w2 = np.where(~sat2, ratio2 * m2, 0.0)
        if it < 4:
            w1[f1_obs] *= 1e-4
            w2[f2_obs] *= 1e-4

        if enable_sat and tau1 is not None and np.any(sat1):
            v1_p = np.maximum(0.0, tau1 - x1_pred)
            v1_n = np.maximum(0.0, x1_pred - (-tau1))
            sat_sc1 = max((0.20 * tau1) ** 2, 9.0 * sig1_rob**2)
            w1 += np.where(sat1_pos & (v1_p > 0), (nu + 1.0) / (nu + v1_p**2 / sat_sc1), 0.0)
            w1 += np.where(sat1_neg & (v1_n > 0), (nu + 1.0) / (nu + v1_n**2 / sat_sc1), 0.0)
        if enable_sat and tau2 is not None and np.any(sat2):
            v2_p = np.maximum(0.0, tau2 - x2_pred)
            v2_n = np.maximum(0.0, x2_pred - (-tau2))
            sat_sc2 = max((0.20 * tau2) ** 2, 9.0 * sig2_rob**2)
            w2 += np.where(sat2_pos & (v2_p > 0), ratio2 * (nu + 1.0) / (nu + v2_p**2 / sat_sc2), 0.0)
            w2 += np.where(sat2_neg & (v2_n > 0), ratio2 * (nu + 1.0) / (nu + v2_n**2 / sat_sc2), 0.0)

        W1 = sparse.diags(w1, 0, format="csc")
        W2 = sparse.diags(w2, 0, format="csc")
        H1tW1 = H1.T @ W1; H2tW2 = H2.T @ W2
        A11 = H1tW1 @ H1 + H2tW2 @ H2 + Px
        A12 = H2tW2 @ H2
        A22 = H2tW2 @ H2 + Pb + 1e-4 * sparse.eye(n, format="csc")
        A = sparse.bmat([[A11, A12], [A12, A22]], format="csc")
        rhs = np.concatenate([H1tW1 @ y1 + H2tW2 @ y2_use, H2tW2 @ y2_use + 1e-4 * b0])
        sol = spsolve(A, rhs)
        x, b = sol[:n], sol[n:]

    return x, b, f1_obs.astype(float), f2_obs.astype(float)

def single_imu_async_student_t(t_grid, t1, y1, sig1_nom, q_d2=1.0, nu=2.5, n_iter=12):
    n = len(t_grid)
    _, D2 = build_d1_d2(n)
    P = q_d2 * (D2.T @ D2)
    H1 = build_async_interp_matrix(t1, t_grid)
    sig1_rob = max(sig1_nom, 3.0 * robust_mad_diff2(y1))
    x = signal.medfilt(np.interp(t_grid, t1, y1), kernel_size=9)
    for _ in range(n_iter):
        r = y1 - (H1 @ x)
        w = (nu + 1.0) / (nu + r**2 / sig1_rob**2)
        W = sparse.diags(w, 0, format="csc")
        x = spsolve(H1.T @ W @ H1 + P, H1.T @ (w * y1))
    return x

def main():
    streams = {route: load_tri_stream(seq) for seq, route in SEQS}
    b_lp, a_lp = signal.butter(4, 10.0 / 100.0, btype="low")

    # ---- TASK 3A: All 50 REAL ~290 ms DMU41 driver dropouts ----
    rows_3a = []
    for route, st in streams.items():
        t_d, w_d, a_d = st["t_d"], st["w_d"], st["a_d"]
        t_a, w_a, a_a = st["t_a"], st["w_a"], st["a_a"]
        t_g, w_g, a_g = st["t_g"], st["w_g"], st["a_g"]
        r_ad = st["r_ad"]
        for gi_num, gi in enumerate(np.where(np.diff(t_d) > 0.050)[0]):
            tg0, tg1 = t_d[gi], t_d[gi + 1]
            if tg0 - 2.0 < max(t_d[0], t_a[0], t_g[0]) or tg1 + 2.0 > min(t_d[-1], t_a[-1], t_g[-1]): continue
            t_mid = 0.5 * (tg0 + tg1)
            t_grid = np.arange(t_mid - 2.0, t_mid + 2.0, 0.005)
            gap_mask = (t_grid > tg0) & (t_grid < tg1)
            if np.sum(gap_mask) < 5: continue
            m_d = (t_d >= t_grid[0]) & (t_d <= t_grid[-1])
            m_a = (t_a >= t_grid[0]) & (t_a <= t_grid[-1])
            t1 = t_d[m_d]; t2 = t_a[m_a]

            w_a_win = np.column_stack([np.interp(t_grid, t2, w_a[m_a, i]) for i in range(3)])
            w_a_sm = signal.filtfilt(b_lp, a_lp, w_a_win, axis=0)
            dw_a_sm = np.gradient(w_a_sm, 0.005, axis=0)
            lever_g = np.cross(dw_a_sm, r_ad) + np.cross(w_a_sm, np.cross(w_a_sm, r_ad))
            lever_on_t2 = np.column_stack([np.interp(t2, t_grid, lever_g[:, i]) for i in range(3)])

            for ch_name, ch_i, is_gyro in [("wz", 2, True), ("ay", 1, False), ("ax", 0, False)]:
                if is_gyro:
                    y1 = w_d[m_d, ch_i]; y2 = w_a[m_a, ch_i]
                    gt = np.interp(t_grid, t_g, w_g[:, ch_i])
                    sig1, sig2, q_obs, q_gap = 0.002, 0.0035, 3.0, 120.0
                else:
                    y1 = a_d[m_d, ch_i]; y2 = a_a[m_a, ch_i] - lever_on_t2[:, ch_i]
                    gt_raw = np.interp(t_grid, t_g, a_g[:, ch_i])
                    gt_on_t1 = np.interp(t1, t_g, a_g[:, ch_i])
                    gt = gt_raw + float(np.median(y1 - gt_on_t1))
                    sig1, sig2, q_obs, q_gap = 0.06, 0.30, 0.25, 20.0

                x_b0 = np.interp(t_grid, t1, y1)
                b_loc = float(np.median(np.interp(t1, t2, y2) - y1))
                x_b2 = signal.filtfilt(b_lp, a_lp, np.interp(t_grid, t2, y2 - b_loc))
                x_b4, _, _, _ = kmrds_async(t_grid, t1, y1, sig1, t2, y2, sig2, q_d2_obs=q_gap, robust=False, is_accel=not is_gyro)
                t0 = time.perf_counter()
                x_p4, _, _, _ = kmrds_async(t_grid, t1, y1, sig1, t2, y2, sig2, q_d2_obs=q_obs, q_d2_gap=q_gap, robust=True, is_accel=not is_gyro)
                rt = (time.perf_counter() - t0) * 1000.0
                for mname, xh in [("B0_DMU_Linear", x_b0), ("B2_Aeva_LP10", x_b2), ("B4_Gauss_MR_DualRTS", x_b4), ("P_C3_KMRDS_v4", x_p4)]:
                    rows_3a.append({"channel": ch_name, "method": mname,
                                    "rmse_gap": float(np.sqrt(np.mean((xh[gap_mask]-gt[gap_mask])**2))),
                                    "p90": float(np.sqrt(np.mean((xh[gap_mask]-gt[gap_mask])**2))), "rt_ms": rt if mname=="P_C3_KMRDS_v4" else 0.0})
    df3a = pd.DataFrame(rows_3a)
    print("\n================ C3 R2c (EXACT ASYNC v4) TASK 3A: ALL 50 REAL ~290 ms DROPOUTS ================")
    for ch in ["wz", "ay", "ax"]:
        print(f"\n--- {ch} ---")
        print(df3a[df3a["channel"]==ch].groupby("method", sort=False).agg(
            rmse_gap=("rmse_gap", "mean"), p90_rmse=("p90", lambda x: np.percentile(x, 90)), rt_ms=("rt_ms", "mean")
        ).round(5).to_string())

    # ---- TASK 3B: All 6 Dual-IMU Fault Scenarios on BOTH wz AND ay ----
    rng = np.random.default_rng(20261224)
    rows_3b = []
    scenarios = ["F1_DMU_500ms_Drop", "F2_DMU_Spikes_2pct", "F3_Aeva_Spikes_3pct",
                 "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F6_Aeva_StepBiasJump"]
    for route, st in streams.items():
        t_d, w_d, a_d = st["t_d"], st["w_d"], st["a_d"]
        t_a, w_a, a_a = st["t_a"], st["w_a"], st["a_a"]
        r_ad = st["r_ad"]
        dt_d = np.diff(t_d)
        bad = np.zeros(len(t_d), dtype=bool); bad[:-1] |= (dt_d > 0.008); bad[1:] |= (dt_d > 0.008)
        bad_cs = np.concatenate([[0], np.cumsum(bad)])
        t_min, t_max = max(t_d[0], t_a[0]) + 5.0, min(t_d[-1], t_a[-1]) - 5.0
        cands = [(np.max(np.abs(a_d[s:s+1000, 1]))/2.5 + np.max(np.abs(w_d[s:s+1000, 2]))/0.35, s)
                 for s in range(500, len(t_d) - 1500, 200)
                 if t_d[s] >= t_min and t_d[s+1000] <= t_max and bad_cs[s+1000] - bad_cs[s] == 0]
        cands.sort(reverse=True)
        chosen = []
        for _, s in cands:
            if all(abs(s - c) >= 2000 for c in chosen):
                chosen.append(s)
                if len(chosen) >= 6: break

        for wi, s in enumerate(sorted(chosen)):
            t_grid = np.arange(t_d[s], t_d[s] + 5.0, 0.005)[:1000]
            m_d = (t_d >= t_grid[0]) & (t_d <= t_grid[-1])
            m_a = (t_a >= t_grid[0]) & (t_a <= t_grid[-1])
            t1_c = t_d[m_d]; t2_c = t_a[m_a]

            w_a_win = np.column_stack([np.interp(t_grid, t2_c, w_a[m_a, i]) for i in range(3)])
            w_a_sm = signal.filtfilt(b_lp, a_lp, w_a_win, axis=0)
            dw_a_sm = np.gradient(w_a_sm, 0.005, axis=0)
            lever_g = np.cross(dw_a_sm, r_ad) + np.cross(w_a_sm, np.cross(w_a_sm, r_ad))
            lever_on_t2 = np.column_stack([np.interp(t2_c, t_grid, lever_g[:, i]) for i in range(3)])

            for ch_name, ch_i, is_gyro in [("wz", 2, True), ("ay", 1, False)]:
                if is_gyro:
                    gt = np.interp(t_grid, t_d, w_d[:, ch_i])
                    y1_c = w_d[m_d, ch_i].copy(); y2_c = w_a[m_a, ch_i].copy()
                    sig1, sig2, q_obs, q_gap = 0.002, 0.0035, 3.0, 120.0
                    spike_sc, clip_tau, jump_amp = 0.35, 0.20, 0.15
                else:
                    gt = np.interp(t_grid, t_d, a_d[:, ch_i])
                    y1_c = a_d[m_d, ch_i].copy(); y2_c = a_a[m_a, ch_i] - lever_on_t2[:, ch_i]
                    sig1, sig2, q_obs, q_gap = 0.06, 0.30, 0.25, 20.0
                    spike_sc, clip_tau, jump_amp = 4.0, 1.8, 2.5

                for fscen in scenarios:
                    t1, y1 = t1_c.copy(), y1_c.copy()
                    t2, y2 = t2_c.copy(), y2_c.copy()
                    fault_mask = np.zeros(len(t_grid), dtype=bool)
                    tau1_arg = None
                    if fscen == "F1_DMU_500ms_Drop":
                        t_drop0, t_drop1 = t_grid[450], t_grid[550]
                        keep = ~((t1 >= t_drop0) & (t1 <= t_drop1))
                        t1, y1 = t1[keep], y1[keep]
                        fault_mask[450:550] = True
                    elif fscen == "F2_DMU_Spikes_2pct":
                        sp = rng.random(len(t1)) < 0.02
                        y1[sp] += rng.choice([-1.0, 1.0], np.sum(sp)) * rng.uniform(0.6, 1.5, np.sum(sp)) * spike_sc
                        # mark grid samples within 5 ms of spikes
                        for ts in t1[sp]: fault_mask |= (np.abs(t_grid - ts) < 0.005)
                    elif fscen == "F3_Aeva_Spikes_3pct":
                        sp = rng.random(len(t2)) < 0.03
                        y2[sp] += rng.choice([-1.0, 1.0], np.sum(sp)) * rng.uniform(0.6, 1.5, np.sum(sp)) * spike_sc
                        for ts in t2[sp]: fault_mask |= (np.abs(t_grid - ts) < 0.008)
                    elif fscen == "F4_DMU_Saturation":
                        y1 = np.clip(y1, -clip_tau, clip_tau)
                        fault_mask = np.abs(gt) > clip_tau
                        tau1_arg = clip_tau
                    elif fscen == "F5_DMU_StepBiasJump":
                        t_j0, t_j1 = t_grid[400], t_grid[700]
                        y1[(t1 >= t_j0) & (t1 <= t_j1)] += jump_amp
                        fault_mask[400:700] = True
                    elif fscen == "F6_Aeva_StepBiasJump":
                        t_j0, t_j1 = t_grid[400], t_grid[700]
                        y2[(t2 >= t_j0) & (t2 <= t_j1)] += jump_amp
                        fault_mask[400:700] = True

                    x_b0 = np.interp(t_grid, t1, y1)
                    x_b1_rob = single_imu_async_student_t(t_grid, t1, y1, sig1, q_d2=q_obs)
                    b_loc = float(np.median(np.interp(t1, t2, y2) - y1))
                    x_b2 = signal.filtfilt(b_lp, a_lp, np.interp(t_grid, t2, y2 - b_loc))
                    x_b4, _, _, _ = kmrds_async(t_grid, t1, y1, sig1, t2, y2, sig2, q_d2_obs=q_obs, robust=False, is_accel=not is_gyro)
                    t0 = time.perf_counter()
                    x_p4, _, _, _ = kmrds_async(t_grid, t1, y1, sig1, t2, y2, sig2, tau1=tau1_arg, q_d2_obs=q_obs, q_d2_gap=q_gap, robust=True, is_accel=not is_gyro)
                    rt = (time.perf_counter() - t0) * 1000.0

                    for mname, xh in [
                        ("B0_DMU_Linear", x_b0), ("B1_DMU_StudentT_RTS", x_b1_rob),
                        ("B2_Aeva_LP10", x_b2), ("B4_Gauss_MR_DualRTS", x_b4), ("P_C3_KMRDS_v4", x_p4)
                    ]:
                        rows_3b.append({
                            "task": fscen, "channel": ch_name, "method": mname,
                            "rmse_all": float(np.sqrt(np.mean((xh - gt)**2))),
                            "rmse_fault": float(np.sqrt(np.mean((xh[fault_mask] - gt[fault_mask])**2))) if np.any(fault_mask) else np.nan,
                            "rt_ms": rt if mname == "P_C3_KMRDS_v4" else 0.0,
                        })
    df3b = pd.DataFrame(rows_3b)
    df3b.to_csv("sivip_discovery_20261223/stage_c_d/pilot_c3_r2c_async_v4.csv", index=False)
    print("\n================ C3 R2c (EXACT ASYNC v4) TASK 3B: 6 FAULT SCENARIOS (wz & ay) ================")
    for ch in ["wz", "ay"]:
        print(f"\n=== Channel: {ch} ===")
        for fscen in scenarios:
            print(f"\n--- {fscen} ---")
            sub = df3b[(df3b["channel"] == ch) & (df3b["task"] == fscen)]
            print(sub.groupby("method", sort=False)[["rmse_all", "rmse_fault", "rt_ms"]].mean().round(5).to_string())

if __name__ == "__main__":
    main()
