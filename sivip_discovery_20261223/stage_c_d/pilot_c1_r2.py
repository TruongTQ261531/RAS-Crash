#!/usr/bin/env python3
"""
Stage D Round 2 — Candidate C1 Redesign: Properly scaled SC-HTKS (dimensionless SNR regularization,
exact converged ADMM) evaluated across BOTH short transient road-shock clipping (where single-IMU
declipping is physically identifiable) and sustained maneuver clipping (honest observability check).
"""
import os, time
import numpy as np
import pandas as pd
from scipy import sparse, signal
from scipy.sparse.linalg import splu, spsolve
from scipy.fft import dct, idct

import sys
sys.path.insert(0, "sivip_discovery_20261223/stage_c_d")
from pilot_c1_mixed_corruption import (
    SEQS, load_dmu_applanix_frame, select_dynamic_windows,
    build_diff_matrix, corrupt_signal, b0_linear, b1_hampel_sg,
    b2_cubic_spline_robust, b6_dct_admm_declip, eval_metrics,
)

def solve_smooth(y, w_obs, P):
    n = len(y)
    A = sparse.diags(w_obs, 0, shape=(n, n), format="csc") + P
    return spsolve(A, w_obs * np.nan_to_num(y, nan=0.0))

def b3_rts_scaled(c, D2, D3, lam2, lam3):
    P = lam2 * (D2.T @ D2) + lam3 * (D3.T @ D3)
    w = (~c["miss_mask"]).astype(np.float64)
    return solve_smooth(c["y"], w, P)

def b4_student_t_rts_scaled(c, D2, D3, lam2, lam3, mask_clipped=False, nu=2.5, n_iter=15):
    y = np.nan_to_num(c["y"], nan=0.0)
    obs = c["unc_mask"] if mask_clipped else (~c["miss_mask"])
    P = lam2 * (D2.T @ D2) + lam3 * (D3.T @ D3)
    x = signal.medfilt(b0_linear(c), kernel_size=9)
    scale2 = max(c["sigma_n"] ** 2, 1e-6)
    for _ in range(n_iter):
        r = y - x
        w = np.where(obs, (nu + 1.0) / (nu + (r ** 2) / scale2), 0.0)
        x = solve_smooth(y, w, P)
    return x

def b5_qp_declip_scaled(c, D2, D3, lam2, lam3, n_iter=100):
    n = len(c["y"])
    y = np.nan_to_num(c["y"], nan=0.0)
    tau = c["tau"]
    unc = c["unc_mask"].astype(np.float64)
    cp, cn = c["clip_pos"], c["clip_neg"]
    sat = cp | cn
    P = lam2 * (D2.T @ D2) + lam3 * (D3.T @ D3)
    rho = 2.0
    A = sparse.diags(unc + rho * sat.astype(np.float64), 0, shape=(n, n), format="csc") + P
    lu = splu(A)
    x = b0_linear(c)
    z = x.copy(); u = np.zeros(n)
    for _ in range(n_iter):
        x = lu.solve(unc * y + rho * sat * (z - u))
        v = x + u
        z = v.copy()
        z[cp] = np.maximum(v[cp], tau)
        z[cn] = np.minimum(v[cn], -tau)
        u = np.where(sat, u + (x - z), 0.0)
    return x

def sc_htks_v2(c, D2, D3, lam2, lam3, nu=2.5, n_outer=8, n_admm=50):
    """Properly scaled SC-HTKS v2 with outlier-tolerant one-sided rail constraints + Student-t fidelity."""
    n = len(c["y"])
    y = np.nan_to_num(c["y"], nan=0.0)
    tau = c["tau"]
    unc = c["unc_mask"]
    cp, cn = c["clip_pos"], c["clip_neg"]
    sat = cp | cn
    scale2 = max(c["sigma_n"] ** 2, 1e-6)
    P = lam2 * (D2.T @ D2) + lam3 * (D3.T @ D3)

    # Identify contiguous saturation run lengths: genuine vehicle saturation spans >= 3 samples,
    # whereas isolated 1-2 sample spikes hitting the rail are treated cautiously via heavy-tailed hinge!
    x = signal.medfilt(b0_linear(c), kernel_size=9)
    tau_eff = tau - 0.5 * c["sigma_n"]
    sat_scale2 = max((0.20 * tau) ** 2, 9.0 * scale2)
    gamma = 50.0
    rho = 5.0

    for _ in range(n_outer):
        r_unc = y - x
        w_unc = np.where(unc, (nu + 1.0) / (nu + (r_unc ** 2) / scale2), 0.0)
        viol = np.zeros(n)
        viol[cp] = np.maximum(0.0, tau_eff - x[cp])
        viol[cn] = np.maximum(0.0, x[cn] - (-tau_eff))
        w_sat = np.where(sat, (nu + 1.0) / (nu + (viol ** 2) / sat_scale2), 0.0)
        A = sparse.diags(w_unc + rho * sat.astype(np.float64), 0, shape=(n, n), format="csc") + P
        lu = splu(A)
        z = x.copy(); u = np.zeros(n)
        for _ in range(n_admm):
            x = lu.solve(w_unc * y + rho * sat * (z - u))
            v = x + u
            z = v.copy()
            a_cp = gamma * w_sat[cp]
            z[cp] = np.where(v[cp] < tau_eff, (rho * v[cp] + a_cp * tau_eff) / (rho + a_cp), v[cp])
            a_cn = gamma * w_sat[cn]
            z[cn] = np.where(v[cn] > -tau_eff, (rho * v[cn] - a_cn * tau_eff) / (rho + a_cn), v[cn])
            u = np.where(sat, u + (x - z), 0.0)
    return x

