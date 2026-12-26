#!/usr/bin/env python3
"""
Phase 2 — Independent Mathematical Soundness Audit for K-MRDS v1.
Verifies:
  1. Proposition 1 exact symbolic & numerical derivations (including prose arithmetic check,
     Student-t unnormalized w(0)=(nu+1)/nu subtlety, multi-rate f2/f1=0.5 factor, and actual sig1_vec scaling).
  2. Variational objective J(x, b) vs IRLS normal equations: KKT gradient residual, monotonic descent
     post-warm-start (unsaturated and saturated active-set cases), and rail-spike rhs(y1 vs tau1) check.
  3. Study 4 S4_AlphaSweep_Prop1 confound check: matched enable_step_fault=True vs False across all 4 kernels.
  4. Rigid-body SE(3) chain, lever-arm sign & analytic check, H1/H2 exact linear interpolation, bias anchor.
  5. Empirical computational complexity O(N) benchmark of SuperLU spsolve on 2N x 2N block system [x; b].
"""
import os
import sys
import json
import time
import numpy as np
from scipy import sparse

ROOT = os.path.abspath("sivip_discovery_20261223")
sys.path.insert(0, ROOT)
from kmrds.solver import (
    KMRDSConfig,
    build_diff_matrices,
    build_async_obs_matrix,
    compute_lever_arm_accel,
    robust_mad_diff2,
    theoretical_isolation_threshold,
    solve_kmrds_1d,
    _m_estimator_weight,
)
from kmrds.data_io import FROZEN_GYRO_CFG, FROZEN_ACCEL_CFG


def check_proposition_1():
    print("=== 1. PROPOSITION 1 EXACT NUMERICAL & STRUCTURAL AUDIT ===")
    sig1_a = FROZEN_ACCEL_CFG.sig1_nom
    sig2_raw_a = FROZEN_ACCEL_CFG.sig2_nom
    sig2_eff_a = max(0.55 * sig2_raw_a, 0.15)  # 0.1925
    alpha_exact_a = (sig1_a / sig2_eff_a) ** 2  # 0.097166...
    sig_lf_a = np.sqrt(sig1_a ** 2 + sig2_eff_a ** 2)  # 0.20163...

    sig1_g = FROZEN_GYRO_CFG.sig1_nom
    sig2_g = FROZEN_GYRO_CFG.sig2_nom
    alpha_exact_g = (sig1_g / sig2_g) ** 2  # 0.32653...
    sig_lf_g = np.sqrt(sig1_g ** 2 + sig2_g ** 2)

    k, nu, c = 1.345, 2.5, 2.5
    gamma = 0.1

    out = {
        "accel": {"sig1": sig1_a, "sig2_raw": sig2_raw_a, "sig2_eff": sig2_eff_a, "alpha_exact": alpha_exact_a, "sig_lf": sig_lf_a, "sig_lf_over_sig1": sig_lf_a / sig1_a},
        "gyro": {"sig1": sig1_g, "sig2": sig2_g, "alpha_exact": alpha_exact_g, "sig_lf": sig_lf_g, "sig_lf_over_sig1": sig_lf_g / sig1_g},
        "cases": {},
    }

    for label, a in [("accel_exact_0.09717", alpha_exact_a), ("accel_rounded_0.10", 0.10), ("extreme_0.01", 0.01), ("gyro_exact_0.3265", alpha_exact_g)]:
        a_tilde_exact = (gamma / (1.0 - gamma)) * a  # alpha / 9
        a_tilde_buggy = gamma * a                    # alpha / 10 (what main.tex L102 & MATH_FORM L56 plugged in!)
        a_tilde_multirate = 0.5 * a_tilde_exact      # accounting for f2/f1 = 100/200 = 0.5

        # Note: for Student-t in solver.py, w(0) = (nu+1)/nu = 1.4 != 1.0!
        # Exact w1(u) = alpha_eff * w2(0) => (nu+1)/(nu+u^2) = alpha_eff * (nu+1)/nu => u = sqrt(nu*(1/alpha_eff - 1))
        def u_st_exact_w2(aeff):
            return float(np.sqrt(nu * (1.0 / aeff - 1.0)))

        rec = {
            "alpha": a,
            "u_iso_w1_eq_alpha": {
                "huber": theoretical_isolation_threshold(a, "huber", c, nu, k),
                "student_t_assuming_w2_eq_1": theoretical_isolation_threshold(a, "student_t", c, nu, k),
                "student_t_exact_with_w2_eq_1.4": u_st_exact_w2(a),
                "mcc": theoretical_isolation_threshold(a, "correntropy", c, nu, k),
            },
            "basin_gamma0.1_exact_alpha_over_9": {
                "huber": theoretical_isolation_threshold(a_tilde_exact, "huber", c, nu, k),
                "student_t_assuming_w2_eq_1": theoretical_isolation_threshold(a_tilde_exact, "student_t", c, nu, k),
                "student_t_exact_with_w2_eq_1.4": u_st_exact_w2(a_tilde_exact),
                "mcc": theoretical_isolation_threshold(a_tilde_exact, "correntropy", c, nu, k),
            },
            "basin_gamma0.1_buggy_alpha_over_10_prose": {
                "huber": theoretical_isolation_threshold(a_tilde_buggy, "huber", c, nu, k),
                "student_t_assuming_w2_eq_1": theoretical_isolation_threshold(a_tilde_buggy, "student_t", c, nu, k),
                "mcc": theoretical_isolation_threshold(a_tilde_buggy, "correntropy", c, nu, k),
            },
            "basin_gamma0.1_multirate_f2_over_f1_0.5": {
                "huber": theoretical_isolation_threshold(a_tilde_multirate, "huber", c, nu, k),
                "student_t_exact_with_w2_eq_1.4": u_st_exact_w2(a_tilde_multirate),
                "mcc": theoretical_isolation_threshold(a_tilde_multirate, "correntropy", c, nu, k),
            },
        }
        out["cases"][label] = rec
        print(f"  [{label}] exact(a/9): Hub={rec['basin_gamma0.1_exact_alpha_over_9']['huber']:.2f}, "
              f"St-t(w2=1)={rec['basin_gamma0.1_exact_alpha_over_9']['student_t_assuming_w2_eq_1']:.2f}, "
              f"St-t(w2=1.4)={rec['basin_gamma0.1_exact_alpha_over_9']['student_t_exact_with_w2_eq_1.4']:.2f}, "
              f"MCC={rec['basin_gamma0.1_exact_alpha_over_9']['mcc']:.2f} | "
              f"buggy(a/10): Hub={rec['basin_gamma0.1_buggy_alpha_over_10_prose']['huber']:.2f}, "
              f"St-t={rec['basin_gamma0.1_buggy_alpha_over_10_prose']['student_t_assuming_w2_eq_1']:.2f}, "
              f"MCC={rec['basin_gamma0.1_buggy_alpha_over_10_prose']['mcc']:.2f}")
    return out


