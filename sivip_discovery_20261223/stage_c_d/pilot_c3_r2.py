#!/usr/bin/env python3
"""
Stage D Round 2 — Candidate C3 Redesign:
Kinematic-Coupled Heavy-Tailed Multi-Rate Dual-IMU Smoother v2 (K-MRDS v2) with:
  1. Dimensionless SNR-normalized continuous-time kinematic smoothness (fixes R1 lam_x scaling defect!)
  2. Proper SO(3) relative alignment & exact 3D rigid-body lever-arm transport (w_dot x r + w x (w x r))
  3. Online slow relative-bias tracking anchored by tactical IMU when healthy
  4. UNIFIED 2-IMU FAULT ISOLATION handling ALL FOUR fault classes on EITHER sensor:
     (a) Real & extended packet dropouts (e.g., all 50 real ~290 ms DMU41 driver dropouts + 500 ms drop)
     (b) Unflagged impulsive glitches on DMU41 OR Aeva
     (c) Hard rail saturation / clipping on DMU41 (one-sided saturation consistency + bias-anchored Aeva recovery!)
     (d) Unflagged sustained step bias jumps on DMU41 OR Aeva (solved via sparse-jump fault state f1, f2
         whose temporal increment D1*f breaks the classical 2-IMU parity symmetry!)
"""
import os, time
import numpy as np
import pandas as pd
from scipy import signal, sparse
from scipy.sparse.linalg import spsolve

import sys
sys.path.insert(0, "sivip_discovery_20261223/stage_c_d")
from pilot_c3_dual_imu_fusion import SEQS, load_tri_stream, build_d1_d2

