#!/usr/bin/env python3
"""
Stage K — Phase 5 Prospectively SHA-256-Locked Independent Hardware & Same-Platform Confirmation.

Enforces stage_k_scientific_strengthening/SHA256SUMS.txt BEFORE downloading ANY new bytes.
Strictly obeys cumulative <= 2,000,000,000 byte cap (1,669.04 MB prior + ~255.6 MB Stage K = ~1,924.6 MB).

Tracks:
  - Priority A (NavINST Urban02 Day, Queen's Univ., Kingston ON, CC BY 4.0 — DISTINCT PHYSICAL VEHICLE):
      * Track 5A-1: 3-Physical-IMU Non-Circular Evaluation (Xsens 100 Hz + Livox 202 Hz vs Independent KVH1750 200 Hz FOG!)
      * Track 5A-2: Heterogeneous 200 Hz Tactical FOG (KVH1750) + 100 Hz Industrial MEMS (Xsens) across F1-F8
                    with 100% matched scenario-agnostic rail metadata (SatMask comparators + v1 vs K-MRDS-Cand A+B).
  - Priority B (Untouched Boreas-RT boreas-2024-12-10-12-56 Regional — SAME-PLATFORM CONFIRMATION):
      * Track 5B-1: All real natural DMU41 driver dropouts (>50 ms, 6 axes) vs Applanix RTK-INS.
      * Track 5B-2: 8 non-overlapping dynamic 5 s windows across F1-F8 with 100% matched rail comparators.
"""
import os
import sys
import json
import time
import subprocess
import urllib.request
from dataclasses import replace
import numpy as np
import pandas as pd
from scipy import signal, stats

ROOT = os.path.abspath("sivip_discovery_20261223")
OUT = os.path.join(ROOT, "stage_k_scientific_strengthening")
CACHE_K = os.path.join(OUT, "phase5_k_cache")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "stage_g"))
sys.path.insert(0, os.path.join(ROOT, "stage_j_hardening"))
sys.path.insert(0, OUT)

from kmrds.data_io import (
    download_boreas_rt_sequences,
    load_boreas_rt_tri_stream,
    estimate_stream_lag_ms,
    FROZEN_AEVA_LAG_S,
    FROZEN_GYRO_CFG,
    FROZEN_ACCEL_CFG,
)
from kmrds.solver import compute_lever_arm_accel, solve_kmrds_1d
from kmrds.baselines import (
    b0_dmu_linear,
    b2_aeva_cal_lp,
    b5_huber_mr_dual_rts,
    b6_student_t_mr_dual_rts,
)
from run_confirmatory_eval import select_non_overlapping_windows, apply_fault_scenario, prf1
from run_phase4_fairness_and_stats import b4_matched_viblp_qgap, b7_matched_viblp, mmcc_dual_rts_noparity
from candidate_kmrds.solver_cand import KMRDSCandidateConfig, solve_kmrds_cand_1d
from navinst_bag_reader import download_range_verified, parse_bag_chunks_imu

SCENARIOS = [
    "F1_DMU_500ms_Drop", "F2_DMU_Spikes_2pct", "F3_Aeva_Spikes_3pct",
    "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F6_Aeva_StepBiasJump",
    "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen",
]

# Verified connection IDs from 142 KB NavINST Urban02/2023-11-03-11-07-11-Day/imus.bag index
NAVINST_CONN_MAP = {
    0: "/zedx_right/imu",
    2: "/livox/imu",
    3: "/novatel/imu",
    4: "/xsens/imu",
    9: "/zedx_left/imu",
}


def mask_rail_band(t1, y1, tau1):
    """Scenario-agnostic rail-band censoring: masks ONLY samples clipped at |y1 - (+/-tau1)| <= 1e-5*tau1."""
    if tau1 is None or len(t1) == 0:
        return t1, y1
    tol = 1e-5 * tau1
    clipped = (np.abs(y1 - tau1) <= tol) | (np.abs(y1 + tau1) <= tol)
    keep = ~clipped
    return t1[keep], y1[keep]