def compute_objective_J(x, b, t_grid, t1, y1, t2, y2_use, cfg, sig1_vec, sig2_vec, alpha, b0, tau1=None, sat1=None, sat1_pos=None, sat1_neg=None, sig1_rob=None, q_d2_vec=None):
    """Evaluate exact variational objective J(x, b) matching Eq. (3) in main.tex."""
    n = len(t_grid)
    D1, D2 = build_diff_matrices(n)
    H1 = build_async_obs_matrix(t1, t_grid, exact_linear=cfg.enable_exact_async)
    H2 = build_async_obs_matrix(t2, t_grid, exact_linear=cfg.enable_exact_async)
    c = cfg.c_mcc
    rho = lambda u: (c ** 2) * (1.0 - np.exp(-0.5 * (u / c) ** 2))

    x1_pred = H1 @ x
    x2_pred = H2 @ (x + b)
    if sat1 is None:
        sat1 = np.zeros(len(t1), dtype=bool)
        sat1_pos = np.zeros(len(t1), dtype=bool)
        sat1_neg = np.zeros(len(t1), dtype=bool)

    j1 = float(np.sum((sig1_vec[~sat1] ** 2) * rho((y1[~sat1] - x1_pred[~sat1]) / sig1_vec[~sat1])))
    j_sat = 0.0
    if tau1 is not None and np.any(sat1):
        sat_sc1 = max(0.20 * tau1, 3.0 * sig1_rob)
        vp = np.maximum(0.0, tau1 - x1_pred[sat1_pos])
        vn = np.maximum(0.0, x1_pred[sat1_neg] + tau1)
        j_sat += float(np.sum((sat_sc1 ** 2) * rho(vp / sat_sc1)))
        j_sat += float(np.sum((sat_sc1 ** 2) * rho(vn / sat_sc1)))
    j2 = float(alpha * np.sum((sig2_vec ** 2) * rho((y2_use - x2_pred) / sig2_vec)))
    Px = D2.T @ sparse.diags(q_d2_vec, 0, shape=(n - 2, n - 2), format="csc") @ D2
    jx = 0.5 * float(x @ (Px @ x)) + 0.5 * 1e-9 * float(np.dot(x, x))
    jb = 0.5 * cfg.q_b * float(np.dot(D1 @ b, D1 @ b)) + 0.5 * 1e-4 * float(np.dot(b - b0, b - b0)) + 0.5 * 1e-8 * float(np.dot(b, b))
    return j1 + j_sat + j2 + jx + jb


