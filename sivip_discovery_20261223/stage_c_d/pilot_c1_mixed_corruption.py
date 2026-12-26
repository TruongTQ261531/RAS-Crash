#!/usr/bin/env python3
"""
Stage C Pilot C1 — Baseline-First Screening for Joint Mixed-Corruption Automotive IMU Restoration.
Evaluates strong classical + modern baselines vs. proposed Saturation-Constrained Heavy-Tailed
Kinematic Smoother (SC-HTKS, with outlier-tolerant slack for rail-clipped impulses) on real
high-dynamic dev Boreas-RT DMU41 windows across Regional, Suburbs, and Industrial.
"""
import os, json, time
import numpy as np
import pandas as pd
from scipy import sparse, signal
from scipy.sparse.linalg import splu
from scipy.fft import dct, idct

CACHE = "sivip_discovery_20261223/raw_cache"
SEQS = [
    ("boreas-2024-12-03-13-13", "Regional"),
    ("boreas-2024-12-05-14-25", "Suburbs"),
    ("boreas-2024-12-23-17-01", "Industrial"),
]

# ---------- Helpers ----------
def load_dmu_applanix_frame(seq):
    base = os.path.join(CACHE, seq)
    dmu = pd.read_csv(os.path.join(base, "imu/dmu_imu.csv"))
    T_app_dmu = np.loadtxt(os.path.join(base, "calib/T_applanix_dmu.txt")).reshape(4, 4)
    R = T_app_dmu[:3, :3]
    t = dmu["time"].to_numpy(dtype=np.float64) * 1e-9
    w = (R @ dmu[["wx", "wy", "wz"]].to_numpy(dtype=np.float64).T).T
    a = (R @ dmu[["ax", "ay", "az"]].to_numpy(dtype=np.float64).T).T
    # Subtract static gravity mean from az to get dynamic vertical accel
    a_dyn = a.copy()
    a_dyn[:, 2] -= np.median(a[:, 2])
    return t, w, a_dyn

def select_dynamic_windows(t, w, a_dyn, win_len=1000, n_win=6, min_sep=2000):
    """Deterministically select non-overlapping gap-free 5s windows with strong real vehicle excitation."""
    dt = np.diff(t)
    # Valid window: max dt <= 0.008 s (no real dropouts inside the clean ground-truth window)
    bad = np.zeros(len(t), dtype=bool)
    bad[:-1] |= (dt > 0.008)
    bad[1:] |= (dt > 0.008)
    bad_cs = np.concatenate([[0], np.cumsum(bad)])

    step = 200
    cands = []
    for s in range(500, len(t) - win_len - 500, step):
        if bad_cs[s + win_len] - bad_cs[s] > 0:
            continue
        # Score by peak lateral/longitudinal accel + yaw rate excitation
        ax_p = np.max(np.abs(a_dyn[s:s+win_len, 0]))
        ay_p = np.max(np.abs(a_dyn[s:s+win_len, 1]))
        wz_p = np.max(np.abs(w[s:s+win_len, 2]))
        score = ax_p / 3.0 + ay_p / 2.5 + wz_p / 0.35
        cands.append((score, s))
    cands.sort(reverse=True)
    chosen = []
    for sc, s in cands:
        if all(abs(s - c) >= min_sep for c in chosen):
            chosen.append(s)
            if len(chosen) >= n_win:
                break
    return sorted(chosen)

def build_diff_matrix(n, order):
    if order == 2:
        diags = [np.ones(n - 2), -2.0 * np.ones(n - 2), np.ones(n - 2)]
        return sparse.diags(diags, [0, 1, 2], shape=(n - 2, n), format="csc")
    elif order == 3:
        diags = [-np.ones(n - 3), 3.0 * np.ones(n - 3), -3.0 * np.ones(n - 3), np.ones(n - 3)]
        return sparse.diags(diags, [0, 1, 2, 3], shape=(n - 3, n), format="csc")
    raise ValueError(order)

