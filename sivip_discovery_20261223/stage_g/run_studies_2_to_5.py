#!/usr/bin/env python3
"""
Stage G Parallel Confirmatory Runner for Studies 2, 3, 4, and 5 (+ Figure Traces & Execution Receipt).
Reuses the already-completed Study 0 & Study 1 outputs and runs Studies 2-5 across 4 CPU workers
while strictly enforcing the frozen Stage F SHA-256 lock.
"""
import os
import sys
import json
import time
import platform
import tracemalloc
import subprocess
from dataclasses import replace
from datetime import datetime, timezone
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.abspath("sivip_discovery_20261223"))
sys.path.insert(0, os.path.abspath("sivip_discovery_20261223/stage_g"))
from kmrds.data_io import (
    load_boreas_rt_tri_stream,
    FROZEN_AEVA_LAG_S,
    FROZEN_GYRO_CFG,
    FROZEN_ACCEL_CFG,
)
from kmrds.solver import KMRDSConfig, compute_lever_arm_accel, solve_kmrds_1d
from kmrds.baselines import (
    b0_dmu_linear,
    b4_gauss_mr_dual_rts,
    b5_huber_mr_dual_rts,
    b6_student_t_mr_dual_rts,
)
from run_confirmatory_eval import (
    CACHE_DIR,
    EXT_DIR,
    OUT_DIR,
    paired_stats_summary,
    holm_bonferroni,
    prf1,
    select_non_overlapping_windows,
    apply_fault_scenario,
    run_all_baselines_and_kmrds,
    load_external_trajectories,
)

SCENARIOS = [
    "F1_DMU_500ms_Drop", "F2_DMU_Spikes_2pct", "F3_Aeva_Spikes_3pct",
    "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F6_Aeva_StepBiasJump",
    "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen",
]


