#!/usr/bin/env python3
"""
Stage K — Phase 6 Practical Impact, Causal/Fixed-Lag Comparison, Planar Kinematic Integration,
CPU Latency Benchmark, and Frozen Diagnostic Regression on Previously Accessed Cohorts.

All outputs are written strictly under stage_k_scientific_strengthening/.
"""
import os
import sys
import json
import time
import platform
import tracemalloc
import numpy as np
import pandas as pd
from scipy import signal

ROOT = os.path.abspath("sivip_discovery_20261223")
OUT = os.path.join(ROOT, "stage_k_scientific_strengthening")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "stage_g"))
sys.path.insert(0, os.path.join(ROOT, "stage_j_hardening"))
sys.path.insert(0, OUT)

from kmrds.data_io import (
    load_boreas_rt_tri_stream,
    FROZEN_AEVA_LAG_S,
    FROZEN_GYRO_CFG,
    FROZEN_ACCEL_CFG,
)
from kmrds.solver import compute_lever_arm_accel, solve_kmrds_1d
from run_confirmatory_eval import CACHE_DIR, select_non_overlapping_windows, apply_fault_scenario
from run_phase4_fairness_and_stats import b4_matched_viblp_qgap, mmcc_dual_rts_noparity
from candidate_kmrds.solver_cand import KMRDSCandidateConfig, solve_kmrds_cand_1d


def strictly_causal_dual_imu_mcc_kf(t_grid, t1, y1, t2, y2, cfg, tau1=None):
    """
    Strictly causal (ZERO future sample access, ZERO filtfilt!) dual-IMU robust MCC Kalman filter.
    Uses causal 2nd-order Butterworth IIR (signal.lfilter) for accel MEMS vibration, causal running
    bias state b_k, causal constant-velocity state [x_k, xdot_k], and causal MCC reweighting with
    strictly causal rail censoring when |y1 - (+/-tau1)| <= 1e-5*tau1.
    """
    n = len(t_grid)
    dt = float(t_grid[1] - t_grid[0])
    y2_c = y2.copy()
    sig2 = cfg.sig2_nom
    if cfg.is_accel and len(t2) >= 15:
        fs2 = 1.0 / max(float(np.median(np.diff(t2))), 1e-4)
        if cfg.vib_lp_hz < 0.45 * fs2:
            # STRICTLY CAUSAL IIR filter (lfilter, NEVER filtfilt!)
            b_iir, a_iir = signal.butter(2, cfg.vib_lp_hz / (0.5 * fs2), btype="low")
            zi = signal.lfilter_zi(b_iir, a_iir) * y2_c[0]
            y2_c, _ = signal.lfilter(b_iir, a_iir, y2_c, zi=zi)
            sig2 = max(0.55 * cfg.sig2_nom, 0.15)

    # Map observations strictly causally to the first grid index >= t_obs
    idx1 = np.searchsorted(t_grid, t1, side="left")
    idx2 = np.searchsorted(t_grid, t2, side="left")
    obs1 = {}
    for k, val in zip(idx1, y1):
        if 0 <= k < n:
            obs1.setdefault(int(k), []).append(float(val))
    obs2 = {}
    for k, val in zip(idx2, y2_c):
        if 0 <= k < n:
            obs2.setdefault(int(k), []).append(float(val))

    # Stable 2-state [x, b] random-walk + slow relative bias model (no undamped derivative runaway)
    # Broad initial bias variance P_b = (3*sig2)^2 allows causal burn-in without locking startup noise.
    s = np.array([
        float(y1[0]) if len(y1) else 0.0,
        (float(y2_c[0]) - float(y1[0])) if (len(y1) and len(y2_c)) else 0.0,
    ], dtype=float)
    P = np.diag([(2.0 * sig2) ** 2, (3.0 * sig2) ** 2])
    Q = np.diag([
        (0.5 if not cfg.is_accel else 30.0) * dt,
        (1e-4 if not cfg.is_accel else 1e-2) * dt,
    ])
    R1 = cfg.sig1_nom ** 2
    R2 = sig2 ** 2
    c = cfg.c_mcc
    tol1 = (1e-5 * tau1) if tau1 is not None else -1.0
    I2 = np.eye(2)
    H1 = np.array([[1.0, 0.0]])
    H2 = np.array([[1.0, 1.0]])

    x_out = np.zeros(n)
    for k in range(n):
        if k > 0:
            P = P + Q

        # Update from IMU 2 (healthy secondary anchor, strictly causal)
        if k in obs2:
            for val2 in obs2[k]:
                innov = val2 - float((H2 @ s).item())
                S_var = float((H2 @ P @ H2.T).item()) + R2
                u2 = abs(innov) / np.sqrt(max(S_var, R2))
                w2 = float(np.exp(-0.5 * (u2 / max(c, 3.0)) ** 2))
                if w2 > 1e-4:
                    R_eff = R2 / w2
                    K = (P @ H2.T) / (float((H2 @ P @ H2.T).item()) + R_eff)
                    s = s + (K[:, 0] * innov)
                    IKH = I2 - K @ H2
                    P = IKH @ P @ IKH.T + R_eff * (K @ K.T)

        # Update from IMU 1 (strictly causal rail band censoring + causal MCC weight)
        if k in obs1:
            for val1 in obs1[k]:
                is_clipped = (tau1 is not None) and ((abs(val1 - tau1) <= tol1) or (abs(val1 + tau1) <= tol1))
                if is_clipped:
                    continue
                innov = val1 - float((H1 @ s).item())
                S_var = float((H1 @ P @ H1.T).item()) + R1
                u1 = abs(innov) / np.sqrt(max(S_var, R1))
                w1 = float(np.exp(-0.5 * (u1 / c) ** 2))
                if w1 > 1e-4:
                    R_eff = R1 / w1
                    K = (P @ H1.T) / (float((H1 @ P @ H1.T).item()) + R_eff)
                    s = s + (K[:, 0] * innov)
                    IKH = I2 - K @ H1
                    P = IKH @ P @ IKH.T + R_eff * (K @ K.T)

        x_out[k] = s[0]
    return x_out