def corrupt_signal(x, tau, sigma_n, impulse_prob, impulse_scale, dropout_len, rng):
    """Apply realistic automotive mixed corruption: AWGN + impulses + hard rail clipping + burst dropout."""
    n = len(x)
    noise = rng.normal(0.0, sigma_n, size=n)
    # Sparse heavy-tailed impulses (both positive & negative; some will naturally saturate the rail!)
    imp_mask = rng.random(n) < impulse_prob
    imp = np.zeros(n)
    if np.any(imp_mask):
        signs = rng.choice([-1.0, 1.0], size=np.sum(imp_mask))
        mags = rng.uniform(0.6, 1.8, size=np.sum(imp_mask)) * impulse_scale
        imp[imp_mask] = signs * mags

    y_preclip = x + noise + imp
    y = np.clip(y_preclip, -tau, tau)

    # Burst dropout placed in interior [0.2n, 0.8n]
    miss_mask = np.zeros(n, dtype=bool)
    if dropout_len > 0:
        # Place dropout away from extreme ends
        start = int(rng.integers(int(0.2 * n), int(0.8 * n - dropout_len)))
        miss_mask[start:start + dropout_len] = True
        y[miss_mask] = np.nan

    # Detectable clipping rail flags (strictly from observed y and known sensor spec tau!)
    tol = 1e-6 * tau
    clip_pos = (~miss_mask) & (y >= tau - tol)
    clip_neg = (~miss_mask) & (y <= -tau + tol)
    unc_mask = (~miss_mask) & (~clip_pos) & (~clip_neg)

    # Ground-truth tags for diagnostic metrics ONLY (never given to algorithms!)
    true_sat = (~miss_mask) & (np.abs(x) >= tau)
    return {
        "y": y, "tau": tau, "sigma_n": sigma_n,
        "miss_mask": miss_mask, "clip_pos": clip_pos, "clip_neg": clip_neg, "unc_mask": unc_mask,
        "imp_mask_gt": imp_mask & (~miss_mask), "true_sat_gt": true_sat,
    }

# ---------- Baselines ----------
def b0_linear(c):
    y = c["y"].copy()
    n = len(y)
    idx = np.arange(n)
    obs = ~c["miss_mask"]
    return np.interp(idx, idx[obs], y[obs])

def b1_hampel_sg(c):
    x0 = b0_linear(c)
    # Hampel median replacement on observed samples
    k = 7
    med = signal.medfilt(x0, kernel_size=2 * k + 1)
    mad = signal.medfilt(np.abs(x0 - med), kernel_size=2 * k + 1) * 1.4826 + 1e-6
    out = np.abs(x0 - med) > 3.0 * mad
    x1 = x0.copy()
    x1[out] = med[out]
    # Re-interpolate over dropout + outliers
    bad = c["miss_mask"] | out
    idx = np.arange(len(x1))
    if np.sum(~bad) > 4:
        x1 = np.interp(idx, idx[~bad], x1[~bad])
    return signal.savgol_filter(x1, window_length=21, polyorder=3)

def b2_cubic_spline_robust(c):
    from scipy.interpolate import CubicSpline
    x0 = b0_linear(c)
    med = signal.medfilt(x0, kernel_size=15)
    mad = np.median(np.abs(x0 - med)) * 1.4826 + 1e-6
    bad = c["miss_mask"] | (np.abs(x0 - med) > 4.0 * mad)
    idx = np.arange(len(x0))
    good = ~bad
    if np.sum(good) < 4:
        return x0
    cs = CubicSpline(idx[good], x0[good], bc_type="natural")
    return cs(idx)

def _solve_weighted_smooth(y, w_obs, D2, D3, lam2, lam3):
    """Exact O(T) banded Cholesky/LU solve of (diag(w) + lam2 D2^T D2 + lam3 D3^T D3) x = w*y."""
    n = len(y)
    A = sparse.diags(w_obs, 0, shape=(n, n), format="csc") + lam2 * (D2.T @ D2) + lam3 * (D3.T @ D3)
    rhs = w_obs * np.nan_to_num(y, nan=0.0)
    return sparse.linalg.spsolve(A, rhs)

def b3_standard_rts(c, D2, D3, lam2=80.0, lam3=400.0):
    """Equivalent batch MAP form of Gaussian kinematic RTS smoother (exact equivalence per Aravkin 2017)."""
    w = (~c["miss_mask"]).astype(np.float64) / (c["sigma_n"] ** 2 + 1e-8)
    # Normalize weights relative to sigma_n^2 -> scale-invariant smoothness
    w = (~c["miss_mask"]).astype(np.float64)
    return _solve_weighted_smooth(c["y"], w, D2, D3, lam2, lam3)