def _worker_seq_study2_3(args):
    seq_idx, seq, base_seed = args
    st = load_boreas_rt_tri_stream(seq, CACHE_DIR, aeva_lag_s=FROZEN_AEVA_LAG_S)
    rng = np.random.default_rng(base_seed + seq_idx * 97)
    chosen = select_non_overlapping_windows(st["t_d"], st["w_d"], st["a_d"], st["t_a"], n_wins=4, min_sep_s=10.0)

    rows2, rows3, wins_meta, traces = [], [], [], {}
    for wi, s in enumerate(chosen):
        t_grid = np.arange(st["t_d"][s], st["t_d"][s] + 5.0, 0.005)[:1000]
        m_d = (st["t_d"] >= t_grid[0]) & (st["t_d"] <= t_grid[-1])
        m_a = (st["t_a"] >= t_grid[0]) & (st["t_a"] <= t_grid[-1])
        t1_c, t2_c = st["t_d"][m_d], st["t_a"][m_a]
        lever_g = compute_lever_arm_accel(t_grid, t2_c, st["w_a"][m_a], st["r_ad"], lp_hz=10.0)
        lever_t2 = np.column_stack([np.interp(t2_c, t_grid, lever_g[:, i]) for i in range(3)])
        win_id = f"{seq}_w{wi}"

        w_rec = {
            "win_id": win_id, "seq": seq, "route": "Tunnel", "t_grid": t_grid,
            "t1_c": t1_c, "t2_c": t2_c,
            "w1_c": st["w_d"][m_d, 2].copy(), "w2_c": st["w_a"][m_a, 2].copy(),
            "a1_c": st["a_d"][m_d, 1].copy(), "a2_raw": st["a_a"][m_a, 1].copy(),
            "a2_c": st["a_a"][m_a, 1] - lever_t2[:, 1],
            "gt_w": np.interp(t_grid, st["t_d"], st["w_d"][:, 2]),
            "gt_a": np.interp(t_grid, st["t_d"], st["a_d"][:, 1]),
            "w_a_3d": st["w_a"][m_a].copy(), "r_ad": st["r_ad"].copy(),
        }
        if wi < 2:  # keep up to 20 windows for Study 4 stress tests
            wins_meta.append(w_rec)

        for ch_name, is_gyro in [("wz", True), ("ay", False)]:
            cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
            gt = w_rec["gt_w"] if is_gyro else w_rec["gt_a"]
            y1_c = w_rec["w1_c"] if is_gyro else w_rec["a1_c"]
            y2_c = w_rec["w2_c"] if is_gyro else w_rec["a2_c"]
            y2_nolev = w_rec["w2_c"] if is_gyro else w_rec["a2_raw"]

            for fscen in SCENARIOS:
                t1, y1, t2, y2, tau1_arg, fgrid, fobs1, fobs2 = apply_fault_scenario(
                    fscen, t_grid, t1_c, y1_c, t2_c, y2_c, is_gyro, rng
                )
                preds, tms, res_k = run_all_baselines_and_kmrds(t_grid, t1, y1, t2, y2, cfg, tau1=tau1_arg)

                if fscen in ("F2_DMU_Spikes_2pct", "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"):
                    p_fi, r_fi, f1_fi = prf1(res_k["fault1_flag"], fobs1)
                elif fscen in ("F3_Aeva_Spikes_3pct", "F6_Aeva_StepBiasJump"):
                    p_fi, r_fi, f1_fi = prf1(res_k["fault2_flag"], fobs2)
                else:
                    p_fi, r_fi, f1_fi = np.nan, np.nan, np.nan

                for mname, xh in preds.items():
                    rmse_all = float(np.sqrt(np.mean((xh - gt) ** 2)))
                    mae_all = float(np.mean(np.abs(xh - gt)))
                    rmse_flt = float(np.sqrt(np.mean((xh[fgrid] - gt[fgrid]) ** 2))) if np.any(fgrid) else np.nan
                    peak_err = float(abs(np.max(np.abs(xh)) - np.max(np.abs(gt)))) if fscen == "F4_DMU_Saturation" else np.nan
                    rows2.append({
                        "win_id": win_id, "sequence": seq, "route": "Tunnel", "channel": ch_name,
                        "scenario": fscen, "method": mname,
                        "rmse_all": rmse_all, "mae_all": mae_all, "rmse_fault": rmse_flt,
                        "peak_err": peak_err, "rt_ms": tms[mname],
                        "fi_prec": p_fi if mname == "KMRDS_Proposed" else np.nan,
                        "fi_rec": r_fi if mname == "KMRDS_Proposed" else np.nan,
                        "fi_f1": f1_fi if mname == "KMRDS_Proposed" else np.nan,
                    })

                if ch_name == "wz" and fscen in ("F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F8_DMU_Frozen"):
                    dyn_val = float(np.max(np.abs(gt))) if fscen != "F5_DMU_StepBiasJump" else float(np.std(gt))
                    k_dyn = f"tr_{fscen}_dyn"
                    if k_dyn not in traces or dyn_val > traces[k_dyn]:
                        traces[k_dyn] = dyn_val
                        traces[f"tr_{fscen}_t"] = t_grid - t_grid[0]
                        traces[f"tr_{fscen}_t1"] = t1 - t_grid[0]
                        traces[f"tr_{fscen}_y1"] = y1
                        traces[f"tr_{fscen}_gt"] = gt
                        traces[f"tr_{fscen}_b4"] = preds["B4_Gauss_MR_DualRTS"]
                        traces[f"tr_{fscen}_b6"] = preds["B6_StudentT_MR_DualRTS"]
                        traces[f"tr_{fscen}_kmrds"] = preds["KMRDS_Proposed"]
                        traces[f"tr_{fscen}_w1"] = res_k["w1"]

                # Study 3: All 9 Component Ablations (reusing B4/Full where identical!)
                ablations = [
                    ("Full_KMRDS", None, None, None),
                    ("A1_Kernel_Gaussian", None, None, None),
                    ("A2_Kernel_Huber", replace(cfg, kernel="huber"), y2, tau1_arg),
                    ("A3_Kernel_StudentT", replace(cfg, kernel="student_t"), y2, tau1_arg),
                    ("A4_No_LeverArm", cfg, y2_nolev if fscen not in ("F3_Aeva_Spikes_3pct", "F6_Aeva_StepBiasJump") else (y2 + (y2_nolev - y2_c)), tau1_arg),
                    ("A5_No_BiasTrack", replace(cfg, enable_bias_track=False), y2, tau1_arg),
                    ("A6_No_MemsVibLP", replace(cfg, enable_mems_vib_lp=False), y2, tau1_arg),
                    ("A7_No_SatRail", replace(cfg, enable_sat=False), y2, None),
                    ("A8_No_StepParity", replace(cfg, enable_step_fault=False), y2, tau1_arg),
                    ("A9_NearestBin", replace(cfg, enable_exact_async=False), y2, tau1_arg),
                ]
                for aname, acfg, ay2, atau in ablations:
                    if aname == "Full_KMRDS":
                        axh = preds["KMRDS_Proposed"]
                    elif aname == "A1_Kernel_Gaussian":
                        axh = preds["B4_Gauss_MR_DualRTS"]
                    elif aname == "A4_No_LeverArm" and is_gyro:
                        axh = preds["KMRDS_Proposed"]
                    elif aname == "A6_No_MemsVibLP" and is_gyro:
                        axh = preds["KMRDS_Proposed"]
                    elif aname == "A7_No_SatRail" and tau1_arg is None:
                        axh = preds["KMRDS_Proposed"]
                    else:
                        axh = solve_kmrds_1d(t_grid, t1, y1, t2, ay2, acfg, tau1=atau)["x"]
                    rows3.append({
                        "win_id": win_id, "route": "Tunnel", "channel": ch_name,
                        "scenario": fscen, "ablation": aname,
                        "rmse_all": float(np.sqrt(np.mean((axh - gt) ** 2))),
                    })

    return rows2, rows3, wins_meta, traces