def fixed_lag_kmrds_cand(t_grid, t1, y1, t2, y2, cfg, tau1=None, lag_s=0.50, past_s=2.0, stride_s=0.25):
    """
    Causal fixed-lag sliding K-MRDS-Cand smoother: outputs estimates for [t_cur - stride_s, t_cur]
    using ONLY observations with timestamps <= t_cur + lag_s (strictly bounded future lookahead = lag_s!).
    """
    n = len(t_grid)
    dt = float(t_grid[1] - t_grid[0])
    t0, t_end = float(t_grid[0]), float(t_grid[-1])
    x_out = np.zeros(n)
    filled = np.zeros(n, dtype=bool)
    cand_cfg = KMRDSCandidateConfig(**cfg.__dict__, fix_rail_rhs_and_band=True, min_sat_dur_s=0.015)

    # First block initializes at t0 + lag_s; step forward by stride_s
    t_eval = t0
    while t_eval < t_end + 1e-9:
        t_horizon = min(t_end, t_eval + stride_s + lag_s)
        t_start = max(t0, t_horizon - (past_s + lag_s))
        g_mask = (t_grid >= t_start - 1e-9) & (t_grid <= t_horizon + 1e-9)
        tg_sub = t_grid[g_mask]
        if len(tg_sub) < 10:
            t_eval += stride_s
            continue
        m1 = (t1 >= tg_sub[0]) & (t1 <= tg_sub[-1])
        m2 = (t2 >= tg_sub[0]) & (t2 <= tg_sub[-1])
        x_sub = solve_kmrds_cand_1d(tg_sub, t1[m1], y1[m1], t2[m2], y2[m2], cand_cfg, tau1=tau1)["x"]
        # Emit ONLY samples up to t_eval + stride_s (strictly >= lag_s behind t_horizon, except final tail)
        emit_end = t_end + 1e-9 if t_horizon >= t_end - 1e-9 else (t_eval + stride_s)
        emit_mask = (tg_sub >= t_eval - 1e-9) & (tg_sub <= emit_end)
        g_idx = np.where(g_mask)[0][emit_mask]
        x_out[g_idx] = x_sub[emit_mask]
        filled[g_idx] = True
        t_eval += stride_s
    if not np.all(filled):
        x_out[~filled] = np.interp(t_grid[~filled], t_grid[filled], x_out[filled])
    return x_out


