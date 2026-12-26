#!/usr/bin/env python3
"""
Stage K — Phase 1 Quantitative Audits (1B Saturation Metadata Fairness, 1C Reference Integrity,
1D Complete 16-Cell Statistical Reassessment).

All computations are strictly read-only on historical files and write exclusively to
sivip_discovery_20261223/stage_k_scientific_strengthening/.
"""
import os
import sys
import json
from dataclasses import replace
import numpy as np
import pandas as pd
from scipy import stats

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
from kmrds.solver import KMRDSConfig, compute_lever_arm_accel, solve_kmrds_1d
from kmrds.baselines import b5_huber_mr_dual_rts, b6_student_t_mr_dual_rts
from run_confirmatory_eval import (
    CACHE_DIR,
    select_non_overlapping_windows,
    apply_fault_scenario,
    holm_bonferroni,
    cliffs_delta,
)
from run_phase4_fairness_and_stats import (
    b4_matched_viblp_qgap,
    b7_matched_viblp,
    mmcc_dual_rts_noparity,
    cluster_paired_stats,
)

SCENARIOS = [
    "F1_DMU_500ms_Drop", "F2_DMU_Spikes_2pct", "F3_Aeva_Spikes_3pct",
    "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F6_Aeva_StepBiasJump",
    "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen",
]


def mask_rail_samples(t1, y1, tau1):
    """Saturation-aware censoring: mask samples at or beyond known clipping rail |y1| >= tau1 - tol."""
    if tau1 is None or len(t1) == 0:
        return t1, y1
    tol = 1e-5 * tau1
    keep = np.abs(y1) < (tau1 - tol)
    return t1[keep], y1[keep]


