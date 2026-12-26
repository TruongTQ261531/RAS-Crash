#!/usr/bin/env python3
"""
Phase 5 — Prospectively SHA-256-Locked Bounded Confirmation of Frozen K-MRDS v1
on 4 Untouched Outdoor GNSS-Locked Boreas-RT Dual-IMU Sequences
(Skyway, Industrial, Regional [Dec 10], Suburbs [Jan 8, 2025]).

All downloads and outputs live strictly under stage_j_hardening/
(never modifies v1 files or raw_cache/).
"""
import os
import sys
import json
import time
import subprocess
import numpy as np
import pandas as pd
from scipy import signal, stats

ROOT = os.path.abspath("sivip_discovery_20261223")
OUT = os.path.join(ROOT, "stage_j_hardening")
P5_CACHE = os.path.join(OUT, "phase5_cache")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "stage_g"))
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
    b4_gauss_mr_dual_rts,
    b5_huber_mr_dual_rts,
    b6_student_t_mr_dual_rts,
    b7_bac_innovation_switch,
)
from run_confirmatory_eval import select_non_overlapping_windows, apply_fault_scenario, prf1
from run_phase4_fairness_and_stats import b4_matched_viblp_qgap, b7_matched_viblp, mmcc_dual_rts_noparity


def detect_natural_anomalies_agnostic(st, seq, route):
    """Solver-agnostic natural anomaly inventory (dropouts + unexplained raw inter-sensor disagreements)."""
    t_d, w_d = st["t_d"], st["w_d"]
    t_a, w_a = st["t_a"], st["w_a"]
    t_g, w_g = st["t_g"], st["w_g"]

    dmu_gaps = np.where(np.diff(t_d) > 0.050)[0]
    aev_gaps = np.where(np.diff(t_a) > 0.050)[0]

    # Check unexplained raw wz disagreement outside known dropouts (>50 ms, >max(10*MAD, 0.05 rad/s) in 6 Hz LP)
    t0 = max(t_d[0], t_a[0], t_g[0]) + 1.0
    t1 = min(t_d[-1], t_a[-1], t_g[-1]) - 1.0
    t_u = np.arange(t0, t1, 0.005)
    wd_u = np.interp(t_u, t_d, w_d[:, 2])
    wa_u = np.interp(t_u, t_a, w_a[:, 2])
    wg_u = np.interp(t_u, t_g, w_g[:, 2])
    b_lp, a_lp = signal.butter(2, 6.0 / 100.0, btype="low")
    wd_lp = signal.filtfilt(b_lp, a_lp, wd_u)
    wa_lp = signal.filtfilt(b_lp, a_lp, wa_u)
    diff = wd_lp - wa_lp
    med = float(np.median(diff))
    mad = float(np.median(np.abs(diff - med)) * 1.4826)
    thr = max(10.0 * mad, 0.05)

    # Mask out +/- 0.5s around known DMU/Aeva dropouts
    near_gap = np.zeros(len(t_u), dtype=bool)
    for gi in dmu_gaps:
        near_gap |= (t_u >= t_d[gi] - 0.5) & (t_u <= t_d[gi + 1] + 0.5)
    for gi in aev_gaps:
        near_gap |= (t_u >= t_a[gi] - 0.5) & (t_u <= t_a[gi + 1] + 0.5)

    anom_mask = (~near_gap) & (np.abs(diff - med) > thr)
    padded = np.concatenate([[False], anom_mask, [False]])
    starts = np.where(padded[1:] & ~padded[:-1])[0]
    ends = np.where(~padded[1:] & padded[:-1])[0]
    unexplained = []
    for s_i, e_i in zip(starts, ends):
        dur_ms = (e_i - s_i) * 5.0
        if dur_ms >= 50.0:
            err_d_vs_g = float(np.sqrt(np.mean((wd_u[s_i:e_i] - wg_u[s_i:e_i]) ** 2)))
            err_a_vs_g = float(np.sqrt(np.mean((wa_u[s_i:e_i] - med - wg_u[s_i:e_i]) ** 2)))
            unexplained.append({
                "sequence": seq, "route": route,
                "t_rel_s": round(float(t_u[s_i] - t0), 2),
                "dur_ms": round(dur_ms, 1),
                "max_abs_diff_rads": round(float(np.max(np.abs(diff[s_i:e_i] - med))), 4),
                "rmse_dmu_vs_applanix": round(err_d_vs_g, 5),
                "rmse_aeva_vs_applanix": round(err_a_vs_g, 5),
            })
    return {
        "n_dmu_gaps_gt50ms": int(len(dmu_gaps)),
        "max_dmu_gap_ms": round(float(np.max(np.diff(t_d)) * 1e3), 2),
        "n_aeva_gaps_gt50ms": int(len(aev_gaps)),
        "max_aeva_gap_ms": round(float(np.max(np.diff(t_a)) * 1e3), 2),
        "wz_diff_mad_rads": round(mad, 5),
        "unexplained_disagreements": unexplained,
    }


