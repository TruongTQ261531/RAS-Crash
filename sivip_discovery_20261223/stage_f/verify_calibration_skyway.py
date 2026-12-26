#!/usr/bin/env python3
"""
Stage F Calibration-Only Verification on Untouched Route: Skyway (3 sequences).
Strictly verifies:
  1. Hardware synchronization stability (Aeva group delay vs Applanix RTK-INS) on an unseen elevated-bridge route.
  2. 3D extrinsic chain & lever-arm consistency.
  3. Zero-retuning generalization of Dev-frozen K-MRDS configs on real DMU41 driver dropouts and dual-IMU faults.
Does NOT touch any Locked Test route (Tunnel, Freeway) or External dataset (Boreas-2021, KITTI).
"""
import os
import sys
import json
import time
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.abspath("sivip_discovery_20261223"))
from kmrds.data_io import (
    download_boreas_rt_sequences,
    load_boreas_rt_tri_stream,
    estimate_stream_lag_ms,
    FROZEN_GYRO_CFG,
    FROZEN_ACCEL_CFG,
)
from kmrds.solver import compute_lever_arm_accel, solve_kmrds_1d
from kmrds.baselines import (
    b0_dmu_linear,
    b1_dmu_student_t_rts,
    b2_aeva_cal_lp,
    b3_naive_precision_avg,
    b4_gauss_mr_dual_rts,
    b5_huber_mr_dual_rts,
    b6_student_t_mr_dual_rts,
    b7_bac_innovation_switch,
)