def run_phase1b_saturation_fairness():
    """
    Audit 1B: Post-hoc diagnostic on the 40 previously accessed Tunnel windows (10 seqs)
    explicitly labeled as diagnostic reanalysis of exposed test data:
      1. Compare K-MRDS with tau1=clip_tau vs K-MRDS with tau1=None (no rail metadata)
      2. Compare matched saturation-aware baselines given the EXACT SAME tau1=clip_tau
         via rail censoring (B4_Matched_SatMask, B6_SatMask, MMCC_SatMask, KMRDS_SatMaskOnly)
      3. Test scenario-agnostic passing of tau1=clip_tau across ALL F1-F8 to expose
         what happens when unclipped signals or spikes exceed tau1 under v1 solver.py!
    """
    proto = json.load(open(os.path.join(ROOT, "stage_f/FROZEN_PROTOCOL.json")))
    locked_seqs = proto["data_splits"]["locked_confirmatory_test"]["sequences"]
    eligible_seqs = [s for s in locked_seqs if os.path.getsize(os.path.join(CACHE_DIR, s, "imu/aeva_imu.csv")) >= 1000]
    seed_locked = proto["evaluation_rules"]["random_seed_locked"]

    rows_f47 = []
    rows_all_tau = []

    for seq_idx, seq in enumerate(eligible_seqs):
        st = load_boreas_rt_tri_stream(seq, CACHE_DIR, aeva_lag_s=FROZEN_AEVA_LAG_S)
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
                fixed_rail = 0.20 if is_gyro else 1.8

                for fscen in SCENARIOS:
                    t1, y1, t2, y2, tau1_arg, _, _, _ = apply_fault_scenario(
                        fscen, t_grid, t1_c, y1_c, t2_c, y2_c, is_gyro, rng
                    )
                    # Check 3: What happens if v1 K-MRDS receives tau1=fixed_rail consistently across ALL F1-F8?
                    # Also check fraction of samples exceeding fixed_rail without being clipped!
                    n_over = int(np.sum(np.abs(y1) > fixed_rail * (1.0 + 1e-4)))
                    n_at_or_over = int(np.sum(np.abs(y1) >= fixed_rail * (1.0 - 1e-5)))
                    x_orig = solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg, tau1=tau1_arg)["x"]
                    x_const_tau = solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg, tau1=fixed_rail)["x"]
                    rows_all_tau.append({
                        "win_id": win_id, "sequence": seq, "channel": ch_name, "scenario": fscen,
                        "orig_tau1_arg": str(tau1_arg),
                        "n_samples_strictly_over_tau": n_over,
                        "n_samples_ge_tau": n_at_or_over,
                        "rmse_v1_scenario_tau": float(np.sqrt(np.mean((x_orig - gt) ** 2))),
                        "rmse_v1_consistent_tau": float(np.sqrt(np.mean((x_const_tau - gt) ** 2))),
                    })

                    if fscen in ("F4_DMU_Saturation", "F7_Compound_Drop_Spikes_Sat"):
                        t1_m, y1_m = mask_rail_samples(t1, y1, fixed_rail)
                        preds = {
                            "KMRDS_v1_WithTau": x_orig,
                            "KMRDS_v1_NoTau": solve_kmrds_1d(t_grid, t1, y1, t2, y2, replace(cfg, enable_sat=False), tau1=None)["x"],
                            "KMRDS_SatMaskOnly": solve_kmrds_1d(t_grid, t1_m, y1_m, t2, y2, replace(cfg, enable_sat=False), tau1=None)["x"],
                            "B4_Matched_NoTau": b4_matched_viblp_qgap(t_grid, t1, y1, t2, y2, cfg),
                            "B4_Matched_SatMask": b4_matched_viblp_qgap(t_grid, t1_m, y1_m, t2, y2, cfg),
                            "B6_StudT_NoTau": b6_student_t_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
                            "B6_StudT_SatMask": b6_student_t_mr_dual_rts(t_grid, t1_m, y1_m, t2, y2, cfg),
                            "MMCC_NoTau": mmcc_dual_rts_noparity(t_grid, t1, y1, t2, y2, cfg),
                            "MMCC_SatMask": mmcc_dual_rts_noparity(t_grid, t1_m, y1_m, t2, y2, cfg),
                        }
                        for mname, xh in preds.items():
                            rows_f47.append({
                                "win_id": win_id, "sequence": seq, "channel": ch_name,
                                "scenario": fscen, "method": mname,
                                "rmse_all": float(np.sqrt(np.mean((xh - gt) ** 2))),
                            })

    df_f47 = pd.DataFrame(rows_f47)
    df_all = pd.DataFrame(rows_all_tau)
    df_f47.to_csv(os.path.join(OUT, "phase1b_saturation_fairness_f47.csv"), index=False)
    df_all.to_csv(os.path.join(OUT, "phase1b_consistent_tau_all_scenarios.csv"), index=False)

    piv_f47 = df_f47.pivot_table(index=["channel", "scenario"], columns="method", values="rmse_all", aggfunc="mean")
    piv_all = df_all.groupby(["channel", "scenario"]).agg(
        orig_tau1=("orig_tau1_arg", "first"),
        mean_n_strictly_over=("n_samples_strictly_over_tau", "mean"),
        mean_n_ge_tau=("n_samples_ge_tau", "mean"),
        rmse_v1_scenario_tau=("rmse_v1_scenario_tau", "mean"),
        rmse_v1_consistent_tau=("rmse_v1_consistent_tau", "mean"),
    )
    return piv_f47, piv_all


