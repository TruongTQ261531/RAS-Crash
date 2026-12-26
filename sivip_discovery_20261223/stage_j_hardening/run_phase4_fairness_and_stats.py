#!/usr/bin/env python3
"""
Phase 4 — Baseline Fairness Reanalysis (Post-Hoc Matched-Preprocessing Diagnostic)
and Cluster-Aware Sequence-Level Statistical Audit (N=10 Tunnel Traversals).

Preserves ALL original v1 CSV/JSON outputs completely untouched.
Outputs strictly inside sivip_discovery_20261223/stage_j_hardening/:
  - phase4_matched_controls_study1.csv
  - phase4_matched_controls_study2.csv
  - CLUSTER_LEVEL_RESULTS.csv
  - phase4_audit_summary.json
"""
import os
import sys
import json
from dataclasses import replace
import numpy as np
import pandas as pd
from scipy import sparse, stats
from scipy.sparse.linalg import spsolve

ROOT = os.path.abspath("sivip_discovery_20261223")
OUT = os.path.join(ROOT, "stage_j_hardening")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "stage_g"))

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
    _coverage_mask,
    _hampel_safe_lp,
    solve_kmrds_1d,
)
from kmrds.baselines import b7_bac_innovation_switch
from run_confirmatory_eval import (
    CACHE_DIR,
    select_non_overlapping_windows,
    apply_fault_scenario,
    holm_bonferroni,
    cliffs_delta,
)

SCENARIOS = [
    "F1_DMU_500ms_Drop", "F2_DMU_Spikes_2pct", "F3_Aeva_Spikes_3pct",
    "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F6_Aeva_StepBiasJump",
    "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen",
]


def b4_matched_viblp_qgap(t_grid, t1, y1, t2, y2, cfg_base: KMRDSConfig) -> np.ndarray:
    """
    Post-hoc matched-preprocessing Gaussian Dual-RTS control:
    Gives Gaussian Dual-RTS the EXACT SAME Hampel-safe 12 Hz MEMS vibration pre-filter
    (and sig2_eff = max(0.55*sig2, 0.15)) AND adaptive q_d2_gap across primary dropouts
    that B5, B6, and K-MRDS received.
    """
    n = len(t_grid)
    m1_n, m2_n = len(t1), len(t2)
    if m1_n == 0 and m2_n == 0:
        return np.zeros(n)
    D1, D2 = build_diff_matrices(n)
    H1 = build_async_obs_matrix(t1, t_grid, exact_linear=True)
    H2 = build_async_obs_matrix(t2, t_grid, exact_linear=True)

    y2_use = y2.copy()
    sig2_eff = cfg_base.sig2_nom
    if cfg_base.enable_mems_vib_lp and cfg_base.is_accel and m2_n >= 25:
        y2_use, _ = _hampel_safe_lp(t2, y2, cfg_base.vib_lp_hz)
        sig2_eff = max(0.55 * cfg_base.sig2_nom, 0.15)
    alpha = (cfg_base.sig1_nom / max(sig2_eff, 1e-9)) ** 2

    cov1 = _coverage_mask(t1, t_grid, max_gap_s=0.015)
    cov2 = _coverage_mask(t2, t_grid, max_gap_s=0.025)
    y1_g = np.interp(t_grid, t1, y1) if m1_n > 0 else np.zeros(n)
    y2_g = np.interp(t_grid, t2, y2_use) if m2_n > 0 else np.zeros(n)
    both = cov1 & cov2
    b0 = float(np.median(y2_g[both] - y1_g[both])) if np.sum(both) >= 5 else 0.0

    q_d2_vec = np.where(~cov1[1:-1], cfg_base.q_d2_gap, cfg_base.q_d2_obs)
    Px = D2.T @ sparse.diags(q_d2_vec, 0, shape=(n - 2, n - 2), format="csc") @ D2
    Pb = cfg_base.q_b * (D1.T @ D1) + 1e-8 * sparse.eye(n, format="csc")

    W1 = sparse.eye(m1_n, format="csc")
    W2 = alpha * sparse.eye(m2_n, format="csc")
    H1tW1 = H1.T @ W1
    H2tW2 = H2.T @ W2
    if m2_n > 0:
        A11 = H1tW1 @ H1 + H2tW2 @ H2 + Px + 1e-9 * sparse.eye(n, format="csc")
        A12 = H2tW2 @ H2
        A22 = H2tW2 @ H2 + Pb + 1e-4 * sparse.eye(n, format="csc")
        A = sparse.bmat([[A11, A12], [A12, A22]], format="csc")
        rhs = np.concatenate([H1tW1 @ y1 + H2tW2 @ y2_use, H2tW2 @ y2_use + 1e-4 * b0])
        sol = spsolve(A, rhs)
        return sol[:n]
    A = H1tW1 @ H1 + Px + 1e-9 * sparse.eye(n, format="csc")
    return spsolve(A, H1tW1 @ y1)