def b4a_student_t_rts(c, D2, D3, lam2=80.0, lam3=400.0, nu=2.5, n_iter=15, mask_clipped=False):
    """Huang et al. (IEEE TAES 2020) / Aravkin (2017) Student-t robust RTS smoother via IRLS."""
    y = np.nan_to_num(c["y"], nan=0.0)
    obs = c["unc_mask"] if mask_clipped else (~c["miss_mask"])
    # Initialize from median-filtered linear interpolation so impulses don't bias initial scale
    x = signal.medfilt(b0_linear(c), kernel_size=11)
    scale2 = max(c["sigma_n"] ** 2, 1e-6)
    for _ in range(n_iter):
        r = y - x
        # Student-t IRLS weight: (nu + 1) / (nu + r^2 / scale2)
        w = np.where(obs, (nu + 1.0) / (nu + (r ** 2) / scale2), 0.0)
        x = _solve_weighted_smooth(y, w, D2, D3, lam2, lam3)
    return x

def b5_consistent_qp_declip(c, D2, D3, lam2=80.0, lam3=400.0, n_iter=80):
    """Consistent convex QP declipper (hard rail inequality, quadratic unclipped fidelity -> vulnerable to impulses)."""
    n = len(c["y"])
    y = np.nan_to_num(c["y"], nan=0.0)
    tau = c["tau"]
    unc = c["unc_mask"].astype(np.float64)
    cp = c["clip_pos"]
    cn = c["clip_neg"]
    rho = 1.0
    P = lam2 * (D2.T @ D2) + lam3 * (D3.T @ D3)
    A = sparse.diags(unc + rho * (cp | cn).astype(np.float64), 0, shape=(n, n), format="csc") + P
    lu = splu(A)
    x = b0_linear(c)
    z = x.copy()
    u = np.zeros(n)
    for _ in range(n_iter):
        rhs = unc * y + rho * (cp | cn) * (z - u)
        x = lu.solve(rhs)
        v = x + u
        z = v.copy()
        z[cp] = np.maximum(v[cp], tau)
        z[cn] = np.minimum(v[cn], -tau)
        u = u + (x - z)
        u[~(cp | cn)] = 0.0
    return x

def b6_dct_admm_declip(c, n_iter=80):
    """Zaviska et al. (2021) style consistent sparse-DCT ADMM declipper (hard rail + L1 in DCT domain)."""
    n = len(c["y"])
    y = np.nan_to_num(c["y"], nan=0.0)
    tau = c["tau"]
    unc = c["unc_mask"]
    cp = c["clip_pos"]
    cn = c["clip_neg"]
    # ADMM: min ||alpha||_1 s.t. x = idct(alpha), x in Gamma (softly on unc with noise sigma, hard on rail)
    # Use orthogonal DCT-II: D^T D = I
    lam = 0.02 * tau
    rho = 1.0
    x = b0_linear(c)
    z = dct(x, norm="ortho")
    u = np.zeros(n)
    sigma2 = c["sigma_n"] ** 2 + 1e-6
    w_unc = 1.0 / (1.0 + rho * sigma2)
    for _ in range(n_iter):
        # x-update: min (1/2sigma^2)||M_unc(x-y)||^2 + (rho/2)||x - idct(z-u)||^2 s.t. rail inequalities
        v = idct(z - u, norm="ortho")
        x = v.copy()
        x[unc] = (y[unc] / sigma2 + rho * v[unc]) / (1.0 / sigma2 + rho)
        x[cp] = np.maximum(v[cp], tau)
        x[cn] = np.minimum(v[cn], -tau)
        # z-update: soft-thresholding in DCT domain
        dx = dct(x, norm="ortho") + u
        z = np.sign(dx) * np.maximum(np.abs(dx) - lam / rho, 0.0)
        u = u + (dct(x, norm="ortho") - z)
    return x

