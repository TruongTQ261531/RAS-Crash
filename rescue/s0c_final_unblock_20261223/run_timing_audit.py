#!/usr/bin/env python3
"""Gate T: Direct camera-to-Applanix timing audit for Boreas-RT (S0c Final Unblock)."""
from __future__ import annotations

import io
import json
from pathlib import Path
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.spatial.transform import Rotation


OUT_DIR = Path("rescue/s0c_final_unblock_20261223")
RAW_ROOT = Path("rescue/raw_sample")


def load_applanix(seq: str) -> tuple[np.ndarray, np.ndarray]:
    raw = (RAW_ROOT / seq / "applanix/gps_post_process.csv").read_bytes()
    last_nl = raw.rfind(b"\n")
    df = pd.read_csv(io.BytesIO(raw[:last_nl]))
    t_s = df["GPSTime"].to_numpy(dtype=np.float64)
    # Applanix body angular velocity [wx, wy, wz] in rad/s (note CSV order is angvel_z, angvel_y, angvel_x)
    w_a = np.column_stack([
        df["angvel_x"].to_numpy(dtype=np.float64),
        df["angvel_y"].to_numpy(dtype=np.float64),
        df["angvel_z"].to_numpy(dtype=np.float64),
    ])
    return t_s, w_a


def load_calib(seq: str) -> tuple[np.ndarray, np.ndarray]:
    cdir = RAW_ROOT / seq / "calib"
    P = np.loadtxt(cdir / "P_camera.txt")
    K = P[:3, :3].copy()
    T_al = np.loadtxt(cdir / "T_applanix_lidar.txt")
    T_cl = np.loadtxt(cdir / "T_camera_lidar.txt")
    # T_X_Y maps Y -> X, so R_A_C = R_A_L @ R_C_L.T
    R_ac = T_al[:3, :3] @ T_cl[:3, :3].T
    return K, R_ac


def verify_synthetic_sign_convention(K: np.ndarray, R_ac: np.ndarray) -> dict:
    """Synthetic 3D fixture verifying recoverPose sign and R_A_C projection."""
    rng = np.random.default_rng(20261223)
    # True vehicle rotation about Applanix +z (UP) by +0.025 rad (~1.43 deg)
    true_phi_a = np.array([0.0, 0.0, 0.025])
    R_a_motion = Rotation.from_rotvec(true_phi_a).as_matrix()
    # In camera frame: R_c_motion = R_ac.T @ R_a_motion @ R_ac
    R_c_motion = R_ac.T @ R_a_motion @ R_ac
    # Points in frame 1 (in front of camera, z in [8, 40] m)
    pts3d_1 = np.column_stack([
        rng.uniform(-10, 10, 300),
        rng.uniform(-5, 5, 300),
        rng.uniform(8, 40, 300),
    ])
    # Camera moves forward (along +z_C) by 1.5 m and rotates by R_c_motion:
    # X_2 = R_c_motion.T @ (X_1 - t_cam_in_1)
    t_cam_in_1 = np.array([0.0, 0.0, 1.5])
    pts3d_2 = (R_c_motion.T @ (pts3d_1 - t_cam_in_1).T).T

    p1 = (K @ pts3d_1.T).T
    p1 = p1[:, :2] / p1[:, 2:3]
    p2 = (K @ pts3d_2.T).T
    p2 = p2[:, :2] / p2[:, 2:3]

    E, mask = cv2.findEssentialMat(p1, p2, K, method=cv2.USAC_MAGSAC, prob=0.9999, threshold=0.5)
    _, R_21, _, _ = cv2.recoverPose(E, p1, p2, K, mask=mask)
    # R_21 maps X_1 -> X_2, so camera physical rotation is R_21.T
    phi_c = Rotation.from_matrix(R_21.T).as_rotvec()
    phi_a = R_ac @ phi_c
    err = float(np.linalg.norm(phi_a - true_phi_a))
    assert err < 1e-4, f"Synthetic sign check failed: err={err}, phi_a={phi_a}"
    return {
        "true_phi_a_rad": true_phi_a.tolist(),
        "recovered_phi_a_rad": phi_a.tolist(),
        "l2_error_rad": err,
        "passed": True,
    }


