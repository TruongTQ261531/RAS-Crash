#!/usr/bin/env python3
"""Stage C.0 — Physical, Synchronization, Extrinsic, Noise & Dropout Audit of Dev Boreas-RT Streams."""
import os
import json
import numpy as np
import pandas as pd
from scipy import signal

CACHE = "sivip_discovery_20261223/raw_cache"
SEQS = [
    ("boreas-2024-12-03-13-13", "Regional"),
    ("boreas-2024-12-05-14-25", "Suburbs"),
    ("boreas-2024-12-23-17-01", "Industrial"),
]

def load_T(path):
    return np.loadtxt(path).reshape(4, 4)

def best_rot_match(w_src, w_ref, candidate_dict):
    """Test candidate 3x3 rotation matrices to empirically verify frame direction & sign."""
    best_name, best_corr, best_R, best_rmse = None, -1e9, None, 1e9
    for name, R in candidate_dict.items():
        w_mapped = (R @ w_src.T).T
        # compute mean Pearson corr across 3 axes and RMSE
        corrs = [np.corrcoef(w_mapped[:, i], w_ref[:, i])[0, 1] for i in range(3)]
        mc = float(np.mean(corrs))
        rmse = float(np.sqrt(np.mean((w_mapped - w_ref) ** 2)))
        if mc > best_corr:
            best_name, best_corr, best_R, best_rmse = name, mc, R, rmse
    return best_name, best_corr, best_rmse, best_R

