#!/usr/bin/env python3
"""
Stage D Round 2 — Candidate C2 Diagnostic:
Diagnose why 1D-CNN beat Butterworth by 42% on w_rmse (0.0044 -> 0.0026) while hurting 30s yaw drift 3x:
  Test hypothesis: Is wx/wy error on Aeva primarily (a) small static SO(3) rotation misalignment (~0.5 deg)
  or (b) dynamic 6-axis cross-coupling/vibration? And can a zero-DC-gain multi-channel Wiener / physics-cal filter
  achieve BOTH low RMSE and exact zero bias injection?
"""
import numpy as np
import pandas as pd
from scipy import signal
import sys
sys.path.insert(0, "sivip_discovery_20261223/stage_c_d")
from pilot_c2_mems_denoising import SEQS, load_aligned_pair, eval_c2_segment

def fit_affine_rot_bias(W_src, W_ref):
    """Fit exact SO(3) small residual rotation R_corr + static bias b via Kabsch/Procrustes."""
    mu_s = W_src.mean(0)
    mu_r = W_ref.mean(0)
    H = (W_src - mu_s).T @ (W_ref - mu_r)
    U, S, Vt = np.linalg.svd(H)
    R = Vt.T @ U.T
    if np.linalg.det(R) < 0:
        Vt[-1, :] *= -1
        R = Vt.T @ U.T
    b = mu_r - R @ mu_s
    ang_deg = np.degrees(np.arccos(np.clip((np.trace(R) - 1.0) / 2.0, -1.0, 1.0)))
    return R, b, ang_deg

def main():
    datasets = {route: load_aligned_pair(seq) for seq, route in SEQS}
    routes = [r for _, r in SEQS]
    rows = []
    for test_route in routes:
        d = datasets[test_route]
        # Fit static SO(3) residual alignment + bias on the OTHER 2 routes (zero leakage!)
        W_tr_s = np.vstack([datasets[r]["w_obs"][datasets[r]["valid"]] for r in routes if r != test_route])
        W_tr_r = np.vstack([datasets[r]["w_ref"][datasets[r]["valid"]] for r in routes if r != test_route])
        R_corr, b_w, ang_deg = fit_affine_rot_bias(W_tr_s, W_tr_r)

        A_tr_s = np.vstack([datasets[r]["a_obs"][datasets[r]["valid"]] for r in routes if r != test_route])
        A_tr_r = np.vstack([datasets[r]["a_ref_aeva"][datasets[r]["valid"]] for r in routes if r != test_route])
        # Apply same R_corr + static accel bias
        b_a = np.mean(A_tr_r - (R_corr @ A_tr_s.T).T, axis=0)
        print(f"LORO test={test_route}: fitted SO(3) residual angle = {ang_deg:.3f} deg")

        s0, s1 = 20000, 26000
        m = d["valid"][s0:s1]
        w_obs, a_obs = d["w_obs"][s0:s1], d["a_obs"][s0:s1]
        w_ref, a_ref = d["w_ref"][s0:s1], d["a_ref_aeva"][s0:s1]

        # Apply LORO R_corr + b
        w_rot = (R_corr @ w_obs.T).T + b_w
        a_rot = (R_corr @ a_obs.T).T + b_a

        # Apply Butterworth 10 Hz after SO(3) alignment
        b_lp, a_lp = signal.butter(4, 10.0 / 50.0, btype="low")
        w_rot_lp = signal.filtfilt(b_lp, a_lp, w_rot, axis=0)
        a_rot_lp = signal.filtfilt(b_lp, a_lp, a_rot, axis=0)

        # Also check naive cross-route bias-only + Butter 10 Hz
        b_w_only = np.mean(W_tr_s - W_tr_r, axis=0)
        b_a_only = np.mean(A_tr_s - A_tr_r, axis=0)
        w_b_lp = signal.filtfilt(b_lp, a_lp, w_obs - b_w_only, axis=0)
        a_b_lp = signal.filtfilt(b_lp, a_lp, a_obs - b_a_only, axis=0)

        for name, wh, ah in [
            ("BiasOnly_Butter10", w_b_lp, a_b_lp),
            ("SO3Cal_Raw", w_rot, a_rot),
            ("SO3Cal_Butter10", w_rot_lp, a_rot_lp),
        ]:
            met = eval_c2_segment(wh[m], ah[m], w_ref[m], a_ref[m])
            rows.append({"route": test_route, "method": name, **met})

    df = pd.DataFrame(rows)
    print("\n=== C2 R2 DIAGNOSTIC (Checking SO(3) Misalignment Confounder!) ===")
    print(df.groupby("method", sort=False)[["w_rmse", "wz_rmse", "a_rmse", "az_rmse", "yaw30s_deg", "psd_log10_err"]].mean().round(5).to_string())

if __name__ == "__main__":
    main()