# ---------- Proposed Method: SC-HTKS (Saturation-Constrained Heavy-Tailed Kinematic Smoother) ----------
def proposed_sc_htks(c, D2, D3, lam2=80.0, lam3=400.0, nu=2.5, n_outer=6, n_admm=25):
    """
    Saturation-Constrained Heavy-Tailed Kinematic Smoother (SC-HTKS):
    Jointly solves:
      - Unclipped observations: Student-t IRLS (suppresses unflagged impulsive shocks)
      - Clipped observations (y >= +tau or y <= -tau): Outlier-tolerant one-sided rail constraint!
        Specifically, minimizes sum_{t in Omega_+} rho_sat(max(0, tau - x_t)) where rho_sat is a
        Huber/Student-t bounded one-sided penalty (via slack z_t >= 0 with sparse/heavy-tailed penalty).
        -> True physical saturation peaks (multi-sample smooth dwell) enforce x_t >= tau and reconstruct overshoot!
        -> Isolated rail-clipped impulsive spikes are automatically absorbed by the slack and rejected!
      - Burst dropouts: exact zero observation weight, bridged via continuous-curvature D2/D3 kinematic prior.
    """
    n = len(c["y"])
    y = np.nan_to_num(c["y"], nan=0.0)
    tau = c["tau"]
    unc = c["unc_mask"]
    cp = c["clip_pos"]
    cn = c["clip_neg"]
    sat = cp | cn
    scale2 = max(c["sigma_n"] ** 2, 1e-6)
    P = lam2 * (D2.T @ D2) + lam3 * (D3.T @ D3)

    # Robust initialization (median-filtered linear interp)
    x = signal.medfilt(b0_linear(c), kernel_size=11)

    # Pre-initialize saturation confidence weights w_sat in (0, 1]
    # Note: Even an isolated 1-sample spike on the rail starts with w_sat=1 and gets naturally
    # downweighted by the heavy-tailed one-sided residual max(0, tau - x_t)!
    w_unc = np.where(unc, 1.0, 0.0)
    w_sat = np.where(sat, 1.0, 0.0)

    # Margin for noise around saturation threshold
    tau_eff = tau - 0.5 * c["sigma_n"]

    for outer in range(n_outer):
        # 1. Update Student-t precision weights on unclipped samples
        r_unc = y - x
        w_unc = np.where(unc, (nu + 1.0) / (nu + (r_unc ** 2) / scale2), 0.0)

        # 2. Update heavy-tailed one-sided precision weights on clipped samples:
        #    If x_t >= tau_eff on cp, violation = 0 (weight stays high so rail support stays active).
        #    If a rail-clipped impulse sits far from the smooth trajectory (tau_eff - x_t >> sigma),
        #    its one-sided violation is huge ONLY if isolated; wait — for a true saturation peak
        #    initially flattened by median init, tau_eff - x_t is small (~0 at first!) because medfilt
        #    already sits near +tau! Whereas for an isolated rail-clipped spike, medfilt sits near 0
        #    so tau_eff - x_t is HUGE right from iteration 0!
        viol = np.zeros(n)
        viol[cp] = np.maximum(0.0, tau_eff - x[cp])
        viol[cn] = np.maximum(0.0, x[cn] - (-tau_eff))
        # Redescending Student-t weight on one-sided rail violation:
        # Scale = 2.0 * sigma_n (or 0.15 * tau) so genuine saturation (which enters rail smoothly,
        # viol ~ 0 near boundary) keeps weight ~1.0 while isolated rail-clipped spikes (viol >> 0.3*tau)
        # get crushed to ~0!
        sat_scale2 = max((0.15 * tau) ** 2, 4.0 * scale2)
        w_sat = np.where(sat, (nu + 1.0) / (nu + (viol ** 2) / sat_scale2), 0.0)

        # 3. Inner ADMM solving convex subproblem:
        #    min_x 0.5 sum w_unc (x - y)^2 + 0.5 sum w_sat_eff * hinge(x)^2 + 0.5 x^T P x
        #    Split z = x on sat indices:
        #      z-step: min 0.5*rho*(z - v)^2 + 0.5*w_sat*gamma*max(0, tau_eff - z)^2 (for cp)
        #              which has an EXACT closed-form proximal operator!
        gamma = 25.0  # strong penalty when w_sat ~ 1, soft/ignored when w_sat ~ 0
        rho = 5.0
        A = sparse.diags(w_unc + rho * sat.astype(np.float64), 0, shape=(n, n), format="csc") + P
        lu = splu(A)
        z = x.copy()
        u = np.zeros(n)
        for _ in range(n_admm):
            rhs = w_unc * y + rho * sat * (z - u)
            x = lu.solve(rhs)
            v = x + u
            z = v.copy()
            # Closed-form prox for cp: if v < tau_eff, pull toward tau_eff with weight gamma*w_sat
            a_cp = gamma * w_sat[cp]
            z[cp] = np.where(v[cp] < tau_eff, (rho * v[cp] + a_cp * tau_eff) / (rho + a_cp), v[cp])
            # Closed-form prox for cn: if v > -tau_eff, pull toward -tau_eff with weight gamma*w_sat
            a_cn = gamma * w_sat[cn]
            z[cn] = np.where(v[cn] > -tau_eff, (rho * v[cn] - a_cn * tau_eff) / (rho + a_cn), v[cn])
            u = u + (x - z)
            u[~sat] = 0.0
    return x

