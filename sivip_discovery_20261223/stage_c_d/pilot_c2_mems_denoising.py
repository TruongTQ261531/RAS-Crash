#!/usr/bin/env python3
"""
Stage C Pilot C2 — Baseline-First Screening for Real Low-Cost Automotive MEMS IMU Denoising
(Aeva InvenSense IAM-20680HP 100 Hz vs. Co-Mounted Tactical DMU41 200.2 Hz & Independent Applanix RTK-INS).
Evaluates real non-synthetic vehicle vibration + MEMS noise + bias drift across 3 dev routes.
"""
import os, json, time
import numpy as np
import pandas as pd
from scipy import signal, sparse
from scipy.sparse.linalg import spsolve
import torch
import torch.nn as nn

CACHE = "sivip_discovery_20261223/raw_cache"
SEQS = [
    ("boreas-2024-12-03-13-13", "Regional"),
    ("boreas-2024-12-05-14-25", "Suburbs"),
    ("boreas-2024-12-23-17-01", "Industrial"),
]

def load_aligned_pair(seq, aeva_lag_s=0.009):
    """Load Aeva 100 Hz and DMU41 200.2 Hz mapped into Applanix frame, with lever-arm check."""
    base = os.path.join(CACHE, seq)
    dmu = pd.read_csv(os.path.join(base, "imu/dmu_imu.csv"))
    aeva = pd.read_csv(os.path.join(base, "imu/aeva_imu.csv"))
    T_app_dmu = np.loadtxt(os.path.join(base, "calib/T_applanix_dmu.txt")).reshape(4, 4)
    T_app_lid = np.loadtxt(os.path.join(base, "calib/T_applanix_lidar.txt")).reshape(4, 4)
    T_aev_lid = np.loadtxt(os.path.join(base, "calib/T_aeva_lidar.txt")).reshape(4, 4)
    T_imu_aev = np.loadtxt(os.path.join(base, "calib/T_imu_aeva.txt")).reshape(4, 4)
    # Exact UTIAS chain: p_app = T_app_lid @ inv(T_aev_lid) @ inv(T_imu_aev) @ p_aeva_imu
    T_app_aev = T_app_lid @ np.linalg.inv(T_aev_lid) @ np.linalg.inv(T_imu_aev)
    R_d = T_app_dmu[:3, :3]
    R_a = T_app_aev[:3, :3]
    r_a_minus_d = T_app_aev[:3, 3] - T_app_dmu[:3, 3]

    t_d = dmu["time"].to_numpy(dtype=np.float64) * 1e-9
    t_a = aeva["time"].to_numpy(dtype=np.float64) * 1e-6 + aeva_lag_s
    w_d = (R_d @ dmu[["wx", "wy", "wz"]].to_numpy(dtype=np.float64).T).T
    a_d = (R_d @ dmu[["ax", "ay", "az"]].to_numpy(dtype=np.float64).T).T
    w_a = (R_a @ aeva[["wx", "wy", "wz"]].to_numpy(dtype=np.float64).T).T
    a_a = (R_a @ aeva[["ax", "ay", "az"]].to_numpy(dtype=np.float64).T).T

    # Restrict to overlap where both sensors are active and DMU has no gap
    t0 = max(t_d[0], t_a[0]) + 5.0
    t1 = min(t_d[-1], t_a[-1]) - 5.0
    m_a = (t_a >= t0) & (t_a <= t1)
    t_u = t_a[m_a]
    w_a_u = w_a[m_a]
    a_a_u = a_a[m_a]
    w_d_u = np.column_stack([np.interp(t_u, t_d, w_d[:, i]) for i in range(3)])
    a_d_u = np.column_stack([np.interp(t_u, t_d, a_d[:, i]) for i in range(3)])

    # Mask out epochs within 0.2s of any real DMU dropout so reference is 100% genuinely observed
    dt_d = np.diff(t_d)
    gap_idx = np.where(dt_d > 0.010)[0]
    valid = np.ones(len(t_u), dtype=bool)
    for gi in gap_idx:
        valid &= ~((t_u >= t_d[gi] - 0.1) & (t_u <= t_d[gi + 1] + 0.1))

    # Lever-arm kinematic transport of DMU accel to Aeva IMU location (reference at Aeva mount)
    # Using lightly smoothed DMU angular velocity derivative
    b_lp, a_lp = signal.butter(4, 15.0 / 50.0, btype="low")
    w_sm = signal.filtfilt(b_lp, a_lp, w_d_u, axis=0)
    dw_sm = np.gradient(w_sm, 0.01, axis=0)
    a_lever = np.cross(dw_sm, r_a_minus_d) + np.cross(w_sm, np.cross(w_sm, r_a_minus_d))
    a_d_at_aeva = a_d_u + a_lever

    return {
        "seq": seq, "t": t_u, "valid": valid,
        "w_obs": w_a_u, "a_obs": a_a_u,
        "w_ref": w_d_u, "a_ref_dmu": a_d_u, "a_ref_aeva": a_d_at_aeva,
        "lever_m": r_a_minus_d,
    }

