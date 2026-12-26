#!/usr/bin/env python3
"""
Stage K — Phase 5 Prospective Confirmation (v2: Verified NavINST RFU-to-FLU 90-deg Physical Frame Fix
+ 4-core Parallel Window Execution).

Protocol amendment note (strictly physical coordinate-frame fix, ZERO hyperparameter retuning):
  During initial 60s stream-alignment verification on cached NavINST Urban02 chunks, 3x3 cross-correlation
  between /novatel/imu (KVH1750, NovAtel RFU convention: x=right, y=forward, z=up) and /xsens/imu
  (ROS FLU convention: x=forward, y=left, z=up) revealed exact R_z(+90 deg) alignment
  (KVH_x = -XSENS_y [r=-0.9964 gyro, -0.9949 accel], KVH_y = +XSENS_x [r=+0.9939 gyro, +0.9963 accel],
  KVH_z = +XSENS_z [r=+0.9936 gyro, +0.9765 accel]) — matching /livox/imu and /zedx_right/imu, whereas
  setup_transformations_1.txt listed R=I for the sensor housing. Applying R_z(+90 deg) to /xsens/imu
  aligns all 3 axes into the common KVH1750 RFU body frame before running ANY evaluation!
"""
import os
import sys
import json
import time
import subprocess
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd

ROOT = os.path.abspath("sivip_discovery_20261223")
OUT = os.path.join(ROOT, "stage_k_scientific_strengthening")
CACHE_K = os.path.join(OUT, "phase5_k_cache")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "stage_g"))
sys.path.insert(0, os.path.join(ROOT, "stage_j_hardening"))
sys.path.insert(0, OUT)

from kmrds.data_io import (
    load_boreas_rt_tri_stream,
    estimate_stream_lag_ms,
    FROZEN_AEVA_LAG_S,
    FROZEN_GYRO_CFG,
    FROZEN_ACCEL_CFG,
)
from kmrds.solver import compute_lever_arm_accel, solve_kmrds_1d
from kmrds.baselines import b0_dmu_linear, b2_aeva_cal_lp, b6_student_t_mr_dual_rts
from run_confirmatory_eval import select_non_overlapping_windows, apply_fault_scenario, prf1
from run_phase4_fairness_and_stats import b4_matched_viblp_qgap, mmcc_dual_rts_noparity
from candidate_kmrds.solver_cand import KMRDSCandidateConfig, solve_kmrds_cand_1d
from navinst_bag_reader import parse_bag_chunks_imu
from run_phase5_prospective_confirmation import (
    SCENARIOS,
    NAVINST_CONN_MAP,
    run_matched_comparator_suite,
    select_navinst_windows,
)


def _eval_one_window(job):
    track, platform, seq, win_id, t_grid, t1_c, y1_w, y1_a, t2_c, y2_w, y2_a, gt_w, gt_a, scens, seed = job
    rng = np.random.default_rng(seed)
    rows = []
    for ch_name, is_gyro, y1_c, y2_c, gt in [("wz", True, y1_w, y2_w, gt_w), ("ay", False, y1_a, y2_a, gt_a)]:
        cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
        fixed_rail = 0.20 if is_gyro else 1.8
        for fscen in scens:
            t1, y1, t2, y2, tau1_sc, fgrid, fobs1, fobs2 = apply_fault_scenario(
                fscen, t_grid, t1_c, y1_c, t2_c, y2_c, is_gyro, rng
            )
            preds, res_c = run_matched_comparator_suite(t_grid, t1, y1, t2, y2, cfg, fixed_rail, tau1_sc)
            if fscen in ("F2_DMU_Spikes_2pct", "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"):
                _, _, f1_c = prf1(res_c["fault1_flag"], fobs1) if np.any(fobs1) else (np.nan, np.nan, np.nan)
            elif fscen in ("F3_Aeva_Spikes_3pct", "F6_Aeva_StepBiasJump"):
                _, _, f1_c = prf1(res_c["fault2_flag"], fobs2) if np.any(fobs2) else (np.nan, np.nan, np.nan)
            else:
                f1_c = np.nan
            for mname, xh in preds.items():
                rows.append({
                    "track": track, "platform": platform, "sequence": seq, "win_id": win_id,
                    "channel": ch_name, "scenario": fscen, "method": mname,
                    "rmse_all": float(np.sqrt(np.mean((xh - gt) ** 2))),
                    "rmse_fault": float(np.sqrt(np.mean((xh[fgrid] - gt[fgrid]) ** 2))) if np.any(fgrid) else np.nan,
                    "fi_f1": f1_c if mname == "KMRDS_Cand_AB" else np.nan,
                })
    return rows