# ---------- Evaluation ----------
def eval_metrics(x_hat, x_true, c, dt=1.0/200.2):
    err = x_hat - x_true
    rmse = float(np.sqrt(np.mean(err ** 2)))
    mae = float(np.mean(np.abs(err)))
    # Clipped-region RMSE (only where true signal exceeded rail!)
    sat_gt = c["true_sat_gt"]
    sat_rmse = float(np.sqrt(np.mean(err[sat_gt] ** 2))) if np.any(sat_gt) else np.nan
    # Peak restoration error (on max |x_true|)
    peak_err = float(abs(np.max(np.abs(x_hat)) - np.max(np.abs(x_true))))
    # Dropout-region RMSE
    miss = c["miss_mask"]
    miss_rmse = float(np.sqrt(np.mean(err[miss] ** 2))) if np.any(miss) else np.nan
    # Open-loop integral error (velocity increment delta-v or angle increment delta-theta over 5s window!)
    int_true = np.cumsum(x_true) * dt
    int_hat = np.cumsum(x_hat) * dt
    int_rmse = float(np.sqrt(np.mean((int_hat - int_true) ** 2)))
    return {
        "rmse": rmse, "mae": mae, "sat_rmse": sat_rmse,
        "peak_err": peak_err, "miss_rmse": miss_rmse, "int_rmse": int_rmse,
    }