def estimate_lag_ms(t_a, sig_a, t_b, sig_b, max_lag_ms=100.0, step_ms=0.5):
    """Grid search constant shift delta such that sig_a(t + delta) ~ sig_b(t)."""
    # Restrict to overlap with 1 s margin
    t0 = max(t_a[0], t_b[0]) + 1.0
    t1 = min(t_a[-1], t_b[-1]) - 1.0
    # Use a uniform 200 Hz grid on first 180 s of overlap (or full if shorter)
    t_end = min(t1, t0 + 180.0)
    t_grid = np.arange(t0, t_end, 0.005)
    b_g = np.interp(t_grid, t_b, sig_b)
    b_g = b_g - np.mean(b_g)
    b_norm = np.linalg.norm(b_g) + 1e-12
    lags = np.arange(-max_lag_ms, max_lag_ms + 1e-9, step_ms)
    corrs = []
    rmses = []
    for lag_ms in lags:
        a_g = np.interp(t_grid + lag_ms * 1e-3, t_a, sig_a)
        a_c = a_g - np.mean(a_g)
        c = float(np.dot(a_c, b_g) / ((np.linalg.norm(a_c) + 1e-12) * b_norm))
        r = float(np.sqrt(np.mean((a_c - b_g) ** 2)))
        corrs.append(c)
        rmses.append(r)
    idx = int(np.argmin(rmses))
    return {
        "best_lag_ms": float(lags[idx]),
        "min_rmse": float(rmses[idx]),
        "zero_lag_rmse": float(rmses[len(lags)//2]),
        "max_corr": float(corrs[idx]),
        "zero_lag_corr": float(corrs[len(lags)//2]),
    }

def main():
    report = {}
    for seq, route in SEQS:
        base = os.path.join(CACHE, seq)
        print(f"\n==================== {seq} ({route}) ====================")
        dmu = pd.read_csv(os.path.join(base, "imu/dmu_imu.csv"))
        aeva = pd.read_csv(os.path.join(base, "imu/aeva_imu.csv"))
        gps = pd.read_csv(os.path.join(base, "applanix/gps_post_process.csv"))

        print("DMU cols:", list(dmu.columns), "rows:", len(dmu))
        print("Aeva cols:", list(aeva.columns), "rows:", len(aeva))
        print("GPS cols:", list(gps.columns), "rows:", len(gps))

        # Timestamps -> UTC seconds
        # Inspect magnitudes to verify units
        t_dmu_raw = dmu.iloc[:, 0].to_numpy(dtype=np.float64)
        t_aeva_raw = aeva.iloc[:, 0].to_numpy(dtype=np.float64)
        t_gps_raw = gps.iloc[:, 0].to_numpy(dtype=np.float64)
        print(f"Raw t0: dmu={t_dmu_raw[0]:.3e}, aeva={t_aeva_raw[0]:.3e}, gps={t_gps_raw[0]:.3e}")

        t_dmu = t_dmu_raw * 1e-9 if t_dmu_raw[0] > 1e17 else (t_dmu_raw * 1e-6 if t_dmu_raw[0] > 1e14 else t_dmu_raw)
        t_aeva = t_aeva_raw * 1e-9 if t_aeva_raw[0] > 1e17 else (t_aeva_raw * 1e-6 if t_aeva_raw[0] > 1e14 else t_aeva_raw)
        # Check gps time unit (GPSTime in seconds since 1970 or GPS week? Note Boreas gps_post_process GPSTime is UTC seconds since epoch!)
        t_gps = t_gps_raw * 1e-9 if t_gps_raw[0] > 1e17 else (t_gps_raw * 1e-6 if t_gps_raw[0] > 1e14 else t_gps_raw)

        dt_dmu = np.diff(t_dmu)
        dt_aeva = np.diff(t_aeva)
        dt_gps = np.diff(t_gps)
        print(f"Duration (s): dmu={t_dmu[-1]-t_dmu[0]:.1f} (fs={1/np.median(dt_dmu):.2f}Hz), "
              f"aeva={t_aeva[-1]-t_aeva[0]:.1f} (fs={1/np.median(dt_aeva):.2f}Hz), "
              f"gps={t_gps[-1]-t_gps[0]:.1f} (fs={1/np.median(dt_gps):.2f}Hz)")
        print(f"Overlap vs DMU: aeva_dt0={t_aeva[0]-t_dmu[0]:.2f}s, gps_dt0={t_gps[0]-t_dmu[0]:.2f}s")

        # Real dropout catalog
        dmu_gaps_ms = dt_dmu[dt_dmu > 0.010] * 1000.0
        aeva_gaps_ms = dt_aeva[dt_aeva > 0.020] * 1000.0
        print(f"DMU real gaps >10ms: n={len(dmu_gaps_ms)}, >20ms={int(np.sum(dmu_gaps_ms>20))}, "
              f">50ms={int(np.sum(dmu_gaps_ms>50))}, >100ms={int(np.sum(dmu_gaps_ms>100))}, "
              f"max={float(np.max(dmu_gaps_ms)) if len(dmu_gaps_ms) else 0:.1f} ms")
        if len(dmu_gaps_ms):
            print("  Top 10 DMU gaps (ms):", np.round(np.sort(dmu_gaps_ms)[-10:], 1).tolist())
        print(f"Aeva real gaps >20ms: n={len(aeva_gaps_ms)}, max={float(np.max(aeva_gaps_ms)) if len(aeva_gaps_ms) else 0:.1f} ms")

        # Load calibration matrices
        T_app_dmu = load_T(os.path.join(base, "calib/T_applanix_dmu.txt"))
        T_app_lid = load_T(os.path.join(base, "calib/T_applanix_lidar.txt"))
        T_aev_lid = load_T(os.path.join(base, "calib/T_aeva_lidar.txt"))
        T_imu_aev = load_T(os.path.join(base, "calib/T_imu_aeva.txt"))

        # Test all plausible chains for T_app_aeva_imu
        chains_app_aeva = {
            "T_app_lid @ inv(T_aev_lid) @ inv(T_imu_aev)": T_app_lid @ np.linalg.inv(T_aev_lid) @ np.linalg.inv(T_imu_aev),
            "T_app_lid @ inv(T_aev_lid) @ T_imu_aev": T_app_lid @ np.linalg.inv(T_aev_lid) @ T_imu_aev,
            "T_app_lid @ T_aev_lid @ inv(T_imu_aev)": T_app_lid @ T_aev_lid @ np.linalg.inv(T_imu_aev),
            "T_app_lid @ T_aev_lid @ T_imu_aev": T_app_lid @ T_aev_lid @ T_imu_aev,
            "inv(T_app_lid) @ T_aev_lid @ T_imu_aev": np.linalg.inv(T_app_lid) @ T_aev_lid @ T_imu_aev,
        }

        # Interpolate DMU and GPS onto common 100 Hz grid in overlap to test rotations
        t0 = max(t_dmu[0], t_aeva[0], t_gps[0]) + 2.0
        t1 = min(t_dmu[-1], t_aeva[-1], t_gps[-1]) - 2.0
        t_cmp = np.arange(t0, min(t1, t0 + 240.0), 0.01)

        w_dmu_raw = dmu[["wx", "wy", "wz"]].to_numpy(dtype=np.float64)
        a_dmu_raw = dmu[["ax", "ay", "az"]].to_numpy(dtype=np.float64)
        w_aev_raw = aeva[["wx", "wy", "wz"]].to_numpy(dtype=np.float64)
        a_aev_raw = aeva[["ax", "ay", "az"]].to_numpy(dtype=np.float64)

        # Find gps angular velocity and accel columns
        w_gps_cols = [c for c in ["angvel_x", "angvel_y", "angvel_z"] if c in gps.columns]
        a_gps_cols = [c for c in ["accelx", "accely", "accelz"] if c in gps.columns]
        w_gps_raw = gps[w_gps_cols].to_numpy(dtype=np.float64)
        a_gps_raw = gps[a_gps_cols].to_numpy(dtype=np.float64)

        # Check mean gravity magnitude on each sensor to verify m/s^2 vs g
        print(f"Mean |a|: dmu={np.mean(np.linalg.norm(a_dmu_raw, axis=1)):.3f}, "
              f"aeva={np.mean(np.linalg.norm(a_aev_raw, axis=1)):.3f}, "
              f"gps={np.mean(np.linalg.norm(a_gps_raw, axis=1)):.3f}")

        # Resample to t_cmp
        w_dmu_c = np.column_stack([np.interp(t_cmp, t_dmu, w_dmu_raw[:, i]) for i in range(3)])
        a_dmu_c = np.column_stack([np.interp(t_cmp, t_dmu, a_dmu_raw[:, i]) for i in range(3)])
        w_aev_c = np.column_stack([np.interp(t_cmp, t_aeva, w_aev_raw[:, i]) for i in range(3)])
        a_aev_c = np.column_stack([np.interp(t_cmp, t_aeva, a_aev_raw[:, i]) for i in range(3)])
        w_gps_c = np.column_stack([np.interp(t_cmp, t_gps, w_gps_raw[:, i]) for i in range(3)])
        a_gps_c = np.column_stack([np.interp(t_cmp, t_gps, a_gps_raw[:, i]) for i in range(3)])

        # Verify T_applanix_dmu direction against GPS
        dmu_cands = {"R_app_dmu": T_app_dmu[:3, :3], "R_app_dmu.T": T_app_dmu[:3, :3].T}
        dm_name, dm_corr, dm_rmse, R_app_dmu = best_rot_match(w_dmu_c, w_gps_c, dmu_cands)
        print(f"DMU->Applanix rot match: {dm_name}, corr={dm_corr:.5f}, rmse={dm_rmse:.5f} rad/s")
        if dm_name == "R_app_dmu.T":
            T_app_dmu_use = np.linalg.inv(T_app_dmu)
        else:
            T_app_dmu_use = T_app_dmu

        # Verify Aeva_IMU->Applanix chain against GPS
        aeva_rot_cands = {k: T[:3, :3] for k, T in chains_app_aeva.items()}
        aeva_rot_cands.update({k + " [T]": T[:3, :3].T for k, T in chains_app_aeva.items()})
        ae_name, ae_corr, ae_rmse, R_app_aev = best_rot_match(w_aev_c, w_gps_c, aeva_rot_cands)
        print(f"Aeva->Applanix rot match: {ae_name}, corr={ae_corr:.5f}, rmse={ae_rmse:.5f} rad/s")

        # Also check accel correlation for that chain
        a_dmu_app = (R_app_dmu @ a_dmu_c.T).T
        a_aev_app = (R_app_aev @ a_aev_c.T).T
        print("Mean a in Applanix frame: GPS=", np.round(a_gps_c.mean(0), 3),
              "DMU=", np.round(a_dmu_app.mean(0), 3),
              "Aeva=", np.round(a_aev_app.mean(0), 3))
        print("Accel corr (DMU vs GPS):", [round(float(np.corrcoef(a_dmu_app[:, i], a_gps_c[:, i])[0, 1]), 4) for i in range(3)])
        print("Accel corr (Aeva vs DMU):", [round(float(np.corrcoef(a_aev_app[:, i], a_dmu_app[:, i])[0, 1]), 4) for i in range(3)])

        # Compute exact lever arm between DMU and Aeva IMU
        base_chain_key = ae_name.replace(" [T]", "")
        T_app_aev_use = chains_app_aeva[base_chain_key]
        if ae_name.endswith(" [T]"):
            T_app_aev_use = np.linalg.inv(T_app_aev_use)
        T_dmu_aev = np.linalg.inv(T_app_dmu_use) @ T_app_aev_use
        lever_m = T_dmu_aev[:3, 3]
        print(f"Lever arm r_(Aeva|DMU) in DMU frame (m): {np.round(lever_m, 4)}, |r|={np.linalg.norm(lever_m):.4f} m")

        # Estimate precise time lags using wz in Applanix frame
        w_dmu_app_full = (R_app_dmu @ w_dmu_raw.T).T
        w_aev_app_full = (R_app_aev @ w_aev_raw.T).T
        lag_dmu_gps = estimate_lag_ms(t_dmu, w_dmu_app_full[:, 2], t_gps, w_gps_raw[:, 2], max_lag_ms=50.0, step_ms=0.5)
        lag_aev_dmu = estimate_lag_ms(t_aeva, w_aev_app_full[:, 2], t_dmu, w_dmu_app_full[:, 2], max_lag_ms=100.0, step_ms=0.5)
        lag_aev_gps = estimate_lag_ms(t_aeva, w_aev_app_full[:, 2], t_gps, w_gps_raw[:, 2], max_lag_ms=100.0, step_ms=0.5)
        print("Lag DMU vs GPS (wz):", lag_dmu_gps)
        print("Lag Aeva vs DMU (wz):", lag_aev_dmu)
        print("Lag Aeva vs GPS (wz):", lag_aev_gps)

        # Residual & noise spectral analysis (Aeva vs DMU in Applanix frame after lag check)
        w_dmu_app = (R_app_dmu @ w_dmu_c.T).T
        w_aev_app = (R_app_aev @ w_aev_c.T).T
        res_w = w_aev_app - w_dmu_app
        res_a = a_aev_app - a_dmu_app
        # Also residual of DMU vs GPS
        res_dg_w = w_dmu_app - w_gps_c
        res_dg_a = a_dmu_app - a_gps_c

        print(f"Gyro residual Aeva-DMU: mean(bias)={np.round(res_w.mean(0), 5)}, std={np.round(res_w.std(0), 5)} rad/s")
        print(f"Gyro residual DMU-GPS : mean(bias)={np.round(res_dg_w.mean(0), 5)}, std={np.round(res_dg_w.std(0), 5)} rad/s")
        print(f"Accel residual Aeva-DMU: mean(bias)={np.round(res_a.mean(0), 4)}, std={np.round(res_a.std(0), 4)} m/s^2")
        print(f"Accel residual DMU-GPS : mean(bias)={np.round(res_dg_a.mean(0), 4)}, std={np.round(res_dg_a.std(0), 4)} m/s^2")

        # Rolling 10s median bias drift of Aeva-DMU
        win10 = 1000  # 10s at 100 Hz
        n_blk = len(res_w) // win10
        blk_w = np.array([np.median(res_w[i*win10:(i+1)*win10], axis=0) for i in range(n_blk)])
        blk_a = np.array([np.median(res_a[i*win10:(i+1)*win10], axis=0) for i in range(n_blk)])
        print(f"10s-block bias drift std (Aeva-DMU): gyro={np.round(blk_w.std(0), 5)} rad/s, accel={np.round(blk_a.std(0), 4)} m/s^2")

        # Spectral power breakdown of Aeva-DMU residual (0-5 Hz, 5-15 Hz, 15-50 Hz)
        f_psd, p_wz = signal.welch(res_w[:, 2] - res_w[:, 2].mean(), fs=100.0, nperseg=512)
        _, p_ay = signal.welch(res_a[:, 1] - res_a[:, 1].mean(), fs=100.0, nperseg=512)
        _, p_az = signal.welch(res_a[:, 2] - res_a[:, 2].mean(), fs=100.0, nperseg=512)
        def band_frac(f, p):
            tot = np.trapezoid(p, f) + 1e-18
            return {
                "0-5Hz": round(float(np.trapezoid(p[f<=5], f[f<=5])/tot), 3),
                "5-15Hz": round(float(np.trapezoid(p[(f>=5)&(f<=15)], f[(f>=5)&(f<=15)])/tot), 3),
                "15-50Hz": round(float(np.trapezoid(p[f>=15], f[f>=15])/tot), 3),
                "peak_Hz": round(float(f[np.argmax(p)]), 2),
            }
        print("Aeva-DMU residual PSD bands: wz=", band_frac(f_psd, p_wz), "ay=", band_frac(f_psd, p_ay), "az=", band_frac(f_psd, p_az))

        # Dynamic range & kurtosis of clean DMU in Applanix frame
        a_dmu_app_full = (R_app_dmu @ a_dmu_raw.T).T
        a_dyn = a_dmu_app_full - np.array([0.0, 0.0, a_dmu_app_full[:, 2].mean()])
        from scipy.stats import kurtosis
        print("DMU max |w| (rad/s):", np.round(np.max(np.abs(w_dmu_app_full), axis=0), 3),
              "p99:", np.round(np.percentile(np.abs(w_dmu_app_full), 99, axis=0), 3))
        print("DMU max |a_dyn| (m/s^2):", np.round(np.max(np.abs(a_dyn), axis=0), 3),
              "p99:", np.round(np.percentile(np.abs(a_dyn), 99, axis=0), 3),
              "kurt:", np.round(kurtosis(a_dyn, axis=0), 2))

        report[seq] = {
            "route": route,
            "n_dmu": int(len(dmu)), "n_aeva": int(len(aeva)), "n_gps": int(len(gps)),
            "fs_dmu_hz": round(float(1/np.median(dt_dmu)), 3),
            "fs_aeva_hz": round(float(1/np.median(dt_aeva)), 3),
            "fs_gps_hz": round(float(1/np.median(dt_gps)), 3),
            "dmu_gaps_gt10ms_count": int(len(dmu_gaps_ms)),
            "dmu_gaps_gt50ms_count": int(np.sum(dmu_gaps_ms > 50)),
            "dmu_gaps_max_ms": round(float(np.max(dmu_gaps_ms)) if len(dmu_gaps_ms) else 0.0, 2),
            "aeva_gaps_gt20ms_count": int(len(aeva_gaps_ms)),
            "dmu_rot_match": dm_name, "dmu_gps_corr": round(dm_corr, 5),
            "aeva_rot_match": ae_name, "aeva_gps_corr": round(ae_corr, 5),
            "lever_arm_m": [round(float(x), 4) for x in lever_m],
            "lever_arm_norm_m": round(float(np.linalg.norm(lever_m)), 4),
            "lag_dmu_gps": lag_dmu_gps,
            "lag_aeva_dmu": lag_aev_dmu,
            "lag_aeva_gps": lag_aev_gps,
            "res_aeva_dmu_w_mean": [round(float(x), 6) for x in res_w.mean(0)],
            "res_aeva_dmu_w_std": [round(float(x), 6) for x in res_w.std(0)],
            "res_aeva_dmu_a_mean": [round(float(x), 5) for x in res_a.mean(0)],
            "res_aeva_dmu_a_std": [round(float(x), 5) for x in res_a.std(0)],
            "res_dmu_gps_w_std": [round(float(x), 6) for x in res_dg_w.std(0)],
            "res_dmu_gps_a_std": [round(float(x), 5) for x in res_dg_a.std(0)],
            "psd_wz": band_frac(f_psd, p_wz),
            "psd_ay": band_frac(f_psd, p_ay),
            "psd_az": band_frac(f_psd, p_az),
        }

    out_path = "sivip_discovery_20261223/stage_c_d/dev_stream_audit.json"
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print("\nSaved audit to", out_path)

if __name__ == "__main__":
    main()