def b7_matched_viblp(t_grid, t1, y1, t2, y2, cfg_base: KMRDSConfig) -> np.ndarray:
    """Post-hoc matched-preprocessing B7 control: applies Hampel-safe 12 Hz MEMS vib LP to y2 on accel."""
    y2_use = y2.copy()
    sig2_eff = cfg_base.sig2_nom
    if cfg_base.is_accel and len(t2) >= 25:
        y2_use, _ = _hampel_safe_lp(t2, y2, cfg_base.vib_lp_hz)
        sig2_eff = max(0.55 * cfg_base.sig2_nom, 0.15)
    return b7_bac_innovation_switch(t_grid, t1, y1, cfg_base.sig1_nom, t2, y2_use, sig2_eff)


def mmcc_dual_rts_noparity(t_grid, t1, y1, t2, y2, cfg_base: KMRDSConfig, p_mix: float = 0.5, c1: float = 2.0, c2: float = 5.0) -> np.ndarray:
    """
    Closest prior-art baseline: Maximum Mixture Correntropy (MMCC, Lu et al., Signal Processing 2021 style)
    dual-IMU smoother with two kernel bandwidths (c1=2.0, c2=5.0) and matched preprocessing
    (same vib LP, bias tracking, exact H1/H2, q_d2_gap), WITHOUT K-MRDS's M=2 step-parity breaker or sat rail.
    """
    n = len(t_grid)
    m1_n, m2_n = len(t1), len(t2)
    if m1_n == 0 and m2_n == 0:
        return np.zeros(n)
    D1, D2 = build_diff_matrices(n)
    H1 = build_async_obs_matrix(t1, t_grid, exact_linear=True)
    H2 = build_async_obs_matrix(t2, t_grid, exact_linear=True)

    y2_use = y2.copy()
    sig2_eff = cfg_base.sig2_nom
    if cfg_base.enable_mems_vib_lp and cfg_base.is_accel and m2_n >= 25:
        y2_use, _ = _hampel_safe_lp(t2, y2, cfg_base.vib_lp_hz)
        sig2_eff = max(0.55 * cfg_base.sig2_nom, 0.15)
    alpha = (cfg_base.sig1_nom / max(sig2_eff, 1e-9)) ** 2

    from kmrds.solver import robust_mad_diff2
    sig1_rob = max(cfg_base.sig1_nom, 3.0 * robust_mad_diff2(y1)) if m1_n > 10 else cfg_base.sig1_nom
    sig2_rob = max(sig2_eff, 2.5 * robust_mad_diff2(y2_use)) if m2_n > 10 else sig2_eff

    cov1 = _coverage_mask(t1, t_grid, 0.015)
    cov2 = _coverage_mask(t2, t_grid, 0.025)
    y1_g = np.interp(t_grid, t1, y1) if m1_n > 0 else np.zeros(n)
    y2_g = np.interp(t_grid, t2, y2_use) if m2_n > 0 else np.zeros(n)
    both = cov1 & cov2
    b0 = float(np.median(y2_g[both] - y1_g[both])) if np.sum(both) >= 5 else 0.0
    x = np.where(cov1, y1_g, y2_g - b0)
    b = np.full(n, b0)

    q_d2_vec = np.where(~cov1[1:-1], cfg_base.q_d2_gap, cfg_base.q_d2_obs)
    Px = D2.T @ sparse.diags(q_d2_vec, 0, shape=(n - 2, n - 2), format="csc") @ D2
    Pb = cfg_base.q_b * (D1.T @ D1) + 1e-8 * sparse.eye(n, format="csc")

    # Normalized MMCC weight so w(0) = 1
    denom0 = p_mix / (c1 ** 2) + (1.0 - p_mix) / (c2 ** 2)
    def mmcc_w(u):
        num = (p_mix / (c1 ** 2)) * np.exp(-0.5 * (u / c1) ** 2) + ((1.0 - p_mix) / (c2 ** 2)) * np.exp(-0.5 * (u / c2) ** 2)
        return num / denom0

    for it in range(cfg_base.n_iter):
        x_prev = x.copy()
        w1 = mmcc_w((y1 - H1 @ x) / sig1_rob) if m1_n > 0 else np.zeros(0)
        w2 = alpha * mmcc_w((y2_use - H2 @ (x + b)) / sig2_rob) if m2_n > 0 else np.zeros(0)
        W1 = sparse.diags(w1, 0, format="csc")
        W2 = sparse.diags(w2, 0, format="csc")
        H1tW1 = H1.T @ W1
        H2tW2 = H2.T @ W2
        A11 = H1tW1 @ H1 + H2tW2 @ H2 + Px + 1e-9 * sparse.eye(n, format="csc")
        A12 = H2tW2 @ H2
        A22 = H2tW2 @ H2 + Pb + 1e-4 * sparse.eye(n, format="csc")
        A = sparse.bmat([[A11, A12], [A12, A22]], format="csc")
        rhs = np.concatenate([H1tW1 @ y1 + H2tW2 @ y2_use, H2tW2 @ y2_use + 1e-4 * b0])
        sol = spsolve(A, rhs)
        x, b = sol[:n], sol[n:]
        if it >= 5 and np.linalg.norm(x - x_prev) / (np.linalg.norm(x_prev) + 1e-12) < cfg_base.tol:
            break
    return x