def estimate_pair_rotation(img1_path: Path, img2_path: Path, K: np.ndarray, R_ac: np.ndarray) -> dict:
    im1 = cv2.imread(str(img1_path), cv2.IMREAD_GRAYSCALE)
    im2 = cv2.imread(str(img2_path), cv2.IMREAD_GRAYSCALE)
    assert im1 is not None and im2 is not None, f"Failed to decode {img1_path} or {img2_path}"
    # Downsample 2x for fast, robust SIFT while scaling K identically
    scale = 0.5
    im1_s = cv2.resize(im1, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    im2_s = cv2.resize(im2, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    K_s = K.copy()
    K_s[0, 0] *= scale
    K_s[1, 1] *= scale
    K_s[0, 2] *= scale
    K_s[1, 2] *= scale

    sift = cv2.SIFT_create(nfeatures=4000)
    kp1, des1 = sift.detectAndCompute(im1_s, None)
    kp2, des2 = sift.detectAndCompute(im2_s, None)
    bf = cv2.BFMatcher(cv2.NORM_L2)
    matches = bf.knnMatch(des1, des2, k=2)
    good = [m for m, n in matches if m.distance < 0.75 * n.distance]
    pts1 = np.float64([kp1[m.queryIdx].pt for m in good])
    pts2 = np.float64([kp2[m.trainIdx].pt for m in good])

    E, mask = cv2.findEssentialMat(pts1, pts2, K_s, method=cv2.USAC_MAGSAC, prob=0.9999, threshold=0.75)
    n_inliers, R_21, _, pose_mask = cv2.recoverPose(E, pts1, pts2, K_s, mask=mask)
    phi_c = Rotation.from_matrix(R_21.T).as_rotvec()
    phi_a = R_ac @ phi_c
    return {
        "n_good_matches": len(good),
        "n_inliers": int(n_inliers),
        "inlier_ratio": float(n_inliers / max(len(good), 1)),
        "phi_a_x": float(phi_a[0]),
        "phi_a_y": float(phi_a[1]),
        "phi_a_z": float(phi_a[2]),
        "phi_down": float(-phi_a[2]),
    }


def integrate_applanix(t_s: np.ndarray, w_series: np.ndarray, t0_s: float, t1_s: float) -> float:
    """Trapezoidal integration of 200 Hz Applanix angular velocity over [t0_s, t1_s]."""
    # Include exact endpoints via linear interpolation on 200 Hz (5 ms) grid
    m = (t_s > t0_s) & (t_s < t1_s)
    ts = np.concatenate([[t0_s], t_s[m], [t1_s]])
    ws = np.interp(ts, t_s, w_series)
    return float(np.trapezoid(ws, ts))


def eval_curve(pairs: list[dict], t_s: np.ndarray, w_series: np.ndarray, deltas_ms: np.ndarray, sign: float = 1.0) -> np.ndarray:
    rmses = []
    for d_ms in deltas_ms:
        d_s = d_ms / 1000.0
        errs = []
        for p in pairs:
            ref = integrate_applanix(t_s, w_series, p["t0_s"] + d_s, p["t1_s"] + d_s)
            errs.append(sign * p["phi_a_z"] - ref)
        rmses.append(float(np.sqrt(np.mean(np.square(errs)))))
    return np.array(rmses)


def main() -> None:
    lock = json.loads((OUT_DIR / "TIMING_PROTOCOL_LOCK.json").read_text())
    K_reg, R_ac_reg = load_calib("boreas-2024-12-03-13-13")
    syn = verify_synthetic_sign_convention(K_reg, R_ac_reg)
    print("SYNTHETIC_SIGN_CHECK:", syn)

    all_pair_rows = []
    window_pairs = {}
    applanix_cache = {}

    for w in lock["windows"]:
        wid = w["window_id"]
        seq = w["sequence"]
        if seq not in applanix_cache:
            applanix_cache[seq] = load_applanix(seq)
        t_s, w_a = applanix_cache[seq]
        K, R_ac = load_calib(seq)
        ts_list = w["timestamps_us"]
        pairs = []
        for i in range(len(ts_list) - 1):
            t0_us, t1_us = ts_list[i], ts_list[i + 1]
            p1 = RAW_ROOT / seq / "camera" / f"{t0_us}.png"
            p2 = RAW_ROOT / seq / "camera" / f"{t1_us}.png"
            est = estimate_pair_rotation(p1, p2, K, R_ac)
            t0_s, t1_s = t0_us / 1e6, t1_us / 1e6
            ref_z_0 = integrate_applanix(t_s, w_a[:, 2], t0_s, t1_s)
            row = {
                "window_id": wid,
                "role": w["role"],
                "sequence": seq,
                "route": w["route"],
                "t0_us": t0_us,
                "t1_us": t1_us,
                "t0_s": t0_s,
                "t1_s": t1_s,
                "dt_s": t1_s - t0_s,
                "ref_phi_a_z_delta0": ref_z_0,
                **est,
            }
            pairs.append(row)
            all_pair_rows.append(row)
            print(
                f"{wid} [{i}] dt={row['dt_s']*1000:.1f}ms inliers={est['n_inliers']}/{est['n_good_matches']} "
                f"cam_z={est['phi_a_z']:+.5f} ref_z(0)={ref_z_0:+.5f} diff={est['phi_a_z']-ref_z_0:+.5f}"
            )
        window_pairs[wid] = pairs

    # Coarse-to-fine search on [-100, +100] ms
    deltas_coarse = np.arange(-100.0, 100.0 + 1e-9, 2.0)
    deltas_fine = np.arange(-100.0, 100.0 + 1e-9, 0.5)

    results = {}
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.2), sharey=False)

    for ax, w in zip(axes, lock["windows"]):
        wid = w["window_id"]
        seq = w["sequence"]
        t_s, w_a = applanix_cache[seq]
        pairs = window_pairs[wid]

        curve_z = eval_curve(pairs, t_s, w_a[:, 2], deltas_fine, sign=1.0)
        curve_wrong_sign = eval_curve(pairs, t_s, w_a[:, 2], deltas_fine, sign=-1.0)
        curve_wrong_axis = eval_curve(pairs, t_s, w_a[:, 0], deltas_fine, sign=1.0)

        best_idx = int(np.argmin(curve_z))
        best_delta = float(deltas_fine[best_idx])
        best_rmse = float(curve_z[best_idx])
        zero_idx = int(np.argmin(np.abs(deltas_fine)))
        zero_rmse = float(curve_z[zero_idx])
        max_rmse = float(np.max(curve_z))
        # Identifiability: contrast ratio (max - min) / max, and width of 1.25x min_rmse band
        contrast = float((max_rmse - best_rmse) / max(max_rmse, 1e-12))
        near_min = deltas_fine[curve_z <= best_rmse * 1.25]
        band_width_ms = float(near_min[-1] - near_min[0]) if len(near_min) > 1 else 0.0
        identifiable = bool(contrast >= 0.25 and band_width_ms <= 40.0)

        # Injected shift test on estimation window: shift camera timestamps by +25 ms and -35 ms
        injected = {}
        if w["role"] == "estimation_motion_excited":
            for shift_ms in [25.0, -35.0]:
                shifted_pairs = [
                    {**p, "t0_s": p["t0_s"] - shift_ms / 1000.0, "t1_s": p["t1_s"] - shift_ms / 1000.0}
                    for p in pairs
                ]
                c_sh = eval_curve(shifted_pairs, t_s, w_a[:, 2], deltas_fine, sign=1.0)
                d_sh = float(deltas_fine[int(np.argmin(c_sh))])
                injected[f"shift_{shift_ms:+.0f}ms"] = {
                    "expected_delta_ms": best_delta + shift_ms,
                    "recovered_delta_ms": d_sh,
                    "recovery_error_ms": float(d_sh - (best_delta + shift_ms)),
                }

        results[wid] = {
            "role": w["role"],
            "sequence": seq,
            "route": w["route"],
            "n_intervals": len(pairs),
            "best_delta_ms": best_delta,
            "best_rmse_rad": best_rmse,
            "rmse_at_0ms_rad": zero_rmse,
            "rmse_wrong_sign_min_rad": float(np.min(curve_wrong_sign)),
            "rmse_wrong_axis_min_rad": float(np.min(curve_wrong_axis)),
            "contrast_ratio": contrast,
            "band_1p25x_min_ms": [float(near_min[0]), float(near_min[-1])],
            "band_width_ms": band_width_ms,
            "identifiable": identifiable,
            "injected_shift_tests": injected,
        }

        ax.plot(deltas_fine, curve_z * 1000.0, label="Correct sign (+z)", lw=2)
        ax.plot(deltas_fine, curve_wrong_sign * 1000.0, "--", label="Wrong sign (-z)", alpha=0.7)
        ax.axvline(0.0, color="gray", ls=":", lw=1)
        ax.axvline(best_delta, color="tab:red", ls="--", lw=1.2, label=f"Best={best_delta:+.1f} ms")
        ax.set_title(f"{wid} ({w['route']})\nidentifiable={identifiable}")
        ax.set_xlabel("delta = t_phys - t_cam (ms)")
        ax.set_ylabel("RMSE (mrad)")
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(OUT_DIR / "TIMING_OBJECTIVE_CURVES.png", dpi=150)
    plt.close()

    # Cross-route verification: apply frozen delta from W_EST_REG_275 to W_VER_SUB_60 without refitting
    frozen_delta = results["W_EST_REG_275"]["best_delta_ms"]
    t_sub, w_sub = applanix_cache["boreas-2024-12-05-14-25"]
    ver_rmse_at_frozen = float(eval_curve(window_pairs["W_VER_SUB_60"], t_sub, w_sub[:, 2], np.array([frozen_delta]))[0])
    ver_rmse_at_0 = results["W_VER_SUB_60"]["rmse_at_0ms_rad"]
    ver_best_delta = results["W_VER_SUB_60"]["best_delta_ms"]
    delta_discrepancy_ms = float(abs(ver_best_delta - frozen_delta))

    # Reference interpolation uncertainty on 200 Hz (5 ms) grid is <= 2.5 ms half-step
    ref_half_step_ms = 2.5
    est_band_half = results["W_EST_REG_275"]["band_width_ms"] / 2.0
    total_unc_ms = float(np.sqrt(ref_half_step_ms**2 + max(delta_discrepancy_ms, est_band_half)**2))

    # Geometry decision per T4
    if (
        results["W_EST_REG_275"]["identifiable"]
        and results["W_VER_SUB_60"]["identifiable"]
        and delta_discrepancy_ms <= 5.0
        and total_unc_ms <= 5.0
    ):
        geom_decision = "PASS_CALIBRATED"
    elif results["W_EST_REG_275"]["identifiable"]:
        geom_decision = "TIMING_UNCERTAINTY_MODE_CANDIDATE"
    else:
        geom_decision = "BLOCKED_CAMERA_TIMING"

    verification = {
        "synthetic_sign_check": syn,
        "frozen_estimation_window": "W_EST_REG_275",
        "frozen_delta_ms": frozen_delta,
        "verification_window": "W_VER_SUB_60",
        "verification_best_delta_ms": ver_best_delta,
        "cross_route_discrepancy_ms": delta_discrepancy_ms,
        "verification_rmse_at_0ms_rad": ver_rmse_at_0,
        "verification_rmse_at_frozen_delta_rad": ver_rmse_at_frozen,
        "reference_grid_half_step_ms": ref_half_step_ms,
        "conservative_total_uncertainty_ms": total_unc_ms,
        "residual_timing_gate_ms": 5.0,
        "geometry_decision": geom_decision,
        "windows": results,
    }
    (OUT_DIR / "TIMING_VERIFICATION.json").write_text(json.dumps(verification, indent=2) + "\n")

    # Save TIMING_OFFSET_RESULTS.csv
    res_rows = []
    for wid, r in results.items():
        res_rows.append({
            "window_id": wid,
            "role": r["role"],
            "sequence": r["sequence"],
            "route": r["route"],
            "n_intervals": r["n_intervals"],
            "best_delta_ms": r["best_delta_ms"],
            "best_rmse_mrad": r["best_rmse_rad"] * 1000.0,
            "rmse_at_0ms_mrad": r["rmse_at_0ms_rad"] * 1000.0,
            "rmse_wrong_sign_min_mrad": r["rmse_wrong_sign_min_rad"] * 1000.0,
            "rmse_wrong_axis_min_mrad": r["rmse_wrong_axis_min_rad"] * 1000.0,
            "contrast_ratio": r["contrast_ratio"],
            "band_1p25x_lo_ms": r["band_1p25x_min_ms"][0],
            "band_1p25x_hi_ms": r["band_1p25x_min_ms"][1],
            "band_width_ms": r["band_width_ms"],
            "identifiable": r["identifiable"],
        })
    pd.DataFrame(res_rows).to_csv(OUT_DIR / "TIMING_OFFSET_RESULTS.csv", index=False)
    pd.DataFrame(all_pair_rows).to_csv(OUT_DIR / "TIMING_PAIR_MEASUREMENTS.csv", index=False)

    print("\n=== TIMING VERIFICATION SUMMARY ===")
    print(json.dumps({
        "frozen_delta_ms": frozen_delta,
        "verification_best_delta_ms": ver_best_delta,
        "cross_route_discrepancy_ms": delta_discrepancy_ms,
        "ver_rmse_0ms_mrad": ver_rmse_at_0 * 1000.0,
        "ver_rmse_frozen_mrad": ver_rmse_at_frozen * 1000.0,
        "conservative_total_uncertainty_ms": total_unc_ms,
        "geometry_decision": geom_decision,
    }, indent=2))


if __name__ == "__main__":
    main()