def run_matched_comparator_suite(t_grid, t1, y1, t2, y2, cfg, fixed_rail, tau1_scenario):
    """
    Run full matched-information comparator suite:
      - Standard comparators (no rail): B0, B2, B4_Matched, B5, B6, B7_Matched, MMCC_NoParity
      - Matched rail-aware comparators (consistent scenario-agnostic fixed_rail):
        B4_Matched_SatMask, B6_SatMask, MMCC_SatMask
      - Historical K-MRDS v1 (both scenario-dependent tau1_scenario and consistent fixed_rail)
      - Stage K Candidate K-MRDS-Cand (A+B, consistent fixed_rail, AND tau1=None check)
    """
    t1_m, y1_m = mask_rail_band(t1, y1, fixed_rail)
    cand_cfg = KMRDSCandidateConfig(**cfg.__dict__, fix_rail_rhs_and_band=True, min_sat_dur_s=0.015)

    preds = {
        "B0_DMU_Linear": b0_dmu_linear(t_grid, t1, y1),
        "B2_Secondary_LP10": b2_aeva_cal_lp(t_grid, t1, y1, t2, y2, lp_hz=10.0),
        "B4_Matched_VibLP_QGap": b4_matched_viblp_qgap(t_grid, t1, y1, t2, y2, cfg),
        "B4_Matched_SatMask": b4_matched_viblp_qgap(t_grid, t1_m, y1_m, t2, y2, cfg),
        "B5_Huber_MR_DualRTS": b5_huber_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
        "B6_StudentT_MR_DualRTS": b6_student_t_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
        "B6_SatMask": b6_student_t_mr_dual_rts(t_grid, t1_m, y1_m, t2, y2, cfg),
        "B7_Matched_VibLP": b7_matched_viblp(t_grid, t1, y1, t2, y2, cfg),
        "MMCC_DualRTS_NoParity": mmcc_dual_rts_noparity(t_grid, t1, y1, t2, y2, cfg),
        "MMCC_SatMask": mmcc_dual_rts_noparity(t_grid, t1_m, y1_m, t2, y2, cfg),
        "KMRDS_v1_ScenarioTau": solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg, tau1=tau1_scenario)["x"],
        "KMRDS_v1_ConsistentTau": solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg, tau1=fixed_rail)["x"],
    }
    res_cand = solve_kmrds_cand_1d(t_grid, t1, y1, t2, y2, cand_cfg, tau1=fixed_rail)
    preds["KMRDS_Cand_AB"] = res_cand["x"]
    return preds, res_cand


def align_navinst_sensor_frame(w_src, a_src, t_src, w_ref, t_ref, r_expected_3x3):
    """
    Verify official CAD rotation R (setup_transformations_1.txt) against actual physical gyro
    correlation on the first 60s of driving. Strictly checks R vs R^T (frame convention ambiguity
    in ROS TF parent->child vs child->parent) without fitting arbitrary matrices!
    """
    t0 = max(t_src[0], t_ref[0]) + 5.0
    t1 = min(t0 + 60.0, t_src[-1] - 1.0, t_ref[-1] - 1.0)
    tu = np.arange(t0, t1, 0.01)
    wr = np.column_stack([np.interp(tu, t_ref, w_ref[:, i]) for i in range(3)])
    ws = np.column_stack([np.interp(tu, t_src, w_src[:, i]) for i in range(3)])
    wr_c = wr - np.mean(wr, axis=0)
    ws_c = ws - np.mean(ws, axis=0)

    best_name, best_R, best_score = None, None, -1e9
    for name, R_try in [("R_cad", r_expected_3x3), ("R_cad_T", r_expected_3x3.T)]:
        w_rot = (R_try @ ws_c.T).T
        corrs = [float(np.corrcoef(w_rot[:, i], wr_c[:, i])[0, 1]) for i in range(3)]
        sc = float(np.mean(corrs))
        if sc > best_score:
            best_score = sc
            best_name = name
            best_R = R_try
            best_corrs = corrs
    w_out = (best_R @ w_src.T).T
    a_out = (best_R @ a_src.T).T
    return w_out, a_out, {"rotation_used": best_name, "axis_corrs_w": [round(c, 5) for c in best_corrs]}


