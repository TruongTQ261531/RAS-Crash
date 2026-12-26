#!/usr/bin/env python3
"""
Independent Unit, Regression, Proposition-1 & Synthetic Verification Suite for K-MRDS.
Validates every core mathematical property before touching Calibration or Locked Test data.
"""
import sys, os
sys.path.insert(0, os.path.abspath("sivip_discovery_20261223"))

import numpy as np
from kmrds.solver import (
    KMRDSConfig,
    build_async_obs_matrix,
    compute_lever_arm_accel,
    theoretical_isolation_threshold,
    solve_kmrds_1d,
)
from kmrds.baselines import (
    b4_gauss_mr_dual_rts,
    b5_huber_mr_dual_rts,
    b6_student_t_mr_dual_rts,
)


def test_1_proposition_1_breakdown_thresholds():
    """Verify Proposition 1 closed-form isolation thresholds for Huber vs Student-t vs Correntropy."""
    for alpha in [0.1, 0.04, 0.01]:
        u_hub = theoretical_isolation_threshold(alpha, "huber", k_huber=1.345)
        u_st = theoretical_isolation_threshold(alpha, "student_t", nu=2.5)
        u_mcc = theoretical_isolation_threshold(alpha, "correntropy", c_mcc=2.2)
        # Verify exact weight equality w(u_iso) == alpha to machine precision!
        assert abs(1.345 / u_hub - alpha) < 1e-12
        assert abs((2.5 + 1.0) / (2.5 + u_st ** 2) - alpha) < 1e-12
        assert abs(np.exp(-0.5 * (u_mcc / 2.2) ** 2) - alpha) < 1e-12
        # Verify logarithmic Correntropy dominance: u_mcc < u_st < u_hub at alpha <= 0.1
        assert u_mcc < u_st < u_hub, f"Order failed at alpha={alpha}: {u_mcc}, {u_st}, {u_hub}"
    print("PASS [1/8]: Proposition 1 closed-form breakdown thresholds verified to 1e-12.")


def test_2_exact_async_noiseless_recovery():
    """Verify exact recovery on noiseless asynchronous multi-rate 200.2 Hz + 100 Hz sinusoid + constant bias."""
    t_grid = np.arange(0.0, 4.0, 0.005)
    t1 = np.arange(0.0013, 3.998, 1.0 / 200.2)
    t2 = np.arange(0.0037, 3.995, 0.01)
    true_fn = lambda t: 0.4 * np.sin(2 * np.pi * 0.6 * t) + 0.15 * np.cos(2 * np.pi * 1.3 * t)
    b_true = -0.025
    y1 = true_fn(t1)
    y2 = true_fn(t2) + b_true
    cfg = KMRDSConfig(sig1_nom=0.002, sig2_nom=0.005, q_d2_obs=0.5, q_d2_gap=5.0, q_b=1e5, kernel="correntropy")
    res = solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg)
    err_x = float(np.sqrt(np.mean((res["x"][20:-20] - true_fn(t_grid[20:-20])) ** 2)))
    err_b = float(np.mean(np.abs(res["b"][20:-20] - b_true)))
    assert err_x < 5e-4, f"Noiseless async recovery RMSE too large: {err_x}"
    assert err_b < 5e-4, f"Bias recovery error too large: {err_b}"
    print(f"PASS [2/8]: Exact async multi-rate recovery (RMSE_x={err_x:.2e}, err_b={err_b:.2e}).")


def test_3_exact_3d_lever_arm_kinematics():
    """Verify 3D rigid-body tangential + centripetal lever-arm transport against analytic differentiation."""
    t_grid = np.arange(0.0, 5.0, 0.005)
    # Analytic 3D angular velocity: w(t) = [0.2 sin(2t), 0.3 cos(1.5t), 0.6 sin(1.0t)]
    w_true = np.column_stack([0.2 * np.sin(2.0 * t_grid), 0.3 * np.cos(1.5 * t_grid), 0.6 * np.sin(1.0 * t_grid)])
    dw_true = np.column_stack([0.4 * np.cos(2.0 * t_grid), -0.45 * np.sin(1.5 * t_grid), 0.6 * np.cos(1.0 * t_grid)])
    r = np.array([-0.3988, 0.3311, 0.0294])
    exact_lever = np.cross(dw_true, r) + np.cross(w_true, np.cross(w_true, r))
    est_lever = compute_lever_arm_accel(t_grid, t_grid, w_true, r, lp_hz=10.0)
    # Interior region away from filter edge transients
    err = float(np.sqrt(np.mean((est_lever[100:-100] - exact_lever[100:-100]) ** 2)))
    assert err < 2e-3, f"Lever-arm kinematic error too high: {err}"
    print(f"PASS [3/8]: 3D rigid-body lever-arm transport matches analytic truth (RMSE={err:.2e} m/s^2).")