def run_phase1c_reference_integrity():
    """
    Audit 1C: Inspect Applanix gps_post_process.csv columns, quantify window-specific median
    alignment offsets for Study 1 (33 Tunnel gaps) and Phase 5 (47 outdoor gaps), and test
    whether replacing per-window median alignment with physics-based gravity projection from
    Applanix roll/pitch changes any method ranking or relative error reduction!
    """
    proto = json.load(open(os.path.join(ROOT, "stage_f/FROZEN_PROTOCOL.json")))
    locked_seqs = [s for s in proto["data_splits"]["locked_confirmatory_test"]["sequences"]
                   if os.path.getsize(os.path.join(CACHE_DIR, s, "imu/aeva_imu.csv")) >= 1000]
    p5_proto = json.load(open(os.path.join(ROOT, "stage_j_hardening/EXTERNAL_PROTOCOL.json")))
    p5_seqs = [s["sequence"] for s in p5_proto["selection_rule"]["selected_sequences"]]
    p5_cache = os.path.join(ROOT, "stage_j_hardening/phase5_cache")

    # Inspect exact columns of gps_post_process.csv
    sample_gps = pd.read_csv(os.path.join(CACHE_DIR, locked_seqs[0], "applanix/gps_post_process.csv"), nrows=5)
    gps_cols = list(sample_gps.columns)

    records = []
    for cohort, seqs, cdir in [("Tunnel_Study1", locked_seqs, CACHE_DIR), ("Outdoor_Phase5", p5_seqs, p5_cache)]:
        for seq in seqs:
            st = load_boreas_rt_tri_stream(seq, cdir, aeva_lag_s=FROZEN_AEVA_LAG_S)
            gps = pd.read_csv(os.path.join(cdir, seq, "applanix/gps_post_process.csv"))
            t_d, a_d, t_a, w_a, a_a, t_g, a_g = st["t_d"], st["a_d"], st["t_a"], st["w_a"], st["a_a"], st["t_g"], st["a_g"]
            ok_g = np.concatenate([[True], np.diff(gps["GPSTime"].to_numpy(dtype=float)) > 0])
            roll = gps["roll"].to_numpy(dtype=float)[ok_g]
            pitch = gps["pitch"].to_numpy(dtype=float)[ok_g]

            # Specific force in body frame from gravity-removed Applanix accel + rotated gravity:
            # Check sign convention empirically against DMU41 on the sequence (using roll/pitch).
            # Standard aerospace/ENU body gravity projection: g_body = g * [-sin(pitch), cos(pitch)*sin(roll), cos(pitch)*cos(roll)]
            g0 = 9.80665
            # Check both sign conventions on roll/pitch against a_d - a_g
            a_g_on_d = np.column_stack([np.interp(t_d, t_g, a_g[:, i]) for i in range(3)])
            diff_da = a_d - a_g_on_d
            r_d = np.interp(t_d, t_g, roll)
            p_d = np.interp(t_d, t_g, pitch)
            g_cand1 = g0 * np.column_stack([-np.sin(p_d), np.cos(p_d) * np.sin(r_d), np.cos(p_d) * np.cos(r_d)])
            g_cand2 = g0 * np.column_stack([np.sin(p_d), -np.cos(p_d) * np.sin(r_d), np.cos(p_d) * np.cos(r_d)])
            # Pick whichever matches diff_da better (purely diagnostic to verify Applanix convention)
            e1 = np.mean(np.abs(diff_da - g_cand1), axis=0)
            e2 = np.mean(np.abs(diff_da - g_cand2), axis=0)
            best_g_fn = (lambda r, p: g0 * np.column_stack([-np.sin(p), np.cos(p) * np.sin(r), np.cos(p) * np.cos(r)])) if np.sum(e1) < np.sum(e2) else (lambda r, p: g0 * np.column_stack([np.sin(p), -np.cos(p) * np.sin(r), np.cos(p) * np.cos(r)]))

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
                lever_g = compute_lever_arm_accel(t_grid, t2, w_a[m_a], st["r_ad"], lp_hz=10.0)
                lever_t2 = np.column_stack([np.interp(t2, t_grid, lever_g[:, i]) for i in range(3)])
                r_g = np.interp(t_grid, t_g, roll)
                p_g = np.interp(t_grid, t_g, pitch)
                g_body_grid = best_g_fn(r_g, p_g)
                r_t1 = np.interp(t1, t_g, roll)
                p_t1 = np.interp(t1, t_g, pitch)
                g_body_t1 = best_g_fn(r_t1, p_t1)

                for ch_name, ch_i in [("ax", 0), ("ay", 1), ("az", 2)]:
                    y1 = a_d[m_d, ch_i]
                    y2 = a_a[m_a, ch_i] - lever_t2[:, ch_i]
                    a_g_grid = np.interp(t_grid, t_g, a_g[:, ch_i])
                    a_g_t1 = np.interp(t1, t_g, a_g[:, ch_i])

                    # 1. Existing window-median aligned gt
                    med_off = float(np.median(y1 - a_g_t1))
                    gt_med = a_g_grid + med_off
                    # 2. Physics-based gravity-rotated Applanix specific force (ZERO window-median shift!)
                    gt_phys = a_g_grid + g_body_grid[:, ch_i]
                    # 3. Gravity-rotated + static residual DMU-vs-Applanix bias (median of y1 - gt_phys)
                    phys_res_off = float(np.median(y1 - (a_g_t1 + g_body_t1[:, ch_i])))
                    gt_phys_debias = gt_phys + phys_res_off

                    x_b0 = np.interp(t_grid, t1, y1)
                    x_b4m = b4_matched_viblp_qgap(t_grid, t1, y1, t2, y2, FROZEN_ACCEL_CFG)
                    x_k = solve_kmrds_1d(t_grid, t1, y1, t2, y2, FROZEN_ACCEL_CFG)["x"]

                    records.append({
                        "cohort": cohort, "sequence": seq, "gap_id": f"{seq}_g{gi_idx}", "channel": ch_name,
                        "med_offset_ms2": med_off,
                        "phys_residual_bias_ms2": phys_res_off,
                        "intra_win_grav_ptp_ms2": float(np.ptp(g_body_grid[:, ch_i])),
                        "rmse_b0_med": float(np.sqrt(np.mean((x_b0[gm] - gt_med[gm]) ** 2))),
                        "rmse_b4m_med": float(np.sqrt(np.mean((x_b4m[gm] - gt_med[gm]) ** 2))),
                        "rmse_k_med": float(np.sqrt(np.mean((x_k[gm] - gt_med[gm]) ** 2))),
                        "rmse_b0_phys": float(np.sqrt(np.mean((x_b0[gm] - gt_phys[gm]) ** 2))),
                        "rmse_b4m_phys": float(np.sqrt(np.mean((x_b4m[gm] - gt_phys[gm]) ** 2))),
                        "rmse_k_phys": float(np.sqrt(np.mean((x_k[gm] - gt_phys[gm]) ** 2))),
                        "rmse_b0_phys_debias": float(np.sqrt(np.mean((x_b0[gm] - gt_phys_debias[gm]) ** 2))),
                        "rmse_b4m_phys_debias": float(np.sqrt(np.mean((x_b4m[gm] - gt_phys_debias[gm]) ** 2))),
                        "rmse_k_phys_debias": float(np.sqrt(np.mean((x_k[gm] - gt_phys_debias[gm]) ** 2))),
                    })

    df_ref = pd.DataFrame(records)
    df_ref.to_csv(os.path.join(OUT, "phase1c_reference_alignment_sensitivity.csv"), index=False)
    summary = df_ref.groupby(["cohort", "channel"]).agg(
        n_gaps=("gap_id", "count"),
        mean_med_off=("med_offset_ms2", "mean"),
        std_med_off=("med_offset_ms2", "std"),
        mean_phys_res=("phys_residual_bias_ms2", "mean"),
        mean_grav_ptp=("intra_win_grav_ptp_ms2", "mean"),
        b0_med=("rmse_b0_med", "mean"),
        b4m_med=("rmse_b4m_med", "mean"),
        k_med=("rmse_k_med", "mean"),
        b0_phys=("rmse_b0_phys", "mean"),
        b4m_phys=("rmse_b4m_phys", "mean"),
        k_phys=("rmse_k_phys", "mean"),
        b0_phys_db=("rmse_b0_phys_debias", "mean"),
        b4m_phys_db=("rmse_b4m_phys_debias", "mean"),
        k_phys_db=("rmse_k_phys_debias", "mean"),
    )
    return gps_cols, summary