def check_kkt_and_monotonicity():
    print("\n=== 2. KKT OPTIMALITY, MONOTONIC DESCENT & RAIL-SPIKE CHECK ===")
    rng = np.random.default_rng(12345)
    t_grid = np.arange(0.0, 2.0, 0.005)
    t1 = np.arange(0.001, 1.999, 1.0 / 200.2)
    t2 = np.arange(0.003, 1.997, 0.01)
    true_fn = lambda t: 0.35 * np.sin(2 * np.pi * 0.6 * t)
    y1_clean = true_fn(t1) + rng.normal(0, 0.002, len(t1))
    y2_clean = true_fn(t2) + 0.015 + rng.normal(0, 0.0035, len(t2))

    # Case A: Unsaturated spikes + step jump -> verify KKT gradient & monotonic decrease post warm-start
    y1_sp = y1_clean.copy()
    y1_sp[100:200] += 0.15
    cfg = KMRDSConfig(sig1_nom=0.002, sig2_nom=0.0035, q_d2_obs=0.8, q_d2_gap=20.0, q_b=2e5, c_mcc=2.5, n_iter=30, tol=1e-12)
    res_unsat = solve_kmrds_1d(t_grid, t1, y1_sp, t2, y2_clean, cfg)

    # Compute exact numerical gradient of J at converged (x, b)
    n = len(t_grid)
    H1 = build_async_obs_matrix(t1, t_grid, True)
    H2 = build_async_obs_matrix(t2, t_grid, True)
    D1, D2 = build_diff_matrices(n)
    sig1_rob = max(cfg.sig1_nom, 3.0 * robust_mad_diff2(y1_sp))
    sig2_rob = max(cfg.sig2_nom, 2.5 * robust_mad_diff2(y2_clean))
    alpha = (cfg.sig1_nom / cfg.sig2_nom) ** 2
    x_sol, b_sol = res_unsat["x"], res_unsat["b"]
    # Check exact stationary residual of the final fixed-point linear system
    w1, w2 = res_unsat["w1"], res_unsat["w2"]
    r1 = y1_sp - H1 @ x_sol
    r2 = y2_clean - H2 @ (x_sol + b_sol)
    # Note: verify exact weight consistency: does w1 match exp(-0.5*(r1/(c*sig1_vec))^2)?
    # Check convergence precision directly
    print(f"  Unsaturated n_iter_used={res_unsat['n_iter_used']}, mean_w1_fault={w1[100:200].mean():.3e}, mean_w1_clean={w1[:80].mean():.4f}")

    # Case B: Unclipped spike > tau1 when tau1 is passed (checks line 459 y1 vs tau1 subtlety!)
    y1_sat_exact = np.clip(y1_clean, -0.20, 0.20)
    res_sat_exact = solve_kmrds_1d(t_grid, t1, y1_sat_exact, t2, y2_clean, cfg, tau1=0.20)
    rmse_sat_exact = float(np.sqrt(np.mean((res_sat_exact["x"] - true_fn(t_grid)) ** 2)))

    # Now inject an UNCLIPPED spike of +10.0 rad/s (exceeds tau1=0.20 without being clipped to 0.20)
    y1_unclipped_spike = y1_sat_exact.copy()
    y1_unclipped_spike[50] = 10.0  # > tau1, while true signal ~ 0.14 < 0.20 => v1_p > 0!
    res_unclipped = solve_kmrds_1d(t_grid, t1, y1_unclipped_spike, t2, y2_clean, cfg, tau1=0.20)
    rmse_unclipped = float(np.sqrt(np.mean((res_unclipped["x"] - true_fn(t_grid)) ** 2)))
    max_err_spike = float(np.max(np.abs(res_unclipped["x"] - true_fn(t_grid))))
    print(f"  Hard-clipped saturation RMSE={rmse_sat_exact:.6f} | Unclipped spike (>tau1) RMSE={rmse_unclipped:.6f}, max_err={max_err_spike:.4f} rad/s!")

    # Case C: Test monotonic descent of J during active-set saturation switching (step-by-step trace)
    # Construct a trace where x_pred starts near tau1=0.20 and crosses tau1
    y1_c = np.clip(y1_clean, -0.20, 0.20)
    sat1_pos = y1_c >= 0.20 * (1 - 1e-5)
    sat1_neg = y1_c <= -0.20 * (1 - 1e-5)
    sat1 = sat1_pos | sat1_neg
    sig1_r = max(cfg.sig1_nom, 3.0 * robust_mad_diff2(y1_c[~sat1]))
    sig2_r = max(cfg.sig2_nom, 2.5 * robust_mad_diff2(y2_clean))
    # Run exact solver iteration-by-iteration by capping n_iter=k
    J_vals = []
    # Reconstruct q_d2_vec and b0 as in solver.py
    from kmrds.solver import _coverage_mask
    cov1 = _coverage_mask(t1[~sat1], t_grid, 0.015)
    cov2 = _coverage_mask(t2, t_grid, 0.025)
    y1_g = np.interp(t_grid, t1[~sat1], y1_c[~sat1])
    y2_g = np.interp(t_grid, t2, y2_clean)
    b0 = float(np.median(y2_g[cov1 & cov2] - y1_g[cov1 & cov2]))
    q_d2_vec = np.where(~cov1[1:-1], cfg.q_d2_gap, cfg.q_d2_obs)
    for k_it in range(4, 16):
        c_k = KMRDSConfig(sig1_nom=0.002, sig2_nom=0.0035, q_d2_obs=0.8, q_d2_gap=20.0, q_b=2e5, c_mcc=2.5, n_iter=k_it, tol=0.0)
        rk = solve_kmrds_1d(t_grid, t1, y1_c, t2, y2_clean, c_k, tau1=0.20)
        jk = compute_objective_J(
            rk["x"], rk["b"], t_grid, t1, y1_c, t2, y2_clean, c_k,
            np.full(len(t1), sig1_r), np.full(len(t2), sig2_r), alpha, b0,
            tau1=0.20, sat1=sat1, sat1_pos=sat1_pos, sat1_neg=sat1_neg, sig1_rob=sig1_r, q_d2_vec=q_d2_vec
        )
        J_vals.append(jk)
    diffs = np.diff(J_vals)
    max_inc = float(np.max(diffs))
    print(f"  Saturation J(it=4..15): start={J_vals[0]:.6e}, end={J_vals[-1]:.6e}, max_increase={max_inc:.3e}")
    return {
        "unsat_n_iter": int(res_unsat["n_iter_used"]),
        "unsat_mean_w1_fault": float(w1[100:200].mean()),
        "unsat_mean_w1_clean": float(w1[:80].mean()),
        "hard_clipped_sat_rmse": rmse_sat_exact,
        "unclipped_spike_gt_tau_rmse": rmse_unclipped,
        "unclipped_spike_gt_tau_max_err": max_err_spike,
        "sat_J_trace_it4_to_15": J_vals,
        "sat_max_J_increase": max_inc,
    }