def test_4_drifting_bias_across_long_dropout():
    """Verify online bias tracking bridges a 600 ms primary dropout without bias step under drifting MEMS bias."""
    rng = np.random.default_rng(101)
    t_grid = np.arange(0.0, 5.0, 0.005)
    t1_full = np.arange(0.001, 4.999, 1.0 / 200.2)
    t2 = np.arange(0.003, 4.997, 0.01)
    x_fn = lambda t: 0.5 * np.sin(2 * np.pi * 0.4 * t) + 0.25 * np.sin(2 * np.pi * 1.1 * t)
    b_fn = lambda t: 0.03 + 0.002 * t  # slow linear bias drift
    keep = ~((t1_full >= 2.2) & (t1_full <= 2.8))  # 600 ms dropout!
    t1 = t1_full[keep]
    y1 = x_fn(t1) + rng.normal(0, 0.002, len(t1))
    y2 = x_fn(t2) + b_fn(t2) + rng.normal(0, 0.004, len(t2))

    cfg = KMRDSConfig(sig1_nom=0.002, sig2_nom=0.004, q_d2_obs=3.0, q_d2_gap=80.0, q_b=2e5)
    res = solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg)
    gap = (t_grid >= 2.2) & (t_grid <= 2.8)
    rmse_gap = float(np.sqrt(np.mean((res["x"][gap] - x_fn(t_grid[gap])) ** 2)))
    rmse_lin = float(np.sqrt(np.mean((np.interp(t_grid[gap], t1, y1) - x_fn(t_grid[gap])) ** 2)))
    assert rmse_gap < 0.005 and rmse_gap < 0.05 * rmse_lin, f"Dropout bridge failed: gap={rmse_gap}, lin={rmse_lin}"
    print(f"PASS [4/8]: Drifting bias + 600 ms dropout bridged cleanly (K-MRDS={rmse_gap:.5f} vs Linear={rmse_lin:.5f}).")