def run_phase1d_statistical_reassessment():
    """
    Audit 1D: Reconcile ALL 16 Study 2 cells from CLUSTER_LEVEL_RESULTS.csv and compute
    fixed-comparator sequence-level (N=10) Holm (m=16) statistics WITHOUT post-hoc test-mean
    baseline selection.
    """
    df_cl = pd.read_csv(os.path.join(ROOT, "stage_j_hardening/CLUSTER_LEVEL_RESULTS.csv"))
    df_s2_orig = pd.read_csv(os.path.join(ROOT, "stage_g/study2_dual_imu_faults.csv"))
    df_s2_p4 = pd.read_csv(os.path.join(ROOT, "stage_j_hardening/phase4_matched_controls_study2.csv"))
    df_all = pd.concat([
        df_s2_orig[["win_id", "sequence", "channel", "scenario", "method", "rmse_all"]],
        df_s2_p4[["win_id", "sequence", "channel", "scenario", "method", "rmse_all"]],
    ], ignore_index=True)

    # 1. Exact reconciliation of the 16 cells in CLUSTER_LEVEL_RESULTS.csv (BEST_ORIG & BEST_MATCHED)
    rows = []
    for tag in ["BEST_ORIG", "BEST_MATCHED"]:
        sub = df_cl[(df_cl["study"] == "Study2_DualIMUFaults") & (df_cl["baseline"].str.startswith(tag))].copy()
        assert len(sub) == 16, f"Expected 16 rows for {tag}, got {len(sub)}"
        for _, r in sub.iterrows():
            direction = "KMRDS_FAVORABLE" if r["mean_diff"] > 0 else "COMPARATOR_FAVORABLE"
            sig = r["p_holm_family"] <= 0.05
            cat = f"{direction}_SIGNIFICANT" if sig else "NON_SIGNIFICANT"
            rows.append({
                "comparator_rule": tag,
                "comparator_name": r["baseline"].split(":", 1)[1],
                "posthoc_selected_from_test_mean": True,
                "channel": r["channel"],
                "scenario": r["scenario"],
                "n_clusters": int(r["n_clusters"]),
                "mean_kmrds": float(r["mean_prop"]),
                "mean_comp": float(r["mean_base"]),
                "abs_diff_comp_minus_kmrds": float(r["mean_diff"]),
                "hl_median_diff": float(r["hl_median_diff"]),
                "rel_red_pct": float(r["rel_red_pct"]),
                "ci95_rel_lo": float(r["ci95_rel_lo"]),
                "ci95_rel_hi": float(r["ci95_rel_hi"]),
                "win_clusters": int(r["win_clusters"]),
                "p_wilcoxon_seq10": float(r["p_wilcoxon_seq"]),
                "p_holm_m16": float(r["p_holm_family"]),
                "cliffs_delta_seq10": float(r["cliffs_delta_seq"]),
                "outcome_category": cat,
            })

    # 2. Fixed pre-specified comparators (ZERO post-hoc test-mean selection!)
    fixed_comps = [
        "B4_Matched_VibLP_QGap",
        "B5_Huber_MR_DualRTS",
        "B6_StudentT_MR_DualRTS",
        "B7_Matched_VibLP",
        "MMCC_DualRTS_NoParity",
    ]
    for comp in fixed_comps:
        raw_p = []
        tmp_rows = []
        for ch in ["wz", "ay"]:
            for sc in SCENARIOS:
                sub = df_all[(df_all["channel"] == ch) & (df_all["scenario"] == sc)]
                seq_k = sub[sub["method"] == "KMRDS_Proposed"].groupby("sequence")["rmse_all"].mean().sort_index()
                seq_b = sub[sub["method"] == comp].groupby("sequence")["rmse_all"].mean().reindex(seq_k.index)
                st_c = cluster_paired_stats(seq_k.values, seq_b.values)
                raw_p.append(st_c["p_wilcoxon_seq"])
                tmp_rows.append((ch, sc, st_c))
        adj_p = holm_bonferroni(raw_p)
        for (ch, sc, st_c), ph in zip(tmp_rows, adj_p):
            direction = "KMRDS_FAVORABLE" if st_c["mean_diff"] > 0 else "COMPARATOR_FAVORABLE"
            sig = ph <= 0.05
            cat = f"{direction}_SIGNIFICANT" if sig else "NON_SIGNIFICANT"
            rows.append({
                "comparator_rule": f"FIXED:{comp}",
                "comparator_name": comp,
                "posthoc_selected_from_test_mean": False,
                "channel": ch,
                "scenario": sc,
                "n_clusters": st_c["n_clusters"],
                "mean_kmrds": st_c["mean_prop"],
                "mean_comp": st_c["mean_base"],
                "abs_diff_comp_minus_kmrds": st_c["mean_diff"],
                "hl_median_diff": st_c["hl_median_diff"],
                "rel_red_pct": st_c["rel_red_pct"],
                "ci95_rel_lo": st_c["ci95_rel_lo"],
                "ci95_rel_hi": st_c["ci95_rel_hi"],
                "win_clusters": st_c["win_clusters"],
                "p_wilcoxon_seq10": st_c["p_wilcoxon_seq"],
                "p_holm_m16": ph,
                "cliffs_delta_seq10": st_c["cliffs_delta_seq"],
                "outcome_category": cat,
            })

    df_out = pd.DataFrame(rows)
    df_out.to_csv(os.path.join(OUT, "STATISTICAL_REASSESSMENT.csv"), index=False)
    counts = df_out.groupby(["comparator_rule", "outcome_category"]).size().unstack(fill_value=0)
    return df_out, counts