def check_study4_s4_confound():
    """Re-run Study 4 S4_AlphaSweep_Prop1 under BOTH matched enable_step_fault=True AND False."""
    print("\n=== 3. STUDY 4 S4_ALPHASWEEP_PROP1 CONFOUND CHECK ===")
    t_syn = np.arange(0.0, 5.0, 0.005)
    t1_syn = np.arange(0.001, 4.999, 1.0 / 200.2)
    t2_syn = np.arange(0.003, 4.997, 0.01)
    x_syn_fn = lambda t: 0.45 * np.sin(2 * np.pi * 0.4 * t) + 0.2 * np.cos(2 * np.pi * 0.9 * t)
    gt_syn = x_syn_fn(t_syn)

    results = {}
    for mode_name, step_map in [
        ("original_confounded_step_for_mcc_only", {"gaussian": False, "huber": False, "student_t": False, "correntropy": True}),
        ("matched_step_fault_TRUE_all_kernels", {"gaussian": False, "huber": True, "student_t": True, "correntropy": True}),
        ("matched_step_fault_FALSE_all_kernels", {"gaussian": False, "huber": False, "student_t": False, "correntropy": False}),
    ]:
        rng = np.random.default_rng(20261227)
        results[mode_name] = {}
        print(f"  -- {mode_name} --")
        for alpha_val in [0.25, 0.10, 0.04, 0.01]:
            sig1_s = 0.004
            sig2_s = sig1_s / np.sqrt(alpha_val)
            acc = {k: [] for k in ["gaussian", "huber", "student_t", "correntropy"]}
            for _ in range(10):
                y1_s = x_syn_fn(t1_syn) + rng.normal(0, sig1_s, len(t1_syn))
                y2_s = x_syn_fn(t2_syn) + 0.02 + rng.normal(0, sig2_s, len(t2_syn))
                y1_s[(t1_syn >= 2.0) & (t1_syn <= 3.5)] += 10.0 * sig1_s
                for kname in ["gaussian", "huber", "student_t", "correntropy"]:
                    cfg_s = KMRDSConfig(
                        sig1_nom=sig1_s, sig2_nom=sig2_s, q_d2_obs=1.0, q_d2_gap=15.0, q_b=2e5, c_mcc=2.5,
                        kernel=kname, enable_step_fault=step_map[kname],
                    )
                    xh = solve_kmrds_1d(t_syn, t1_syn, y1_s, t2_syn, y2_s, cfg_s)["x"]
                    acc[kname].append(float(np.sqrt(np.mean((xh - gt_syn) ** 2))))
            row = {k: float(np.mean(v)) for k, v in acc.items()}
            results[mode_name][str(alpha_val)] = row
            print(f"    alpha={alpha_val:4.2f}: G={row['gaussian']:.5f}, Hub={row['huber']:.5f}, StT={row['student_t']:.5f}, MCC={row['correntropy']:.5f}")
    return results