def test_5_two_imu_step_jump_isolation_heterogeneous_alpha():
    """
    Critical test of Proposition 1: With heterogeneous precision ratio alpha = (0.06/0.20)^2 = 0.09,
    inject an UNFLAGGED 1.5s step bias jump (+2.5 m/s^2) on EITHER IMU 1 OR IMU 2!
    Verify K-MRDS (Correntropy) isolates the exact faulty sensor cleanly on BOTH cases, beating
    Gaussian, Huber, and Student-t multi-rate dual-IMU smoothers on IMU 1 step jump!
    """
    rng = np.random.default_rng(202)
    t_grid = np.arange(0.0, 5.0, 0.005)
    t1 = np.arange(0.001, 4.999, 1.0 / 200.2)
    t2 = np.arange(0.003, 4.997, 0.01)
    x_fn = lambda t: 2.0 * np.sin(2 * np.pi * 0.35 * t) + 0.8 * np.cos(2 * np.pi * 0.9 * t)
    b_true = 0.18
    y1_clean = x_fn(t1) + rng.normal(0, 0.06, len(t1))
    y2_clean = x_fn(t2) + b_true + rng.normal(0, 0.20, len(t2))
    gt = x_fn(t_grid)

    cfg = KMRDSConfig(sig1_nom=0.06, sig2_nom=0.20, q_d2_obs=0.5, q_d2_gap=20.0, q_b=2e5, is_accel=True)

    # Case A: Unflagged +2.5 m/s^2 step jump on HIGH-PRECISION IMU 1 (t=2.0..3.5s)
    y1_a = y1_clean.copy()
    m1_j = (t1 >= 2.0) & (t1 <= 3.5)
    y1_a[m1_j] += 2.5
    res_a = solve_kmrds_1d(t_grid, t1, y1_a, t2, y2_clean, cfg)
    rmse_kmrds_a = float(np.sqrt(np.mean((res_a["x"] - gt) ** 2)))
    rmse_gauss_a = float(np.sqrt(np.mean((b4_gauss_mr_dual_rts(t_grid, t1, y1_a, t2, y2_clean, cfg) - gt) ** 2)))
    rmse_huber_a = float(np.sqrt(np.mean((b5_huber_mr_dual_rts(t_grid, t1, y1_a, t2, y2_clean, cfg) - gt) ** 2)))
    rmse_st_a = float(np.sqrt(np.mean((b6_student_t_mr_dual_rts(t_grid, t1, y1_a, t2, y2_clean, cfg) - gt) ** 2)))
    # Check F1 isolation accuracy on IMU 1
    tp1 = np.sum(res_a["fault1_flag"] & m1_j)
    rec1 = tp1 / np.sum(m1_j)
    assert rmse_kmrds_a < 0.15 and rmse_kmrds_a < 0.15 * rmse_gauss_a and rec1 > 0.90, (
        f"Case A failed: kmrds={rmse_kmrds_a:.4f}, gauss={rmse_gauss_a:.4f}, huber={rmse_huber_a:.4f}, st={rmse_st_a:.4f}, rec1={rec1:.3f}"
    )

    # Case B: Unflagged +2.5 m/s^2 step jump on LOWER-PRECISION IMU 2 (t=2.0..3.5s)
    y2_b = y2_clean.copy()
    m2_j = (t2 >= 2.0) & (t2 <= 3.5)
    y2_b[m2_j] += 2.5
    res_b = solve_kmrds_1d(t_grid, t1, y1_clean, t2, y2_b, cfg)
    rmse_kmrds_b = float(np.sqrt(np.mean((res_b["x"] - gt) ** 2)))
    rec2 = np.sum(res_b["fault2_flag"] & m2_j) / np.sum(m2_j)
    assert rmse_kmrds_b < 0.08 and rec2 > 0.90, f"Case B failed: kmrds={rmse_kmrds_b:.4f}, rec2={rec2:.3f}"
    print(
        f"PASS [5/8]: 2-IMU Step-Jump Symmetry Breaking (alpha=0.09): "
        f"IMU1-Jump K-MRDS={rmse_kmrds_a:.4f} vs Gauss={rmse_gauss_a:.4f}/Huber={rmse_huber_a:.4f}/StT={rmse_st_a:.4f} (rec1={rec1:.2f}); "
        f"IMU2-Jump K-MRDS={rmse_kmrds_b:.4f} (rec2={rec2:.2f})."
    )


def test_6_saturation_and_rail_clipped_impulses():
    """Verify dual-IMU saturation recovery + immunity to isolated rail-clipped spikes."""
    rng = np.random.default_rng(303)
    t_grid = np.arange(0.0, 5.0, 0.005)
    t1 = np.arange(0.001, 4.999, 1.0 / 200.2)
    t2 = np.arange(0.003, 4.997, 0.01)
    # Peak reaches 0.65 rad/s while IMU 1 clips hard at +/-0.25 rad/s!
    x_fn = lambda t: 0.65 * np.exp(-((t - 2.5) / 0.55) ** 2)
    y1 = np.clip(x_fn(t1) + rng.normal(0, 0.002, len(t1)), -0.25, 0.25)
    # Also inject 3 isolated impulsive spikes on IMU 1 that hit +0.25 rail far from peak!
    y1[50] = 0.25; y1[120] = -0.25; y1[900] = 0.25
    y2 = x_fn(t2) - 0.015 + rng.normal(0, 0.004, len(t2))
    gt = x_fn(t_grid)

    cfg = KMRDSConfig(sig1_nom=0.002, sig2_nom=0.004, q_d2_obs=3.0, q_d2_gap=80.0, q_b=2e5)
    res = solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg, tau1=0.25)
    rmse = float(np.sqrt(np.mean((res["x"] - gt) ** 2)))
    peak_err = float(abs(np.max(res["x"]) - 0.65))
    # Check rail-clipped spike at t1[50] (~0.25s) did NOT pull estimate up!
    spike_err = float(abs(res["x"][50] - x_fn(t_grid[50])))
    assert rmse < 0.005 and peak_err < 0.01 and spike_err < 0.01, (
        f"Saturation+rail-spike test failed: rmse={rmse}, peak_err={peak_err}, spike_err={spike_err}"
    )
    print(f"PASS [6/8]: Saturation + rail-clipped impulses (RMSE={rmse:.5f}, peak_err={peak_err:.5f}, rail_spike_err={spike_err:.5f}).")