def run_phase6a_6b_causal_and_kinematic():
    """Run 6A (strictly causal vs fixed-lag vs offline) + 6B (planar heading & lateral dv drift) on Dev/Cal (12 windows)."""
    proto = json.load(open(os.path.join(ROOT, "stage_f/FROZEN_PROTOCOL.json")))
    dev_cal_seqs = (
        proto["data_splits"]["development_exploratory"]["sequences_used"]
        + proto["data_splits"]["calibration_verification"]["sequences_used"]
    )
    elig = [s for s in dev_cal_seqs if os.path.exists(os.path.join(CACHE_DIR, s, "imu/aeva_imu.csv"))
            and os.path.getsize(os.path.join(CACHE_DIR, s, "imu/aeva_imu.csv")) >= 1000]

    rng = np.random.default_rng(20261231)
    scens = ["F1_DMU_500ms_Drop", "F4_DMU_Saturation", "F5_DMU_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"]
    rows = []
    for seq in elig:
        st = load_boreas_rt_tri_stream(seq, CACHE_DIR, aeva_lag_s=FROZEN_AEVA_LAG_S)
        chosen = select_non_overlapping_windows(st["t_d"], st["w_d"], st["a_d"], st["t_a"], n_wins=2, min_sep_s=10.0)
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
                cand_cfg = KMRDSCandidateConfig(**cfg.__dict__, fix_rail_rhs_and_band=True, min_sat_dur_s=0.015)
                fixed_rail = 0.20 if is_gyro else 1.8
                gt = np.interp(t_grid, st["t_d"], st["w_d"][:, 2] if is_gyro else st["a_d"][:, 1])
                y1_c = st["w_d"][m_d, 2].copy() if is_gyro else st["a_d"][m_d, 1].copy()
                y2_c = st["w_a"][m_a, 2].copy() if is_gyro else (st["a_a"][m_a, 1] - lever_t2[:, 1])

                for sc in scens:
                    t1, y1, t2, y2, _, _, _, _ = apply_fault_scenario(sc, t_grid, t1_c, y1_c, t2_c, y2_c, is_gyro, rng)
                    preds = {
                        "B0_DMU_Linear_Offline": np.interp(t_grid, t1, y1),
                        "B4_Matched_Offline": b4_matched_viblp_qgap(t_grid, t1, y1, t2, y2, cfg),
                        "Causal_DualKF_MCC_0ms": strictly_causal_dual_imu_mcc_kf(t_grid, t1, y1, t2, y2, cfg, tau1=fixed_rail),
                        "FixedLag_KMRDS_500ms": fixed_lag_kmrds_cand(t_grid, t1, y1, t2, y2, cfg, tau1=fixed_rail, lag_s=0.50),
                        "Offline_KMRDS_Cand_5s": solve_kmrds_cand_1d(t_grid, t1, y1, t2, y2, cand_cfg, tau1=fixed_rail)["x"],
                    }
                    for mname, xh in preds.items():
                        err = xh - gt
                        rmse = float(np.sqrt(np.mean(err ** 2)))
                        # Exact 5s planar integrated drift: heading (deg) for wz, lateral delta-v (m/s) for ay
                        int_abs = float(np.abs(np.sum(err) * 0.005))
                        int_unit_val = (int_abs * 180.0 / np.pi) if is_gyro else int_abs
                        rows.append({
                            "win_id": win_id, "sequence": seq, "channel": ch_name, "scenario": sc,
                            "method": mname, "rmse_all": rmse,
                            "int_drift_deg_or_ms": int_unit_val,
                        })
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, "phase6_causal_and_kinematic.csv"), index=False)
    return df