def select_navinst_windows(t_ref, w_ref, a_ref, t_aux, n_wins=12, min_sep_s=20.0):
    """Deterministically select non-overlapping high-dynamic 5s windows on NavINST (metadata/excitation only)."""
    dt_r = np.median(np.diff(t_ref))
    win_n = int(round(5.0 / dt_r))
    t_min = max(t_ref[0], t_aux[0]) + 4.0
    t_max = min(t_ref[-1], t_aux[-1]) - 4.0
    bad = np.zeros(len(t_ref), dtype=bool)
    dts = np.diff(t_ref)
    bad[:-1] |= (dts > 3.0 * dt_r)
    bad[1:] |= (dts > 3.0 * dt_r)
    bad_cs = np.concatenate([[0], np.cumsum(bad)])

    cands = []
    step = max(1, int(round(1.0 / dt_r)))
    for s in range(int(round(2.0 / dt_r)), len(t_ref) - win_n - int(round(2.0 / dt_r)), step):
        if t_ref[s] < t_min or t_ref[s + win_n] > t_max:
            continue
        if bad_cs[s + win_n] - bad_cs[s] != 0:
            continue
        sc = float(np.max(np.abs(w_ref[s : s + win_n, 2])) / 0.35 + np.max(np.abs(a_ref[s : s + win_n, 1])) / 2.5)
        cands.append((sc, s))
    cands.sort(reverse=True)
    chosen = []
    for _, s in cands:
        if all(abs(t_ref[s] - t_ref[c]) >= min_sep_s for c in chosen):
            chosen.append(s)
            if len(chosen) >= n_wins:
                break
    return sorted(chosen)


