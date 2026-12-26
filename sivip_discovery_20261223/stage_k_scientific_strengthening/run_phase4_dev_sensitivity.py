#!/usr/bin/env python3
"""
Stage K — Phase 4 Development-Only Centered Sensitivity Analysis (Dev + Cal Skyway ONLY).

Strictly separated by gyro (FROZEN_GYRO_CFG) and accel (FROZEN_ACCEL_CFG) nominal settings,
centered on actual frozen values (c_mcc=2.5, q_d2_gap=20.0/3.0, q_d2_obs=0.8/0.05,
vib_lp_hz=12.0, jump_asymmetry_ratio=1.6, min_sat_dur_s=0.015).
ZERO access to Tunnel, KITTI, Boreas-2021, Phase 5 Outdoor, or NavINST!
"""
import os
import sys
import json
from dataclasses import replace
import numpy as np
import pandas as pd

ROOT = os.path.abspath("sivip_discovery_20261223")
OUT = os.path.join(ROOT, "stage_k_scientific_strengthening")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "stage_g"))
sys.path.insert(0, OUT)

from kmrds.data_io import (
    load_boreas_rt_tri_stream,
    FROZEN_AEVA_LAG_S,
    FROZEN_GYRO_CFG,
    FROZEN_ACCEL_CFG,
)
from kmrds.solver import compute_lever_arm_accel
from run_confirmatory_eval import CACHE_DIR, select_non_overlapping_windows, apply_fault_scenario
from candidate_kmrds.solver_cand import KMRDSCandidateConfig, solve_kmrds_cand_1d