def build_d2(n):
    return sparse.diags([np.ones(n-2), -2*np.ones(n-2), np.ones(n-2)], [0, 1, 2], shape=(n-2, n), format="csc")

def student_t_smoother(y, lam=30.0, nu=3.0, n_iter=10):
    n = len(y)
    D2 = build_d2(n)
    P = lam * (D2.T @ D2)
    x = signal.savgol_filter(y, 11, 3)
    mad = np.median(np.abs(y - x)) * 1.4826 + 1e-6
    scale2 = mad ** 2
    for _ in range(n_iter):
        r = y - x
        w = (nu + 1.0) / (nu + (r ** 2) / scale2)
        A = sparse.diags(w, 0, shape=(n, n), format="csc") + P
        x = spsolve(A, w * y)
    return x

def stft_wiener(y, fs=100.0, nperseg=128):
    """Adaptive STFT spectral-subtraction / empirical Wiener denoising."""
    f, t, Z = signal.stft(y, fs=fs, nperseg=nperseg, noverlap=nperseg*3//4)
    P = np.abs(Z) ** 2
    # Estimate noise PSD floor per frequency bin from the 20th percentile across time frames
    # (captures stationary + roof vibration background noise without using ground truth!)
    N_est = np.percentile(P, 20, axis=1, keepdims=True)
    # Zero out subtraction below 2 Hz (preserve true vehicle maneuver DC/low-freq!)
    N_est[f < 2.0, :] = 0.0
    G = np.maximum(P - N_est, 0.0) / (P + 1e-12)
    _, x_hat = signal.istft(G * Z, fs=fs, nperseg=nperseg, noverlap=nperseg*3//4)
    return x_hat[:len(y)]

def soft_wavelet_haar_like(y, levels=3):
    """Multi-scale undecimated B-spline/Haar-like detail shrinkage (no external pywt dependency)."""
    # Simple à trous dyadic stationary wavelet with [1/4, 1/2, 1/4] scaling filter
    c = y.copy()
    details = []
    for lv in range(levels):
        step = 2 ** lv
        k = np.zeros(2 * step + 1)
        k[0] = 0.25; k[step] = 0.5; k[2 * step] = 0.25
        c_next = np.convolve(np.pad(c, step, mode="reflect"), k, mode="valid")
        details.append(c - c_next)
        c = c_next
    # BayesShrink/VisuShrink on fine details only
    sig = np.median(np.abs(details[0])) / 0.6745 + 1e-9
    out = c.copy()
    for lv, d in enumerate(details):
        # Level-dependent noise std estimate via MAD
        sd_d = np.median(np.abs(d)) / 0.6745 + 1e-9
        var_x = max(np.var(d) - sd_d ** 2, 0.0)
        thr = (sd_d ** 2) / (np.sqrt(var_x) + 1e-9) if var_x > 0 else np.max(np.abs(d))
        thr = min(thr, sd_d * np.sqrt(2 * np.log(len(y))))
        out += np.sign(d) * np.maximum(np.abs(d) - thr, 0.0)
    return out

class TinyDilated1DCNN(nn.Module):
    """Brossard et al. (IEEE RA-L 2020) style lightweight residual dilated 1D-CNN."""
    def __init__(self, in_ch=6, hid=32):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(in_ch, hid, kernel_size=5, padding=2),
            nn.GELU(),
            nn.Conv1d(hid, hid, kernel_size=5, padding=4, dilation=2),
            nn.GELU(),
            nn.Conv1d(hid, hid, kernel_size=5, padding=8, dilation=4),
            nn.GELU(),
            nn.Conv1d(hid, in_ch, kernel_size=3, padding=1),
        )
    def forward(self, x):
        return x + self.net(x)

def eval_c2_segment(w_hat, a_hat, w_ref, a_ref, dt=0.01):
    w_rmse = float(np.sqrt(np.mean((w_hat - w_ref) ** 2)))
    wz_rmse = float(np.sqrt(np.mean((w_hat[:, 2] - w_ref[:, 2]) ** 2)))
    a_rmse = float(np.sqrt(np.mean((a_hat - a_ref) ** 2)))
    az_rmse = float(np.sqrt(np.mean((a_hat[:, 2] - a_ref[:, 2]) ** 2)))
    # Open-loop 30s yaw integration drift (deg)
    n30 = min(3000, len(w_hat))
    yaw_drift_deg = float(np.abs(np.sum(w_hat[:n30, 2] - w_ref[:n30, 2]) * dt) * 180.0 / np.pi)
    # Spectral PSD error in 0-10 Hz vehicle band on ay
    f, p_ref = signal.welch(a_ref[:, 1], fs=100.0, nperseg=256)
    _, p_hat = signal.welch(a_hat[:, 1], fs=100.0, nperseg=256)
    m_b = f <= 10.0
    psd_log_err = float(np.mean(np.abs(np.log10(p_hat[m_b] + 1e-8) - np.log10(p_ref[m_b] + 1e-8))))
    return {
        "w_rmse": w_rmse, "wz_rmse": wz_rmse, "a_rmse": a_rmse,
        "az_rmse": az_rmse, "yaw30s_deg": yaw_drift_deg, "psd_log10_err": psd_log_err
    }

def main():
    datasets = {}
    for seq, route in SEQS:
        d = load_aligned_pair(seq)
        datasets[route] = d
        print(f"Loaded {route} ({seq}): {len(d['t'])} epochs ({d['valid'].sum()} valid), lever={np.round(d['lever_m'], 4)}")

    # Static bias check: estimate bias from first 30s of each sequence (or cross-route static bias!)
    # Compare TWO bias regimes: (a) cross-route mean bias learned on other 2 routes (realistic factory/transfer cal!)
    # and (b) per-sequence initial-10s oracle/static cal.
    routes = [r for _, r in SEQS]
    rows = []

    # Prepare leave-one-route-out 1D-CNN check (lightweight CPU, ~10s total)
    torch.manual_seed(42)

    for test_route in routes:
        d = datasets[test_route]
        # Learn cross-route mean bias from the OTHER two dev routes (zero leakage!)
        other_w_bias = np.mean([
            np.mean((datasets[r]["w_obs"] - datasets[r]["w_ref"])[datasets[r]["valid"]], axis=0)
            for r in routes if r != test_route
        ], axis=0)
        other_a_bias = np.mean([
            np.mean((datasets[r]["a_obs"] - datasets[r]["a_ref_aeva"])[datasets[r]["valid"]], axis=0)
            for r in routes if r != test_route
        ], axis=0)

        # Evaluate on clean 60-second contiguous block in the middle of the route (no DMU gaps or masked)
        # Pick a 6000-sample block starting at index 20000
        s0, s1 = 20000, 26000
        m = d["valid"][s0:s1]
        w_obs = d["w_obs"][s0:s1]
        a_obs = d["a_obs"][s0:s1]
        w_ref = d["w_ref"][s0:s1]
        a_ref = d["a_ref_aeva"][s0:s1]  # lever-arm transported DMU reference at Aeva mount!

        # Bias-calibrated input (cross-route static cal)
        w_cal = w_obs - other_w_bias
        a_cal = a_obs - other_a_bias

        def run_method(name, w_hat, a_hat, rt_ms):
            met = eval_c2_segment(w_hat[m], a_hat[m], w_ref[m], a_ref[m])
            rows.append({"route": test_route, "method": name, "runtime_ms": rt_ms, **met})

        run_method("B0_Raw_Aeva", w_obs, a_obs, 0.0)
        run_method("B1_CrossRoute_BiasCal", w_cal, a_cal, 0.1)

        for fc in [5.0, 10.0, 15.0]:
            t0 = time.perf_counter()
            b, a = signal.butter(4, fc / 50.0, btype="low")
            wh = signal.filtfilt(b, a, w_cal, axis=0)
            ah = signal.filtfilt(b, a, a_cal, axis=0)
            run_method(f"B2_Butter_{int(fc)}Hz", wh, ah, (time.perf_counter()-t0)*1000)

        t0 = time.perf_counter()
        wh = signal.savgol_filter(w_cal, 15, 3, axis=0)
        ah = signal.savgol_filter(a_cal, 15, 3, axis=0)
        run_method("B3_SavGol_15", wh, ah, (time.perf_counter()-t0)*1000)

        t0 = time.perf_counter()
        wh = np.column_stack([soft_wavelet_haar_like(w_cal[:, i], 3) for i in range(3)])
        ah = np.column_stack([soft_wavelet_haar_like(a_cal[:, i], 3) for i in range(3)])
        run_method("B4_SWT_BayesShrink", wh, ah, (time.perf_counter()-t0)*1000)

        t0 = time.perf_counter()
        wh = np.column_stack([stft_wiener(w_cal[:, i]) for i in range(3)])
        ah = np.column_stack([stft_wiener(a_cal[:, i]) for i in range(3)])
        run_method("B5_STFT_Wiener", wh, ah, (time.perf_counter()-t0)*1000)

        t0 = time.perf_counter()
        wh = np.column_stack([student_t_smoother(w_cal[:, i], lam=12.0) for i in range(3)])
        ah = np.column_stack([student_t_smoother(a_cal[:, i], lam=12.0) for i in range(3)])
        run_method("B6_StudentT_RTS", wh, ah, (time.perf_counter()-t0)*1000)

        # B7: Lightweight Brossard-style Dilated 1D-CNN trained on the other 2 routes (leave-one-route-out)
        t0 = time.perf_counter()
        X_tr, Y_tr = [], []
        for r in routes:
            if r == test_route: continue
            dr = datasets[r]
            # Normalize accel by 10.0, gyro by 0.2 so both scales O(1)
            obs_r = np.hstack([(dr["w_obs"] - other_w_bias) / 0.2, (dr["a_obs"] - other_a_bias) / 10.0])
            ref_r = np.hstack([dr["w_ref"] / 0.2, dr["a_ref_aeva"] / 10.0])
            for st in range(1000, len(obs_r) - 1000, 500):
                if dr["valid"][st:st+500].all():
                    X_tr.append(obs_r[st:st+500].T)
                    Y_tr.append(ref_r[st:st+500].T)
        X_tr = torch.tensor(np.array(X_tr), dtype=torch.float32)
        Y_tr = torch.tensor(np.array(Y_tr), dtype=torch.float32)
        model = TinyDilated1DCNN(6, 32)
        opt = torch.optim.Adam(model.parameters(), lr=3e-3)
        for ep in range(35):
            perm = torch.randperm(len(X_tr))
            for i in range(0, len(X_tr), 32):
                bx = X_tr[perm[i:i+32]]
                by = Y_tr[perm[i:i+32]]
                loss = nn.functional.mse_loss(model(bx), by)
                opt.zero_grad(); loss.backward(); opt.step()
        model.eval()
        t_inf = time.perf_counter()
        with torch.no_grad():
            x_te = torch.tensor(np.hstack([w_cal / 0.2, a_cal / 10.0]).T[None, :, :], dtype=torch.float32)
            y_te = model(x_te).numpy()[0].T
        inf_ms = (time.perf_counter() - t_inf) * 1000.0
        wh = y_te[:, :3] * 0.2
        ah = y_te[:, 3:] * 10.0
        run_method("B7_Dilated1DCNN_LORO", wh, ah, inf_ms)

    df = pd.DataFrame(rows)
    df.to_csv("sivip_discovery_20261223/stage_c_d/pilot_c2_results.csv", index=False)
    print("\n================ PILOT C2 SUMMARY (Mean over 3 Dev Routes, LORO Bias/Model) ================")
    agg = df.groupby("method", sort=False).agg(
        w_rmse=("w_rmse", "mean"),
        wz_rmse=("wz_rmse", "mean"),
        a_rmse=("a_rmse", "mean"),
        az_rmse=("az_rmse", "mean"),
        yaw30s_deg=("yaw30s_deg", "mean"),
        psd_log10_err=("psd_log10_err", "mean"),
        rt_ms=("runtime_ms", "mean"),
    )
    print(agg.round(5).to_string())

if __name__ == "__main__":
    main()