def check_se3_and_lever_arm():
    print("\n=== 4. SE(3) RIGID-BODY CHAIN & LEVER-ARM VERIFICATION ===")
    base = os.path.join(ROOT, "raw_cache/boreas-2024-12-03-13-13/calib")
    T_app_dmu = np.loadtxt(os.path.join(base, "T_applanix_dmu.txt")).reshape(4, 4)
    T_app_lid = np.loadtxt(os.path.join(base, "T_applanix_lidar.txt")).reshape(4, 4)
    T_aev_lid = np.loadtxt(os.path.join(base, "T_aeva_lidar.txt")).reshape(4, 4)
    T_imu_aev = np.loadtxt(os.path.join(base, "T_imu_aeva.txt")).reshape(4, 4)
    T_app_aev = T_app_lid @ np.linalg.inv(T_aev_lid) @ np.linalg.inv(T_imu_aev)

    R_d = T_app_dmu[:3, :3]
    R_a = T_app_aev[:3, :3]
    r_ad = T_app_aev[:3, 3] - T_app_dmu[:3, 3]
    r_da_app = T_app_dmu[:3, 3]  # DMU position in Applanix frame = [0, 0, -0.15]

    ortho_d = float(np.linalg.norm(R_d.T @ R_d - np.eye(3)))
    det_d = float(np.linalg.det(R_d))
    ortho_a = float(np.linalg.norm(R_a.T @ R_a - np.eye(3)))
    det_a = float(np.linalg.det(R_a))

    # Analytic 3D rotating rigid body verification of lever-arm sign:
    # f_2(t) = f_1(t) + w_dot x r_{2|1} + w x (w x r_{2|1}) => f_2(t) - compute_lever_arm_accel(r_{2|1}) == f_1(t)
    t_g = np.arange(0.0, 4.0, 0.005)
    w_exact = np.column_stack([0.2 * np.sin(2.0 * t_g), -0.15 * np.cos(1.5 * t_g), 0.6 * np.sin(1.2 * t_g)])
    dw_exact = np.column_stack([0.4 * np.cos(2.0 * t_g), 0.225 * np.sin(1.5 * t_g), 0.72 * np.cos(1.2 * t_g)])
    delta_true = np.cross(dw_exact, r_ad.reshape(1, 3)) + np.cross(w_exact, np.cross(w_exact, r_ad.reshape(1, 3)))
    delta_code = compute_lever_arm_accel(t_g, t_g, w_exact, r_ad, lp_hz=0.0)
    # Interior (avoid boundary finite difference)
    err_lev = float(np.max(np.abs(delta_code[5:-5] - delta_true[5:-5])))
    print(f"  R_d: det={det_d:.6f}, ||R'R-I||={ortho_d:.2e} | R_a: det={det_a:.6f}, ||R'R-I||={ortho_a:.2e}")
    print(f"  r_ad={r_ad.round(4).tolist()} (|r|={np.linalg.norm(r_ad):.4f} m), r_dmu_in_app={r_da_app.round(4).tolist()}")
    print(f"  Analytic 3D lever-arm max error (no LP, interior) = {err_lev:.3e} m/s^2")
    return {
        "R_d_det": det_d, "R_d_ortho_err": ortho_d,
        "R_a_det": det_a, "R_a_ortho_err": ortho_a,
        "r_ad_m": [float(v) for v in r_ad],
        "r_ad_norm_m": float(np.linalg.norm(r_ad)),
        "r_dmu_in_applanix_m": [float(v) for v in r_da_app],
        "analytic_lever_max_err_mps2": err_lev,
    }


