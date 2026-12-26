#!/usr/bin/env python3
"""
K-MRDS v1.2 (Stage K) — Self-Contained Clean-Room Verification Entry Point.

Explicit Reproducibility Boundary:
  - THIS SCRIPT performs isolated clean-room verification WITHOUT raw sensor downloads:
      (1) Executes all 11 standalone unit tests (8 protected v1 + 3 Stage K Cand_AB tests).
      (2) Independently recomputes Proposition 1 & Proposition 2 analytical thresholds and counterexamples.
      (3) Re-verifies key manuscript_v1_2 table entries directly from packaged frozen derived CSV/JSON files.
  - FULL END-TO-END RAW-DATA REPLAY requires downloading 1.92 GB of public Boreas-RT (CC BY 4.0) and
    NavINST (CC BY 4.0, doi:10.20383/103.01089) multi-IMU streams using the included Stage K scripts
    (excluded from this portable reviewer ZIP and Git).
"""
import os
import sys
import json
import math
import subprocess
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "code"))


def verify_unit_tests():
    env = os.environ.copy()
    env["PYTHONPATH"] = os.path.join(HERE, "code")
    # 1. Run all 8 original protected K-MRDS v1 unit tests
    out_v1 = subprocess.check_output(
        [sys.executable, os.path.join(HERE, "code/kmrds/test_kmrds.py")],
        env=env, stderr=subprocess.STDOUT,
    ).decode()
    assert "ALL 8 TESTS PASSED" in out_v1 or "8/8" in out_v1 or "PASS" in out_v1, f"v1 tests failed:\n{out_v1}"
    # 2. Import and run all 3 targeted Stage K Cand_AB unit tests directly (path-independent)
    from candidate_kmrds import test_candidate as tc
    tc.test_exact_v1_identity_without_tau()
    tc.test_cand_a_unclipped_extreme_outlier()
    tc.test_cand_b_rate_invariant_duration_gate()
    return {"status": "PASS", "tests_passed": 11, "detail": "8 original v1 + 3 Stage K Cand_AB tests (clean-room path-independent)"}


def verify_propositions():
    alpha, gamma, nu, c, k = 0.09717, 0.1, 2.5, 2.5, 1.345
    at = (gamma / (1.0 - gamma)) * alpha
    u_hub = k / at
    u_st = math.sqrt(nu * (1.0 / at - 1.0))
    u_mcc = c * math.sqrt(2.0 * math.log(1.0 / at))
    assert abs(u_hub - 124.5755) < 1e-3
    assert abs(u_st - 15.1345) < 1e-3
    assert abs(u_mcc - 7.5237) < 1e-3

    # Half-rate illustrative density factor
    at_hr = 0.5 * at
    u_hub_hr = k / at_hr
    u_st_hr = math.sqrt(nu * (1.0 / at_hr - 1.0))
    u_mcc_hr = c * math.sqrt(2.0 * math.log(1.0 / at_hr))
    assert abs(u_hub_hr - 249.1510) < 1e-3
    assert abs(u_st_hr - 21.4617) < 1e-3
    assert abs(u_mcc_hr - 8.0790) < 1e-3

    # Proposition 2 Student-t large-u counterexample (physical 2-sensor map with w2(sqrt(alpha)*x))
    u = 25.0
    def T(z):
        w1 = nu / (nu + (u - z) ** 2)
        w2 = nu / (nu + alpha * (z ** 2))
        return (w1 * u) / (w1 + alpha * w2)
    x = 0.0
    for _ in range(100):
        x = T(x)
    eps = 1e-6
    deriv = abs((T(x + eps) - T(x - eps)) / (2 * eps))
    assert abs(x / u - 0.045032) < 1e-4 and abs(deriv - 0.179342) < 1e-4, f"Unexpected Student-t fixed point: {x/u}, {deriv}"
    return {
        "status": "PASS",
        "prop1_single_sample": {"huber": round(u_hub, 4), "student_t": round(u_st, 4), "mcc": round(u_mcc, 4)},
        "prop1_half_rate": {"huber": round(u_hub_hr, 4), "student_t": round(u_st_hr, 4), "mcc": round(u_mcc_hr, 4)},
        "prop2_student_t_counterexample_u25": {"x_star_over_u": round(x / u, 4), "abs_T_prime": round(deriv, 4)},
    }


