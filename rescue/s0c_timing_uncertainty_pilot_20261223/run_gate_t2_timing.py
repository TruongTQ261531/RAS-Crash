#!/usr/bin/env python3
"""Gate T2: Multi-window dev timing audit & empirical envelope lock (S0c Amendment)."""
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


OUT_DIR = Path("rescue/s0c_timing_uncertainty_pilot_20261223")
RAW_ROOT = Path("rescue/raw_sample")


def load_applanix(seq: str) -> tuple[np.ndarray, np.ndarray]:
    raw = (RAW_ROOT / seq / "applanix/gps_post_process.csv").read_bytes()
    df = pd.read_csv(io.BytesIO(raw[:raw.rfind(b"\n")]))
    t_s = df["GPSTime"].to_numpy(dtype=np.float64)
    w_a = np.column_stack([
        df["angvel_x"].to_numpy(dtype=np.float64),
        df["angvel_y"].to_numpy(dtype=np.float64),
        df["angvel_z"].to_numpy(dtype=np.float64),
    ])
    return t_s, w_a


def load_calib(seq: str) -> tuple[np.ndarray, np.ndarray]:
    cdir = RAW_ROOT / seq / "calib"
    K = np.loadtxt(cdir / "P_camera.txt")[:3, :3].copy()
    T_al = np.loadtxt(cdir / "T_applanix_lidar.txt")
    T_cl = np.loadtxt(cdir / "T_camera_lidar.txt")
    R_ac = T_al[:3, :3] @ T_cl[:3, :3].T
    return K, R_ac


def estimate_pair_rotation(img1_path: Path, img2_path: Path, K: np.ndarray, R_ac: np.ndarray) -> dict:
    im1 = cv2.imread(str(img1_path), cv2.IMREAD_GRAYSCALE)
    im2 = cv2.imread(str(img2_path), cv2.IMREAD_GRAYSCALE)
    assert im1 is not None and im2 is not None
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
    n_inliers, R_21, _, _ = cv2.recoverPose(E, pts1, pts2, K_s, mask=mask)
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


def integrate_ref(t_s: np.ndarray, w_series: np.ndarray, t0_s: float, t1_s: float) -> float:
    m = (t_s > t0_s) & (t_s < t1_s)
    ts = np.concatenate([[t0_s], t_s[m], [t1_s]])
    ws = np.interp(ts, t_s, w_series)
    return float(np.trapezoid(ws, ts))


def eval_curve(pairs: list[dict], t_s: np.ndarray, w_series: np.ndarray, deltas_ms: np.ndarray, sign: float = 1.0) -> np.ndarray:
    rmses = []
    for d_ms in deltas_ms:
        d_s = d_ms / 1000.0
        errs = [sign * p["phi_a_z"] - integrate_ref(t_s, w_series, p["t0_s"] + d_s, p["t1_s"] + d_s) for p in pairs]
        rmses.append(float(np.sqrt(np.mean(np.square(errs)))))
    return np.array(rmses)