def hodges_lehmann_paired(diff: np.ndarray) -> float:
    """Hodges-Lehmann median of Walsh averages (d_i + d_j)/2 for i <= j."""
    n = len(diff)
    walsh = [(diff[i] + diff[j]) * 0.5 for i in range(n) for j in range(i, n)]
    return float(np.median(walsh))


def cluster_paired_stats(seq_prop: np.ndarray, seq_base: np.ndarray, n_boot: int = 10000, seed: int = 42) -> dict:
    """Sequence-level (cluster-aggregated, N=10 Tunnel traversals) paired non-parametric statistics."""
    ep = np.asarray(seq_prop, dtype=float)
    eb = np.asarray(seq_base, dtype=float)
    n = len(ep)
    diff = eb - ep  # positive => K-MRDS beats baseline
    if np.all(np.abs(diff) < 1e-15):
        p_w = 1.0
    else:
        _, p_w = stats.wilcoxon(ep, eb, alternative="two-sided", zero_method="wilcox")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    b_diff = np.mean(diff[idx], axis=1)
    b_rel = 100.0 * (np.mean(eb[idx], axis=1) - np.mean(ep[idx], axis=1)) / np.maximum(np.mean(eb[idx], axis=1), 1e-12)
    rel_pct = 100.0 * (np.mean(eb) - np.mean(ep)) / max(float(np.mean(eb)), 1e-12)
    return {
        "n_clusters": int(n),
        "mean_prop": float(np.mean(ep)),
        "mean_base": float(np.mean(eb)),
        "mean_diff": float(np.mean(diff)),
        "hl_median_diff": hodges_lehmann_paired(diff),
        "ci95_diff_lo": float(np.percentile(b_diff, 2.5)),
        "ci95_diff_hi": float(np.percentile(b_diff, 97.5)),
        "rel_red_pct": float(rel_pct),
        "ci95_rel_lo": float(np.percentile(b_rel, 2.5)),
        "ci95_rel_hi": float(np.percentile(b_rel, 97.5)),
        "win_clusters": int(np.sum(ep < eb)),
        "p_wilcoxon_seq": float(p_w),
        "cliffs_delta_seq": cliffs_delta(ep, eb),
    }


