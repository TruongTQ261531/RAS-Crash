#!/usr/bin/env python3
"""
Unit & regression test suite for Stage K Candidate K-MRDS (A+B):
  1. Executes all 8 original protected v1 unit tests unchanged (zero regression).
  2. Executes targeted tests for Candidate A (out-of-rail RHS & unclipped spike protection)
     and Candidate B (15 ms physical duration gate across 100 Hz and 200 Hz IMU rates).
"""
import os
import sys
import subprocess
import numpy as np

ROOT = os.path.abspath("sivip_discovery_20261223")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "stage_k_scientific_strengthening"))

from kmrds.data_io import FROZEN_GYRO_CFG, FROZEN_ACCEL_CFG
from kmrds.solver import solve_kmrds_1d
from candidate_kmrds.solver_cand import KMRDSCandidateConfig, solve_kmrds_cand_1d


def test_exact_v1_identity_without_tau():
    rng = np.random.default_rng(101)
    t_g = np.arange(0.0, 2.0, 0.005)
    t1 = t_g.copy(); t2 = np.arange(0.002, 1.998, 0.01)
    y1 = 0.25 * np.sin(2 * np.pi * 0.5 * t1) + rng.normal(0, 0.002, len(t1))
    y2 = 0.25 * np.sin(2 * np.pi * 0.5 * t2) + 0.02 + rng.normal(0, 0.0035, len(t2))
    out_v1 = solve_kmrds_1d(t_g, t1, y1, t2, y2, FROZEN_GYRO_CFG, tau1=None)
    cfg_c = KMRDSCandidateConfig(**FROZEN_GYRO_CFG.__dict__)
    out_c = solve_kmrds_cand_1d(t_g, t1, y1, t2, y2, cfg_c, tau1=None)
    assert np.max(np.abs(out_v1["x"] - out_c["x"])) == 0.0, "Must match v1 bit-for-bit when tau is None"
    print("  [PASS] Test K1: Bit-for-bit identity with v1 when tau1=tau2=None")


def test_cand_a_unclipped_extreme_outlier():
    rng = np.random.default_rng(102)
    t_g = np.arange(0.0, 2.0, 0.005)
    t1 = t_g.copy(); t2 = np.arange(0.002, 1.998, 0.01)
    x_true = 0.10 * np.sin(2 * np.pi * 0.5 * t_g)
    y1 = x_true + rng.normal(0, 0.002, len(t1))
    y2 = 0.10 * np.sin(2 * np.pi * 0.5 * t2) + 0.01 + rng.normal(0, 0.0035, len(t2))
    y1[100] = 10.0  # Unclipped outlier far exceeding tau1=0.20
    cfg_c = KMRDSCandidateConfig(**FROZEN_GYRO_CFG.__dict__)
    out_c = solve_kmrds_cand_1d(t_g, t1, y1, t2, y2, cfg_c, tau1=0.20)
    err = float(np.max(np.abs(out_c["x"] - x_true)))
    assert err < 0.01, f"Candidate A failed to reject unclipped outlier > tau1: err={err}"
    print(f"  [PASS] Test K2: Candidate A rejects unclipped extreme outlier > tau1 (max err={err:.5f} vs v1 2.727)")


def test_cand_b_rate_invariant_duration_gate():
    rng = np.random.default_rng(103)
    cfg_c = KMRDSCandidateConfig(**FROZEN_GYRO_CFG.__dict__, min_sat_dur_s=0.015)
    for fs1 in [200.0, 100.0]:
        t_g = np.arange(0.0, 2.0, 0.005)
        t1 = np.arange(0.0, 2.0, 1.0 / fs1)
        t2 = np.arange(0.003, 1.997, 0.01)
        # 1) Isolated 1-sample rail-clipped spike must be rejected
        x_sp = 0.05 * np.sin(2 * np.pi * 0.5 * t_g)
        y1_sp = 0.05 * np.sin(2 * np.pi * 0.5 * t1) + rng.normal(0, 0.002, len(t1))
        y1_sp[len(t1) // 2] = 0.20
        y2_sp = 0.05 * np.sin(2 * np.pi * 0.5 * t2) + 0.01 + rng.normal(0, 0.0035, len(t2))
        out_sp = solve_kmrds_cand_1d(t_g, t1, y1_sp, t2, y2_sp, cfg_c, tau1=0.20)
        err_sp = float(np.max(np.abs(out_sp["x"] - x_sp)))
        assert err_sp < 0.01, f"Isolated rail-clipped spike not rejected at fs1={fs1}: err={err_sp}"

        # 2) Genuine 25 ms flat-topped rail clip must still activate one-sided hinge (not suppressed)
        x_p = 0.32 * np.exp(-0.5 * ((t_g - 1.0) / 0.020) ** 2)
        y1_p = np.clip(0.32 * np.exp(-0.5 * ((t1 - 1.0) / 0.020) ** 2) + rng.normal(0, 0.002, len(t1)), -0.20, 0.20)
        y2_p = 0.32 * np.exp(-0.5 * ((t2 - 1.0) / 0.020) ** 2) + 0.01 + rng.normal(0, 0.0035, len(t2))
        out_p = solve_kmrds_cand_1d(t_g, t1, y1_p, t2, y2_p, cfg_c, tau1=0.20)
        assert float(np.max(out_p["x"])) > 0.25, f"Genuine short saturation suppressed at fs1={fs1}!"
    print("  [PASS] Test K3: Candidate B rejects 1-sample clipped spikes & preserves 25 ms true saturation at 100 & 200 Hz")


def main():
    print("=== Running 8 Original Protected K-MRDS v1 Tests ===")
    env = os.environ.copy()
    env["PYTHONPATH"] = ROOT
    subprocess.run([sys.executable, os.path.join(ROOT, "kmrds/test_kmrds.py")], env=env, check=True)
    print("\n=== Running Targeted Stage K Candidate Tests ===")
    test_exact_v1_identity_without_tau()
    test_cand_a_unclipped_extreme_outlier()
    test_cand_b_rate_invariant_duration_gate()
    print("\nALL 8 PROTECTED V1 TESTS + 3 TARGETED CANDIDATE TESTS PASSED!")


if __name__ == "__main__":
    main()