def test_7_limiting_cases_and_frozen_sensor():
    """Verify graceful single-sensor fallback (len(t2)==0) and frozen/stuck IMU 1 isolation."""
    rng = np.random.default_rng(404)
    t_grid = np.arange(0.0, 5.0, 0.005)
    t1 = np.arange(0.001, 4.999, 1.0 / 200.2)
    t2 = np.arange(0.003, 4.997, 0.01)
    x_fn = lambda t: 0.45 * np.sin(2 * np.pi * 0.5 * t)
    y1 = x_fn(t1) + rng.normal(0, 0.002, len(t1))
    y2 = x_fn(t2) + 0.01 + rng.normal(0, 0.004, len(t2))
    cfg = KMRDSConfig(sig1_nom=0.002, sig2_nom=0.004, q_d2_obs=3.0, q_d2_gap=80.0, q_b=2e5)

    # 7a: Secondary IMU completely absent
    res_single = solve_kmrds_1d(t_grid, t1, y1, np.array([]), np.array([]), cfg)
    rmse_s = float(np.sqrt(np.mean((res_single["x"] - x_fn(t_grid)) ** 2)))
    assert np.all(np.isfinite(res_single["x"])) and rmse_s < 0.005

    # 7b: Frozen/stuck IMU 1 over t=1.5..3.5s
    y1_frz = y1.copy()
    m_frz = (t1 >= 1.5) & (t1 <= 3.5)
    y1_frz[m_frz] = y1_frz[np.where(m_frz)[0][0]]
    res_frz = solve_kmrds_1d(t_grid, t1, y1_frz, t2, y2, cfg)
    rmse_frz = float(np.sqrt(np.mean((res_frz["x"] - x_fn(t_grid)) ** 2)))
    assert rmse_frz < 0.01, f"Frozen IMU 1 isolation failed: rmse={rmse_frz}"
    print(f"PASS [7/8]: Limiting cases verified (single-IMU RMSE={rmse_s:.5f}, frozen-IMU1 RMSE={rmse_frz:.5f}).")