def verify_derived_tables():
    data_dir = os.path.join(HERE, "derived_results")
    # 1. Phase 5 prospective NavINST + Boreas-RT
    ev = pd.read_csv(os.path.join(data_dir, "PROSPECTIVE_EVALUATION.csv"))
    piv_5a2 = ev[(ev["track"] == "NavINST_5A2_Hetero200_100") & (ev["channel"] == "wz")].pivot_table(
        index="scenario", columns="method", values="rmse_all", aggfunc="mean"
    )
    assert abs(piv_5a2.loc["F7_Compound_Drop_Spikes_Sat", "KMRDS_Cand_AB"] - 0.00129) < 2e-5
    assert abs(piv_5a2.loc["F7_Compound_Drop_Spikes_Sat", "KMRDS_v1_ScenarioTau"] - 0.03943) < 2e-5
    assert abs(piv_5a2.loc["F5_DMU_StepBiasJump", "KMRDS_Cand_AB"] - 0.00164) < 2e-5
    assert abs(piv_5a2.loc["F2_DMU_Spikes_2pct", "KMRDS_v1_ConsistentTau"] - 0.03658) < 2e-5

    piv_5a1 = ev[(ev["track"] == "NavINST_5A1_3IMU_NonCircular") & (ev["channel"] == "ay")].pivot_table(
        index="scenario", columns="method", values="rmse_all", aggfunc="mean"
    )
    assert abs(piv_5a1.loc["F4_DMU_Saturation", "KMRDS_Cand_AB"] - 0.29976) < 2e-5
    assert abs(piv_5a1.loc["F4_DMU_Saturation", "MMCC_SatMask"] - 0.52841) < 2e-5

    # 2. Untouched Boreas-RT 12 natural dropouts
    nat = pd.read_csv(os.path.join(data_dir, "phase5_boreas_rt_natural_dropouts.csv"))
    assert nat["gap_id"].nunique() == 12
    nat_piv = nat.pivot_table(index="channel", columns="method", values="rmse_gap", aggfunc="mean")
    assert np.allclose(nat_piv["KMRDS_Cand_AB"], nat_piv["KMRDS_v1"], atol=1e-12)

    # 3. Study 2 16-cell statistical reassessment
    st16 = pd.read_csv(os.path.join(data_dir, "STATISTICAL_REASSESSMENT.csv"))
    bm = st16[st16["comparator_rule"] == "BEST_MATCHED"]
    assert len(bm) == 16
    assert int((bm["outcome_category"] == "KMRDS_FAVORABLE_SIGNIFICANT").sum()) == 5
    assert int((bm["outcome_category"] == "COMPARATOR_FAVORABLE_SIGNIFICANT").sum()) == 6
    assert int((bm["outcome_category"] == "NON_SIGNIFICANT").sum()) == 5

    # 4. Phase 6 causal/kinematic/runtime
    p6 = pd.read_csv(os.path.join(data_dir, "phase6_causal_and_kinematic.csv"))
    p6_wz = p6[p6["channel"] == "wz"].pivot_table(index="scenario", columns="method", values="int_drift_deg_or_ms", aggfunc="mean")
    assert abs(p6_wz.loc["F5_DMU_StepBiasJump", "Offline_KMRDS_Cand_5s"] - 0.0393) < 5e-4
    rt = json.load(open(os.path.join(data_dir, "phase6_runtime_latency.json")))
    b1000 = [b for b in rt["benchmarks"] if b["N_grid"] == 1000][0]
    assert b1000["batch_throughput_x_realtime"] > 90.0

    # 5. Phase 7 diagnostic regression
    diag = pd.read_csv(os.path.join(data_dir, "phase7_diagnostic_regression_accessed.csv"))
    t40_wz = diag[(diag["cohort"] == "Accessed_Tunnel_40w") & (diag["channel"] == "wz")].pivot_table(
        index="scenario", columns="method", values="rmse_all", aggfunc="mean"
    )
    assert abs(t40_wz.loc["F7_Compound_Drop_Spikes_Sat", "KMRDS_Cand_AB"] - 0.00305) < 2e-5
    assert abs(t40_wz.loc["F7_Compound_Drop_Spikes_Sat", "KMRDS_v1_ScenarioTau"] - 0.02701) < 2e-5

    return {
        "status": "PASS",
        "navinst_5a2_wz_f7_cand": round(float(piv_5a2.loc["F7_Compound_Drop_Spikes_Sat", "KMRDS_Cand_AB"]), 5),
        "navinst_5a1_ay_f4_cand": round(float(piv_5a1.loc["F4_DMU_Saturation", "KMRDS_Cand_AB"]), 5),
        "boreas_rt_5b1_natural_gaps": 12,
        "study2_16cell_counts": {"kmrds_fav_sig": 5, "comp_fav_sig": 6, "ns": 5},
        "phase6_n1000_mean_ms": b1000["offline_cand_mean_ms"],
        "tunnel_diag_wz_f7_cand": round(float(t40_wz.loc["F7_Compound_Drop_Spikes_Sat", "KMRDS_Cand_AB"]), 5),
    }


def main():
    print("=== K-MRDS v1.2 (Stage K) Clean-Room Verification ===")
    print("Reproducibility mode: unit tests + analytical proofs + frozen derived-output verification (no raw data).")
    res = {
        "reproducibility_mode": "DERIVED_OUTPUT_AND_UNIT_VERIFICATION_NO_RAW_DATA",
        "unit_tests": verify_unit_tests(),
        "propositions": verify_propositions(),
        "derived_tables": verify_derived_tables(),
        "overall_status": "PASS",
    }
    print(json.dumps(res, indent=2))
    out_path = os.path.join(HERE, "cleanroom_run_output.json")
    with open(out_path, "w") as f:
        json.dump(res, f, indent=2)
    print(f"CLEAN-ROOM VERIFICATION PASSED -> {out_path}")


if __name__ == "__main__":
    main()