def main() -> None:
    lock = json.loads((OUT_DIR / "AMENDED_PROTOCOL_LOCK.json").read_text())
    crit = lock["timing_audit_rules"]["identifiability_criteria"]
    deltas_ms = np.arange(-100.0, 100.0 + 1e-9, 0.5)

    app_cache = {}
    pair_rows = []
    win_rows = []
    fig, axes = plt.subplots(1, len(lock["windows"]), figsize=(18, 3.8))

    for ax, w in zip(axes, lock["windows"]):
        wid = w["window_id"]
        seq = w["sequence"]
        if seq not in app_cache:
            app_cache[seq] = load_applanix(seq)
        t_s, w_a = app_cache[seq]
        K, R_ac = load_calib(seq)
        ts_list = w["timestamps_us"]
        pairs = []
        for i in range(len(ts_list) - 1):
            t0_us, t1_us = ts_list[i], ts_list[i + 1]
            est = estimate_pair_rotation(
                RAW_ROOT / seq / "camera" / f"{t0_us}.png",
                RAW_ROOT / seq / "camera" / f"{t1_us}.png",
                K,
                R_ac,
            )
            t0_s, t1_s = t0_us / 1e6, t1_us / 1e6
            ref_z0 = integrate_ref(t_s, w_a[:, 2], t0_s, t1_s)
            row = {
                "window_id": wid,
                "route": w["route"],
                "role": w["role"],
                "sequence": seq,
                "pair_idx": i,
                "t0_us": t0_us,
                "t1_us": t1_us,
                "t0_s": t0_s,
                "t1_s": t1_s,
                "dt_s": t1_s - t0_s,
                "ref_phi_a_z_0": ref_z0,
                **est,
            }
            pairs.append(row)
            pair_rows.append(row)

        curve = eval_curve(pairs, t_s, w_a[:, 2], deltas_ms, sign=1.0)
        curve_ws = eval_curve(pairs, t_s, w_a[:, 2], deltas_ms, sign=-1.0)
        best_i = int(np.argmin(curve))
        best_d = float(deltas_ms[best_i])
        best_rmse = float(curve[best_i])
        rmse_0 = float(curve[int(np.argmin(np.abs(deltas_ms)))])
        ws_min = float(np.min(curve_ws))
        contrast = float((np.max(curve) - best_rmse) / max(np.max(curve), 1e-12))
        min_inliers = min(p["n_inliers"] for p in pairs)
        ws_ratio = float(ws_min / max(best_rmse, 1e-12))
        identifiable = bool(
            min_inliers >= crit["min_inliers_per_pair"]
            and w["applanix_wz_range_rad_s"] >= crit["min_applanix_wz_range_rad_s"]
            and ws_ratio >= crit["min_wrong_sign_rmse_ratio"]
            and contrast >= crit["min_contrast_ratio"]
        )
        # Curvature-based interpolation error diagnostic on Applanix 200 Hz grid
        m_span = (t_s >= ts_list[0] / 1e6) & (t_s <= ts_list[-1] / 1e6)
        w_seg = w_a[m_span, 2]
        d2w_max = float(np.max(np.abs(np.diff(w_seg, n=2))) / (0.005**2)) if len(w_seg) > 3 else 0.0
        interp_rate_err = float(d2w_max * (0.005**2) / 8.0)

        win_rows.append({
            "window_id": wid,
            "route": w["route"],
            "role": w["role"],
            "sequence": seq,
            "n_intervals": len(pairs),
            "wz_range_rad_s": w["applanix_wz_range_rad_s"],
            "min_inliers": min_inliers,
            "best_delta_ms": best_d,
            "best_rmse_mrad": best_rmse * 1000.0,
            "rmse_at_0ms_mrad": rmse_0 * 1000.0,
            "wrong_sign_min_mrad": ws_min * 1000.0,
            "wrong_sign_ratio": ws_ratio,
            "contrast_ratio": contrast,
            "interp_rate_bound_rad_s": interp_rate_err,
            "identifiable": identifiable,
        })
        print(
            f"{wid:10s} ({w['route']:10s} | {w['role'][:10]:10s}) inliers>={min_inliers:4d} "
            f"delta={best_d:+5.1f}ms rmse={best_rmse*1000:.3f}mrad (0ms:{rmse_0*1000:.3f}) "
            f"ws_ratio={ws_ratio:.1f}x ident={identifiable}"
        )

        ax.plot(deltas_ms, curve * 1000.0, lw=2, label="+z")
        ax.plot(deltas_ms, curve_ws * 1000.0, "--", alpha=0.6, label="-z")
        ax.axvline(0.0, color="gray", ls=":", lw=1)
        ax.axvline(best_d, color="tab:red", ls="--", lw=1.2, label=f"{best_d:+.1f}ms")
        ax.set_title(f"{wid} ({w['route']})\nident={identifiable}")
        ax.set_xlabel("delta (ms)")
        ax.set_ylabel("RMSE (mrad)")
        ax.legend(fontsize=7)
        ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(OUT_DIR / "TIMING_OBJECTIVE_CURVES_T2.png", dpi=150)
    plt.close()

    wdf = pd.DataFrame(win_rows)
    wdf.to_csv(OUT_DIR / "TIMING_WINDOW_RESULTS.csv", index=False)
    pd.DataFrame(pair_rows).to_csv(OUT_DIR / "TIMING_PAIR_CACHE.csv", index=False)

    # Freeze empirical admissible timing envelope using timing_calibration windows ONLY
    cal_df = wdf[(wdf["role"] == "timing_calibration") & (wdf["identifiable"])]
    ver_df = wdf[wdf["role"].str.startswith("timing_verification")]
    margin_ms = 5.0
    d_lo = float(cal_df["best_delta_ms"].min() - margin_ms)
    d_hi = float(cal_df["best_delta_ms"].max() + margin_ms)

    ver_checks = []
    for _, r in ver_df.iterrows():
        inside = bool(d_lo <= r["best_delta_ms"] <= d_hi) if r["identifiable"] else None
        ver_checks.append({
            "window_id": r["window_id"],
            "route": r["route"],
            "identifiable": bool(r["identifiable"]),
            "best_delta_ms": float(r["best_delta_ms"]),
            "inside_frozen_envelope": inside,
        })

    # Also compute empirical visual residual scale on calibration windows (at best_delta) for Gate N2
    cal_res_mrad = cal_df["best_rmse_mrad"].tolist()
    receipt = {
        "envelope_id": "EMPIRICAL_DEV_TIMING_ENVELOPE_20261223",
        "calibrated_on_windows": cal_df["window_id"].tolist(),
        "calibration_deltas_ms": cal_df["best_delta_ms"].tolist(),
        "predeclared_allowance_margin_ms": margin_ms,
        "frozen_envelope_ms": [d_lo, d_hi],
        "stress_envelope_ms": [-100.0, 100.0],
        "calibration_best_rmse_mrad": cal_res_mrad,
        "verification_checks": ver_checks,
        "all_identifiable_verification_inside_envelope": all(
            c["inside_frozen_envelope"] for c in ver_checks if c["identifiable"]
        ),
        "scientific_caveat": "Empirically calibrated on 3 dev windows across Regional and Suburbs; NOT a guaranteed universal bound for all Boreas-RT sequences.",
    }
    (OUT_DIR / "TIMING_ENVELOPE_RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print("\n=== TIMING ENVELOPE RECEIPT ===")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