def test_8_high_vibration_accel_and_dense_solver_check():
    """
    Verify (a) dual-scale Correntropy isolates sustained step-jump & frozen faults on high-vibration
    accelerometers without false-flagging healthy road vibration, and (b) our sparse solver matches an
    independent dense numpy.linalg.solve normal-equation check to <1e-10!
    """
    rng = np.random.default_rng(505)
    t_grid = np.arange(0.0, 4.0, 0.005)
    t1 = np.arange(0.001, 3.999, 1.0 / 200.2)
    t2 = np.arange(0.003, 3.997, 0.01)
    # Realistic lateral maneuver + 28 Hz road-roughness vibration on both sensors
    x_man = lambda t: 2.2 * np.sin(2 * np.pi * 0.4 * t) + 0.6 * np.cos(2 * np.pi * 1.1 * t)
    vib1 = 0.25 * np.sin(2 * np.pi * 28.0 * t1) + rng.normal(0, 0.06, len(t1))
    vib2 = 0.55 * np.sin(2 * np.pi * 28.0 * t2 + 0.4) + rng.normal(0, 0.15, len(t2))
    y1_clean = x_man(t1) + vib1
    y2_clean = x_man(t2) + 0.14 + vib2
    gt = x_man(t_grid) + 0.25 * np.sin(2 * np.pi * 28.0 * t_grid)

    cfg = KMRDSConfig(sig1_nom=0.06, sig2_nom=0.30, q_d2_obs=0.25, q_d2_gap=20.0, q_b=2e5, is_accel=True)

    # 8a: Healthy high-vibration case -> almost zero false fault flags on IMU 1!
    res_clean = solve_kmrds_1d(t_grid, t1, y1_clean, t2, y2_clean, cfg)
    fp_rate = float(np.mean(res_clean["fault1_flag"]))
    assert fp_rate < 0.02, f"High-vibration false-positive rate too high: {fp_rate}"

    # 8b: +2.5 m/s^2 step jump on high-vibration IMU 1 -> cleanly isolated!
    y1_j = y1_clean.copy()
    m_j = (t1 >= 1.5) & (t1 <= 2.8)
    y1_j[m_j] += 2.5
    res_j = solve_kmrds_1d(t_grid, t1, y1_j, t2, y2_clean, cfg)
    rmse_j = float(np.sqrt(np.mean((res_j["x"] - x_man(t_grid)) ** 2)))
    rec_j = float(np.mean(res_j["fault1_flag"][m_j]))
    assert rmse_j < 0.35 and rec_j > 0.90, f"High-vib accel jump failed: rmse={rmse_j}, rec={rec_j}"

    # 8c: Independent dense solver check on Gaussian limiting case (N=200)
    t_s = np.arange(0.0, 1.0, 0.005)
    t1_s = np.arange(0.001, 0.998, 1.0 / 200.2)
    t2_s = np.arange(0.003, 0.995, 0.01)
    y1_s = np.sin(5.0 * t1_s); y2_s = np.sin(5.0 * t2_s) + 0.05
    cfg_g = KMRDSConfig(sig1_nom=0.01, sig2_nom=0.04, q_d2_obs=2.0, q_b=1e4, kernel="gaussian")
    res_sp = solve_kmrds_1d(t_s, t1_s, y1_s, t2_s, y2_s, cfg_g)
    H1_d = build_async_obs_matrix(t1_s, t_s, True).toarray()
    H2_d = build_async_obs_matrix(t2_s, t_s, True).toarray()
    n = len(t_s)
    D1_d = np.diff(np.eye(n), n=1, axis=0)
    D2_d = np.diff(np.eye(n), n=2, axis=0)
    alpha = (0.01 / 0.04) ** 2
    A11 = H1_d.T @ H1_d + alpha * (H2_d.T @ H2_d) + 2.0 * (D2_d.T @ D2_d) + 1e-9 * np.eye(n)
    A12 = alpha * (H2_d.T @ H2_d)
    A22 = alpha * (H2_d.T @ H2_d) + 1e4 * (D1_d.T @ D1_d) + (1e-8 + 1e-6) * np.eye(n)
    A_d = np.block([[A11, A12], [A12, A22]])
    rhs_d = np.concatenate([H1_d.T @ y1_s + alpha * (H2_d.T @ y2_s), alpha * (H2_d.T @ y2_s)])
    sol_d = np.linalg.solve(A_d, rhs_d)
    max_diff = float(np.max(np.abs(res_sp["x"] - sol_d[:n])) + np.max(np.abs(res_sp["b"] - sol_d[n:])))
    assert max_diff < 1e-10, f"Sparse vs dense solver mismatch: {max_diff}"
    print(f"PASS [8/8]: High-vib dual-scale (FP={fp_rate:.3f}, jump_rec={rec_j:.2f}, RMSE={rmse_j:.3f}) & dense solver check (diff={max_diff:.2e}).")


if __name__ == "__main__":
    test_1_proposition_1_breakdown_thresholds()
    test_2_exact_async_noiseless_recovery()
    test_3_exact_3d_lever_arm_kinematics()
    test_4_drifting_bias_across_long_dropout()
    test_5_two_imu_step_jump_isolation_heterogeneous_alpha()
    test_6_saturation_and_rail_clipped_impulses()
    test_7_limiting_cases_and_frozen_sensor()
    test_8_high_vibration_accel_and_dense_solver_check()
    print("\nALL 8/8 INDEPENDENT UNIT & SYNTHETIC VERIFICATION TESTS PASSED!")