def compute_icc_oneway(df_sub: pd.DataFrame, group_col: str, val_col: str) -> float:
    """One-way random effects ICC(1) quantifying within-sequence clustering of window/gap errors."""
    groups = [g[val_col].to_numpy(dtype=float) for _, g in df_sub.groupby(group_col)]
    k = len(groups)
    ns = np.array([len(g) for g in groups], dtype=float)
    N = float(np.sum(ns))
    if k < 2 or N <= k:
        return float("nan")
    grand_mean = np.mean(np.concatenate(groups))
    ss_between = sum(len(g) * (np.mean(g) - grand_mean) ** 2 for g in groups)
    ss_within = sum(np.sum((g - np.mean(g)) ** 2) for g in groups)
    ms_between = ss_between / (k - 1)
    ms_within = ss_within / (N - k)
    n0 = (N - np.sum(ns ** 2) / N) / (k - 1)
    denom = ms_between + (n0 - 1.0) * ms_within
    if denom <= 0:
        return 0.0
    return float((ms_between - ms_within) / denom)


def main():
    proto = json.load(open(os.path.join(ROOT, "stage_f/FROZEN_PROTOCOL.json")))
    locked_seqs = proto["data_splits"]["locked_confirmatory_test"]["sequences"]
    eligible_seqs = [s for s in locked_seqs if os.path.getsize(os.path.join(CACHE_DIR, s, "imu/aeva_imu.csv")) >= 1000]
    seed_locked = proto["evaluation_rules"]["random_seed_locked"]

    # =========================================================================
    # PART A: POST-HOC MATCHED-PREPROCESSING CONTROLS ON STUDY 1 (33 REAL GAPS)
    # =========================================================================
    print("=== PHASE 4A: POST-HOC MATCHED CONTROLS ON STUDY 1 (33 REAL DROPOUTS) ===")
    s1_orig = pd.read_csv(os.path.join(ROOT, "stage_g/study1_real_dropouts.csv"))
    m1_rows = []
    streams = {}
    for seq in eligible_seqs:
        st = load_boreas_rt_tri_stream(seq, CACHE_DIR, aeva_lag_s=FROZEN_AEVA_LAG_S)
        streams[seq] = st
        t_d, w_d, a_d, t_a, w_a, a_a, t_g, w_g, a_g, r_ad = (
            st["t_d"], st["w_d"], st["a_d"], st["t_a"], st["w_a"], st["a_a"],
            st["t_g"], st["w_g"], st["a_g"], st["r_ad"],
        )
        for gi_idx, gi in enumerate(np.where(np.diff(t_d) > 0.050)[0]):
            tg0, tg1 = t_d[gi], t_d[gi + 1]
            if tg0 - 2.0 < max(t_d[0], t_a[0], t_g[0]) or tg1 + 2.0 > min(t_d[-1], t_a[-1], t_g[-1]):
                continue
            t_mid = 0.5 * (tg0 + tg1)
            t_grid = np.arange(t_mid - 2.0, t_mid + 2.0, 0.005)[:800]
            gm = (t_grid > tg0) & (t_grid < tg1)
            if gm.sum() < 5:
                continue
            m_d = (t_d >= t_grid[0]) & (t_d <= t_grid[-1])
            m_a = (t_a >= t_grid[0]) & (t_a <= t_grid[-1])
            t1, t2 = t_d[m_d], t_a[m_a]
            if len(t1) < 20 or len(t2) < 20:
                continue
            lever_g = compute_lever_arm_accel(t_grid, t2, w_a[m_a], r_ad, lp_hz=10.0)
            lever_t2 = np.column_stack([np.interp(t2, t_grid, lever_g[:, i]) for i in range(3)])
            gap_id = f"{seq}_g{gi_idx}"
            for ch_name, ch_i, is_gyro in [("wx", 0, True), ("wy", 1, True), ("wz", 2, True), ("ax", 0, False), ("ay", 1, False), ("az", 2, False)]:
                cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
                if is_gyro:
                    y1, y2 = w_d[m_d, ch_i], w_a[m_a, ch_i]
                    gt = np.interp(t_grid, t_g, w_g[:, ch_i])
                else:
                    y1 = a_d[m_d, ch_i]
                    y2 = a_a[m_a, ch_i] - lever_t2[:, ch_i]
                    gt = np.interp(t_grid, t_g, a_g[:, ch_i]) + float(np.median(y1 - np.interp(t1, t_g, a_g[:, ch_i])))
                ctrl_preds = {
                    "B4_Matched_VibLP_QGap": b4_matched_viblp_qgap(t_grid, t1, y1, t2, y2, cfg),
                    "B7_Matched_VibLP": b7_matched_viblp(t_grid, t1, y1, t2, y2, cfg),
                    "MMCC_DualRTS_NoParity": mmcc_dual_rts_noparity(t_grid, t1, y1, t2, y2, cfg),
                }
                for mname, xh in ctrl_preds.items():
                    m1_rows.append({
                        "sequence": seq, "gap_id": gap_id, "channel": ch_name, "method": mname,
                        "rmse_gap": float(np.sqrt(np.mean((xh[gm] - gt[gm]) ** 2))),
                    })
    df_m1 = pd.DataFrame(m1_rows)
    df_m1.to_csv(os.path.join(OUT, "phase4_matched_controls_study1.csv"), index=False)

    # Compare Study 1 Original B4/B7/K-MRDS vs Matched Controls
    s1_all = pd.concat([s1_orig[["sequence", "gap_id", "channel", "method", "rmse_gap"]], df_m1], ignore_index=True)
    piv_s1 = s1_all.pivot_table(index="channel", columns="method", values="rmse_gap", aggfunc="mean")
    s1_cols = ["B0_DMU_Linear", "B4_Gauss_MR_DualRTS", "B4_Matched_VibLP_QGap", "B5_Huber_MR_DualRTS", "B6_StudentT_MR_DualRTS", "B7_BAC_InnovSwitch", "B7_Matched_VibLP", "MMCC_DualRTS_NoParity", "KMRDS_Proposed"]
    print(piv_s1.loc[["wx", "wy", "wz", "ax", "ay", "az"], s1_cols].round(5).to_string())

    # =========================================================================
    # PART B: POST-HOC MATCHED CONTROLS ON STUDY 2 (40 LOCKED WINDOWS, F1-F8)
    # =========================================================================
    print("\n=== PHASE 4A: POST-HOC MATCHED CONTROLS ON STUDY 2 (40 WINDOWS, EXACT SAME SEEDS) ===")
    s2_orig = pd.read_csv(os.path.join(ROOT, "stage_g/study2_dual_imu_faults.csv"))
    m2_rows = []
    for seq_idx, seq in enumerate(eligible_seqs):
        st = streams[seq]
        rng = np.random.default_rng(seed_locked + seq_idx * 97)
        chosen = select_non_overlapping_windows(st["t_d"], st["w_d"], st["a_d"], st["t_a"], n_wins=4, min_sep_s=10.0)
        for wi, s in enumerate(chosen):
            t_grid = np.arange(st["t_d"][s], st["t_d"][s] + 5.0, 0.005)[:1000]
            m_d = (st["t_d"] >= t_grid[0]) & (st["t_d"] <= t_grid[-1])
            m_a = (st["t_a"] >= t_grid[0]) & (st["t_a"] <= t_grid[-1])
            t1_c, t2_c = st["t_d"][m_d], st["t_a"][m_a]
            lever_g = compute_lever_arm_accel(t_grid, t2_c, st["w_a"][m_a], st["r_ad"], lp_hz=10.0)
            lever_t2 = np.column_stack([np.interp(t2_c, t_grid, lever_g[:, i]) for i in range(3)])
            win_id = f"{seq}_w{wi}"
            for ch_name, is_gyro in [("wz", True), ("ay", False)]:
                cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
                gt = np.interp(t_grid, st["t_d"], st["w_d"][:, 2] if is_gyro else st["a_d"][:, 1])
                y1_c = st["w_d"][m_d, 2].copy() if is_gyro else st["a_d"][m_d, 1].copy()
                y2_c = st["w_a"][m_a, 2].copy() if is_gyro else (st["a_a"][m_a, 1] - lever_t2[:, 1])
                for fscen in SCENARIOS:
                    t1, y1, t2, y2, tau1_arg, _, _, _ = apply_fault_scenario(fscen, t_grid, t1_c, y1_c, t2_c, y2_c, is_gyro, rng)
                    ctrl_preds = {
                        "B4_Matched_VibLP_QGap": b4_matched_viblp_qgap(t_grid, t1, y1, t2, y2, cfg),
                        "B7_Matched_VibLP": b7_matched_viblp(t_grid, t1, y1, t2, y2, cfg),
                        "MMCC_DualRTS_NoParity": mmcc_dual_rts_noparity(t_grid, t1, y1, t2, y2, cfg),
                    }
                    for mname, xh in ctrl_preds.items():
                        m2_rows.append({
                            "win_id": win_id, "sequence": seq, "channel": ch_name,
                            "scenario": fscen, "method": mname,
                            "rmse_all": float(np.sqrt(np.mean((xh - gt) ** 2))),
                        })
    df_m2 = pd.DataFrame(m2_rows)
    df_m2.to_csv(os.path.join(OUT, "phase4_matched_controls_study2.csv"), index=False)

    s2_all = pd.concat([s2_orig[["win_id", "sequence", "channel", "scenario", "method", "rmse_all"]], df_m2], ignore_index=True)
    for ch in ["wz", "ay"]:
        print(f"\n--- Study 2 Matched Controls ({ch}) ---")
        piv_s2 = s2_all[s2_all["channel"] == ch].pivot_table(index="scenario", columns="method", values="rmse_all", aggfunc="mean")
        print(piv_s2.loc[SCENARIOS, ["B4_Gauss_MR_DualRTS", "B4_Matched_VibLP_QGap", "B6_StudentT_MR_DualRTS", "B7_BAC_InnovSwitch", "B7_Matched_VibLP", "MMCC_DualRTS_NoParity", "KMRDS_Proposed"]].round(5).to_string())

    # =========================================================================
    # PART C: CLUSTER-AWARE SEQUENCE-LEVEL (N=10) STATISTICAL AUDIT + ICC
    # =========================================================================
    print("\n=== PHASE 4B: SEQUENCE-LEVEL CLUSTER-AWARE STATS (N=10 TUNNEL SEQS) ===")
    cluster_rows = []
    # 1. Study 1 (6 axes) — K-MRDS vs B0, B4, B4_Matched, B6
    s1_raw_p_b0 = []
    s1_b0_indices = []
    for ch in ["wx", "wy", "wz", "ax", "ay", "az"]:
        sub = s1_all[s1_all["channel"] == ch]
        icc_k = compute_icc_oneway(sub[sub["method"] == "KMRDS_Proposed"], "sequence", "rmse_gap")
        sk = sub[sub["method"] == "KMRDS_Proposed"].groupby("sequence")["rmse_gap"].mean()
        for base in ["B0_DMU_Linear", "B4_Gauss_MR_DualRTS", "B4_Matched_VibLP_QGap", "B6_StudentT_MR_DualRTS"]:
            sb = sub[sub["method"] == base].groupby("sequence")["rmse_gap"].mean().reindex(sk.index)
            st_c = cluster_paired_stats(sk.values, sb.values)
            row = {"study": "Study1_RealDropouts", "channel": ch, "scenario": "Real_290ms_Drop", "baseline": base, "icc_kmrds": round(icc_k, 4), **st_c}
            if base == "B0_DMU_Linear":
                s1_b0_indices.append(len(cluster_rows))
                s1_raw_p_b0.append(st_c["p_wilcoxon_seq"])
            cluster_rows.append(row)
    # Holm across the 6 axes for Study 1 vs B0
    for idx_r, p_h in zip(s1_b0_indices, holm_bonferroni(s1_raw_p_b0)):
        cluster_rows[idx_r]["p_holm_family"] = p_h
        cluster_rows[idx_r]["holm_family_size"] = 6

    # 2. Study 2 (16 channel x scenario cells) — K-MRDS vs strongest original dual-IMU baseline (B4-B7),
    #    strongest matched dual-IMU baseline (incl. B4_Matched, B7_Matched, MMCC), and each of B4, B5, B6, B7
    s2_best_orig_indices, s2_best_orig_p = [], []
    s2_best_match_indices, s2_best_match_p = [], []
    orig_dual = ["B4_Gauss_MR_DualRTS", "B5_Huber_MR_DualRTS", "B6_StudentT_MR_DualRTS", "B7_BAC_InnovSwitch"]
    match_dual = orig_dual + ["B4_Matched_VibLP_QGap", "B7_Matched_VibLP", "MMCC_DualRTS_NoParity"]

    for ch in ["wz", "ay"]:
        for fscen in SCENARIOS:
            sub = s2_all[(s2_all["channel"] == ch) & (s2_all["scenario"] == fscen)]
            icc_k = compute_icc_oneway(sub[sub["method"] == "KMRDS_Proposed"], "sequence", "rmse_all")
            sk = sub[sub["method"] == "KMRDS_Proposed"].groupby("sequence")["rmse_all"].mean()
            means_d = sub.groupby("method")["rmse_all"].mean()
            best_orig_name = min(orig_dual, key=lambda m: means_d[m])
            best_match_name = min(match_dual, key=lambda m: means_d[m])

            # Compute K-MRDS vs best original dual-IMU baseline, best matched dual-IMU baseline, and MMCC
            checked_bases = []
            for tag, bname in [("BEST_ORIG:" + best_orig_name, best_orig_name), ("BEST_MATCHED:" + best_match_name, best_match_name), ("MMCC_DualRTS_NoParity", "MMCC_DualRTS_NoParity")]:
                sb = sub[sub["method"] == bname].groupby("sequence")["rmse_all"].mean().reindex(sk.index)
                st_c = cluster_paired_stats(sk.values, sb.values)
                row = {"study": "Study2_DualIMUFaults", "channel": ch, "scenario": fscen, "baseline": tag, "icc_kmrds": round(icc_k, 4), **st_c}
                if tag.startswith("BEST_ORIG:"):
                    s2_best_orig_indices.append(len(cluster_rows))
                    s2_best_orig_p.append(st_c["p_wilcoxon_seq"])
                elif tag.startswith("BEST_MATCHED:"):
                    s2_best_match_indices.append(len(cluster_rows))
                    s2_best_match_p.append(st_c["p_wilcoxon_seq"])
                cluster_rows.append(row)

    # Apply strict 16-cell Holm-Bonferroni correction at sequence level!
    for idx_r, p_h in zip(s2_best_orig_indices, holm_bonferroni(s2_best_orig_p)):
        cluster_rows[idx_r]["p_holm_family"] = p_h
        cluster_rows[idx_r]["holm_family_size"] = 16
    for idx_r, p_h in zip(s2_best_match_indices, holm_bonferroni(s2_best_match_p)):
        cluster_rows[idx_r]["p_holm_family"] = p_h
        cluster_rows[idx_r]["holm_family_size"] = 16

    df_cl = pd.DataFrame(cluster_rows)
    df_cl.to_csv(os.path.join(OUT, "CLUSTER_LEVEL_RESULTS.csv"), index=False)

    print("\n--- Study 1 Sequence-Level (N=10) vs B0 & B4_Matched ---")
    print(df_cl[(df_cl["study"] == "Study1_RealDropouts") & (df_cl["baseline"].isin(["B0_DMU_Linear", "B4_Gauss_MR_DualRTS", "B4_Matched_VibLP_QGap"]))][
        ["channel", "baseline", "mean_prop", "mean_base", "rel_red_pct", "win_clusters", "p_wilcoxon_seq", "p_holm_family", "icc_kmrds"]
    ].round(5).to_string(index=False))

    print("\n--- Study 2 Sequence-Level (N=10) vs BEST_MATCHED Dual-IMU Baseline (Holm m=16) ---")
    print(df_cl[(df_cl["study"] == "Study2_DualIMUFaults") & (df_cl["baseline"].str.startswith("BEST_MATCHED:"))][
        ["channel", "scenario", "baseline", "mean_prop", "mean_base", "rel_red_pct", "win_clusters", "p_wilcoxon_seq", "p_holm_family", "icc_kmrds"]
    ].round(5).to_string(index=False))


if __name__ == "__main__":
    main()