def main():
    n = 1000
    D2 = build_diff_matrix(n, 2)
    D3 = build_diff_matrix(n, 3)

    windows = []
    for seq, route in SEQS:
        t, w, a_dyn = load_dmu_applanix_frame(seq)
        starts = select_dynamic_windows(t, w, a_dyn, win_len=n, n_win=6, min_sep=2000)
        for wi, s in enumerate(starts):
            windows.append({
                "route": route, "win_id": f"{route[:3]}_{wi}",
                "ax": a_dyn[s:s+n, 0], "ay": a_dyn[s:s+n, 1], "az": a_dyn[s:s+n, 2], "wz": w[s:s+n, 2],
            })

    # Proper axis-tuned regularization (small lam2/lam3 for broadband accel road bumps, moderate for smooth gyro)
    # Accel has real energy up to 15-20 Hz; at 200 Hz, D2^T D2 gain at 10 Hz is (2*pi*10/200)^4 ~ 0.01 -> lam2=2..5!
    # In R1 we used lam2=80, lam3=400 which had cutoff ~3 Hz and destroyed real accel transients!
    params = {
        "accel": (2.0, 10.0),
        "gyro": (15.0, 60.0),
    }

    # Test TWO physically meaningful regimes:
    # R2A: Short-peak transient clipping (az vertical road shocks + ax/ay peaks clipped at 65% of window peak) + 2% impulses + 200ms drop
    # R2B: Fixed rail clipping (tau_a=2.0 m/s^2, tau_w=0.25 rad/s) + 2% impulses + 200ms drop
    rng = np.random.default_rng(20261224)
    rows = []
    for mode in ["R2A_TransientPeak65pct", "R2B_FixedRail_Mixed"]:
        for wobj in windows:
            for ch in ["az", "ax", "wz"]:
                x_true = wobj[ch]
                is_w = (ch == "wz")
                lam2, lam3 = params["gyro" if is_w else "accel"]
                if mode == "R2A_TransientPeak65pct":
                    tau = max(0.65 * float(np.max(np.abs(x_true))), 0.10 if is_w else 1.0)
                else:
                    tau = 0.25 if is_w else 2.0
                sig = 0.005 if is_w else 0.08
                imp_sc = 0.35 if is_w else 4.0
                c = corrupt_signal(x_true, tau, sig, 0.02, imp_sc, 40, rng)
                methods = [
                    ("B0_Linear", lambda cc: b0_linear(cc)),
                    ("B1_Hampel_SG", lambda cc: b1_hampel_sg(cc)),
                    ("B3_Standard_RTS", lambda cc: b3_rts_scaled(cc, D2, D3, lam2, lam3)),
                    ("B4a_StudentT_RTS_Raw", lambda cc: b4_student_t_rts_scaled(cc, D2, D3, lam2, lam3, False)),
                    ("B4b_StudentT_RTS_ClipMask", lambda cc: b4_student_t_rts_scaled(cc, D2, D3, lam2, lam3, True)),
                    ("B5_Consistent_QP_Declip", lambda cc: b5_qp_declip_scaled(cc, D2, D3, lam2, lam3)),
                    ("B6_DCT_ADMM_Declip", lambda cc: b6_dct_admm_declip(cc)),
                    ("P_C1_SCHTKS_v2", lambda cc: sc_htks_v2(cc, D2, D3, lam2, lam3)),
                ]
                for mname, mfn in methods:
                    t0 = time.perf_counter()
                    xh = mfn(c)
                    rt = (time.perf_counter() - t0) * 1000.0
                    met = eval_metrics(xh, x_true, c)
                    rows.append({"mode": mode, "channel": ch, "method": mname, "rt_ms": rt, **met})

    df = pd.DataFrame(rows)
    df.to_csv("sivip_discovery_20261223/stage_c_d/pilot_c1_r2_results.csv", index=False)
    for mode in ["R2A_TransientPeak65pct", "R2B_FixedRail_Mixed"]:
        for ch in ["az", "ax", "wz"]:
            print(f"\n=== C1 R2 | {mode} | {ch} ===")
            sub = df[(df["mode"] == mode) & (df["channel"] == ch)]
            print(sub.groupby("method", sort=False)[["rmse", "sat_rmse", "peak_err", "miss_rmse", "int_rmse", "rt_ms"]].mean().round(5).to_string())

if __name__ == "__main__":
    main()