def extract_best_real_dropout_trace(eligible_seqs):
    """Quickly extract the highest-dynamic real Tunnel wz & ay dropout trace for Figure 2."""
    best = {}
    for seq in eligible_seqs:
        st = load_boreas_rt_tri_stream(seq, CACHE_DIR, aeva_lag_s=FROZEN_AEVA_LAG_S)
        t_d, w_d, a_d, t_a, w_a, a_a, t_g, w_g, a_g, r_ad = (
            st["t_d"], st["w_d"], st["a_d"], st["t_a"], st["w_a"], st["a_a"],
            st["t_g"], st["w_g"], st["a_g"], st["r_ad"],
        )
        for gi in np.where(np.diff(t_d) > 0.050)[0]:
            tg0, tg1 = t_d[gi], t_d[gi + 1]
            if tg0 - 2.0 < max(t_d[0], t_a[0], t_g[0]) or tg1 + 2.0 > min(t_d[-1], t_a[-1], t_g[-1]):
                continue
            t_mid = 0.5 * (tg0 + tg1)
            t_grid = np.arange(t_mid - 2.0, t_mid + 2.0, 0.005)[:800]
            gm = (t_grid > tg0) & (t_grid < tg1)
            if gm.sum() < 5:
                continue
            gt_w = np.interp(t_grid, t_g, w_g[:, 2])
            dyn_w = float(np.max(np.abs(gt_w[gm])) + np.ptp(gt_w[gm]))
            if "real_drop_wz_dyn" not in best or dyn_w > best["real_drop_wz_dyn"]:
                m_d = (t_d >= t_grid[0]) & (t_d <= t_grid[-1])
                m_a = (t_a >= t_grid[0]) & (t_a <= t_grid[-1])
                t1, t2 = t_d[m_d], t_a[m_a]
                y1, y2 = w_d[m_d, 2], w_a[m_a, 2]
                res_k = solve_kmrds_1d(t_grid, t1, y1, t2, y2, FROZEN_GYRO_CFG)
                best["real_drop_wz_dyn"] = dyn_w
                best["real_drop_wz_t"] = t_grid - t_mid
                best["real_drop_wz_t1"] = t1 - t_mid
                best["real_drop_wz_y1"] = y1
                best["real_drop_wz_gt"] = gt_w
                best["real_drop_wz_b0"] = b0_dmu_linear(t_grid, t1, y1)
                best["real_drop_wz_b4"] = b4_gauss_mr_dual_rts(t_grid, t1, y1, t2, y2, FROZEN_GYRO_CFG)
                best["real_drop_wz_kmrds"] = res_k["x"]
                best["real_drop_wz_gap"] = np.array([tg0 - t_mid, tg1 - t_mid])
    return best