def main():
    n = 1000
    D2 = build_diff_matrix(n, 2)
    D3 = build_diff_matrix(n, 3)

    # Collect 18 high-dynamic dev windows (6 per route)
    windows = []
    for seq, route in SEQS:
        t, w, a_dyn = load_dmu_applanix_frame(seq)
        starts = select_dynamic_windows(t, w, a_dyn, win_len=n, n_win=6, min_sep=2000)
        for wi, s in enumerate(starts):
            # Test on 3 axes with rich dynamics: ax (longitudinal), ay (lateral), wz (yaw rate)
            windows.append({
                "seq": seq, "route": route, "win_id": f"{route[:3]}_{wi}",
                "ax": a_dyn[s:s+n, 0], "ay": a_dyn[s:s+n, 1], "wz": w[s:s+n, 2],
            })
    print(f"Selected {len(windows)} non-overlapping high-dynamic 5s dev windows across 3 routes.")

    # Regimes: realistic automotive mixed corruption (applied to ax, ay, wz with axis-appropriate scales)
    # Note: rail tau chosen so genuine peaks clip on high-dynamic windows (e.g., 55% of window peak,
    # bounded below by realistic automotive threshold, OR fixed physical rail: 2.0 m/s^2 for accel, 0.25 rad/s for wz)
    regimes = [
        {"name": "M1_ModMixed", "tau_a": 2.0, "tau_w": 0.25, "sig_a": 0.08, "sig_w": 0.005, "p_imp": 0.015, "imp_a": 4.0, "imp_w": 0.35, "drop": 40},
        {"name": "M2_SevMixed", "tau_a": 1.5, "tau_w": 0.18, "sig_a": 0.12, "sig_w": 0.008, "p_imp": 0.030, "imp_a": 5.0, "imp_w": 0.45, "drop": 60},
        {"name": "M3_ClipNoiseOnly", "tau_a": 1.8, "tau_w": 0.20, "sig_a": 0.08, "sig_w": 0.005, "p_imp": 0.0, "imp_a": 0.0, "imp_w": 0.0, "drop": 0},
        {"name": "M4_ImpDropOnly", "tau_a": 99.0, "tau_w": 99.0, "sig_a": 0.08, "sig_w": 0.005, "p_imp": 0.025, "imp_a": 4.5, "imp_w": 0.40, "drop": 50},
    ]

    methods = [
        ("B0_Linear", lambda c: b0_linear(c)),
        ("B1_Hampel_SG", lambda c: b1_hampel_sg(c)),
        ("B2_CubicSpline", lambda c: b2_cubic_spline_robust(c)),
        ("B3_Standard_RTS", lambda c: b3_standard_rts(c, D2, D3)),
        ("B4a_StudentT_RTS_Raw", lambda c: b4a_student_t_rts(c, D2, D3, mask_clipped=False)),
        ("B4b_StudentT_RTS_ClipMask", lambda c: b4a_student_t_rts(c, D2, D3, mask_clipped=True)),
        ("B5_Consistent_QP_Declip", lambda c: b5_consistent_qp_declip(c, D2, D3)),
        ("B6_DCT_ADMM_Declip", lambda c: b6_dct_admm_declip(c)),
        ("P_C1_SC_HTKS", lambda c: proposed_sc_htks(c, D2, D3)),
    ]

    rows = []
    rng = np.random.default_rng(20261223)
    for reg in regimes:
        for wobj in windows:
            for ch in ["ax", "ay", "wz"]:
                x_true = wobj[ch]
                is_w = (ch == "wz")
                tau = reg["tau_w"] if is_w else reg["tau_a"]
                sig = reg["sig_w"] if is_w else reg["sig_a"]
                imp_sc = reg["imp_w"] if is_w else reg["imp_a"]
                c = corrupt_signal(x_true, tau, sig, reg["p_imp"], imp_sc, reg["drop"], rng)
                sat_frac = float(np.mean(c["true_sat_gt"]))
                for mname, mfn in methods:
                    t0 = time.perf_counter()
                    x_hat = mfn(c)
                    rt_ms = (time.perf_counter() - t0) * 1000.0
                    met = eval_metrics(x_hat, x_true, c)
                    rows.append({
                        "regime": reg["name"], "route": wobj["route"], "win_id": wobj["win_id"],
                        "channel": ch, "sat_frac": sat_frac, "method": mname,
                        "runtime_ms": rt_ms, **met,
                    })

    df = pd.DataFrame(rows)
    out_csv = "sivip_discovery_20261223/stage_c_d/pilot_c1_results.csv"
    df.to_csv(out_csv, index=False)

    # Print crisp summary tables for Accel (ax+ay) and Gyro (wz)
    for ch_grp, ch_list in [("ACCEL (ax, ay) [m/s^2]", ["ax", "ay"]), ("GYRO (wz) [rad/s]", ["wz"])]:
        print(f"\n================ PILOT C1 SUMMARY: {ch_grp} ================")
        sub = df[df["channel"].isin(ch_list)]
        for reg_name in [r["name"] for r in regimes]:
            sr = sub[sub["regime"] == reg_name]
            n_sat = int(sr[sr["method"] == "B0_Linear"]["sat_rmse"].notna().sum())
            print(f"\n--- Regime: {reg_name} (windows w/ true saturation: {n_sat}/{len(sr[sr['method']=='B0_Linear'])}) ---")
            agg = sr.groupby("method", sort=False).agg(
                rmse=("rmse", "mean"),
                sat_rmse=("sat_rmse", "mean"),
                peak_err=("peak_err", "mean"),
                miss_rmse=("miss_rmse", "mean"),
                int_rmse=("int_rmse", "mean"),
                rt_ms=("runtime_ms", "mean"),
            )
            print(agg.round(5).to_string())

if __name__ == "__main__":
    main()