def run_phase6c_runtime_scaling():
    """Benchmark exact CPU time, memory, and latency across window lengths N in [250, 500, 1000, 2000, 4000]."""
    rng = np.random.default_rng(42)
    cand_cfg = KMRDSCandidateConfig(**FROZEN_GYRO_CFG.__dict__, fix_rail_rhs_and_band=True, min_sat_dur_s=0.015)
    bench = []
    for n_pts in [250, 500, 1000, 2000, 4000]:
        dur_s = n_pts * 0.005
        t_g = np.arange(0.0, dur_s, 0.005)[:n_pts]
        t1 = np.arange(0.001, dur_s - 0.001, 1.0 / 200.2)
        t2 = np.arange(0.003, dur_s - 0.002, 0.01)
        y1 = 0.25 * np.sin(2 * np.pi * 0.4 * t1) + rng.normal(0, 0.002, len(t1))
        y2 = 0.25 * np.sin(2 * np.pi * 0.4 * t2) + 0.02 + rng.normal(0, 0.0035, len(t2))
        y1[(t1 >= 0.4 * dur_s) & (t1 <= 0.6 * dur_s)] += 0.15
        times_cand, times_causal = [], []
        for _ in range(5):
            t0 = time.perf_counter()
            solve_kmrds_cand_1d(t_g, t1, y1, t2, y2, cand_cfg, tau1=0.20)
            times_cand.append((time.perf_counter() - t0) * 1e3)
            if n_pts == 1000:
                t0 = time.perf_counter()
                strictly_causal_dual_imu_mcc_kf(t_g, t1, y1, t2, y2, FROZEN_GYRO_CFG, tau1=0.20)
                times_causal.append((time.perf_counter() - t0) * 1e3)
        rec = {
            "N_grid": n_pts, "window_s": dur_s,
            "offline_cand_mean_ms": round(float(np.mean(times_cand)), 2),
            "offline_cand_median_ms": round(float(np.median(times_cand)), 2),
            "offline_cand_p95_ms": round(float(np.percentile(times_cand, 95)), 2),
            "batch_throughput_x_realtime": round(dur_s * 1e3 / float(np.mean(times_cand)), 1),
        }
        if times_causal:
            rec["strictly_causal_kf_mean_ms_5s"] = round(float(np.mean(times_causal)), 2)
            rec["strictly_causal_per_sample_us"] = round(float(np.mean(times_causal)) * 1e3 / n_pts, 1)
        bench.append(rec)
    out = {"platform": platform.platform(), "cpu_count": os.cpu_count(), "benchmarks": bench}
    with open(os.path.join(OUT, "phase6_runtime_latency.json"), "w") as f:
        json.dump(out, f, indent=2)
    return out