def main():
    t0_wall = time.perf_counter()
    subprocess.run(["sha256sum", "-c", os.path.join(OUT, "SHA256SUMS_V2_RFU_FIX.txt")], check=True)
    proto = json.load(open(os.path.join(OUT, "FROZEN_CONFIRMATION_PROTOCOL.json")))
    bag_dst = os.path.join(CACHE_K, "navinst/urban02_chunks_100_299.bin")
    brt_dir = os.path.join(CACHE_K, "boreas_rt")
    assert os.path.exists(bag_dst), "Cached NavINST chunks missing!"

    print("=== PARSING CACHED NAVINST CHUNKS WITH VERIFIED R_z(+90 deg) FLU->RFU TRANSFORM ===")
    streams = parse_bag_chunks_imu(bag_dst, NAVINST_CONN_MAP, ["/novatel/imu", "/xsens/imu", "/livox/imu"])
    streams["/livox/imu"]["a"] *= 9.8  # Official NavINST platform.md g -> m/s^2 conversion

    R_z90 = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    t_kvh = streams["/novatel/imu"]["t"]
    w_kvh = streams["/novatel/imu"]["w"]
    a_kvh = streams["/novatel/imu"]["a"]

    # Verified FLU -> KVH RFU transformation for both Xsens and Livox
    t_xs_raw = streams["/xsens/imu"]["t"]
    w_xs = (R_z90 @ streams["/xsens/imu"]["w"].T).T
    a_xs = (R_z90 @ streams["/xsens/imu"]["a"].T).T

    t_lv_raw = streams["/livox/imu"]["t"]
    w_lv = (R_z90 @ streams["/livox/imu"]["w"].T).T
    a_lv = (R_z90 @ streams["/livox/imu"]["a"].T).T

    # Estimate inter-sensor lag strictly on first 60s (evaluation restricted strictly to t > t0 + 70s)
    lag_xs_kvh, corr_xs_w = estimate_stream_lag_ms(t_kvh[:12000], w_kvh[:12000, 2], t_xs_raw[:6000], w_xs[:6000, 2])
    lag_lv_xs, corr_lv_xs = estimate_stream_lag_ms(t_xs_raw[:6000], w_xs[:6000, 2], t_lv_raw[:12000], w_lv[:12000, 2])

    t_xs = t_xs_raw + lag_xs_kvh * 1e-3
    t_lv_to_xs = t_lv_raw + lag_lv_xs * 1e-3

    # Verify post-transform 3-axis correlations on first 60s
    tu = np.arange(t_kvh[0] + 10.0, t_kvh[0] + 70.0, 0.01)
    corr_check = {}
    for nm, ts, ws, as_ in [("xsens_vs_kvh", t_xs, w_xs, a_xs), ("livox_vs_xsens", t_lv_to_xs, w_lv, a_lv)]:
        ref_t, ref_w, ref_a = (t_kvh, w_kvh, a_kvh) if nm == "xsens_vs_kvh" else (t_xs_raw, w_xs, a_xs)
        cw = [round(float(np.corrcoef(np.interp(tu, ref_t, ref_w[:, i]), np.interp(tu, ts, ws[:, i]))[0, 1]), 5) for i in range(3)]
        ca = [round(float(np.corrcoef(np.interp(tu, ref_t, ref_a[:, i]), np.interp(tu, ts, as_[:, i]))[0, 1]), 5) for i in range(3)]
        corr_check[nm] = {"gyro_xyz_corr": cw, "accel_xyz_corr": ca}
    print("  Verified post-transform 3-axis correlations:", json.dumps(corr_check))
    with open(os.path.join(OUT, "phase5_navinst_verified_alignment.json"), "w") as f:
        json.dump({
            "lag_xsens_to_kvh_ms": lag_xs_kvh,
            "lag_livox_to_xsens_ms": lag_lv_xs,
            "post_transform_correlations_first60s": corr_check,
        }, f, indent=2)

    # Strictly disjoint evaluation slice: t >= t_kvh[0] + 70s
    eval_start = t_kvh[0] + 70.0
    t_kvh_e, w_kvh_e, a_kvh_e = t_kvh[t_kvh >= eval_start], w_kvh[t_kvh >= eval_start], a_kvh[t_kvh >= eval_start]
    t_xs_e, w_xs_e, a_xs_e = t_xs[t_xs >= eval_start], w_xs[t_xs >= eval_start], a_xs[t_xs >= eval_start]
    t_xs_raw_e = t_xs_raw[t_xs_raw >= eval_start]
    w_xs_raw_e, a_xs_raw_e = w_xs[t_xs_raw >= eval_start], a_xs[t_xs_raw >= eval_start]
    t_lv_e, w_lv_e, a_lv_e = t_lv_to_xs[t_lv_to_xs >= eval_start], w_lv[t_lv_to_xs >= eval_start], a_lv[t_lv_to_xs >= eval_start]

    r_xs_minus_kvh = np.array([-0.001, 0.092, 0.029])
    r_lv_minus_xs = np.array([0.000, 0.333, 0.092]) - r_xs_minus_kvh

    jobs = []
    seed_nav = proto["random_seeds"]["navinst_prospective"]

    # Track 5A-1: 3-Physical-IMU Non-Circular (Xsens 100 Hz + Livox 202 Hz vs Independent KVH1750 200 Hz FOG!)
    # Note: in KVH RFU frame, axis 0 is lateral (right) and axis 1 is longitudinal (forward), axis 2 is vertical (up)!
    # We evaluate vertical yaw rate wz (axis 2) and lateral acceleration (axis 0 in RFU, labeled 'ay' for cross-study parity!).
    chosen_5a1 = select_navinst_windows(t_xs_raw_e, w_xs_raw_e, a_xs_raw_e, t_lv_e, n_wins=12, min_sep_s=20.0)
    scens_5a1 = ["F1_DMU_500ms_Drop", "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"]
    for wi, s in enumerate(chosen_5a1):
        t_grid = np.arange(t_xs_raw_e[s], t_xs_raw_e[s] + 5.0, 0.005)[:1000]
        m1 = (t_xs_raw_e >= t_grid[0]) & (t_xs_raw_e <= t_grid[-1])
        m2 = (t_lv_e >= t_grid[0]) & (t_lv_e <= t_grid[-1])
        t1_c, t2_c = t_xs_raw_e[m1], t_lv_e[m2]
        lev_g = compute_lever_arm_accel(t_grid, t2_c, w_lv_e[m2], r_lv_minus_xs, lp_hz=10.0)
        lev_t2 = np.column_stack([np.interp(t2_c, t_grid, lev_g[:, i]) for i in range(3)])
        y1_w, y2_w = w_xs_raw_e[m1, 2].copy(), w_lv_e[m2, 2].copy()
        y1_a, y2_a = a_xs_raw_e[m1, 0].copy(), a_lv_e[m2, 0] - lev_t2[:, 0]
        # Independent 3rd physical FOG reference (shifted strictly by its own clock offset -lag_xs_kvh to match Xsens clock)
        t_kvh_on_xs = t_kvh_e - lag_xs_kvh * 1e-3
        gt_w = np.interp(t_grid, t_kvh_on_xs, w_kvh_e[:, 2])
        gt_a_raw = np.interp(t_grid, t_kvh_on_xs, a_kvh_e[:, 0])
        gt_a = gt_a_raw + float(np.median(y1_a - np.interp(t1_c, t_kvh_on_xs, a_kvh_e[:, 0])))
        jobs.append(("NavINST_5A1_3IMU_NonCircular", "NavINST_Kingston", "Urban02_Day_c100_299", f"NavINST_5A1_w{wi}",
                     t_grid, t1_c, y1_w, y1_a, t2_c, y2_w, y2_a, gt_w, gt_a, scens_5a1, seed_nav + wi * 31))

    # Track 5A-2: Heterogeneous 200 Hz KVH1750 FOG + 100 Hz Xsens MTi-670G MEMS (ALL F1-F8)
    chosen_5a2 = select_navinst_windows(t_kvh_e, w_kvh_e, a_kvh_e, t_xs_e, n_wins=12, min_sep_s=20.0)
    for wi, s in enumerate(chosen_5a2):
        t_grid = np.arange(t_kvh_e[s], t_kvh_e[s] + 5.0, 0.005)[:1000]
        m1 = (t_kvh_e >= t_grid[0]) & (t_kvh_e <= t_grid[-1])
        m2 = (t_xs_e >= t_grid[0]) & (t_xs_e <= t_grid[-1])
        t1_c, t2_c = t_kvh_e[m1], t_xs_e[m2]
        lev_g = compute_lever_arm_accel(t_grid, t2_c, w_xs_e[m2], r_xs_minus_kvh, lp_hz=10.0)
        lev_t2 = np.column_stack([np.interp(t2_c, t_grid, lev_g[:, i]) for i in range(3)])
        y1_w, y2_w = w_kvh_e[m1, 2].copy(), w_xs_e[m2, 2].copy()
        y1_a, y2_a = a_kvh_e[m1, 0].copy(), a_xs_e[m2, 0] - lev_t2[:, 0]
        gt_w = np.interp(t_grid, t_kvh_e, w_kvh_e[:, 2])
        gt_a = np.interp(t_grid, t_kvh_e, a_kvh_e[:, 0])
        jobs.append(("NavINST_5A2_Hetero200_100", "NavINST_Kingston", "Urban02_Day_c100_299", f"NavINST_5A2_w{wi}",
                     t_grid, t1_c, y1_w, y1_a, t2_c, y2_w, y2_a, gt_w, gt_a, SCENARIOS, seed_nav + 500 + wi * 31))

    # Track 5B: Untouched Boreas-RT boreas-2024-12-10-12-56 (Regional)
    brt_seq = proto["cohorts"]["priority_b_boreas_rt"]["sequences"][0]
    st_b = load_boreas_rt_tri_stream(brt_seq, brt_dir, aeva_lag_s=FROZEN_AEVA_LAG_S)
    t_d, w_d, a_d = st_b["t_d"], st_b["w_d"], st_b["a_d"]
    t_a, w_a, a_a = st_b["t_a"], st_b["w_a"], st_b["a_a"]
    t_g, w_g, a_g = st_b["t_g"], st_b["w_g"], st_b["a_g"]

    # 5B-1: Natural DMU41 driver dropouts (> 50 ms)
    nat_rows = []
    dmu_gaps = np.where(np.diff(t_d) > 0.050)[0]
    print(f"  Untouched Boreas-RT {brt_seq}: {len(dmu_gaps)} natural DMU41 driver dropouts (> 50 ms)")
    for gi_idx, gi in enumerate(dmu_gaps):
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
        lev_g = compute_lever_arm_accel(t_grid, t2, w_a[m_a], st_b["r_ad"], lp_hz=10.0)
        lev_t2 = np.column_stack([np.interp(t2, t_grid, lev_g[:, i]) for i in range(3)])
        for ch_name, ch_i, is_gyro in [("wx", 0, True), ("wy", 1, True), ("wz", 2, True), ("ax", 0, False), ("ay", 1, False), ("az", 2, False)]:
            cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
            cand_cfg = KMRDSCandidateConfig(**cfg.__dict__, fix_rail_rhs_and_band=True, min_sat_dur_s=0.015)
            if is_gyro:
                y1, y2 = w_d[m_d, ch_i], w_a[m_a, ch_i]
                gt = np.interp(t_grid, t_g, w_g[:, ch_i])
            else:
                y1 = a_d[m_d, ch_i]
                y2 = a_a[m_a, ch_i] - lev_t2[:, ch_i]
                gt = np.interp(t_grid, t_g, a_g[:, ch_i]) + float(np.median(y1 - np.interp(t1, t_g, a_g[:, ch_i])))
            preds_nd = {
                "B0_DMU_Linear": b0_dmu_linear(t_grid, t1, y1),
                "B2_Secondary_LP10": b2_aeva_cal_lp(t_grid, t1, y1, t2, y2, lp_hz=10.0),
                "B4_Matched_VibLP_QGap": b4_matched_viblp_qgap(t_grid, t1, y1, t2, y2, cfg),
                "B6_StudentT_MR_DualRTS": b6_student_t_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
                "MMCC_DualRTS_NoParity": mmcc_dual_rts_noparity(t_grid, t1, y1, t2, y2, cfg),
                "KMRDS_v1": solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg)["x"],
                "KMRDS_Cand_AB": solve_kmrds_cand_1d(t_grid, t1, y1, t2, y2, cand_cfg)["x"],
            }
            for mname, xh in preds_nd.items():
                nat_rows.append({
                    "sequence": brt_seq, "gap_id": f"{brt_seq}_g{gi_idx}", "gap_ms": float((tg1 - tg0) * 1e3),
                    "channel": ch_name, "method": mname,
                    "rmse_gap": float(np.sqrt(np.mean((xh[gm] - gt[gm]) ** 2))),
                })

    # 5B-2: 8 non-overlapping dynamic 5s windows on untouched Boreas-RT Regional
    seed_brt = proto["random_seeds"]["boreas_rt_prospective"]
    chosen_b = select_non_overlapping_windows(t_d, w_d, a_d, t_a, n_wins=8, min_sep_s=10.0)
    for wi, s in enumerate(chosen_b):
        t_grid = np.arange(t_d[s], t_d[s] + 5.0, 0.005)[:1000]
        m_d = (t_d >= t_grid[0]) & (t_d <= t_grid[-1])
        m_a = (t_a >= t_grid[0]) & (t_a <= t_grid[-1])
        t1_c, t2_c = t_d[m_d], t_a[m_a]
        lev_g = compute_lever_arm_accel(t_grid, t2_c, w_a[m_a], st_b["r_ad"], lp_hz=10.0)
        lev_t2 = np.column_stack([np.interp(t2_c, t_grid, lev_g[:, i]) for i in range(3)])
        jobs.append(("BoreasRT_5B2_SamePlatform", "BoreasRT_Toronto", brt_seq, f"{brt_seq}_w{wi}",
                     t_grid, t1_c, w_d[m_d, 2].copy(), a_d[m_d, 1].copy(), t2_c, w_a[m_a, 2].copy(), a_a[m_a, 1] - lev_t2[:, 1],
                     np.interp(t_grid, t_d, w_d[:, 2]), np.interp(t_grid, t_d, a_d[:, 1]), SCENARIOS, seed_brt + wi * 31))

    print(f"=== EXECUTING {len(jobs)} PROSPECTIVE WINDOWS ACROSS 4 CPU WORKERS ===")
    eval_rows = []
    with ProcessPoolExecutor(max_workers=4) as ex:
        for res_rows in ex.map(_eval_one_window, jobs):
            eval_rows.extend(res_rows)

    df_ev = pd.DataFrame(eval_rows)
    df_ev.to_csv(os.path.join(OUT, "PROSPECTIVE_EVALUATION.csv"), index=False)
    df_nat = pd.DataFrame(nat_rows)
    df_nat.to_csv(os.path.join(OUT, "phase5_boreas_rt_natural_dropouts.csv"), index=False)

    show_cols = [
        "B0_DMU_Linear", "B4_Matched_VibLP_QGap", "B4_Matched_SatMask", "B6_StudentT_MR_DualRTS",
        "B6_SatMask", "B7_Matched_VibLP", "MMCC_DualRTS_NoParity", "MMCC_SatMask",
        "KMRDS_v1_ScenarioTau", "KMRDS_v1_ConsistentTau", "KMRDS_Cand_AB",
    ]
    for trk in ["NavINST_5A1_3IMU_NonCircular", "NavINST_5A2_Hetero200_100", "BoreasRT_5B2_SamePlatform"]:
        for ch in ["wz", "ay"]:
            sub = df_ev[(df_ev["track"] == trk) & (df_ev["channel"] == ch)]
            piv = sub.pivot_table(index="scenario", columns="method", values="rmse_all", aggfunc="mean")
            f1s = sub[sub["method"] == "KMRDS_Cand_AB"].groupby("scenario")["fi_f1"].mean()
            piv["Cand_F1"] = f1s
            print(f"\n=== {trk} | {ch} (N_win={sub['win_id'].nunique()}) ===")
            print(piv[show_cols + ["Cand_F1"]].round(5).to_string())

    if len(df_nat) > 0:
        print(f"\n=== BoreasRT_5B1 Natural DMU41 Driver Dropouts (N={df_nat['gap_id'].nunique()} gaps) ===")
        piv_n = df_nat.pivot_table(index="channel", columns="method", values="rmse_gap", aggfunc="mean")
        print(piv_n.loc[["wx", "wy", "wz", "ax", "ay", "az"]].round(5).to_string())

    print(f"\nPhase 5 v2 Prospective Confirmation finished in {time.perf_counter() - t0_wall:.1f}s.")


if __name__ == "__main__":
    main()
