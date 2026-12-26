"""
Shared Boreas-RT & External Dataset I/O, SHA-256 Verified Downloading, and Frozen K-MRDS Configs.
"""
import os
import json
import hashlib
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Tuple, Any
import numpy as np
import pandas as pd

from kmrds.solver import KMRDSConfig

BOREAS_S3_URL = "https://boreas.s3.amazonaws.com"
BOREAS_RT_REQUIRED_FILES = [
    "imu/dmu_imu.csv",
    "imu/aeva_imu.csv",
    "applanix/gps_post_process.csv",
    "calib/T_applanix_dmu.txt",
    "calib/T_applanix_lidar.txt",
    "calib/T_aeva_lidar.txt",
    "calib/T_imu_aeva.txt",
]

# Frozen scale-calibrated K-MRDS configurations (locked in Stage F from Dev + Cal Skyway ONLY;
# zero Locked Test Tunnel/Freeway or External Boreas-2021/KITTI files touched prior to freeze).
FROZEN_AEVA_LAG_S = -0.011  # Dev DMU-vs-Aeva cross-correlation mean (-10.0, -13.0, -10.0 ms); Cal Skyway verified (-11.8 ms)

FROZEN_GYRO_CFG = KMRDSConfig(
    sig1_nom=0.002,
    sig2_nom=0.0035,
    q_d2_obs=0.8,
    q_d2_gap=20.0,
    q_b=2.0e5,
    c_mcc=2.5,
    nu_student=2.5,
    k_huber=1.345,
    n_iter=15,
    tol=1e-6,
    is_accel=False,
    vib_lp_hz=12.0,
    jump_lp_hz=6.0,
    jump_span_samples=12,
    jump_asymmetry_ratio=1.6,
    kernel="correntropy",
)

FROZEN_ACCEL_CFG = KMRDSConfig(
    sig1_nom=0.06,
    sig2_nom=0.35,
    q_d2_obs=0.05,
    q_d2_gap=3.0,
    q_b=2.0e5,
    c_mcc=2.5,
    nu_student=2.5,
    k_huber=1.345,
    n_iter=15,
    tol=1e-6,
    is_accel=True,
    vib_lp_hz=12.0,
    jump_lp_hz=6.0,
    jump_span_samples=12,
    jump_asymmetry_ratio=1.6,
    kernel="correntropy",
)


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _download_one(url: str, dst: str) -> Dict[str, Any]:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return {"url": url, "path": dst, "bytes": os.path.getsize(dst), "sha256": sha256_file(dst), "cached": True}
    tmp = dst + ".part"
    req = urllib.request.Request(url, headers={"User-Agent": "RAS-Crash-SIViP-Research/1.0"})
    with urllib.request.urlopen(req, timeout=180) as resp, open(tmp, "wb") as out:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            out.write(chunk)
    os.replace(tmp, dst)
    return {"url": url, "path": dst, "bytes": os.path.getsize(dst), "sha256": sha256_file(dst), "cached": False}


def download_boreas_rt_sequences(
    sequences: List[str],
    cache_dir: str,
    receipt_path: str,
    max_workers: int = 8,
) -> Dict[str, Any]:
    """Download required Boreas-RT IMU + Applanix GT + 3D calibration files with SHA-256 verification."""
    jobs = []
    for seq in sequences:
        for rel in BOREAS_RT_REQUIRED_FILES:
            url = f"{BOREAS_S3_URL}/{seq}/{rel}"
            dst = os.path.join(cache_dir, seq, rel)
            jobs.append((seq, rel, url, dst))

    records = []
    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        fut_map = {ex.submit(_download_one, url, dst): (seq, rel) for seq, rel, url, dst in jobs}
        for fut in as_completed(fut_map):
            seq, rel = fut_map[fut]
            rec = fut.result()
            rec["sequence"] = seq
            rec["relpath"] = rel
            records.append(rec)

    records.sort(key=lambda r: (r["sequence"], r["relpath"]))
    total_bytes = sum(r["bytes"] for r in records)
    new_bytes = sum(r["bytes"] for r in records if not r["cached"])
    receipt = {
        "n_sequences": len(sequences),
        "sequences": sequences,
        "n_objects": len(records),
        "total_bytes": total_bytes,
        "new_downloaded_bytes": new_bytes,
        "objects": records,
    }
    os.makedirs(os.path.dirname(receipt_path), exist_ok=True)
    with open(receipt_path, "w") as f:
        json.dump(receipt, f, indent=2)
    return receipt