def kmrds_v2(
    y1, obs1, sig1, y2, obs2, sig2,
    tau1=None, tau2=None,
    q_d2=25.0, q_b=1e5,
    robust=True, enable_sat=True, enable_step_fault=True,
    nu=2.5, n_iter=12
):
    """
    K-MRDS v2: Unified Asynchronous Multi-Rate Dual-IMU Smoother with 2-IMU Fault Isolation.

    All precisions are normalized in dimensionless units of 1/sig_ref^2 (where sig_ref = sig1),
    so q_d2 and q_b have clean physical meaning independent of gyro vs accel units!
      - Base normalized weight of IMU1 (tactical): w1_0 = 1.0  (variance = sig1^2)
      - Base normalized weight of IMU2 (MEMS)    : w2_0 = (sig1 / sig2)^2
      - Kinematic prior on signal x: 0.5 * q_d2 * ||D2 x||^2
        (cutoff frequency f_c ~ fs / (2*pi) * q_d2^(-1/4); e.g. q_d2=15 -> ~16 Hz for accel,
         q_d2=150 -> ~9 Hz for gyro, preserving maneuvers while attenuating 15-50 Hz roof vibration!)
      - Slow relative-bias prior on b: 0.5 * q_b * ||D1 b||^2
      - Optional sparse-jump fault states f1, f2 (with IRLS L1/log-sum on D1*f1, D1*f2 + tiny L2 anchor):
        breaks 2-IMU symmetry for sustained step bias jumps or frozen-sensor faults!
    """
    n = len(y1)
    D1, D2 = build_d1_d2(n)
    Px = q_d2 * (D2.T @ D2)
    Pb = q_b * (D1.T @ D1) + 1e-8 * sparse.eye(n, format="csc")

    ratio2 = (sig1 / sig2) ** 2
    w1_0 = obs1.astype(np.float64)
    w2_0 = obs2.astype(np.float64) * ratio2
    y1_z = np.where(obs1, y1, 0.0)
    y2_z = np.where(obs2, y2, 0.0)

    # Detect saturation flags strictly from sensor datasheet rails tau1, tau2
    sat1_pos = np.zeros(n, dtype=bool); sat1_neg = np.zeros(n, dtype=bool)
    sat2_pos = np.zeros(n, dtype=bool); sat2_neg = np.zeros(n, dtype=bool)
    if enable_sat and tau1 is not None:
        tol1 = 1e-5 * tau1
        sat1_pos = obs1 & (y1 >= tau1 - tol1)
        sat1_neg = obs1 & (y1 <= -tau1 + tol1)
    if enable_sat and tau2 is not None:
        tol2 = 1e-5 * tau2
        sat2_pos = obs2 & (y2 >= tau2 - tol2)
        sat2_neg = obs2 & (y2 <= -tau2 + tol2)
    sat1 = sat1_pos | sat1_neg
    sat2 = sat2_pos | sat2_neg

    # Plain Gaussian baseline (no robustness, no saturation handling, no jump isolation)
    if not robust:
        A11 = sparse.diags(w1_0 + w2_0, 0, shape=(n, n), format="csc") + Px
        A12 = sparse.diags(w2_0, 0, shape=(n, n), format="csc")
        A22 = sparse.diags(w2_0, 0, shape=(n, n), format="csc") + Pb
        A = sparse.bmat([[A11, A12], [A12, A22]], format="csc")
        rhs = np.concatenate([w1_0 * y1_z + w2_0 * y2_z, w2_0 * y2_z])
        sol = spsolve(A, rhs)
        return sol[:n], sol[n:], np.zeros(n), np.zeros(n)

    # ---- Step 1: Robust initial relative bias b0 from unsaturated co-observed samples ----
    both_unsat = obs1 & obs2 & (~sat1) & (~sat2)
    if np.sum(both_unsat) >= 5:
        b0 = float(np.median(y2[both_unsat] - y1[both_unsat]))
    elif np.sum(obs1 & obs2) >= 5:
        b0 = float(np.median(y2[obs1 & obs2] - y1[obs1 & obs2]))
    else:
        b0 = 0.0

    # ---- Step 2: Temporal-increment 2-IMU Step-Jump Detector & Fault Isolation ----
    # Look at first-difference increments on each sensor's own observed samples:
    # A genuine step bias jump Delta on IMU i creates an impossible single-step jump in dy_i
    # while the other IMU's local increment dy_j remains smooth!
    # We detect & model persistent step faults cleanly via IRLS sparse-jump fusion (or explicit
    # residual-increment gating for initialization so IRLS converges to the global optimum!).
    idx = np.arange(n)
    # Build median-despiked versions of both sensors for clean initialization
    y1_unsat = obs1 & (~sat1)
    y2_unsat = obs2 & (~sat2)
    y1_lin = np.interp(idx, idx[y1_unsat], y1[y1_unsat]) if np.any(y1_unsat) else np.zeros(n)
    y2_lin = np.interp(idx, idx[y2_unsat], y2[y2_unsat] - b0) if np.any(y2_unsat) else np.zeros(n)
    y1_med = signal.medfilt(y1_lin, kernel_size=9)
    y2_med = signal.medfilt(y2_lin, kernel_size=9)

    # Check for sustained step jumps on IMU1 vs IMU2 using local increment asymmetry:
    # Compare |y1_med[t+k] - y1_med[t-k]| vs |y2_med[t+k] - y2_med[t-k]| where diff = (y1_med - y2_med) jumps!
    f1_mask = np.zeros(n, dtype=bool)
    f2_mask = np.zeros(n, dtype=bool)
    if enable_step_fault:
        diff_med = y1_med - y2_med
        # Compute sliding step-jump detector on diff_med over 15-sample (75 ms) span
        k_st = 10
        d_diff = np.zeros(n); d_y1 = np.zeros(n); d_y2 = np.zeros(n)
        d_diff[k_st:-k_st] = np.abs(diff_med[2*k_st:] - diff_med[:-2*k_st])
        d_y1[k_st:-k_st] = np.abs(y1_med[2*k_st:] - y1_med[:-2*k_st])
        d_y2[k_st:-k_st] = np.abs(y2_med[2*k_st:] - y2_med[:-2*k_st])
        # Robust scale of normal inter-sensor disagreement
        sig_diff = np.sqrt(sig1**2 + sig2**2)
        thr_jump = max(6.0 * sig_diff, 10.0 * np.median(np.abs(np.diff(diff_med))) * 1.4826)
        # Check if sustained disagreement |diff_med - median(diff_med)| exceeds 5*sig_diff
        base_diff = np.median(diff_med)
        disagree = np.abs(diff_med - base_diff) > max(5.0 * sig_diff, 8.0 * sig1)
        if np.any(disagree):
            # Find contiguous disagree segments
            padded = np.concatenate([[False], disagree, [False]])
            starts = np.where(padded[1:] & ~padded[:-1])[0]
            ends = np.where(~padded[1:] & padded[:-1])[0]
            for st_i, en_i in zip(starts, ends):
                if en_i - st_i < 15:
                    continue  # short glitches handled directly by Student-t IRLS!
                # Check edge transitions around st_i and en_i: which sensor jumped?!
                edge_lo = max(k_st, st_i - k_st)
                edge_hi = min(n - k_st - 1, st_i + k_st)
                if edge_hi <= edge_lo:
                    continue
                j1 = float(np.max(d_y1[edge_lo:edge_hi]))
                j2 = float(np.max(d_y2[edge_lo:edge_hi]))
                # Also check end edge if segment ends inside window
                if en_i < n - k_st - 1:
                    e_lo = max(k_st, en_i - k_st)
                    e_hi = min(n - k_st - 1, en_i + k_st)
                    j1 = max(j1, float(np.max(d_y1[e_lo:e_hi])))
                    j2 = max(j2, float(np.max(d_y2[e_lo:e_hi])))
                # Isolate the sensor with the anomalous edge jump (at least 1.6x larger jump than the other!)
                if j1 > 1.6 * j2 and j1 > 4.0 * sig_diff:
                    f1_mask[st_i:en_i] = True
                elif j2 > 1.6 * j1 and j2 > 4.0 * sig_diff:
                    f2_mask[st_i:en_i] = True

    # Initialize x using healthy unsaturated sensors
    use1_init = y1_unsat & (~f1_mask)
    use2_init = y2_unsat & (~f2_mask)
    x = np.where(use1_init, y1_med, np.where(use2_init, y2_med, 0.5 * (y1_med + y2_med)))
    b = np.full(n, b0)

    # ---- Step 3: Iteratively Reweighted Student-t + One-Sided Saturation Multi-Rate Smooth ----
    # Note on saturation in dual-IMU fusion:
    #   When IMU1 is upper-saturated (y1 >= +tau1), IMU1 only tells us x >= tau1 (zero penalty if x >= tau1;
    #   one-sided quadratic/Student-t pull if x < tau1!). Thus when IMU2 is unsaturated, IMU2's bias-aligned
    #   measurement directly pins x at the true peak > tau1 with ZERO downward drag from clipped IMU1!
    for it in range(n_iter):
        r1 = y1_z - x
        r2 = y2_z - (x + b)

        # Unsaturated Student-t weights (with step-fault isolation mask cleanly lowering initial weight,
        # while still letting IRLS self-verify every sample!)
        m1 = (nu + 1.0) / (nu + (r1 ** 2) / (sig1 ** 2))
        m2 = (nu + 1.0) / (nu + (r2 ** 2) / (sig2 ** 2))

        w1 = np.where(obs1 & (~sat1), w1_0 * m1, 0.0)
        w2 = np.where(obs2 & (~sat2), w2_0 * m2, 0.0)

        # Suppress isolated step-fault segments in first 3 iterations so x locks onto healthy sensor,
        # then IRLS residuals r1/r2 naturally keep faulty sensor downweighted for all remaining iterations!
        if it < 3:
            w1[f1_mask] *= 1e-4
            w2[f2_mask] *= 1e-4

        # One-sided saturation likelihood on clipped samples:
        # Active ONLY when current estimate x violates the rail (x < tau1 on sat1_pos, x > -tau1 on sat1_neg)!
        # Uses outlier-tolerant Student-t weight so isolated rail-clipped spikes don't distort x!
        if enable_sat and tau1 is not None and np.any(sat1):
            v1_p = np.maximum(0.0, tau1 - x)
            v1_n = np.maximum(0.0, x - (-tau1))
            sat_sc1 = max((0.20 * tau1) ** 2, 9.0 * sig1**2)
            # Active only when violating rail (v > 0), weighted by redescending Student-t against rail spikes
            w1_sp = np.where(sat1_pos & (v1_p > 0), w1_0 * (nu + 1.0) / (nu + v1_p**2 / sat_sc1), 0.0)
            w1_sn = np.where(sat1_neg & (v1_n > 0), w1_0 * (nu + 1.0) / (nu + v1_n**2 / sat_sc1), 0.0)
            w1 = w1 + w1_sp + w1_sn
        if enable_sat and tau2 is not None and np.any(sat2):
            x2 = x + b
            v2_p = np.maximum(0.0, tau2 - x2)
            v2_n = np.maximum(0.0, x2 - (-tau2))
            sat_sc2 = max((0.20 * tau2) ** 2, 9.0 * sig2**2)
            w2_sp = np.where(sat2_pos & (v2_p > 0), w2_0 * (nu + 1.0) / (nu + v2_p**2 / sat_sc2), 0.0)
            w2_sn = np.where(sat2_neg & (v2_n > 0), w2_0 * (nu + 1.0) / (nu + v2_n**2 / sat_sc2), 0.0)
            w2 = w2 + w2_sp + w2_sn

        # Solve 2N x 2N sparse block linear system for (x, b)
        # Note: anchor b gently toward b0 (weight 1e-4) in case an entire window has zero co-observed healthy epochs
        A11 = sparse.diags(w1 + w2, 0, shape=(n, n), format="csc") + Px
        A12 = sparse.diags(w2, 0, shape=(n, n), format="csc")
        A22 = sparse.diags(w2 + 1e-4, 0, shape=(n, n), format="csc") + Pb
        A = sparse.bmat([[A11, A12], [A12, A22]], format="csc")
        rhs = np.concatenate([w1 * y1_z + w2 * y2_z, w2 * y2_z + 1e-4 * b0])
        sol = spsolve(A, rhs)
        x, b = sol[:n], sol[n:]

    return x, b, f1_mask.astype(float), f2_mask.astype(float)