def main():
    print("=== PHASE 1B: SATURATION METADATA & COMPARISON FAIRNESS ===")
    piv_f47, piv_all = run_phase1b_saturation_fairness()
    print("\n--- F4 & F7 Matched-Information Rail-Metadata Control (Mean RMSE, 40 Tunnel Windows) ---")
    print(piv_f47[["KMRDS_v1_WithTau", "KMRDS_v1_NoTau", "KMRDS_SatMaskOnly", "B4_Matched_NoTau", "B4_Matched_SatMask", "B6_StudT_SatMask", "MMCC_NoTau", "MMCC_SatMask"]].round(5).to_string())
    print("\n--- Scenario-Agnostic Consistent tau1 = clip_tau Across ALL F1-F8 in v1 Solver ---")
    print(piv_all.round(5).to_string())

    print("\n=== PHASE 1C: REFERENCE INTEGRITY & MEDIAN ALIGNMENT SENSITIVITY ===")
    gps_cols, ref_sum = run_phase1c_reference_integrity()
    print("Applanix gps_post_process.csv columns:", gps_cols)
    print(ref_sum.round(4).to_string())

    print("\n=== PHASE 1D: COMPLETE 16-CELL STATISTICAL REASSESSMENT ===")
    df_st, counts = run_phase1d_statistical_reassessment()
    print("\n--- Outcome Category Counts Across All 16 Study 2 Cells (N=10 Clusters, Holm m=16) ---")
    print(counts.to_string())
    print("\n--- Detailed BEST_MATCHED 16-Cell Breakdown ---")
    bm = df_st[df_st["comparator_rule"] == "BEST_MATCHED"]
    print(bm[["channel", "scenario", "comparator_name", "mean_kmrds", "mean_comp", "abs_diff_comp_minus_kmrds", "rel_red_pct", "win_clusters", "p_wilcoxon_seq10", "p_holm_m16", "outcome_category"]].to_string(index=False))

    # Write MATCHED_INFORMATION_AUDIT.json
    audit_json = {
        "phase1b_f47_matched_rail_rmse": json.loads(piv_f47.round(6).to_json(orient="index")),
        "phase1b_consistent_tau_all_scenarios": json.loads(piv_all.reset_index().round(6).to_json(orient="records")),
        "phase1c_gps_columns": gps_cols,
        "phase1c_reference_alignment_summary": json.loads(ref_sum.reset_index().round(6).to_json(orient="records")),
        "phase1d_16cell_counts": json.loads(counts.to_json(orient="index")),
    }
    with open(os.path.join(OUT, "MATCHED_INFORMATION_AUDIT.json"), "w") as f:
        json.dump(audit_json, f, indent=2)
    print("\nSaved MATCHED_INFORMATION_AUDIT.json and STATISTICAL_REASSESSMENT.csv.")


if __name__ == "__main__":
    main()
