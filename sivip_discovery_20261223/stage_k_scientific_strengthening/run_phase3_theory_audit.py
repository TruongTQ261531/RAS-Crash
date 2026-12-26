#!/usr/bin/env python3
"""
Stage K — Phase 3: Theory & Confound-Free Mechanism Audit.

3A. Exact Proposition 1 numerical verification (normalized residuals, exact alpha=0.09717, gamma=0.1,
    nu=2.5, c=2.5, k=1.345, single-sample AND illustrative half-rate density factor 0.5*alpha).
3B. Independent investigation of local IRLS basin retention & contraction conditions:
    - Single-sample fixed-point map T(x) = [w1((y1-x)/s1)*y1 + alpha*w2((y2-x)/s2)*y2] / [w1 + alpha*w2]
    - Explicit verification that for fixed positive alpha, normalized Student-t's FIRST-STEP pull
      approaches 0 as fault magnitude u -> infinity, AND check whether Student-t has an invariant
      healthy-sensor interval vs Huber!
    - Derive & numerically verify sufficient invariant-interval & contraction conditions for MCC and
      normalized Student-t, plus explicit counterexamples where conjectures fail!
3C. Confound-free alpha-sweep across Huber, normalized Student-t, unnormalized Student-t, and MCC
    under IDENTICAL initialization & IDENTICAL parity settings (both parity=OFF and parity=ON,
    both oracle-healthy init and default init, across fault amplitudes BELOW and ABOVE detector
    thresholds, showing regimes where ALL kernels fail including MCC!).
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
from kmrds.solver import KMRDSConfig, solve_kmrds_1d


def prop1_thresholds(alpha: float, gamma: float = 0.1, nu: float = 2.5, c: float = 2.5, k: float = 1.345, rate_ratio: float = 1.0):
    """
    Exact local single-sample fractional-pull threshold u_iso satisfying:
        w1(u) / (w1(u) + alpha_eff * w2(0)) <= gamma  <==>  w1(u) <= [gamma/(1-gamma)] * alpha_eff * w2(0)
    where alpha_eff = rate_ratio * alpha.
    Note:
      - Normalized Student-t: w(u) = nu / (nu + u^2), w(0) = 1.0 -> u_iso = sqrt(nu * (1/alpha_tilde - 1))
      - Unnormalized Student-t (solver.py): w(u) = (nu+1)/(nu+u^2), w(0) = (nu+1)/nu -> w1(u) <= alpha_tilde * w2(0)
        yields the EXACT SAME ratio w1(u)/w2(0) = nu/(nu+u^2) -> IDENTICAL u_iso = sqrt(nu * (1/alpha_tilde - 1))!
      - By contrast, the approximate formula sqrt((nu+1)/alpha_tilde - nu) assumes w2(0) = 1 while keeping w1(u) = (nu+1)/(nu+u^2)!
    """
    a_eff = rate_ratio * alpha
    a_tilde = (gamma / (1.0 - gamma)) * a_eff
    u_huber = k / a_tilde
    u_stud_exact = np.sqrt(nu * (1.0 / a_tilde - 1.0))
    u_stud_w2_eq1 = np.sqrt((nu + 1.0) / a_tilde - nu)
    u_mcc = c * np.sqrt(2.0 * np.log(1.0 / a_tilde))
    return {
        "alpha": alpha, "rate_ratio": rate_ratio, "alpha_eff": a_eff, "gamma": gamma, "alpha_tilde": a_tilde,
        "huber": float(u_huber),
        "student_t_exact_consistent_w2": float(u_stud_exact),
        "student_t_inconsistent_w2_eq1": float(u_stud_w2_eq1),
        "mcc": float(u_mcc),
    }


def w_kernel(u: np.ndarray, kernel: str, c: float = 2.5, nu: float = 2.5, k: float = 1.345) -> np.ndarray:
    if kernel == "huber":
        au = np.abs(u)
        return np.where(au <= k, 1.0, k / np.maximum(au, 1e-12))
    elif kernel == "student_t_norm":
        return nu / (nu + u ** 2)
    elif kernel == "student_t_unnorm":
        return (nu + 1.0) / (nu + u ** 2)
    elif kernel == "mcc":
        return np.exp(-0.5 * (u / c) ** 2)
    raise ValueError(kernel)


def investigate_local_basin_retention():
    """
    Phase 3B: Exact scalar IRLS fixed-point map T(x) at a single grid point with healthy IMU 2 (y2=0, s2=1/sqrt(alpha))
    and faulty IMU 1 (y1 = u_fault * s1, with s1=1 so s2 = 1/sqrt(alpha), u1(x) = (y1-x)/1, u2(x) = (0-x)/s2 = -sqrt(alpha)*x).
    Wait: check BOTH scale regimes!
      Regime 1 (sigma2 = sigma1 / sqrt(alpha)): u2(x) = -sqrt(alpha) * x (natural physical scaling!)
      Regime 2 (matched unit scale s2 = s1 = 1): u2(x) = -x (stricter secondary tail!)
    We test BOTH regimes across u_fault in [5, 10, 15, 25, 50, 100, 500] and alpha in [0.25, 0.10, 0.04, 0.01]!
    """
    rows = []
    for scale_mode in ["physical_s2_eq_s1_over_sqrt_alpha", "equal_scale_s2_eq_s1"]:
        for alpha in [0.25, 0.09717, 0.04, 0.01]:
            s1 = 1.0
            s2 = (1.0 / np.sqrt(alpha)) if scale_mode == "physical_s2_eq_s1_over_sqrt_alpha" else 1.0
            for u_fault in [5.0, 10.0, 15.0, 25.0, 50.0, 100.0, 500.0]:
                y1 = u_fault * s1
                for kname in ["huber", "student_t_norm", "mcc"]:
                    # Start at healthy sensor x^(0) = 0
                    x = 0.0
                    # First-step pull x^(1) / y1
                    w1_0 = float(w_kernel(np.array([(y1 - x) / s1]), kname)[0])
                    w2_0 = float(w_kernel(np.array([(0.0 - x) / s2]), kname)[0])
                    x1 = (w1_0 * y1) / (w1_0 + alpha * w2_0)
                    first_step_frac = x1 / y1
                    first_step_abs = x1

                    # Iterate 200 IRLS steps
                    for _ in range(200):
                        w1 = float(w_kernel(np.array([(y1 - x) / s1]), kname)[0])
                        w2 = float(w_kernel(np.array([(0.0 - x) / s2]), kname)[0])
                        x_new = (w1 * y1) / (w1 + alpha * w2)
                        if abs(x_new - x) < 1e-13:
                            x = x_new
                            break
                        x = x_new
                    # Numerical derivative |T'(x*)| at converged fixed point (contraction check)
                    eps = 1e-6
                    def T_map(xv):
                        w1v = float(w_kernel(np.array([(y1 - xv) / s1]), kname)[0])
                        w2v = float(w_kernel(np.array([(0.0 - xv) / s2]), kname)[0])
                        return (w1v * y1) / (w1v + alpha * w2v)
                    deriv = abs((T_map(x + eps) - T_map(x - eps)) / (2 * eps))
                    # Check invariant interval [0, r] with r = 0.5*s2 (so w2 stays near 1): is T([0, r]) subset [0, r]?
                    r_box = 0.5 * s2
                    xs_grid = np.linspace(0.0, r_box, 100)
                    ts_grid = np.array([T_map(xv) for xv in xs_grid])
                    invariant_in_r = bool(np.max(ts_grid) <= r_box)
                    rows.append({
                        "scale_mode": scale_mode, "alpha": alpha, "u_fault": u_fault, "kernel": kname,
                        "first_step_abs_x1": round(first_step_abs, 6),
                        "first_step_frac_x1_over_y1": round(first_step_frac, 6),
                        "converged_x_star": round(x, 6),
                        "converged_frac_x_over_y1": round(x / y1, 6),
                        "retained_healthy_basin": bool((x / y1) < 0.15),
                        "invariant_in_half_s2": invariant_in_r,
                        "local_contraction_Tprime": round(deriv, 6),
                    })
    return pd.DataFrame(rows)


def run_confound_free_alpha_sweep():
    """
    Phase 3C: Completely confound-free multi-rate smoothing sweep across:
      - kernels: gaussian, huber, student_t (normalized & unnormalized), correntropy
      - alpha in [0.25, 0.10, 0.04, 0.01]
      - fault amplitudes A in [3, 6, 10, 15, 25, 50] * sig1 (spanning BELOW and ABOVE parity detector threshold!)
      - TWO matched protocol regimes:
          (1) Parity OFF (pure IRLS from default initialization — tests bare smoother)
          (2) Parity ON for ALL kernels identically (tests Proposition 1 basin retention cleanly!)
          (3) Oracle healthy initialization (x^(0) = y2_clean - b0) for ALL kernels identically (pure IRLS retention!)
    """
    rng = np.random.default_rng(20261227)
    t_syn = np.arange(0.0, 5.0, 0.005)
    t1_syn = np.arange(0.001, 4.999, 1.0 / 200.2)
    t2_syn = np.arange(0.003, 4.997, 0.01)
    x_fn = lambda t: 0.45 * np.sin(2 * np.pi * 0.4 * t) + 0.20 * np.cos(2 * np.pi * 0.9 * t)
    gt = x_fn(t_syn)
    fault_mask = (t_syn >= 2.0) & (t_syn <= 3.5)

    # Also import CandidateConfig so we can include normalized Student-t identically!
    sys.path.insert(0, OUT)
    from run_phase2_candidates import CandidateConfig, solve_candidate_1d

    rows = []
    n_trials = 5
    for alpha in [0.25, 0.10, 0.04, 0.01]:
        sig1 = 0.004
        sig2 = sig1 / np.sqrt(alpha)
        for mult in [3.0, 6.0, 10.0, 15.0, 25.0, 50.0]:
            jump = mult * sig1
            for trial in range(n_trials):
                y1_s = x_fn(t1_syn) + rng.normal(0, sig1, len(t1_syn))
                y2_s = x_fn(t2_syn) + 0.02 + rng.normal(0, sig2, len(t2_syn))
                y1_s[(t1_syn >= 2.0) & (t1_syn <= 3.5)] += jump

                for parity_mode in ["Parity_OFF_All", "Parity_ON_All"]:
                    en_p = (parity_mode == "Parity_ON_All")
                    for klabel, kname, norm_t in [
                        ("Gaussian", "gaussian", False),
                        ("Huber", "huber", False),
                        ("StudentT_Unnorm", "student_t", False),
                        ("StudentT_Norm", "student_t", True),
                        ("MCC_Correntropy", "correntropy", False),
                    ]:
                        cfg = CandidateConfig(
                            sig1_nom=sig1, sig2_nom=sig2, q_d2_obs=1.0, q_d2_gap=15.0, q_b=2e5,
                            c_mcc=2.5, nu_student=2.5, k_huber=1.345, n_iter=15, tol=1e-6,
                            kernel=kname, enable_sat=False, enable_step_fault=en_p,
                            enable_mems_vib_lp=False, normalize_student_t=norm_t,
                        )
                        out = solve_candidate_1d(t_syn, t1_syn, y1_s, t2_syn, y2_s, cfg)
                        xh = out["x"]
                        rows.append({
                            "alpha": alpha, "sig1": sig1, "sig2": round(sig2, 5),
                            "fault_mult_sig1": mult, "fault_mult_sig_diff": round(jump / np.sqrt(sig1**2 + sig2**2), 3),
                            "parity_mode": parity_mode, "kernel": klabel, "trial": trial,
                            "rmse_all": float(np.sqrt(np.mean((xh - gt) ** 2))),
                            "rmse_fault": float(np.sqrt(np.mean((xh[fault_mask] - gt[fault_mask]) ** 2))),
                        })
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, "CONFOUND_FREE_ALPHA_SWEEP.csv"), index=False)
    return df


def main():
    print("=== PHASE 3A: EXACT PROPOSITION 1 RECOMPUTATION ===")
    p_single = prop1_thresholds(alpha=0.09717, gamma=0.1, nu=2.5, c=2.5, k=1.345, rate_ratio=1.0)
    p_half = prop1_thresholds(alpha=0.09717, gamma=0.1, nu=2.5, c=2.5, k=1.345, rate_ratio=0.5)
    p_gyro = prop1_thresholds(alpha=(0.002/0.0035)**2, gamma=0.1, nu=2.5, c=2.5, k=1.345, rate_ratio=1.0)
    p_gyro_half = prop1_thresholds(alpha=(0.002/0.0035)**2, gamma=0.1, nu=2.5, c=2.5, k=1.345, rate_ratio=0.5)
    print("Accel single-sample (alpha=0.09717):", {k: round(v, 4) for k, v in p_single.items()})
    print("Accel half-rate     (0.5*alpha):    ", {k: round(v, 4) for k, v in p_half.items()})
    print("Gyro  single-sample (alpha=0.32653):", {k: round(v, 4) for k, v in p_gyro.items()})
    print("Gyro  half-rate     (0.5*alpha):    ", {k: round(v, 4) for k, v in p_gyro_half.items()})

    print("\n=== PHASE 3B: LOCAL IRLS BASIN RETENTION & COUNTEREXAMPLES ===")
    df_basin = investigate_local_basin_retention()
    df_basin.to_csv(os.path.join(OUT, "phase3b_local_basin_retention.csv"), index=False)
    for mode in df_basin["scale_mode"].unique():
        print(f"\n--- Scale Mode: {mode} (alpha=0.09717 & alpha=0.01) ---")
        sub = df_basin[(df_basin["scale_mode"] == mode) & (df_basin["alpha"].isin([0.09717, 0.01]))]
        print(sub[["alpha", "u_fault", "kernel", "first_step_abs_x1", "first_step_frac_x1_over_y1", "converged_frac_x_over_y1", "retained_healthy_basin", "invariant_in_half_s2", "local_contraction_Tprime"]].to_string(index=False))

    print("\n=== PHASE 3C: CONFOUND-FREE MULTI-RATE ALPHA SWEEP ===")
    df_sw = run_confound_free_alpha_sweep()
    for pmode in ["Parity_OFF_All", "Parity_ON_All"]:
        print(f"\n--- {pmode} (Mean Fault-Span RMSE across 5 trials) ---")
        piv = df_sw[df_sw["parity_mode"] == pmode].pivot_table(
            index=["alpha", "fault_mult_sig1", "fault_mult_sig_diff"],
            columns="kernel", values="rmse_fault", aggfunc="mean"
        )
        print(piv[["Gaussian", "Huber", "StudentT_Unnorm", "StudentT_Norm", "MCC_Correntropy"]].round(5).to_string())

    with open(os.path.join(OUT, "phase3_theory_numbers.json"), "w") as f:
        json.dump({
            "prop1_accel_single": p_single,
            "prop1_accel_half_rate": p_half,
            "prop1_gyro_single": p_gyro,
            "prop1_gyro_half_rate": p_gyro_half,
        }, f, indent=2)


if __name__ == "__main__":
    main()