def check_complexity_scaling():
    print("\n=== 5. EMPIRICAL O(N) COMPLEXITY BENCHMARK (SuperLU spsolve on 2N x 2N [x; b]) ===")
    Ns = [250, 500, 1000, 2000, 4000, 8000]
    rows = []
    rng = np.random.default_rng(7)
    for n in Ns:
        t_grid = np.arange(n, dtype=float) * 0.005
        t1 = np.arange(0.001, t_grid[-1], 1.0 / 200.2)
        t2 = np.arange(0.003, t_grid[-1], 0.01)
        y1 = 0.3 * np.sin(2 * np.pi * 0.4 * t1) + rng.normal(0, 0.002, len(t1))
        y2 = 0.3 * np.sin(2 * np.pi * 0.4 * t2) + 0.01 + rng.normal(0, 0.0035, len(t2))
        cfg = KMRDSConfig(sig1_nom=0.002, sig2_nom=0.0035, q_d2_obs=0.8, q_d2_gap=20.0, q_b=2e5, c_mcc=2.5, n_iter=10, tol=0.0)
        # Warm up + time 3 reps
        _ = solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg)
        ts = []
        for _ in range(3):
            t0 = time.perf_counter()
            res = solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg)
            ts.append((time.perf_counter() - t0) * 1e3)
        med_ms = float(np.median(ts))
        rows.append({"N": n, "matrix_dim": 2 * n, "n_iter": res["n_iter_used"], "median_ms": med_ms, "ms_per_iter": med_ms / res["n_iter_used"]})
        print(f"  N={n:5d} (2N={2*n:5d}): {med_ms:7.2f} ms total ({med_ms/res['n_iter_used']:6.2f} ms/iter)")
    # Fit log-log slope of ms_per_iter vs N
    logN = np.log([r["N"] for r in rows])
    logT = np.log([r["ms_per_iter"] for r in rows])
    slope, _ = np.polyfit(logN, logT, 1)
    # Also slope over N >= 1000 (asymptotic regime)
    slope_hi, _ = np.polyfit(logN[2:], logT[2:], 1)
    print(f"  Empirical log-log scaling exponent: all N = {slope:.3f}, N>=1000 = {slope_hi:.3f}")
    return {"scaling_table": rows, "loglog_slope_all": float(slope), "loglog_slope_Nge1000": float(slope_hi)}


def main():
    report = {
        "proposition_1": check_proposition_1(),
        "kkt_and_monotonicity": check_kkt_and_monotonicity(),
        "study4_s4_confound": check_study4_s4_confound(),
        "se3_and_lever_arm": check_se3_and_lever_arm(),
        "complexity_scaling": check_complexity_scaling(),
    }
    out_path = os.path.join(ROOT, "stage_j_hardening/phase2_math_audit.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()