def main():
    t0_wall = time.perf_counter()
    tracemalloc.start()
    subprocess.run(["sha256sum", "-c", "sivip_discovery_20261223/stage_f/PROTOCOL_SHA256.txt"], check=True)
    proto = json.load(open("sivip_discovery_20261223/stage_f/FROZEN_PROTOCOL.json"))
    locked_seqs = proto["data_splits"]["locked_confirmatory_test"]["sequences"]
    eligible_seqs = [s for s in locked_seqs if os.path.getsize(os.path.join(CACHE_DIR, s, "imu/aeva_imu.csv")) >= 1000]
    seed_locked = proto["evaluation_rules"]["random_seed_locked"]

    print(f"=== PARALLEL STAGE G (Studies 2, 3, 4, 5) on {len(eligible_seqs)} Eligible Locked Sequences (4 CPU cores) ===")
    saved_traces = extract_best_real_dropout_trace(eligible_seqs)

    # ---- Parallel Study 2 & Study 3 ----
    t_s23 = time.perf_counter()
    all_r2, all_r3, locked_windows = [], [], []
    with ProcessPoolExecutor(max_workers=4) as ex:
        for r2, r3, wm, tr in ex.map(_worker_seq_study2_3, [(i, s, seed_locked) for i, s in enumerate(eligible_seqs)]):
            all_r2.extend(r2)
            all_r3.extend(r3)
            locked_windows.extend(wm)
            for fkey in ("F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F8_DMU_Frozen"):
                kd = f"tr_{fkey}_dyn"
                if kd in tr and (kd not in saved_traces or tr[kd] > saved_traces[kd]):
                    for k, v in tr.items():
                        if k.startswith(f"tr_{fkey}_"):
                            saved_traces[k] = v
    print(f"  Studies 2 & 3 finished in {time.perf_counter() - t_s23:.1f}s ({len(all_r2)} Study2 rows, {len(all_r3)} Study3 rows).")

    df2 = pd.DataFrame(all_r2)
    df2.to_csv(os.path.join(OUT_DIR, "study2_dual_imu_faults.csv"), index=False)
    df3 = pd.DataFrame(all_r3)
    df3.to_csv(os.path.join(OUT_DIR, "study3_ablations.csv"), index=False)

    # Study 2 Paired Statistical Tests (Wilcoxon + 10k Bootstrap 95% CI + Cliff's delta + Holm-Bonferroni)
    s2_stats = {}
    for ch in ["wz", "ay"]:
        s2_stats[ch] = {}
        for fscen in SCENARIOS:
            sub = df2[(df2["channel"] == ch) & (df2["scenario"] == fscen)]
            pk = sub[sub["method"] == "KMRDS_Proposed"].set_index("win_id")["rmse_all"]
            comp_bases = ["B0_DMU_Linear", "B1_DMU_StudentT_RTS", "B4_Gauss_MR_DualRTS", "B5_Huber_MR_DualRTS", "B6_StudentT_MR_DualRTS", "B7_BAC_InnovSwitch"]
            raw_p, entry = [], {}
            for bname in comp_bases:
                pb = sub[sub["method"] == bname].set_index("win_id")["rmse_all"].reindex(pk.index)
                st_b = paired_stats_summary(pk.values, pb.values)
                entry[bname] = st_b
                raw_p.append(st_b["p_wilcoxon"])
            for bname, ap in zip(comp_bases, holm_bonferroni(raw_p)):
                entry[bname]["p_holm"] = ap
            fk = sub[sub["method"] == "KMRDS_Proposed"]
            entry["KMRDS_fault_isolation"] = {
                "precision": float(fk["fi_prec"].mean()) if fk["fi_prec"].notna().any() else None,
                "recall": float(fk["fi_rec"].mean()) if fk["fi_rec"].notna().any() else None,
                "f1": float(fk["fi_f1"].mean()) if fk["fi_f1"].notna().any() else None,
            }
            s2_stats[ch][fscen] = entry
    with open(os.path.join(OUT_DIR, "study2_paired_stats.json"), "w") as f:
        json.dump(s2_stats, f, indent=2)

    cols_ord = ["B0_DMU_Linear", "B1_DMU_StudentT_RTS", "B2_Aeva_Cal_LP10", "B3_Naive_PrecisionAvg",
                "B4_Gauss_MR_DualRTS", "B5_Huber_MR_DualRTS", "B6_StudentT_MR_DualRTS", "B7_BAC_InnovSwitch", "KMRDS_Proposed"]
    print(f"\n--- STUDY 2: LOCKED CONFIRMATORY FAULTS (N={df2['win_id'].nunique()} non-overlapping windows, 10 Tunnel seqs) ---")
    for ch in ["wz", "ay"]:
        print(f"\n=== Channel: {ch} (Mean Full-Window RMSE) ===")
        piv2 = df2[df2["channel"] == ch].pivot_table(index="scenario", columns="method", values="rmse_all", aggfunc="mean")
        print(piv2.loc[SCENARIOS, cols_ord].round(5).to_string())

    print("\n--- STUDY 3: COMPONENT ABLATION SUMMARY (Mean RMSE across 40 locked windows) ---")
    ab_cols = ["Full_KMRDS", "A1_Kernel_Gaussian", "A2_Kernel_Huber", "A3_Kernel_StudentT",
               "A4_No_LeverArm", "A5_No_BiasTrack", "A6_No_MemsVibLP", "A7_No_SatRail", "A8_No_StepParity", "A9_NearestBin"]
    for ch in ["wz", "ay"]:
        print(f"\n=== Ablations ({ch}) ===")
        piv3 = df3[df3["channel"] == ch].pivot_table(index="scenario", columns="ablation", values="rmse_all", aggfunc="mean")
        print(piv3.loc[SCENARIOS, ab_cols].round(5).to_string())

    # ---- Study 4: Stress, Sensitivity & Explicit Failure-Mode Boundary ----
    t_s4 = time.perf_counter()
    stress_rows = []
    rng_s4 = np.random.default_rng(20261227)
    sub_wins = locked_windows[:15]

    for lag_err_ms in [0.0, 3.0, 6.0, 10.0, 15.0, 20.0]:
        for w in sub_wins:
            t_g = w["t_grid"]; t2_sh = w["t2_c"] + lag_err_ms * 1e-3
            for fscen in ["F1_DMU_500ms_Drop", "F5_DMU_StepBiasJump"]:
                t1, y1, t2, y2, tau1, _, _, _ = apply_fault_scenario(fscen, t_g, w["t1_c"], w["w1_c"], t2_sh, w["w2_c"], True, rng_s4)
                xh = solve_kmrds_1d(t_g, t1, y1, t2, y2, FROZEN_GYRO_CFG, tau1=tau1)["x"]
                stress_rows.append({"study": "S1_LagError", "param": lag_err_ms, "scenario": fscen, "channel": "wz", "method": "KMRDS_Proposed",
                                    "rmse": float(np.sqrt(np.mean((xh - w["gt_w"]) ** 2)))})

    for lev_scale in [0.0, 0.5, 1.0, 1.5, 2.0]:
        for w in sub_wins:
            t_g = w["t_grid"]
            lev_g = compute_lever_arm_accel(t_g, w["t2_c"], w["w_a_3d"], w["r_ad"] * lev_scale, lp_hz=10.0)
            y2_lev = w["a2_raw"] - np.interp(w["t2_c"], t_g, lev_g[:, 1])
            t1, y1, t2, y2, _, _, _, _ = apply_fault_scenario("F1_DMU_500ms_Drop", t_g, w["t1_c"], w["a1_c"], w["t2_c"], y2_lev, False, rng_s4)
            xh = solve_kmrds_1d(t_g, t1, y1, t2, y2, FROZEN_ACCEL_CFG)["x"]
            stress_rows.append({"study": "S2_LeverScale", "param": lev_scale, "scenario": "F1_DMU_500ms_Drop", "channel": "ay", "method": "KMRDS_Proposed",
                                "rmse": float(np.sqrt(np.mean((xh[450:550] - w["gt_a"][450:550]) ** 2)))})

    for dur_ms in [100, 250, 500, 750, 1000]:
        half = int(dur_ms / 10)
        for w in sub_wins:
            t_g = w["t_grid"]
            keep = ~((w["t1_c"] >= t_g[500 - half]) & (w["t1_c"] <= t_g[500 + half]))
            t1, y1 = w["t1_c"][keep], w["w1_c"][keep]
            gm = np.zeros(len(t_g), dtype=bool); gm[500 - half:500 + half] = True
            x_lin = b0_dmu_linear(t_g, t1, y1)
            x_k = solve_kmrds_1d(t_g, t1, y1, w["t2_c"], w["w2_c"], FROZEN_GYRO_CFG)["x"]
            stress_rows.append({"study": "S3_DropDuration", "param": dur_ms, "scenario": "Drop_wz", "channel": "wz", "method": "B0_DMU_Linear",
                                "rmse": float(np.sqrt(np.mean((x_lin[gm] - w["gt_w"][gm]) ** 2)))})
            stress_rows.append({"study": "S3_DropDuration", "param": dur_ms, "scenario": "Drop_wz", "channel": "wz", "method": "KMRDS_Proposed",
                                "rmse": float(np.sqrt(np.mean((x_k[gm] - w["gt_w"][gm]) ** 2)))})

    t_syn = np.arange(0.0, 5.0, 0.005)
    t1_syn = np.arange(0.001, 4.999, 1.0 / 200.2)
    t2_syn = np.arange(0.003, 4.997, 0.01)
    x_syn_fn = lambda t: 0.45 * np.sin(2 * np.pi * 0.4 * t) + 0.2 * np.cos(2 * np.pi * 0.9 * t)
    gt_syn = x_syn_fn(t_syn)
    for alpha_val in [0.25, 0.10, 0.04, 0.01]:
        sig1_s = 0.004; sig2_s = sig1_s / np.sqrt(alpha_val)
        for _ in range(10):
            y1_s = x_syn_fn(t1_syn) + rng_s4.normal(0, sig1_s, len(t1_syn))
            y2_s = x_syn_fn(t2_syn) + 0.02 + rng_s4.normal(0, sig2_s, len(t2_syn))
            y1_s[(t1_syn >= 2.0) & (t1_syn <= 3.5)] += 10.0 * sig1_s
            for kname in ["gaussian", "huber", "student_t", "correntropy"]:
                cfg_s = KMRDSConfig(sig1_nom=sig1_s, sig2_nom=sig2_s, q_d2_obs=1.0, q_d2_gap=15.0, q_b=2e5, c_mcc=2.5,
                                    kernel=kname, enable_step_fault=(kname == "correntropy"))
                xh = solve_kmrds_1d(t_syn, t1_syn, y1_s, t2_syn, y2_s, cfg_s)["x"]
                stress_rows.append({"study": "S4_AlphaSweep_Prop1", "param": alpha_val, "scenario": "10sig_IMU1_Jump",
                                    "channel": "syn", "method": kname, "rmse": float(np.sqrt(np.mean((xh - gt_syn) ** 2)))})

    for w in sub_wins:
        t_g = w["t_grid"]
        y1_f = w["w1_c"].copy(); y2_f = w["w2_c"].copy()
        y1_f[(w["t1_c"] >= t_g[400]) & (w["t1_c"] <= t_g[700])] += 0.15
        y2_f[(w["t2_c"] >= t_g[400]) & (w["t2_c"] <= t_g[700])] += 0.15
        xh = solve_kmrds_1d(t_g, w["t1_c"], y1_f, w["t2_c"], y2_f, FROZEN_GYRO_CFG)["x"]
        stress_rows.append({"study": "S5_FailureBoundary_CommonMode", "param": 0.15, "scenario": "Simultaneous_Dual_Jump",
                            "channel": "wz", "method": "KMRDS_Proposed", "rmse": float(np.sqrt(np.mean((xh - w["gt_w"]) ** 2)))})

    df4 = pd.DataFrame(stress_rows)
    df4.to_csv(os.path.join(OUT_DIR, "study4_sensitivity_stress.csv"), index=False)
    print(f"  Study 4 finished in {time.perf_counter() - t_s4:.1f}s.")
    print("\n--- STUDY 4 HIGHLIGHTS ---")
    print("S1 Lag Error (wz F5_Jump):", df4[(df4["study"]=="S1_LagError") & (df4["scenario"]=="F5_DMU_StepBiasJump")].groupby("param")["rmse"].mean().round(5).to_dict())
    print("S3 Drop Duration (wz):", df4[df4["study"]=="S3_DropDuration"].pivot_table(index="param", columns="method", values="rmse", aggfunc="mean").round(5).to_dict())
    print("S5 Common-Mode Dual-Sensor Failure Boundary (expected ~0.082 rad/s):", round(float(df4[df4["study"]=="S5_FailureBoundary_CommonMode"]["rmse"].mean()), 5))

    # ---- Study 5: External Cross-Platform Semi-Synthetic Transfer (ZERO RETUNING) ----
    t_s5 = time.perf_counter()
    ext_trajs = load_external_trajectories()
    ext_rows = []
    rng_ext = np.random.default_rng(20261228)
    r_ext = np.array([-0.40, 0.32, 0.05])

    for tr in ext_trajs:
        t_all, w_all, a_all = tr["t"], tr["w"], tr["a"]
        fs1 = tr["fs_primary"]; dt1 = 1.0 / fs1
        win_len_n = int(round(5.0 * fs1))
        cands = []
        for s in range(int(2 * fs1), len(t_all) - win_len_n - int(2 * fs1), max(1, int(fs1))):
            if np.max(np.diff(t_all[s:s + win_len_n])) > 2.5 * dt1:
                continue
            sc = float(np.max(np.abs(w_all[s:s + win_len_n, 2])) / 0.35 + np.max(np.abs(a_all[s:s + win_len_n, 1])) / 2.5)
            cands.append((sc, s))
        cands.sort(reverse=True)
        chosen_ext = []
        for _, s in cands:
            if all(abs(t_all[s] - t_all[c]) >= 8.0 for c in chosen_ext):
                chosen_ext.append(s)
                if len(chosen_ext) >= 6:
                    break

        for wi, s in enumerate(sorted(chosen_ext)):
            t0, t1e = t_all[s], t_all[s] + 5.0
            t_grid = np.arange(t0, t1e, 0.005)[:1000]
            m1 = (t_all >= t0) & (t_all <= t1e)
            t1_c = t_all[m1]
            dt2 = 1.0 / tr["fs_secondary"]
            t2_c = np.arange(t0 + 0.0033, t1e - 0.002, dt2)
            w_on_t2 = np.column_stack([np.interp(t2_c, t_all, w_all[:, i]) for i in range(3)])
            a_on_t2 = np.column_stack([np.interp(t2_c, t_all, a_all[:, i]) for i in range(3)])
            lev_true_g = compute_lever_arm_accel(t_grid, t1_c, w_all[m1], r_ext, lp_hz=10.0)
            lev_true_t2 = np.column_stack([np.interp(t2_c, t_grid, lev_true_g[:, i]) for i in range(3)])

            bw = rng_ext.uniform(-0.025, 0.025) + 0.001 * (t2_c - t0)
            ba = rng_ext.uniform(-0.25, 0.25) + 0.01 * (t2_c - t0)
            vib_a = 0.35 * np.sin(2 * np.pi * 22.0 * (t2_c - t0) + rng_ext.uniform(0, 6.28))
            w2_sim = w_on_t2[:, 2] + bw + rng_ext.normal(0, 0.0035, len(t2_c))
            a2_raw_sim = a_on_t2[:, 1] + lev_true_t2[:, 1] + ba + vib_a + rng_ext.normal(0, 0.25, len(t2_c))
            w2_3d_sim = w_on_t2 + rng_ext.normal(0, 0.0035, w_on_t2.shape)
            lev_est_g = compute_lever_arm_accel(t_grid, t2_c, w2_3d_sim, r_ext, lp_hz=10.0)
            a2_trans = a2_raw_sim - np.interp(t2_c, t_grid, lev_est_g[:, 1])

            gt_w = np.interp(t_grid, t1_c, w_all[m1, 2])
            gt_a = np.interp(t_grid, t1_c, a_all[m1, 1])

            for ch_name, is_gyro, y1_c, y2_c, gt in [
                ("wz", True, w_all[m1, 2].copy(), w2_sim, gt_w),
                ("ay", False, a_all[m1, 1].copy(), a2_trans, gt_a),
            ]:
                cfg = FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG
                for fscen in ["F1_DMU_500ms_Drop", "F2_DMU_Spikes_2pct", "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"]:
                    t1, y1, t2, y2, tau1_arg, _, _, _ = apply_fault_scenario(fscen, t_grid, t1_c, y1_c, t2_c, y2_c, is_gyro, rng_ext)
                    preds = {
                        "B0_DMU_Linear": b0_dmu_linear(t_grid, t1, y1),
                        "B4_Gauss_MR_DualRTS": b4_gauss_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
                        "B5_Huber_MR_DualRTS": b5_huber_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
                        "B6_StudentT_MR_DualRTS": b6_student_t_mr_dual_rts(t_grid, t1, y1, t2, y2, cfg),
                        "KMRDS_Proposed": solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg, tau1=tau1_arg)["x"],
                    }
                    for mname, xh in preds.items():
                        ext_rows.append({
                            "dataset": tr["dataset"], "sequence": tr["sequence"], "win_id": f"{tr['sequence']}_w{wi}",
                            "channel": ch_name, "scenario": fscen, "method": mname,
                            "rmse_all": float(np.sqrt(np.mean((xh - gt) ** 2))),
                        })

    df5 = pd.DataFrame(ext_rows)
    df5.to_csv(os.path.join(OUT_DIR, "study5_external_transfer.csv"), index=False)
    print(f"\n--- STUDY 5: EXTERNAL CROSS-PLATFORM SEMI-SYNTHETIC TRANSFER ({time.perf_counter()-t_s5:.1f}s, ZERO RETUNING) ---")
    for ds in df5["dataset"].unique():
        for ch in ["wz", "ay"]:
            print(f"\n=== {ds} ({ch}, N_win={df5[df5['dataset']==ds]['win_id'].nunique()}) ===")
            sub = df5[(df5["dataset"] == ds) & (df5["channel"] == ch)]
            piv5 = sub.pivot_table(index="scenario", columns="method", values="rmse_all", aggfunc="mean")
            print(piv5[["B0_DMU_Linear", "B4_Gauss_MR_DualRTS", "B5_Huber_MR_DualRTS", "B6_StudentT_MR_DualRTS", "KMRDS_Proposed"]].round(5).to_string())

    # Save figure traces & hardware/runtime receipt
    np.savez_compressed(os.path.join(OUT_DIR, "traces_for_figures.npz"), **saved_traces)
    df1 = pd.read_csv(os.path.join(OUT_DIR, "study1_real_dropouts.csv"))
    cur_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    wall_s = time.perf_counter() - t0_wall
    rt_summary = df2.groupby("method")["rt_ms"].agg(["mean", "median", "std"]).to_dict(orient="index")
    receipt_g = {
        "completed_utc": datetime.now(timezone.utc).isoformat(),
        "wall_time_studies_2_to_5_s": round(wall_s, 2),
        "peak_python_heap_mb": round(peak_mem / 1e6, 2),
        "cpu_count": os.cpu_count(),
        "platform": platform.platform(),
        "n_locked_sequences_planned": len(locked_seqs),
        "n_eligible_locked_sequences": len(eligible_seqs),
        "n_excluded_locked_sequences": len(locked_seqs) - len(eligible_seqs),
        "n_real_hardware_dropouts": int(df1["gap_id"].nunique()),
        "n_locked_fault_windows": int(df2["win_id"].nunique()),
        "n_external_windows": int(df5["win_id"].nunique()),
        "runtime_ms_per_5s_window": rt_summary,
    }
    with open(os.path.join(OUT_DIR, "stage_g_execution_receipt.json"), "w") as f:
        json.dump(receipt_g, f, indent=2)
    print(f"\n=== ALL STAGE G STUDIES (0-5) COMPLETE in {wall_s:.1f}s ===")
    print(f"Mean K-MRDS runtime per 5s window (N=1000): {rt_summary['KMRDS_Proposed']['mean']:.2f} ms (median {rt_summary['KMRDS_Proposed']['median']:.2f} ms)")


if __name__ == "__main__":
    main()