def run_prospective_methods(t_grid, t1, y1, t2, y2, cfg, tau1=None):
    preds = {
        "B0_DMU_Linear": b0_dmu_linear(t_grid, t1, y1),
        "B2_Aeva_Cal_LP10": b2_aeva_cal_lp(t_grid, t1, y1, t2, y2, lp_hz=10.0),
        "B4_Gauss_MR_DualRTS": b4_gauss_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
        "B4_Matched_VibLP_QGap": b4_matched_viblp_qgap(t_grid, t1, y1, t2, y2, cfg),
        "B5_Huber_MR_DualRTS": b5_huber_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
        "B6_StudentT_MR_DualRTS": b6_student_t_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
        "B7_BAC_InnovSwitch": b7_bac_innovation_switch(t_grid, t1, y1, cfg.sig1_nom, t2, y2, cfg.sig2_nom),
        "B7_Matched_VibLP": b7_matched_viblp(t_grid, t1, y1, t2, y2, cfg),
        "MMCC_DualRTS_NoParity": mmcc_dual_rts_noparity(t_grid, t1, y1, t2, y2, cfg),
    }
    res_k = solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg, tau1=tau1)
    preds["KMRDS_Proposed"] = res_k["x"]
    return preds, res_k


def main():
    t0_wall = time.perf_counter()
    # Verify frozen protocol lock FIRST
    subprocess.run(["sha256sum", "-c", os.path.join(OUT, "EXTERNAL_PROTOCOL_SHA256.txt")], check=True)
    proto = json.load(open(os.path.join(OUT, "EXTERNAL_PROTOCOL.json")))
    sel = proto["selection_rule"]["selected_sequences"]
    seqs = [s["sequence"] for s in sel]
    route_map = {s["sequence"]: s["route"] for s in sel}

    print(f"=== PHASE 5: DOWNLOADING {len(seqs)} UNTOUCHED OUTDOOR BOREAS-RT SEQUENCES ===")
    receipt_path = os.path.join(OUT, "phase5_download_receipt.json")
    receipt = download_boreas_rt_sequences(seqs, P5_CACHE, receipt_path, max_workers=8)
    print(f"Downloaded {receipt['n_objects']} objects, total={receipt['total_bytes']/1e6:.2f} MB (new={receipt['new_downloaded_bytes']/1e6:.2f} MB)")
    cum_mb = (proto["download_budget"]["prior_used_bytes"] + receipt["total_bytes"]) / 1e6
    print(f"Cumulative download total = {cum_mb:.2f} MB / {proto['download_budget']['cumulative_cap_mb']:.2f} MB")
    assert cum_mb <= proto["download_budget"]["cumulative_cap_mb"], "EXCEEDED 2000 MB CAP!"

    sync_rows, nat_drop_rows, fault_rows = [], [], []
    scenarios = proto["fault_evaluation_protocol"]["scenarios"]
    base_seed = proto["fault_evaluation_protocol"]["random_seed"]

    for seq_idx, seq in enumerate(seqs):
        route = route_map[seq]
        st_raw = load_boreas_rt_tri_stream(seq, P5_CACHE, aeva_lag_s=0.0)
        ld_g, cd_g = estimate_stream_lag_ms(st_raw["t_g"], st_raw["w_g"][:, 2], st_raw["t_d"], st_raw["w_d"][:, 2])
        la_g, ca_g = estimate_stream_lag_ms(st_raw["t_g"], st_raw["w_g"][:, 2], st_raw["t_a"], st_raw["w_a"][:, 2])
        la_d, ca_d = estimate_stream_lag_ms(st_raw["t_d"], st_raw["w_d"][:, 2], st_raw["t_a"], st_raw["w_a"][:, 2])

        st = load_boreas_rt_tri_stream(seq, P5_CACHE, aeva_lag_s=FROZEN_AEVA_LAG_S)
        anom = detect_natural_anomalies_agnostic(st, seq, route)
        sync_rows.append({
            "sequence": seq, "route": route,
            "duration_s": round(float(st["t_d"][-1] - st["t_d"][0]), 1),
            "lever_norm_m": round(float(np.linalg.norm(st["r_ad"])), 4),
            "lag_dmu_to_gps_ms": ld_g, "lag_aeva_to_gps_ms": la_g, "lag_aeva_to_dmu_ms": la_d,
            "corr_dmu_wz": round(cd_g, 6), "corr_aeva_wz": round(ca_g, 6),
            **anom,
        })
        print(f"  [{route:10s}] {seq}: dur={st['t_d'][-1]-st['t_d'][0]:.0f}s, lag_a2d={la_d:+.1f}ms, dmu_gaps={anom['n_dmu_gaps_gt50ms']} (max {anom['max_dmu_gap_ms']}ms), aeva_gaps={anom['n_aeva_gaps_gt50ms']}, unexpl_anom={len(anom['unexplained_disagreements'])}")

        # 1. ALL Natural DMU41 driver dropouts (>50 ms) vs GNSS-locked Applanix RTK-INS
        t_d, w_d, a_d = st["t_d"], st["w_d"], st["a_d"]
        t_a, w_a, a_a = st["t_a"], st["w_a"], st["a_a"]
        t_g, w_g, a_g = st["t_g"], st["w_g"], st["a_g"]
        r_ad = st["r_ad"]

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
                preds, _ = run_prospective_methods(t_grid, t1, y1, t2, y2, cfg)
                for mname, xh in preds.items():
                    err = xh[gm] - gt[gm]
                    nat_drop_rows.append({
                        "sequence": seq, "route": route, "gap_id": gap_id,
                        "gap_ms": float((tg1 - tg0) * 1e3), "channel": ch_name, "method": mname,
                        "rmse_gap": float(np.sqrt(np.mean(err ** 2))),
                        "int_drift": float(np.abs(np.sum(err) * 0.005)),
                    })

        # 2. 4 Non-Overlapping 5s Dynamic Windows per Sequence (16 total) across F1-F8
        rng = np.random.default_rng(base_seed + seq_idx * 97)
        chosen = select_non_overlapping_windows(t_d, w_d, a_d, t_a, n_wins=4, min_sep_s=10.0)
        for wi, s in enumerate(chosen):
            t_grid = np.arange(t_d[s], t_d[s] + 5.0, 0.005)[:1000]
            m_d = (t_d >= t_grid[0]) & (t_d <= t_grid[-1])
            m_a = (t_a >= t_grid[0]) & (t_a <= t_grid[-1])
            t1_c, t2_c = t_d[m_d], t_a[m_a]
            lever_g = compute_lever_arm_accel(t_grid, t2_c, w_a[m_a], r_ad, lp_hz=10.0)
            lever_t2 = np.column_stack([np.interp(t2_c, t_grid, lever_g[:, i]) for i in range(3)])
            win_id = f"{seq}_w{wi}"
            for ch_name, is_gyro in [("wz", True), ("ay", False)]:
                cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
                gt = np.interp(t_grid, t_d, w_d[:, 2] if is_gyro else a_d[:, 1])
                y1_c = w_d[m_d, 2].copy() if is_gyro else a_d[m_d, 1].copy()
                y2_c = w_a[m_a, 2].copy() if is_gyro else (a_a[m_a, 1] - lever_t2[:, 1])
                for fscen in scenarios:
                    t1, y1, t2, y2, tau1_arg, _, fobs1, fobs2 = apply_fault_scenario(fscen, t_grid, t1_c, y1_c, t2_c, y2_c, is_gyro, rng)
                    preds, res_k = run_prospective_methods(t_grid, t1, y1, t2, y2, cfg, tau1=tau1_arg)
                    if fscen in ("F2_DMU_Spikes_2pct", "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"):
                        _, _, f1_fi = prf1(res_k["fault1_flag"], fobs1)
                    elif fscen in ("F3_Aeva_Spikes_3pct", "F6_Aeva_StepBiasJump"):
                        _, _, f1_fi = prf1(res_k["fault2_flag"], fobs2)
                    else:
                        f1_fi = np.nan
                    for mname, xh in preds.items():
                        fault_rows.append({
                            "win_id": win_id, "sequence": seq, "route": route,
                            "channel": ch_name, "scenario": fscen, "method": mname,
                            "rmse_all": float(np.sqrt(np.mean((xh - gt) ** 2))),
                            "fi_f1": f1_fi if mname == "KMRDS_Proposed" else np.nan,
                        })

    with open(os.path.join(OUT, "phase5_sync_and_anomalies.json"), "w") as f:
        json.dump(sync_rows, f, indent=2)
    df_nd = pd.DataFrame(nat_drop_rows)
    df_nd.to_csv(os.path.join(OUT, "phase5_natural_dropouts.csv"), index=False)
    df_fl = pd.DataFrame(fault_rows)
    df_fl.to_csv(os.path.join(OUT, "phase5_faults_matched.csv"), index=False)

    print(f"\n=== PHASE 5 NATURAL DROPOUTS (N={df_nd['gap_id'].nunique()} gaps across 4 outdoor routes vs GNSS-locked Applanix) ===")
    cols_nd = ["B0_DMU_Linear", "B2_Aeva_Cal_LP10", "B4_Gauss_MR_DualRTS", "B4_Matched_VibLP_QGap", "B6_StudentT_MR_DualRTS", "B7_Matched_VibLP", "MMCC_DualRTS_NoParity", "KMRDS_Proposed"]
    piv_nd = df_nd.pivot_table(index="channel", columns="method", values="rmse_gap", aggfunc="mean")
    print(piv_nd.loc[["wx", "wy", "wz", "ax", "ay", "az"], cols_nd].round(5).to_string())

    print("\n=== PHASE 5 PER-ROUTE NATURAL DROPOUT wz & ay (B0 vs B4_Matched vs KMRDS) ===")
    for ch in ["wz", "ay", "az"]:
        sub = df_nd[df_nd["channel"] == ch]
        p_rt = sub.pivot_table(index="route", columns="method", values="rmse_gap", aggfunc="mean")
        g_cnt = sub[sub["method"] == "KMRDS_Proposed"].groupby("route")["gap_id"].nunique()
        p_rt["n_gaps"] = g_cnt
        print(f"  -- {ch} --")
        print(p_rt[["n_gaps", "B0_DMU_Linear", "B4_Gauss_MR_DualRTS", "B4_Matched_VibLP_QGap", "MMCC_DualRTS_NoParity", "KMRDS_Proposed"]].round(5).to_string())

    print(f"\n=== PHASE 5 PROSPECTIVE MATCHED FAULTS (N={df_fl['win_id'].nunique()} outdoor windows, 4 routes) ===")
    for ch in ["wz", "ay"]:
        print(f"\n--- {ch} ---")
        sub = df_fl[df_fl["channel"] == ch]
        piv_fl = sub.pivot_table(index="scenario", columns="method", values="rmse_all", aggfunc="mean")
        f1s = sub[sub["method"] == "KMRDS_Proposed"].groupby("scenario")["fi_f1"].mean()
        piv_fl["KMRDS_F1"] = f1s
        print(piv_fl.loc[scenarios, ["B0_DMU_Linear", "B4_Matched_VibLP_QGap", "B5_Huber_MR_DualRTS", "B6_StudentT_MR_DualRTS", "B7_Matched_VibLP", "MMCC_DualRTS_NoParity", "KMRDS_Proposed", "KMRDS_F1"]].round(5).to_string())

    print(f"\nPhase 5 finished in {time.perf_counter() - t0_wall:.1f}s.")


if __name__ == "__main__":
    main()