def main():
    t0_wall = time.perf_counter()
    # 1. Enforce SHA-256 lock BEFORE downloading ANY fresh data!
    subprocess.run(["sha256sum", "-c", os.path.join(OUT, "SHA256SUMS.txt")], check=True)
    proto = json.load(open(os.path.join(OUT, "FROZEN_CONFIRMATION_PROTOCOL.json")))
    prior_bytes = proto["download_budget"]["prior_cumulative_used_bytes"]
    cap_bytes = proto["download_budget"]["cumulative_cap_bytes"]

    os.makedirs(CACHE_K, exist_ok=True)
    receipts = {"prior_cumulative_used_bytes": prior_bytes, "cumulative_cap_bytes": cap_bytes}

    # 2. Download Priority A (NavINST Urban02 active-driving chunks 100..299 = 164.98 MB)
    nav_spec = proto["cohorts"]["priority_a_navinst"]
    nav_dir = os.path.join(CACHE_K, "navinst")
    os.makedirs(nav_dir, exist_ok=True)
    bag_dst = os.path.join(nav_dir, "urban02_chunks_100_299.bin")
    print(f"=== DOWNLOADING PRIORITY A: NavINST Urban02 Day (chunks 100..299, 164.98 MB) ===")
    nav_rec = download_range_verified(
        nav_spec["bag_url"], nav_spec["byte_range"][0], nav_spec["byte_range"][1], bag_dst
    )
    calib_dst = os.path.join(nav_dir, "setup_transformations_1.txt")
    if not os.path.exists(calib_dst):
        urllib.request.urlretrieve(nav_spec["calib_url"], calib_dst)
    receipts["priority_a_navinst"] = nav_rec

    # 3. Download Priority B (1 untouched Boreas-RT sequence: boreas-2024-12-10-12-56, Regional)
    brt_spec = proto["cohorts"]["priority_b_boreas_rt"]
    brt_dir = os.path.join(CACHE_K, "boreas_rt")
    print(f"=== DOWNLOADING PRIORITY B: Untouched Boreas-RT {brt_spec['sequences']} ===")
    brt_rec = download_boreas_rt_sequences(
        brt_spec["sequences"], brt_dir, os.path.join(OUT, "phase5_boreas_rt_download_receipt.json"), max_workers=8
    )
    receipts["priority_b_boreas_rt"] = {
        "sequences": brt_spec["sequences"],
        "total_bytes": brt_rec["total_bytes"],
        "new_downloaded_bytes": brt_rec["new_downloaded_bytes"],
    }

    total_new = nav_rec["bytes"] + brt_rec["total_bytes"]
    cum_total = prior_bytes + total_new
    receipts["stage_k_total_bytes"] = total_new
    receipts["cumulative_total_bytes"] = cum_total
    receipts["cumulative_total_mb_decimal"] = round(cum_total / 1e6, 2)
    assert cum_total <= cap_bytes, f"BUDGET EXCEEDED: {cum_total} > {cap_bytes}"
    with open(os.path.join(OUT, "phase5_k_download_receipt.json"), "w") as f:
        json.dump(receipts, f, indent=2)
    print(f"Budget verified: {cum_total/1e6:.2f} MB / {cap_bytes/1e6:.2f} MB ({(cap_bytes-cum_total)/1e6:.2f} MB remaining).")

    # =========================================================================
    # PRIORITY A: NAVINST MULTI-IMU PARSING, AUDIT & PROSPECTIVE EVALUATION
    # =========================================================================
    print("\n=== PARSING NAVINST CHUNKS (PURE PYTHON ROSBAG V2.0) ===")
    streams = parse_bag_chunks_imu(bag_dst, NAVINST_CONN_MAP, ["/novatel/imu", "/xsens/imu", "/livox/imu", "/zedx_right/imu"])
    nav_audit = {}
    for top, d in streams.items():
        dts = np.diff(d["t"])
        gaps50 = np.where(dts > 0.050)[0]
        nav_audit[top] = {
            "n_samples": int(len(d["t"])),
            "duration_s": round(float(d["t"][-1] - d["t"][0]), 2),
            "median_hz": round(float(1.0 / np.median(dts)), 2),
            "max_dt_ms": round(float(np.max(dts) * 1e3), 2),
            "n_gaps_gt50ms": int(len(gaps50)),
            "a_mean": [round(float(x), 3) for x in np.mean(d["a"], axis=0)],
            "w_std": [round(float(x), 4) for x in np.std(d["w"], axis=0)],
        }
        print(f"  {top:18s}: N={len(d['t']):6d}, dur={d['t'][-1]-d['t'][0]:.1f}s, fs={1/np.median(dts):.1f}Hz, max_dt={np.max(dts)*1e3:.1f}ms, gaps>50ms={len(gaps50)}, a_mean={nav_audit[top]['a_mean']}")

    # Scale Livox acceleration from g to m/s^2 per official NavINST platform.md ("multiply by 9.8")
    streams["/livox/imu"]["a"] = streams["/livox/imu"]["a"] * 9.8

    # Apply official CAD extrinsics from setup_transformations_1.txt (KVH origin):
    # KVH -> XSENS: R = I, t = [-0.001, 0.092, 0.029]
    # KVH -> LIVOX: yaw = +90 deg -> Rz(+90) = [[0,-1,0],[1,0,0],[0,0,1]], t = [0.000, 0.333, 0.092]
    R_I = np.eye(3)
    R_z90 = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
    t_kvh = streams["/novatel/imu"]["t"]
    w_kvh = streams["/novatel/imu"]["w"]
    a_kvh = streams["/novatel/imu"]["a"]

    w_xs, a_xs, xs_rot = align_navinst_sensor_frame(streams["/xsens/imu"]["w"], streams["/xsens/imu"]["a"], streams["/xsens/imu"]["t"], w_kvh, t_kvh, R_I)
    w_lv, a_lv, lv_rot = align_navinst_sensor_frame(streams["/livox/imu"]["w"], streams["/livox/imu"]["a"], streams["/livox/imu"]["t"], w_kvh, t_kvh, R_z90)
    w_zr, a_zr, zr_rot = align_navinst_sensor_frame(streams["/zedx_right/imu"]["w"], streams["/zedx_right/imu"]["a"], streams["/zedx_right/imu"]["t"], w_kvh, t_kvh, R_z90)

    # Check empirical inter-sensor timestamps lags on first 60s (diagnostic + fixed stream offset if any)
    t_xs_raw = streams["/xsens/imu"]["t"]
    t_lv_raw = streams["/livox/imu"]["t"]
    lag_xs_kvh, corr_xs = estimate_stream_lag_ms(t_kvh[:12000], w_kvh[:12000, 2], t_xs_raw[:6000], w_xs[:6000, 2])
    lag_lv_kvh, corr_lv = estimate_stream_lag_ms(t_kvh[:12000], w_kvh[:12000, 2], t_lv_raw[:12000], w_lv[:12000, 2])
    lag_lv_xs, corr_lv_xs = estimate_stream_lag_ms(t_xs_raw[:6000], w_xs[:6000, 2], t_lv_raw[:12000], w_lv[:12000, 2])

    nav_audit["extrinsic_alignment"] = {"xsens": xs_rot, "livox": lv_rot, "zedx_right": zr_rot}
    nav_audit["sync_lags_first60s"] = {
        "xsens_to_kvh_ms": lag_xs_kvh, "corr_xsens_kvh_wz": round(corr_xs, 6),
        "livox_to_kvh_ms": lag_lv_kvh, "corr_livox_kvh_wz": round(corr_lv, 6),
        "livox_to_xsens_ms": lag_lv_xs, "corr_livox_xsens_wz": round(corr_lv_xs, 6),
    }
    print("  NavINST alignment & sync audit:", json.dumps(nav_audit["sync_lags_first60s"]))
    print("  NavINST rotation checks:", json.dumps(nav_audit["extrinsic_alignment"]))
    with open(os.path.join(OUT, "phase5_navinst_stream_audit.json"), "w") as f:
        json.dump(nav_audit, f, indent=2)

    # Apply non-reference inter-sensor lag estimated strictly on the first 60s, and evaluate ONLY on t > t0 + 70s!
    t_xs = t_xs_raw + lag_xs_kvh * 1e-3
    t_lv = t_lv_raw + lag_lv_kvh * 1e-3
    # For Track 5A-1 (non-circular Xsens + Livox vs KVH), align Livox strictly to Xsens using lag_lv_xs (ZERO KVH!)
    t_lv_to_xs = t_lv_raw + lag_lv_xs * 1e-3

    # Restrict window selection strictly to t > t_kvh[0] + 70s (completely disjoint from 60s lag check!)
    eval_start = t_kvh[0] + 70.0
    m_kvh_ev = t_kvh >= eval_start
    m_xs_ev = t_xs >= eval_start
    m_lv_ev = t_lv_to_xs >= eval_start

    t_kvh_e, w_kvh_e, a_kvh_e = t_kvh[m_kvh_ev], w_kvh[m_kvh_ev], a_kvh[m_kvh_ev]
    t_xs_e, w_xs_e, a_xs_e = t_xs[m_xs_ev], w_xs[m_xs_ev], a_xs[m_xs_ev]
    t_lv_e, w_lv_e, a_lv_e = t_lv_to_xs[m_lv_ev], w_lv[m_lv_ev], a_lv[m_lv_ev]

    r_xs_minus_kvh = np.array([-0.001, 0.092, 0.029])
    r_lv_minus_xs = np.array([0.000, 0.333, 0.092]) - r_xs_minus_kvh

    eval_rows = []
    seed_nav = proto["random_seeds"]["navinst_prospective"]
    rng_nav = np.random.default_rng(seed_nav)

    # ---- TRACK 5A-1: 3-PHYSICAL-IMU NON-CIRCULAR EVALUATION (Xsens 100Hz + Livox 202Hz vs Independent KVH1750 200Hz FOG!) ----
    print("\n=== TRACK 5A-1: NavINST 3-PHYSICAL-IMU NON-CIRCULAR EVALUATION (Xsens + Livox vs Independent KVH1750 FOG) ===")
    chosen_5a1 = select_navinst_windows(t_xs_e, w_xs_e, a_xs_e, t_lv_e, n_wins=12, min_sep_s=20.0)
    for wi, s in enumerate(chosen_5a1):
        t_grid = np.arange(t_xs_e[s], t_xs_e[s] + 5.0, 0.005)[:1000]
        m1 = (t_xs_e >= t_grid[0]) & (t_xs_e <= t_grid[-1])
        m2 = (t_lv_e >= t_grid[0]) & (t_lv_e <= t_grid[-1])
        t1_c, t2_c = t_xs_e[m1], t_lv_e[m2]
        lever_g = compute_lever_arm_accel(t_grid, t2_c, w_lv_e[m2], r_lv_minus_xs, lp_hz=10.0)
        lever_t2 = np.column_stack([np.interp(t2_c, t_grid, lever_g[:, i]) for i in range(3)])
        win_id = f"NavINST_5A1_w{wi}"

        for ch_name, is_gyro in [("wz", True), ("ay", False)]:
            cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
            fixed_rail = 0.20 if is_gyro else 1.8
            y1_c = w_xs_e[m1, 2].copy() if is_gyro else a_xs_e[m1, 1].copy()
            y2_c = w_lv_e[m2, 2].copy() if is_gyro else (a_lv_e[m2, 1] - lever_t2[:, 1])
            # Independent 3rd physical sensor ground truth (KVH1750 FOG! Never enters any solver!)
            gt_raw = np.interp(t_grid, t_kvh_e, w_kvh_e[:, 2] if is_gyro else a_kvh_e[:, 1])
            # For accel, static mounting tilt offset between Xsens and KVH aligned via observed window median (same as Study 1; disclosed!)
            gt = gt_raw if is_gyro else (gt_raw + float(np.median(y1_c - np.interp(t1_c, t_kvh_e, a_kvh_e[:, 1]))))

            for fscen in ["F1_DMU_500ms_Drop", "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"]:
                t1, y1, t2, y2, tau1_sc, fgrid, fobs1, _ = apply_fault_scenario(fscen, t_grid, t1_c, y1_c, t2_c, y2_c, is_gyro, rng_nav)
                preds, res_c = run_matched_comparator_suite(t_grid, t1, y1, t2, y2, cfg, fixed_rail, tau1_sc)
                _, _, f1_c = prf1(res_c["fault1_flag"], fobs1) if np.any(fobs1) else (np.nan, np.nan, np.nan)
                for mname, xh in preds.items():
                    eval_rows.append({
                        "track": "NavINST_5A1_3IMU_NonCircular", "platform": "NavINST_Kingston",
                        "sequence": "Urban02_Day_c100_299", "win_id": win_id, "channel": ch_name,
                        "scenario": fscen, "method": mname,
                        "rmse_all": float(np.sqrt(np.mean((xh - gt) ** 2))),
                        "rmse_fault": float(np.sqrt(np.mean((xh[fgrid] - gt[fgrid]) ** 2))) if np.any(fgrid) else np.nan,
                        "fi_f1": f1_c if mname == "KMRDS_Cand_AB" else np.nan,
                    })

    # ---- TRACK 5A-2: HETEROGENEOUS 200Hz KVH1750 FOG + 100Hz XSENS MEMS CROSS-PLATFORM (ALL F1-F8) ----
    print("=== TRACK 5A-2: NavINST HETEROGENEOUS 200Hz KVH1750 FOG + 100Hz XSENS MEMS (ALL F1-F8) ===")
    chosen_5a2 = select_navinst_windows(t_kvh_e, w_kvh_e, a_kvh_e, t_xs_e, n_wins=12, min_sep_s=20.0)
    for wi, s in enumerate(chosen_5a2):
        t_grid = np.arange(t_kvh_e[s], t_kvh_e[s] + 5.0, 0.005)[:1000]
        m1 = (t_kvh_e >= t_grid[0]) & (t_kvh_e <= t_grid[-1])
        m2 = (t_xs_e >= t_grid[0]) & (t_xs_e <= t_grid[-1])
        t1_c, t2_c = t_kvh_e[m1], t_xs_e[m2]
        lever_g = compute_lever_arm_accel(t_grid, t2_c, w_xs_e[m2], r_xs_minus_kvh, lp_hz=10.0)
        lever_t2 = np.column_stack([np.interp(t2_c, t_grid, lever_g[:, i]) for i in range(3)])
        win_id = f"NavINST_5A2_w{wi}"

        for ch_name, is_gyro in [("wz", True), ("ay", False)]:
            cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
            fixed_rail = 0.20 if is_gyro else 1.8
            gt = np.interp(t_grid, t_kvh_e, w_kvh_e[:, 2] if is_gyro else a_kvh_e[:, 1])
            y1_c = w_kvh_e[m1, 2].copy() if is_gyro else a_kvh_e[m1, 1].copy()
            y2_c = w_xs_e[m2, 2].copy() if is_gyro else (a_xs_e[m2, 1] - lever_t2[:, 1])

            for fscen in SCENARIOS:
                t1, y1, t2, y2, tau1_sc, fgrid, fobs1, fobs2 = apply_fault_scenario(fscen, t_grid, t1_c, y1_c, t2_c, y2_c, is_gyro, rng_nav)
                preds, res_c = run_matched_comparator_suite(t_grid, t1, y1, t2, y2, cfg, fixed_rail, tau1_sc)
                if fscen in ("F2_DMU_Spikes_2pct", "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"):
                    _, _, f1_c = prf1(res_c["fault1_flag"], fobs1)
                elif fscen in ("F3_Aeva_Spikes_3pct", "F6_Aeva_StepBiasJump"):
                    _, _, f1_c = prf1(res_c["fault2_flag"], fobs2)
                else:
                    f1_c = np.nan
                for mname, xh in preds.items():
                    eval_rows.append({
                        "track": "NavINST_5A2_Hetero200_100", "platform": "NavINST_Kingston",
                        "sequence": "Urban02_Day_c100_299", "win_id": win_id, "channel": ch_name,
                        "scenario": fscen, "method": mname,
                        "rmse_all": float(np.sqrt(np.mean((xh - gt) ** 2))),
                        "rmse_fault": float(np.sqrt(np.mean((xh[fgrid] - gt[fgrid]) ** 2))) if np.any(fgrid) else np.nan,
                        "fi_f1": f1_c if mname == "KMRDS_Cand_AB" else np.nan,
                    })

    # =========================================================================
    # PRIORITY B: UNTOUCHED BOREAS-RT SAME-PLATFORM CONFIRMATION
    # =========================================================================
    print("\n=== TRACK 5B: UNTOUCHED BOREAS-RT SAME-PLATFORM CONFIRMATION ===")
    nat_rows = []
    rng_brt = np.random.default_rng(proto["random_seeds"]["boreas_rt_prospective"])
    for seq in brt_spec["sequences"]:
        st = load_boreas_rt_tri_stream(seq, brt_dir, aeva_lag_s=FROZEN_AEVA_LAG_S)
        t_d, w_d, a_d = st["t_d"], st["w_d"], st["a_d"]
        t_a, w_a, a_a = st["t_a"], st["w_a"], st["a_a"]
        t_g, w_g, a_g = st["t_g"], st["w_g"], st["a_g"]

        # 5B-1: All natural DMU41 driver dropouts (>50 ms) across 6 axes
        dmu_gaps = np.where(np.diff(t_d) > 0.050)[0]
        print(f"  {seq}: {len(dmu_gaps)} natural DMU41 driver dropouts (>50 ms)")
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
            lever_g = compute_lever_arm_accel(t_grid, t2, w_a[m_a], st["r_ad"], lp_hz=10.0)
            lever_t2 = np.column_stack([np.interp(t2, t_grid, lever_g[:, i]) for i in range(3)])
            for ch_name, ch_i, is_gyro in [("wx", 0, True), ("wy", 1, True), ("wz", 2, True), ("ax", 0, False), ("ay", 1, False), ("az", 2, False)]:
                cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
                cand_cfg = KMRDSCandidateConfig(**cfg.__dict__, fix_rail_rhs_and_band=True, min_sat_dur_s=0.015)
                if is_gyro:
                    y1, y2 = w_d[m_d, ch_i], w_a[m_a, ch_i]
                    gt = np.interp(t_grid, t_g, w_g[:, ch_i])
                else:
                    y1 = a_d[m_d, ch_i]
                    y2 = a_a[m_a, ch_i] - lever_t2[:, ch_i]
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
                        "sequence": seq, "gap_id": f"{seq}_g{gi_idx}", "gap_ms": float((tg1 - tg0) * 1e3),
                        "channel": ch_name, "method": mname,
                        "rmse_gap": float(np.sqrt(np.mean((xh[gm] - gt[gm]) ** 2))),
                    })

        # 5B-2: 8 non-overlapping dynamic 5 s windows across F1-F8
        chosen_b = select_non_overlapping_windows(t_d, w_d, a_d, t_a, n_wins=8, min_sep_s=10.0)
        for wi, s in enumerate(chosen_b):
            t_grid = np.arange(t_d[s], t_d[s] + 5.0, 0.005)[:1000]
            m_d = (t_d >= t_grid[0]) & (t_d <= t_grid[-1])
            m_a = (t_a >= t_grid[0]) & (t_a <= t_grid[-1])
            t1_c, t2_c = t_d[m_d], t_a[m_a]
            lever_g = compute_lever_arm_accel(t_grid, t2_c, w_a[m_a], st["r_ad"], lp_hz=10.0)
            lever_t2 = np.column_stack([np.interp(t2_c, t_grid, lever_g[:, i]) for i in range(3)])
            win_id = f"{seq}_w{wi}"
            for ch_name, is_gyro in [("wz", True), ("ay", False)]:
                cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
                fixed_rail = 0.20 if is_gyro else 1.8
                gt = np.interp(t_grid, t_d, w_d[:, 2] if is_gyro else a_d[:, 1])
                y1_c = w_d[m_d, 2].copy() if is_gyro else a_d[m_d, 1].copy()
                y2_c = w_a[m_a, 2].copy() if is_gyro else (a_a[m_a, 1] - lever_t2[:, 1])
                for fscen in SCENARIOS:
                    t1, y1, t2, y2, tau1_sc, fgrid, fobs1, fobs2 = apply_fault_scenario(fscen, t_grid, t1_c, y1_c, t2_c, y2_c, is_gyro, rng_brt)
                    preds, res_c = run_matched_comparator_suite(t_grid, t1, y1, t2, y2, cfg, fixed_rail, tau1_sc)
                    if fscen in ("F2_DMU_Spikes_2pct", "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"):
                        _, _, f1_c = prf1(res_c["fault1_flag"], fobs1)
                    elif fscen in ("F3_Aeva_Spikes_3pct", "F6_Aeva_StepBiasJump"):
                        _, _, f1_c = prf1(res_c["fault2_flag"], fobs2)
                    else:
                        f1_c = np.nan
                    for mname, xh in preds.items():
                        eval_rows.append({
                            "track": "BoreasRT_5B2_SamePlatform", "platform": "BoreasRT_Toronto",
                            "sequence": seq, "win_id": win_id, "channel": ch_name,
                            "scenario": fscen, "method": mname,
                            "rmse_all": float(np.sqrt(np.mean((xh - gt) ** 2))),
                            "rmse_fault": float(np.sqrt(np.mean((xh[fgrid] - gt[fgrid]) ** 2))) if np.any(fgrid) else np.nan,
                            "fi_f1": f1_c if mname == "KMRDS_Cand_AB" else np.nan,
                        })

    df_ev = pd.DataFrame(eval_rows)
    df_ev.to_csv(os.path.join(OUT, "PROSPECTIVE_EVALUATION.csv"), index=False)
    df_nat = pd.DataFrame(nat_rows)
    df_nat.to_csv(os.path.join(OUT, "phase5_boreas_rt_natural_dropouts.csv"), index=False)

    show_cols = [
        "B0_DMU_Linear", "B4_Matched_VibLP_QGap", "B4_Matched_SatMask", "B6_StudentT_MR_DualRTS",
        "B6_SatMask", "B7_Matched_VibLP", "MMCC_DualRTS_NoParity", "MMCC_SatMask",
        "KMRDS_v1_ScenarioTau", "KMRDS_v1_ConsistentTau", "KMRDS_Cand_AB",
    ]
    for trk in df_ev["track"].unique():
        for ch in ["wz", "ay"]:
            sub = df_ev[(df_ev["track"] == trk) & (df_ev["channel"] == ch)]
            piv = sub.pivot_table(index="scenario", columns="method", values="rmse_all", aggfunc="mean")
            print(f"\n=== {trk} | {ch} (N_win={sub['win_id'].nunique()}) ===")
            print(piv[show_cols].round(5).to_string())

    if len(df_nat) > 0:
        print(f"\n=== BoreasRT_5B1 Natural DMU41 Driver Dropouts (N={df_nat['gap_id'].nunique()} gaps) ===")
        piv_n = df_nat.pivot_table(index="channel", columns="method", values="rmse_gap", aggfunc="mean")
        print(piv_n.loc[["wx", "wy", "wz", "ax", "ay", "az"]].round(5).to_string())

    print(f"\nPhase 5 Prospective Confirmation finished in {time.perf_counter() - t0_wall:.1f}s.")


if __name__ == "__main__":
    main()