def main():
    proto = json.load(open(os.path.join(ROOT, "stage_f/FROZEN_PROTOCOL.json")))
    dev_cal_seqs = (
        proto["data_splits"]["development_exploratory"]["sequences_used"]
        + proto["data_splits"]["calibration_verification"]["sequences_used"]
    )
    elig = [s for s in dev_cal_seqs if os.path.exists(os.path.join(CACHE_DIR, s, "imu/aeva_imu.csv"))
            and os.path.getsize(os.path.join(CACHE_DIR, s, "imu/aeva_imu.csv")) >= 1000]

    # Collect 2 dynamic non-overlapping windows per Dev/Cal seq (12 windows across 6 seqs)
    windows = []
    for idx_s, seq in enumerate(elig):
        st = load_boreas_rt_tri_stream(seq, CACHE_DIR, aeva_lag_s=FROZEN_AEVA_LAG_S)
        chosen = select_non_overlapping_windows(st["t_d"], st["w_d"], st["a_d"], st["t_a"], n_wins=2, min_sep_s=10.0)
        for wi, s in enumerate(chosen):
            t_grid = np.arange(st["t_d"][s], st["t_d"][s] + 5.0, 0.005)[:1000]
            m_d = (st["t_d"] >= t_grid[0]) & (st["t_d"] <= t_grid[-1])
            m_a = (st["t_a"] >= t_grid[0]) & (st["t_a"] <= t_grid[-1])
            t1_c, t2_c = st["t_d"][m_d], st["t_a"][m_a]
            lever_g = compute_lever_arm_accel(t_grid, t2_c, st["w_a"][m_a], st["r_ad"], lp_hz=10.0)
            lever_t2 = np.column_stack([np.interp(t2_c, t_grid, lever_g[:, i]) for i in range(3)])
            windows.append({
                "win_id": f"{seq}_w{wi}", "sequence": seq, "t_grid": t_grid,
                "t1_c": t1_c, "t2_c": t2_c,
                "w1_c": st["w_d"][m_d, 2].copy(), "w2_c": st["w_a"][m_a, 2].copy(),
                "a1_c": st["a_d"][m_d, 1].copy(), "a2_c": st["a_a"][m_a, 1] - lever_t2[:, 1],
                "gt_w": np.interp(t_grid, st["t_d"], st["w_d"][:, 2]),
                "gt_a": np.interp(t_grid, st["t_d"], st["a_d"][:, 1]),
            })

    # Pre-generate deterministic fault inputs once per window so every parameter setting sees IDENTICAL data!
    rng = np.random.default_rng(20261224)
    scens = ["F1_DMU_500ms_Drop", "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F7_Compound_Drop_Spikes_Sat"]
    pregen = {}
    for w in windows:
        for ch_name, is_gyro in [("wz", True), ("ay", False)]:
            y1_c = w["w1_c"] if is_gyro else w["a1_c"]
            y2_c = w["w2_c"] if is_gyro else w["a2_c"]
            for sc in scens:
                pregen[(w["win_id"], ch_name, sc)] = apply_fault_scenario(
                    sc, w["t_grid"], w["t1_c"], y1_c, w["t2_c"], y2_c, is_gyro, rng
                )

    # Centered parameter grids (explicitly containing frozen nominal value!)
    grids = {
        "wz": [
            ("c_mcc", 2.5, [1.75, 2.0, 2.25, 2.5, 2.75, 3.0, 3.5]),
            ("q_d2_gap", 20.0, [5.0, 10.0, 20.0, 40.0, 80.0]),
            ("q_d2_obs", 0.8, [0.4, 0.8, 1.6]),
            ("jump_asymmetry_ratio", 1.6, [1.2, 1.4, 1.6, 1.8, 2.0]),
            ("min_sat_dur_s", 0.015, [0.0, 0.010, 0.015, 0.025, 0.040]),
        ],
        "ay": [
            ("c_mcc", 2.5, [1.75, 2.0, 2.25, 2.5, 2.75, 3.0, 3.5]),
            ("q_d2_gap", 3.0, [0.75, 1.5, 3.0, 6.0, 12.0]),
            ("q_d2_obs", 0.05, [0.025, 0.05, 0.10]),
            ("vib_lp_hz", 12.0, [8.0, 10.0, 12.0, 15.0, 18.0]),
            ("min_sat_dur_s", 0.015, [0.0, 0.010, 0.015, 0.025, 0.040]),
        ],
    }

    rows = []
    for ch_name, is_gyro in [("wz", True), ("ay", False)]:
        base_cfg = KMRDSCandidateConfig(**(FROZEN_GYRO_CFG if is_gyro else FROZEN_ACCEL_CFG).__dict__)
        fixed_rail = 0.20 if is_gyro else 1.8
        for pname, nom_val, vals in grids[ch_name]:
            for v in vals:
                cfg_v = replace(base_cfg, **{pname: v})
                for w in windows:
                    gt = w["gt_w"] if is_gyro else w["gt_a"]
                    for sc in scens:
                        t1, y1, t2, y2, _, _, _, _ = pregen[(w["win_id"], ch_name, sc)]
                        xh = solve_kmrds_cand_1d(w["t_grid"], t1, y1, t2, y2, cfg_v, tau1=fixed_rail)["x"]
                        rows.append({
                            "channel": ch_name, "param": pname, "nominal_val": nom_val,
                            "value": v, "is_nominal": bool(abs(v - nom_val) < 1e-12),
                            "rel_to_nominal": round(v / nom_val, 3) if nom_val > 0 else np.nan,
                            "win_id": w["win_id"], "scenario": sc,
                            "rmse_all": float(np.sqrt(np.mean((xh - gt) ** 2))),
                        })

    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, "phase4_devcal_centered_sensitivity.csv"), index=False)
    for ch in ["wz", "ay"]:
        print(f"\n=== DEV/CAL CENTERED SENSITIVITY ({ch}, N={len(windows)} windows across 6 Dev/Cal seqs) ===")
        for pname, nom, _ in grids[ch]:
            sub = df[(df["channel"] == ch) & (df["param"] == pname)]
            piv = sub.pivot_table(index="value", columns="scenario", values="rmse_all", aggfunc="mean")
            piv["mean_4scen"] = piv.mean(axis=1)
            print(f"\n-- {ch} : {pname} (nominal={nom}) --")
            print(piv.round(5).to_string())


if __name__ == "__main__":
    main()
