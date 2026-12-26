#!/usr/bin/env python3
"""
Stage G Completion Script:
  - Executes Study 5 (External Cross-Platform Semi-Synthetic Transfer on Boreas-2021 + KITTI Raw OXTS, ZERO retuning).
  - Extracts frozen locked-test waveform traces (traces_for_figures.npz) for Figures 2 & 3.
  - Writes stage_g_execution_receipt.json summarizing runtime, memory, and sample counts across Studies 0-5.
Strictly verifies Stage F SHA-256 lock first.
"""
import os
import sys
import json
import time
import platform
import tracemalloc
import subprocess
from datetime import datetime, timezone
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
from kmrds.solver import compute_lever_arm_accel, solve_kmrds_1d
from kmrds.baselines import (
    b0_dmu_linear,
    b4_gauss_mr_dual_rts,
    b5_huber_mr_dual_rts,
    b6_student_t_mr_dual_rts,
)
from run_confirmatory_eval import (
    CACHE_DIR,
    OUT_DIR,
    select_non_overlapping_windows,
    apply_fault_scenario,
    load_external_trajectories,
    paired_stats_summary,
)
from run_studies_2_to_5 import extract_best_real_dropout_trace


def extract_fault_traces(eligible_seqs, base_seed):
    """Extract the highest-dynamic locked Tunnel traces for F4, F5, F8 (matching exact deterministic seeds)."""
    traces = {}
    for seq_idx, seq in enumerate(eligible_seqs):
        st = load_boreas_rt_tri_stream(seq, CACHE_DIR, aeva_lag_s=FROZEN_AEVA_LAG_S)
        rng = np.random.default_rng(base_seed + seq_idx * 97)
        chosen = select_non_overlapping_windows(st["t_d"], st["w_d"], st["a_d"], st["t_a"], n_wins=4, min_sep_s=10.0)
        for s in chosen:
            t_grid = np.arange(st["t_d"][s], st["t_d"][s] + 5.0, 0.005)[:1000]
            m_d = (st["t_d"] >= t_grid[0]) & (st["t_d"] <= t_grid[-1])
            m_a = (st["t_a"] >= t_grid[0]) & (st["t_a"] <= t_grid[-1])
            t1_c, t2_c = st["t_d"][m_d], st["t_a"][m_a]
            y1_c, y2_c = st["w_d"][m_d, 2].copy(), st["w_a"][m_a, 2].copy()
            gt = np.interp(t_grid, st["t_d"], st["w_d"][:, 2])
            for fscen in ("F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F8_DMU_Frozen"):
                dyn_val = float(np.max(np.abs(gt))) if fscen != "F5_DMU_StepBiasJump" else float(np.std(gt))
                k_dyn = f"tr_{fscen}_dyn"
                if k_dyn not in traces or dyn_val > traces[k_dyn]:
                    t1, y1, t2, y2, tau1_arg, _, _, _ = apply_fault_scenario(fscen, t_grid, t1_c, y1_c, t2_c, y2_c, True, rng)
                    res_k = solve_kmrds_1d(t_grid, t1, y1, t2, y2, FROZEN_GYRO_CFG, tau1=tau1_arg)
                    traces[k_dyn] = dyn_val
                    traces[f"tr_{fscen}_t"] = t_grid - t_grid[0]
                    traces[f"tr_{fscen}_t1"] = t1 - t_grid[0]
                    traces[f"tr_{fscen}_y1"] = y1
                    traces[f"tr_{fscen}_gt"] = gt
                    traces[f"tr_{fscen}_b4"] = b4_gauss_mr_dual_rts(t_grid, t1, y1, t2, y2, FROZEN_GYRO_CFG)
                    traces[f"tr_{fscen}_b6"] = b6_student_t_mr_dual_rts(t_grid, t1, y1, t2, y2, FROZEN_GYRO_CFG)
                    traces[f"tr_{fscen}_kmrds"] = res_k["x"]
                    traces[f"tr_{fscen}_w1"] = res_k["w1"]
    return traces


def main():
    t0_wall = time.perf_counter()
    tracemalloc.start()
    subprocess.run(["sha256sum", "-c", "sivip_discovery_20261223/stage_f/PROTOCOL_SHA256.txt"], check=True)
    proto = json.load(open("sivip_discovery_20261223/stage_f/FROZEN_PROTOCOL.json"))
    locked_seqs = proto["data_splits"]["locked_confirmatory_test"]["sequences"]
    eligible_seqs = [s for s in locked_seqs if os.path.getsize(os.path.join(CACHE_DIR, s, "imu/aeva_imu.csv")) >= 1000]
    seed_locked = proto["evaluation_rules"]["random_seed_locked"]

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
                            "fs_primary": tr["fs_primary"], "fs_secondary": tr["fs_secondary"],
                            "channel": ch_name, "scenario": fscen, "method": mname,
                            "rmse_all": float(np.sqrt(np.mean((xh - gt) ** 2))),
                        })

    df5 = pd.DataFrame(ext_rows)
    df5.to_csv(os.path.join(OUT_DIR, "study5_external_transfer.csv"), index=False)
    print(f"=== STUDY 5: EXTERNAL CROSS-PLATFORM SEMI-SYNTHETIC TRANSFER ({time.perf_counter()-t_s5:.1f}s, ZERO RETUNING) ===")
    for ds in df5["dataset"].unique():
        for ch in ["wz", "ay"]:
            sub = df5[(df5["dataset"] == ds) & (df5["channel"] == ch)]
            print(f"\n--- {ds} ({ch}, N_win={sub['win_id'].nunique()}) ---")
            piv5 = sub.pivot_table(index="scenario", columns="method", values="rmse_all", aggfunc="mean")
            print(piv5[["B0_DMU_Linear", "B4_Gauss_MR_DualRTS", "B5_Huber_MR_DualRTS", "B6_StudentT_MR_DualRTS", "KMRDS_Proposed"]].round(5).to_string())

    # ---- Extract Figure Traces (Real Dropout + Fault Isolation) ----
    t_tr = time.perf_counter()
    traces = extract_best_real_dropout_trace(eligible_seqs)
    traces.update(extract_fault_traces(eligible_seqs, seed_locked))
    np.savez_compressed(os.path.join(OUT_DIR, "traces_for_figures.npz"), **traces)
    print(f"\nSaved traces_for_figures.npz ({len(traces)} arrays) in {time.perf_counter()-t_tr:.1f}s.")

    # ---- Save Final Stage G Execution Receipt ----
    df1 = pd.read_csv(os.path.join(OUT_DIR, "study1_real_dropouts.csv"))
    df2 = pd.read_csv(os.path.join(OUT_DIR, "study2_dual_imu_faults.csv"))
    cur_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    rt_summary = df2.groupby("method")["rt_ms"].agg(["mean", "median", "std"]).to_dict(orient="index")
    receipt_g = {
        "completed_utc": datetime.now(timezone.utc).isoformat(),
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
    print(f"K-MRDS mean runtime per 5s window (N=1000): {rt_summary['KMRDS_Proposed']['mean']:.2f} ms (median {rt_summary['KMRDS_Proposed']['median']:.2f} ms)")


if __name__ == "__main__":
    main()