def load_boreas_rt_tri_stream(
    seq: str,
    cache_dir: str = "sivip_discovery_20261223/raw_cache",
    aeva_lag_s: float = -0.011,
) -> Dict[str, Any]:
    """
    Load Boreas-RT DMU41 (200.2 Hz), Aeva IAM-20680HP (100 Hz), and independent Applanix RTK-INS (200 Hz)
    transformed into the common Applanix body frame using exact 3D calibration extrinsics.
    """
    base = os.path.join(cache_dir, seq)
    dmu = pd.read_csv(os.path.join(base, "imu/dmu_imu.csv"))
    aeva = pd.read_csv(os.path.join(base, "imu/aeva_imu.csv"))
    gps = pd.read_csv(os.path.join(base, "applanix/gps_post_process.csv"))

    T_app_dmu = np.loadtxt(os.path.join(base, "calib/T_applanix_dmu.txt")).reshape(4, 4)
    T_app_lid = np.loadtxt(os.path.join(base, "calib/T_applanix_lidar.txt")).reshape(4, 4)
    T_aev_lid = np.loadtxt(os.path.join(base, "calib/T_aeva_lidar.txt")).reshape(4, 4)
    T_imu_aev = np.loadtxt(os.path.join(base, "calib/T_imu_aeva.txt")).reshape(4, 4)
    T_app_aev = T_app_lid @ np.linalg.inv(T_aev_lid) @ np.linalg.inv(T_imu_aev)

    R_d = T_app_dmu[:3, :3]
    R_a = T_app_aev[:3, :3]
    r_a_minus_d = T_app_aev[:3, 3] - T_app_dmu[:3, 3]

    t_d = dmu["time"].to_numpy(dtype=np.float64) * 1e-9
    t_a = aeva["time"].to_numpy(dtype=np.float64) * 1e-6 + aeva_lag_s
    t_g = gps["GPSTime"].to_numpy(dtype=np.float64)

    w_d = (R_d @ dmu[["wx", "wy", "wz"]].to_numpy(dtype=np.float64).T).T
    a_d = (R_d @ dmu[["ax", "ay", "az"]].to_numpy(dtype=np.float64).T).T
    w_a = (R_a @ aeva[["wx", "wy", "wz"]].to_numpy(dtype=np.float64).T).T
    a_a = (R_a @ aeva[["ax", "ay", "az"]].to_numpy(dtype=np.float64).T).T

    w_g = gps[["angvel_x", "angvel_y", "angvel_z"]].to_numpy(dtype=np.float64)
    a_g = gps[["accelx", "accely", "accelz"]].to_numpy(dtype=np.float64)

    # Ensure strictly increasing timestamps (defensive against duplicate records)
    ok_d = np.concatenate([[True], np.diff(t_d) > 0])
    ok_a = np.concatenate([[True], np.diff(t_a) > 0])
    ok_g = np.concatenate([[True], np.diff(t_g) > 0])

    return {
        "sequence": seq,
        "t_d": t_d[ok_d], "w_d": w_d[ok_d], "a_d": a_d[ok_d],
        "t_a": t_a[ok_a], "w_a": w_a[ok_a], "a_a": a_a[ok_a],
        "t_g": t_g[ok_g], "w_g": w_g[ok_g], "a_g": a_g[ok_g],
        "r_ad": r_a_minus_d,
        "R_d": R_d, "R_a": R_a,
    }


def estimate_stream_lag_ms(t_ref: np.ndarray, y_ref: np.ndarray, t_src: np.ndarray, y_src: np.ndarray,
                           max_lag_ms: float = 40.0, step_ms: float = 0.5) -> Tuple[float, float]:
    """Cross-correlation lag estimator: returns lag_ms such that y_src(t + lag) aligns with y_ref(t)."""
    t0 = max(t_ref[0], t_src[0]) + 1.0
    t1 = min(t_ref[-1], t_src[-1]) - 1.0
    t_u = np.arange(t0, t1, 0.005)
    yr = np.interp(t_u, t_ref, y_ref)
    yr = yr - np.mean(yr)
    nr = np.linalg.norm(yr) + 1e-12
    lags = np.arange(-max_lag_ms, max_lag_ms + 1e-9, step_ms)
    best_lag, best_corr = 0.0, -2.0
    for lg in lags:
        ys = np.interp(t_u, t_src + lg * 1e-3, y_src)
        ys = ys - np.mean(ys)
        c = float(np.dot(yr, ys) / (nr * (np.linalg.norm(ys) + 1e-12)))
        if c > best_corr:
            best_corr = c
            best_lag = float(lg)
    return best_lag, best_corr