def run_frozen_diagnostic_regression_on_accessed_cohorts():
    """
    Phase 7 Diagnostic Regression ONLY on previously accessed Boreas-RT Tunnel (40 windows)
    and Stage J Phase 5 Outdoor (16 windows) — explicitly labeled POST-HOC DIAGNOSTIC REGRESSION,
    NEVER prospective confirmation!
    """
    from run_phase5_prospective_confirmation import mask_rail_band
    proto = json.load(open(os.path.join(ROOT, "stage_f/FROZEN_PROTOCOL.json")))
    tun_seqs = [s for s in proto["data_splits"]["locked_confirmatory_test"]["sequences"]
                if os.path.getsize(os.path.join(CACHE_DIR, s, "imu/aeva_imu.csv")) >= 1000]
    p5_proto = json.load(open(os.path.join(ROOT, "stage_j_hardening/EXTERNAL_PROTOCOL.json")))
    p5_seqs = [s["sequence"] for s in p5_proto["selection_rule"]["selected_sequences"]]
    p5_cache = os.path.join(ROOT, "stage_j_hardening/phase5_cache")

    rows = []
    for cohort, seqs, cdir, seed_base in [
        ("Accessed_Tunnel_40w", tun_seqs, CACHE_DIR, proto["evaluation_rules"]["random_seed_locked"]),
        ("Accessed_OutdoorP5_16w", p5_seqs, p5_cache, p5_proto["fault_evaluation_protocol"]["random_seed"]),
    ]:
        for seq_idx, seq in enumerate(seqs):
            st = load_boreas_rt_tri_stream(seq, cdir, aeva_lag_s=FROZEN_AEVA_LAG_S)
            rng = np.random.default_rng(seed_base + seq_idx * 97)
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
                    cand_cfg = KMRDSCandidateConfig(**cfg.__dict__, fix_rail_rhs_and_band=True, min_sat_dur_s=0.015)
                    fixed_rail = 0.20 if is_gyro else 1.8
                    gt = np.interp(t_grid, st["t_d"], st["w_d"][:, 2] if is_gyro else st["a_d"][:, 1])
                    y1_c = st["w_d"][m_d, 2].copy() if is_gyro else st["a_d"][m_d, 1].copy()
                    y2_c = st["w_a"][m_a, 2].copy() if is_gyro else (st["a_a"][m_a, 1] - lever_t2[:, 1])
                    for sc in ["F1_DMU_500ms_Drop", "F2_DMU_Spikes_2pct", "F3_Aeva_Spikes_3pct", "F4_DMU_Saturation",
                               "F5_DMU_StepBiasJump", "F6_Aeva_StepBiasJump", "F7_Compound_Drop_Spikes_Sat", "F8_DMU_Frozen"]:
                        t1, y1, t2, y2, tau1_sc, _, _, _ = apply_fault_scenario(sc, t_grid, t1_c, y1_c, t2_c, y2_c, is_gyro, rng)
                        t1_m, y1_m = mask_rail_band(t1, y1, fixed_rail)
                        preds = {
                            "B4_Matched_SatMask": b4_matched_viblp_qgap(t_grid, t1_m, y1_m, t2, y2, cfg),
                            "MMCC_SatMask": mmcc_dual_rts_noparity(t_grid, t1_m, y1_m, t2, y2, cfg),
                            "KMRDS_v1_ScenarioTau": solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg, tau1=tau1_sc)["x"],
                            "KMRDS_Cand_AB": solve_kmrds_cand_1d(t_grid, t1, y1, t2, y2, cand_cfg, tau1=fixed_rail)["x"],
                        }
                        for mname, xh in preds.items():
                            rows.append({
                                "cohort": cohort, "sequence": seq, "win_id": win_id, "channel": ch_name,
                                "scenario": sc, "method": mname,
                                "rmse_all": float(np.sqrt(np.mean((xh - gt) ** 2))),
                            })
    df_reg = pd.DataFrame(rows)
    df_reg.to_csv(os.path.join(OUT, "phase7_diagnostic_regression_accessed.csv"), index=False)
    return df_reg


def main():
    print("=== PHASE 6A & 6B: STRICTLY CAUSAL, FIXED-LAG, AND PLANAR KINEMATIC IMPACT ===")
    df6 = run_phase6a_6b_causal_and_kinematic()
    cols = ["B0_DMU_Linear_Offline", "B4_Matched_Offline", "Causal_DualKF_MCC_0ms", "FixedLag_KMRDS_500ms", "Offline_KMRDS_Cand_5s"]
    for ch, unit in [("wz", "deg heading drift"), ("ay", "m/s lateral dv drift")]:
        print(f"\n--- {ch} RMSE (Dev/Cal, N=12 windows) ---")
        print(df6[df6["channel"] == ch].pivot_table(index="scenario", columns="method", values="rmse_all", aggfunc="mean")[cols].round(5).to_string())
        print(f"\n--- {ch} 5s Integrated Planar Drift ({unit}) ---")
        print(df6[df6["channel"] == ch].pivot_table(index="scenario", columns="method", values="int_drift_deg_or_ms", aggfunc="mean")[cols].round(4).to_string())

    print("\n=== PHASE 6C: CPU RUNTIME & LATENCY SCALING ===")
    rt = run_phase6c_runtime_scaling()
    print(pd.DataFrame(rt["benchmarks"]).to_string(index=False))

    print("\n=== PHASE 7 DIAGNOSTIC REGRESSION ON PREVIOUSLY ACCESSED COHORTS (DIAGNOSTIC ONLY!) ===")
    df_reg = run_frozen_diagnostic_regression_on_accessed_cohorts()
    for coh in df_reg["cohort"].unique():
        for ch in ["wz", "ay"]:
            print(f"\n--- {coh} | {ch} ---")
            piv = df_reg[(df_reg["cohort"] == coh) & (df_reg["channel"] == ch)].pivot_table(
                index="scenario", columns="method", values="rmse_all", aggfunc="mean"
            )
            print(piv[["B4_Matched_SatMask", "MMCC_SatMask", "KMRDS_v1_ScenarioTau", "KMRDS_Cand_AB"]].round(5).to_string())


if __name__ == "__main__":
    main()