CACHE_DIR = "sivip_discovery_20261223/raw_cache"
OUT_DIR = "sivip_discovery_20261223/stage_f"
CAL_SEQS = [
    "boreas-2024-12-04-11-45",
    "boreas-2024-12-04-11-56",
    "boreas-2024-12-04-12-08",
]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    print("=== Downloading 3 Untouched Calibration Sequences (Route: Skyway) ===")
    receipt = download_boreas_rt_sequences(
        CAL_SEQS, CACHE_DIR, os.path.join(OUT_DIR, "cal_skyway_download_receipt.json")
    )
    print(f"Downloaded/verified {receipt['n_objects']} objects, total={receipt['total_bytes']/1e6:.2f} MB (new={receipt['new_downloaded_bytes']/1e6:.2f} MB)")

    sync_rows = []
    real_drop_rows = []
    fault_rows = []
    rng = np.random.default_rng(20261225)
    scenarios = [
        "F1_DMU_500ms_Drop", "F2_DMU_Spikes_2pct", "F3_Aeva_Spikes_3pct",
        "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F6_Aeva_StepBiasJump", "F8_DMU_Frozen",
    ]

    for seq in CAL_SEQS:
        # 1. Measure raw lag BEFORE applying 9.0 ms correction
        st_raw = load_boreas_rt_tri_stream(seq, CACHE_DIR, aeva_lag_s=0.0)
        lag_dmu, corr_dmu = estimate_stream_lag_ms(st_raw["t_g"], st_raw["w_g"][:, 2], st_raw["t_d"], st_raw["w_d"][:, 2])
        lag_aev, corr_aev = estimate_stream_lag_ms(st_raw["t_g"], st_raw["w_g"][:, 2], st_raw["t_a"], st_raw["w_a"][:, 2])
        r_ad = st_raw["r_ad"]
        dmu_gaps = np.where(np.diff(st_raw["t_d"]) > 0.050)[0]
        aev_gaps = np.where(np.diff(st_raw["t_a"]) > 0.050)[0]
        sync_rows.append({
            "sequence": seq, "route": "Skyway",
            "lag_dmu_vs_gps_ms": lag_dmu, "corr_dmu_wz": round(corr_dmu, 6),
            "lag_aeva_vs_gps_ms": lag_aev, "corr_aeva_wz": round(corr_aev, 6),
            "lever_arm_m": [round(float(x), 4) for x in r_ad],
            "lever_norm_m": round(float(np.linalg.norm(r_ad)), 4),
            "n_dmu_gaps_gt50ms": int(len(dmu_gaps)),
            "max_dmu_gap_ms": round(float(np.max(np.diff(st_raw["t_d"])) * 1e3), 2),
            "n_aeva_gaps_gt50ms": int(len(aev_gaps)),
        })
        print(f"  {seq}: lag_dmu={lag_dmu:+.1f} ms (r={corr_dmu:.5f}), lag_aeva={lag_aev:+.1f} ms (r={corr_aev:.5f}), |r|={np.linalg.norm(r_ad):.4f} m, dmu_gaps={len(dmu_gaps)}")

        # 2. Load with Dev-frozen -11.0 ms Aeva-to-DMU alignment (ZERO retuning!)
        st = load_boreas_rt_tri_stream(seq, CACHE_DIR, aeva_lag_s=-0.011)
        t_d, w_d, a_d = st["t_d"], st["w_d"], st["a_d"]
        t_a, w_a, a_a = st["t_a"], st["w_a"], st["a_a"]
        t_g, w_g, a_g = st["t_g"], st["w_g"], st["a_g"]

        # 2a. Real hardware DMU41 driver dropouts vs independent Applanix RTK-INS
        for gi in np.where(np.diff(t_d) > 0.050)[0]:
            tg0, tg1 = t_d[gi], t_d[gi + 1]
            if tg0 - 2.0 < max(t_d[0], t_a[0], t_g[0]) or tg1 + 2.0 > min(t_d[-1], t_a[-1], t_g[-1]):
                continue
            t_mid = 0.5 * (tg0 + tg1)
            t_grid = np.arange(t_mid - 2.0, t_mid + 2.0, 0.005)[:800]
            gap_mask = (t_grid > tg0) & (t_grid < tg1)
            if np.sum(gap_mask) < 5:
                continue
            m_d = (t_d >= t_grid[0]) & (t_d <= t_grid[-1])
            m_a = (t_a >= t_grid[0]) & (t_a <= t_grid[-1])
            t1, t2 = t_d[m_d], t_a[m_a]
            if len(t1) < 20 or len(t2) < 20:
                continue
            lever_g = compute_lever_arm_accel(t_grid, t2, w_a[m_a], r_ad, lp_hz=10.0)
            lever_t2 = np.column_stack([np.interp(t2, t_grid, lever_g[:, i]) for i in range(3)])

            for ch_name, ch_i, is_gyro in [("wz", 2, True), ("ay", 1, False), ("ax", 0, False)]:
                cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
                if is_gyro:
                    y1, y2 = w_d[m_d, ch_i], w_a[m_a, ch_i]
                    gt = np.interp(t_grid, t_g, w_g[:, ch_i])
                else:
                    y1 = a_d[m_d, ch_i]
                    y2 = a_a[m_a, ch_i] - lever_t2[:, ch_i]
                    gt_raw = np.interp(t_grid, t_g, a_g[:, ch_i])
                    gt = gt_raw + float(np.median(y1 - np.interp(t1, t_g, a_g[:, ch_i])))

                preds = {
                    "B0_DMU_Lin": b0_dmu_linear(t_grid, t1, y1),
                    "B2_Aeva_LP10": b2_aeva_cal_lp(t_grid, t1, y1, t2, y2, lp_hz=10.0),
                    "B4_Gauss_RTS": b4_gauss_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
                    "B6_StudT_RTS": b6_student_t_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
                    "KMRDS_MCC": solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg)["x"],
                }
                for mname, xh in preds.items():
                    real_drop_rows.append({
                        "sequence": seq, "channel": ch_name, "method": mname,
                        "gap_ms": (tg1 - tg0) * 1e3,
                        "rmse_gap": float(np.sqrt(np.mean((xh[gap_mask] - gt[gap_mask]) ** 2))),
                    })

        # 2b. Controlled Dual-IMU faults on 4 non-overlapping high-dynamic 5s windows per Skyway seq (12 total)
        dt_d = np.diff(t_d)
        bad = np.zeros(len(t_d), bool); bad[:-1] |= (dt_d > 0.008); bad[1:] |= (dt_d > 0.008)
        bad_cs = np.concatenate([[0], np.cumsum(bad)])
        t_min, t_max = max(t_d[0], t_a[0]) + 5.0, min(t_d[-1], t_a[-1]) - 5.0
        cands = [
            (np.max(np.abs(a_d[s:s+1000, 1])) / 2.5 + np.max(np.abs(w_d[s:s+1000, 2])) / 0.35, s)
            for s in range(500, len(t_d) - 1500, 200)
            if t_d[s] >= t_min and t_d[s+1000] <= t_max and bad_cs[s+1000] - bad_cs[s] == 0
        ]
        cands.sort(reverse=True)
        chosen = []
        for _, s in cands:
            if all(abs(s - c) >= 2000 for c in chosen):
                chosen.append(s)
                if len(chosen) >= 4:
                    break

        for s in sorted(chosen):
            t_grid = np.arange(t_d[s], t_d[s] + 5.0, 0.005)[:1000]
            m_d = (t_d >= t_grid[0]) & (t_d <= t_grid[-1])
            m_a = (t_a >= t_grid[0]) & (t_a <= t_grid[-1])
            t1_c, t2_c = t_d[m_d], t_a[m_a]
            lever_g = compute_lever_arm_accel(t_grid, t2_c, w_a[m_a], r_ad, lp_hz=10.0)
            lever_t2 = np.column_stack([np.interp(t2_c, t_grid, lever_g[:, i]) for i in range(3)])

            for ch_name, ch_i, is_gyro in [("wz", 2, True), ("ay", 1, False)]:
                cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
                if is_gyro:
                    gt = np.interp(t_grid, t_d, w_d[:, ch_i])
                    y1_c, y2_c = w_d[m_d, ch_i].copy(), w_a[m_a, ch_i].copy()
                    spike_sc, clip_tau, jump_amp = 0.35, 0.20, 0.15
                else:
                    gt = np.interp(t_grid, t_d, a_d[:, ch_i])
                    y1_c, y2_c = a_d[m_d, ch_i].copy(), a_a[m_a, ch_i] - lever_t2[:, ch_i]
                    spike_sc, clip_tau, jump_amp = 4.0, 1.8, 2.5

                for fscen in scenarios:
                    t1, y1 = t1_c.copy(), y1_c.copy()
                    t2, y2 = t2_c.copy(), y2_c.copy()
                    tau1_arg = None
                    if fscen == "F1_DMU_500ms_Drop":
                        keep = ~((t1 >= t_grid[450]) & (t1 <= t_grid[550]))
                        t1, y1 = t1[keep], y1[keep]
                    elif fscen == "F2_DMU_Spikes_2pct":
                        sp = rng.random(len(t1)) < 0.02
                        y1[sp] += rng.choice([-1.0, 1.0], np.sum(sp)) * rng.uniform(0.6, 1.5, np.sum(sp)) * spike_sc
                    elif fscen == "F3_Aeva_Spikes_3pct":
                        sp = rng.random(len(t2)) < 0.03
                        y2[sp] += rng.choice([-1.0, 1.0], np.sum(sp)) * rng.uniform(0.6, 1.5, np.sum(sp)) * spike_sc
                    elif fscen == "F4_DMU_Saturation":
                        y1 = np.clip(y1, -clip_tau, clip_tau); tau1_arg = clip_tau
                    elif fscen == "F5_DMU_StepBiasJump":
                        y1[(t1 >= t_grid[400]) & (t1 <= t_grid[700])] += jump_amp
                    elif fscen == "F6_Aeva_StepBiasJump":
                        y2[(t2 >= t_grid[400]) & (t2 <= t_grid[700])] += jump_amp
                    elif fscen == "F8_DMU_Frozen":
                        m_fr = (t1 >= t_grid[350]) & (t1 <= t_grid[700])
                        y1[m_fr] = y1[np.where(m_fr)[0][0]]

                    preds = {
                        "B0_Lin": b0_dmu_linear(t_grid, t1, y1),
                        "B4_Gauss": b4_gauss_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
                        "B5_Huber": b5_huber_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
                        "B6_StudT": b6_student_t_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
                        "B7_BAC": b7_bac_innovation_switch(t_grid, t1, y1, cfg.sig1_nom, t2, y2, cfg.sig2_nom),
                        "KMRDS_MCC": solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg, tau1=tau1_arg)["x"],
                    }
                    for mname, xh in preds.items():
                        fault_rows.append({
                            "sequence": seq, "channel": ch_name, "scenario": fscen, "method": mname,
                            "rmse": float(np.sqrt(np.mean((xh - gt) ** 2))),
                        })

    with open(os.path.join(OUT_DIR, "cal_skyway_sync_audit.json"), "w") as f:
        json.dump(sync_rows, f, indent=2)
    df_rd = pd.DataFrame(real_drop_rows)
    df_rd.to_csv(os.path.join(OUT_DIR, "cal_skyway_real_dropouts.csv"), index=False)
    df_fl = pd.DataFrame(fault_rows)
    df_fl.to_csv(os.path.join(OUT_DIR, "cal_skyway_faults.csv"), index=False)

    print(f"\n=== SKYWAY CALIBRATION REAL DROPOUTS (N={len(df_rd)//15} genuine ~290ms gaps vs Applanix RTK-INS) ===")
    for ch in ["wz", "ay", "ax"]:
        sub = df_rd[df_rd["channel"] == ch]
        print(f"  {ch}: " + " | ".join(
            f"{m}={sub[sub['method']==m]['rmse_gap'].mean():.5f}"
            for m in ["B0_DMU_Lin", "B2_Aeva_LP10", "B4_Gauss_RTS", "B6_StudT_RTS", "KMRDS_MCC"]
        ))

    for ch in ["wz", "ay"]:
        print(f"\n=== SKYWAY CALIBRATION FAULTS ({ch}, 12 non-overlapping windows, ZERO retuning) ===")
        piv = df_fl[df_fl["channel"] == ch].pivot_table(index="scenario", columns="method", values="rmse", aggfunc="mean")
        print(piv[["B0_Lin", "B4_Gauss", "B5_Huber", "B6_StudT", "B7_BAC", "KMRDS_MCC"]].round(5).to_string())


if __name__ == "__main__":
    main()