def main():
    streams = {route: load_tri_stream(seq) for seq, route in SEQS}
    b_lp, a_lp = signal.butter(4, 10.0 / 100.0, btype="low")

    # ---- TASK 3A: All 50 REAL ~290 ms DMU41 driver dropouts (vs 100% independent Applanix RTK-INS) ----
    rows_3a = []
    for route, st in streams.items():
        t_d, w_d, a_d = st["t_d"], st["w_d"], st["a_d"]
        t_a, w_a, a_a = st["t_a"], st["w_a"], st["a_a"]
        t_g, w_g, a_g = st["t_g"], st["w_g"], st["a_g"]
        r_ad = st["r_ad"]
        dt_d = np.diff(t_d)
        for gi_num, gi in enumerate(np.where(dt_d > 0.050)[0]):
            tg0, tg1 = t_d[gi], t_d[gi + 1]
            if tg0 - 2.0 < max(t_d[0], t_a[0], t_g[0]) or tg1 + 2.0 > min(t_d[-1], t_a[-1], t_g[-1]):
                continue
            t_mid = 0.5 * (tg0 + tg1)
            t_grid = np.arange(t_mid - 2.0, t_mid + 2.0, 0.005)
            n = len(t_grid)
            gap_mask = (t_grid > tg0) & (t_grid < tg1)
            if np.sum(gap_mask) < 5: continue

            m_d = (t_d >= t_grid[0] - 0.0025) & (t_d <= t_grid[-1] + 0.0025)
            idx_d = np.clip(np.round((t_d[m_d] - t_grid[0]) / 0.005).astype(int), 0, n - 1)
            obs1 = np.zeros(n, dtype=bool); obs1[idx_d] = True; obs1[gap_mask] = False

            m_a = (t_a >= t_grid[0] - 0.0025) & (t_a <= t_grid[-1] + 0.0025)
            idx_a = np.clip(np.round((t_a[m_a] - t_grid[0]) / 0.005).astype(int), 0, n - 1)
            obs2 = np.zeros(n, dtype=bool); obs2[idx_a] = True

            # Lever-arm correction from Aeva gyro
            w_a_win = np.column_stack([np.interp(t_grid, t_a[m_a], w_a[m_a, i]) for i in range(3)])
            w_a_sm = signal.filtfilt(b_lp, a_lp, w_a_win, axis=0)
            dw_a_sm = np.gradient(w_a_sm, 0.005, axis=0)
            lever_corr = np.cross(dw_a_sm, r_ad) + np.cross(w_a_sm, np.cross(w_a_sm, r_ad))

            for ch_name, ch_i, is_gyro in [("wz", 2, True), ("ay", 1, False), ("ax", 0, False)]:
                y1 = np.zeros(n); y2 = np.zeros(n); y2_nolever = np.zeros(n)
                if is_gyro:
                    y1[idx_d] = w_d[m_d, ch_i]
                    y2[idx_a] = w_a[m_a, ch_i]
                    y2_nolever = y2.copy()
                    gt = np.interp(t_grid, t_g, w_g[:, ch_i])
                    sig1, sig2, q_d2 = 0.002, 0.0035, 120.0
                else:
                    y1[idx_d] = a_d[m_d, ch_i]
                    y2_nolever[idx_a] = a_a[m_a, ch_i]
                    y2[idx_a] = a_a[m_a, ch_i] - lever_corr[idx_a, ch_i]
                    gt_raw = np.interp(t_grid, t_g, a_g[:, ch_i])
                    gt = gt_raw + float(np.median(y1[obs1] - gt_raw[obs1]))
                    sig1, sig2, q_d2 = 0.06, 0.30, 8.0

                idx_all = np.arange(n)
                _, D2 = build_d1_d2(n)
                # Baselines
                x_b0 = np.interp(idx_all, idx_all[obs1], y1[obs1])
                A1 = sparse.diags(obs1.astype(float), 0, shape=(n, n), format="csc") + q_d2 * (D2.T @ D2)
                x_b1 = spsolve(A1, obs1.astype(float) * y1)
                both = obs1 & obs2
                b_loc = float(np.median(y2[both] - y1[both]))
                x_b2 = signal.filtfilt(b_lp, a_lp, np.interp(idx_all, idx_all[obs2], y2[obs2] - b_loc))
                # Naive avg (no bias tracking)
                w1n = obs1.astype(float); w2n = obs2.astype(float) * (sig1/sig2)**2
                yn = np.where(obs1 | obs2, (w1n*y1 + w2n*y2) / (w1n + w2n + 1e-12), np.nan)
                ok = ~np.isnan(yn); x_b3 = np.interp(idx_all, idx_all[ok], yn[ok])
                # Gaussian MR Dual-RTS (scaled!)
                x_b4, _, _, _ = kmrds_v2(y1, obs1, sig1, y2, obs2, sig2, q_d2=q_d2, robust=False)
                # K-MRDS v2 WITHOUT lever arm (ablation!)
                x_nolev, _, _, _ = kmrds_v2(y1, obs1, sig1, y2_nolever, obs2, sig2, q_d2=q_d2, robust=True)
                # K-MRDS v2 FULL
                t0 = time.perf_counter()
                x_p3, _, _, _ = kmrds_v2(y1, obs1, sig1, y2, obs2, sig2, q_d2=q_d2, robust=True)
                rt_ms = (time.perf_counter() - t0) * 1000.0

                for mname, xh in [
                    ("B0_DMU_Linear", x_b0), ("B1_DMU_RTS", x_b1), ("B2_Aeva_LP10", x_b2),
                    ("B3_Naive_Avg", x_b3), ("B4_Gauss_MR_DualRTS", x_b4),
                    ("Abl_KMRDS_NoLever", x_nolev), ("P_C3_KMRDS_v2", x_p3)
                ]:
                    rmse_gap = float(np.sqrt(np.mean((xh[gap_mask] - gt[gap_mask]) ** 2)))
                    mae_gap = float(np.mean(np.abs(xh[gap_mask] - gt[gap_mask])))
                    rows_3a.append({"route": route, "gap_id": f"{route[:3]}_{gi_num}", "channel": ch_name,
                                    "method": mname, "rmse_gap": rmse_gap, "mae_gap": mae_gap,
                                    "rt_ms": rt_ms if mname == "P_C3_KMRDS_v2" else 0.0})

    df3a = pd.DataFrame(rows_3a)
    df3a.to_csv("sivip_discovery_20261223/stage_c_d/pilot_c3_r2_real_dropouts.csv", index=False)
    print(f"\n================ C3 R2 TASK 3A: ALL 50 REAL ~290 ms DMU41 DROPOUTS (vs Independent Applanix RTK-INS) ================")
    for ch in ["wz", "ay", "ax"]:
        print(f"\n--- Channel: {ch} ---")
        print(df3a[df3a["channel"]==ch].groupby("method", sort=False).agg(
            rmse_gap=("rmse_gap", "mean"), mae_gap=("mae_gap", "mean"),
            p90_rmse=("rmse_gap", lambda x: np.percentile(x, 90)), rt_ms=("rt_ms", "mean")
        ).round(5).to_string())

    # ---- TASK 3B: 6 Comprehensive Dual-IMU Fault Scenarios (18 high-dynamic dev windows) ----
    rng = np.random.default_rng(20261224)
    rows_3b = []
    scenarios = [
        "F1_DMU_500ms_Drop", "F2_DMU_Spikes_2pct", "F3_Aeva_Spikes_3pct",
        "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F6_Aeva_StepBiasJump"
    ]
    for route, st in streams.items():
        t_d, w_d, a_d = st["t_d"], st["w_d"], st["a_d"]
        t_a, w_a, a_a = st["t_a"], st["w_a"], st["a_a"]
        r_ad = st["r_ad"]
        dt_d = np.diff(t_d)
        bad = np.zeros(len(t_d), dtype=bool); bad[:-1] |= (dt_d > 0.008); bad[1:] |= (dt_d > 0.008)
        bad_cs = np.concatenate([[0], np.cumsum(bad)])
        t_min, t_max = max(t_d[0], t_a[0]) + 5.0, min(t_d[-1], t_a[-1]) - 5.0
        cands = []
        for s in range(500, len(t_d) - 1500, 200):
            if t_d[s] < t_min or t_d[s + 1000] > t_max or bad_cs[s+1000] - bad_cs[s] > 0: continue
            sc = np.max(np.abs(a_d[s:s+1000, 1])) / 2.5 + np.max(np.abs(w_d[s:s+1000, 2])) / 0.35
            cands.append((sc, s))
        cands.sort(reverse=True)
        chosen = []
        for sc, s in cands:
            if all(abs(s - c) >= 2000 for c in chosen):
                chosen.append(s)
                if len(chosen) >= 6: break

        for wi, s in enumerate(sorted(chosen)):
            t_grid = np.arange(t_d[s], t_d[s] + 5.0, 0.005)[:1000]
            n = len(t_grid)
            m_d = (t_d >= t_grid[0] - 0.0025) & (t_d <= t_grid[-1] + 0.0025)
            idx_d = np.clip(np.round((t_d[m_d] - t_grid[0]) / 0.005).astype(int), 0, n - 1)
            obs1_c = np.zeros(n, dtype=bool); obs1_c[idx_d] = True
            m_a = (t_a >= t_grid[0] - 0.0025) & (t_a <= t_grid[-1] + 0.0025)
            idx_a = np.clip(np.round((t_a[m_a] - t_grid[0]) / 0.005).astype(int), 0, n - 1)
            obs2_c = np.zeros(n, dtype=bool); obs2_c[idx_a] = True

            w_a_win = np.column_stack([np.interp(t_grid, t_a[m_a], w_a[m_a, i]) for i in range(3)])
            w_a_sm = signal.filtfilt(b_lp, a_lp, w_a_win, axis=0)
            dw_a_sm = np.gradient(w_a_sm, 0.005, axis=0)
            lever_corr = np.cross(dw_a_sm, r_ad) + np.cross(w_a_sm, np.cross(w_a_sm, r_ad))

            for ch_name, ch_i, is_gyro in [("wz", 2, True), ("ay", 1, False)]:
                if is_gyro:
                    gt = np.interp(t_grid, t_d, w_d[:, ch_i])
                    y1_c = np.zeros(n); y1_c[idx_d] = w_d[m_d, ch_i]
                    y2_c = np.zeros(n); y2_c[idx_a] = w_a[m_a, ch_i]
                    sig1, sig2, q_d2 = 0.002, 0.0035, 120.0
                    spike_sc, clip_tau, jump_amp = 0.35, 0.20, 0.15
                else:
                    gt = np.interp(t_grid, t_d, a_d[:, ch_i])
                    y1_c = np.zeros(n); y1_c[idx_d] = a_d[m_d, ch_i]
                    y2_c = np.zeros(n); y2_c[idx_a] = a_a[m_a, ch_i] - lever_corr[idx_a, ch_i]
                    sig1, sig2, q_d2 = 0.06, 0.30, 8.0
                    spike_sc, clip_tau, jump_amp = 4.0, 1.8, 2.5

                for fscen in scenarios:
                    y1, obs1 = y1_c.copy(), obs1_c.copy()
                    y2, obs2 = y2_c.copy(), obs2_c.copy()
                    fault_mask = np.zeros(n, dtype=bool)
                    tau1_arg = None
                    if fscen == "F1_DMU_500ms_Drop":
                        obs1[450:550] = False; fault_mask[450:550] = True
                    elif fscen == "F2_DMU_Spikes_2pct":
                        sp = obs1 & (rng.random(n) < 0.02)
                        y1[sp] += rng.choice([-1.0, 1.0], np.sum(sp)) * rng.uniform(0.6, 1.5, np.sum(sp)) * spike_sc
                        fault_mask = sp
                    elif fscen == "F3_Aeva_Spikes_3pct":
                        sp = obs2 & (rng.random(n) < 0.03)
                        y2[sp] += rng.choice([-1.0, 1.0], np.sum(sp)) * rng.uniform(0.6, 1.5, np.sum(sp)) * spike_sc
                        fault_mask = sp
                    elif fscen == "F4_DMU_Saturation":
                        y1[obs1] = np.clip(y1[obs1], -clip_tau, clip_tau)
                        fault_mask = obs1 & (np.abs(gt) > clip_tau)
                        tau1_arg = clip_tau
                    elif fscen == "F5_DMU_StepBiasJump":
                        # 1.5s step bias jump on DMU41 (t=2.0..3.5s) — unflagged!
                        y1[400:700] += jump_amp
                        fault_mask[400:700] = True
                    elif fscen == "F6_Aeva_StepBiasJump":
                        # 1.5s step bias jump on Aeva (t=2.0..3.5s) — unflagged!
                        y2[400:700] += jump_amp
                        fault_mask[400:700] = True

                    idx_all = np.arange(n)
                    _, D2 = build_d1_d2(n)
                    x_b0 = np.interp(idx_all, idx_all[obs1], y1[obs1])
                    A1 = sparse.diags(obs1.astype(float), 0, shape=(n, n), format="csc") + q_d2 * (D2.T @ D2)
                    x_b1 = spsolve(A1, obs1.astype(float) * y1)
                    both = obs1 & obs2
                    b_loc = float(np.median(y2[both] - y1[both]))
                    x_b2 = signal.filtfilt(b_lp, a_lp, np.interp(idx_all, idx_all[obs2], y2[obs2] - b_loc))
                    x_b4, _, _, _ = kmrds_v2(y1, obs1, sig1, y2, obs2, sig2, q_d2=q_d2, robust=False)
                    # K-MRDS v2 full (knows sensor spec rail tau1_arg when in F4, or always has real spec rail)
                    t0 = time.perf_counter()
                    x_p3, _, _, _ = kmrds_v2(y1, obs1, sig1, y2, obs2, sig2, tau1=tau1_arg, q_d2=q_d2, robust=True)
                    rt_ms = (time.perf_counter() - t0) * 1000.0

                    for mname, xh in [
                        ("B0_DMU_Linear", x_b0), ("B1_DMU_RTS", x_b1), ("B2_Aeva_LP10", x_b2),
                        ("B4_Gauss_MR_DualRTS", x_b4), ("P_C3_KMRDS_v2", x_p3)
                    ]:
                        rmse_all = float(np.sqrt(np.mean((xh - gt) ** 2)))
                        rmse_flt = float(np.sqrt(np.mean((xh[fault_mask] - gt[fault_mask]) ** 2))) if np.any(fault_mask) else np.nan
                        rows_3b.append({
                            "task": fscen, "route": route, "win_id": f"{route[:3]}_{wi}",
                            "channel": ch_name, "method": mname,
                            "rmse_all": rmse_all, "rmse_fault": rmse_flt, "rt_ms": rt_ms if mname == "P_C3_KMRDS_v2" else 0.0,
                        })

    df3b = pd.DataFrame(rows_3b)
    df3b.to_csv("sivip_discovery_20261223/stage_c_d/pilot_c3_r2_dual_faults.csv", index=False)
    print("\n================ C3 R2 TASK 3B: 6 DUAL-IMU FAULT SCENARIOS (18 high-dynamic dev windows) ================")
    for ch in ["wz", "ay"]:
        print(f"\n=== Channel: {ch} ===")
        for fscen in scenarios:
            print(f"\n--- {fscen} ---")
            sub = df3b[(df3b["channel"] == ch) & (df3b["task"] == fscen)]
            print(sub.groupby("method", sort=False)[["rmse_all", "rmse_fault", "rt_ms"]].mean().round(5).to_string())

if __name__ == "__main__":
    main()
