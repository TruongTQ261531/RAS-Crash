#!/usr/bin/env python3
"""Gate N2: Locked small development feasibility pilot (B0-B4 vs VIBR)."""
from __future__ import annotations

import io
import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.optimize import linprog

from vibr_timing_aware import build_hold_matrix, make_covering_grid


OUT_DIR = Path("rescue/s0c_timing_uncertainty_pilot_20261223")
RAW_ROOT = Path("rescue/raw_sample")


def load_dmu_down(seq: str) -> tuple[np.ndarray, np.ndarray]:
    raw = (RAW_ROOT / seq / "imu/dmu_imu.csv").read_bytes()
    dmu = pd.read_csv(io.BytesIO(raw[:raw.rfind(b"\n")]))
    T_ad = np.loadtxt(RAW_ROOT / seq / "calib/T_applanix_dmu.txt")
    R_ad = T_ad[:3, :3]
    t_s = dmu["time"].to_numpy(dtype=np.float64) / 1e9
    w_d = dmu[["wx", "wy", "wz"]].to_numpy(dtype=np.float64)
    # Physical target: body down-axis angular rate d_A^T R_A_D omega_D, d_A = [0, 0, -1]
    x_down = -(R_ad[2, :] @ w_d.T)
    return t_s, x_down


def build_sparse_lp(
    t_s: np.ndarray,
    y_obs: np.ndarray,
    obs_mask: np.ndarray,
    eta_imu: float,
    l_max: float,
    cam_intervals: list[tuple[float, float]],
    b_cam: np.ndarray,
    eps_cam: float,
    delta_s: float,
    h_half_s: float,
    strip_indices: list[int],
) -> tuple[sparse.csc_matrix, np.ndarray, list[tuple[float | None, float | None]]]:
    n = len(t_s)
    bounds = [
        (float(y_obs[i] - eta_imu), float(y_obs[i] + eta_imu)) if obs_mask[i] else (None, None)
        for i in range(n)
    ]
    rows_r, rows_c, rows_v, b_ub = [], [], [], []
    row_idx = 0
    # Slew-rate constraints
    for i in range(n - 1):
        lim = l_max * float(t_s[i + 1] - t_s[i])
        rows_r.extend([row_idx, row_idx])
        rows_c.extend([i + 1, i])
        rows_v.extend([1.0, -1.0])
        b_ub.append(lim)
        row_idx += 1
        rows_r.extend([row_idx, row_idx])
        rows_c.extend([i + 1, i])
        rows_v.extend([-1.0, 1.0])
        b_ub.append(lim)
        row_idx += 1

    if strip_indices:
        H = build_hold_matrix(t_s, cam_intervals, delta_s=delta_s)
        for j in strip_indices:
            dt_j = cam_intervals[j][1] - cam_intervals[j][0]
            eps_tot = eps_cam + l_max * dt_j * h_half_s
            nz = np.nonzero(H[j])[0]
            if len(nz) == 0:
                continue
            vals = H[j, nz]
            rows_r.extend([row_idx] * len(nz))
            rows_c.extend(nz.tolist())
            rows_v.extend(vals.tolist())
            b_ub.append(float(b_cam[j]) + eps_tot)
            row_idx += 1
            rows_r.extend([row_idx] * len(nz))
            rows_c.extend(nz.tolist())
            rows_v.extend((-vals).tolist())
            b_ub.append(float(-b_cam[j]) + eps_tot)
            row_idx += 1

    A_ub = sparse.csc_matrix((rows_v, (rows_r, rows_c)), shape=(row_idx, n))
    return A_ub, np.array(b_ub, dtype=np.float64), bounds


def solve_union_samples(
    t_s: np.ndarray,
    y_obs: np.ndarray,
    obs_mask: np.ndarray,
    target_indices: np.ndarray,
    eta_imu: float,
    l_max: float,
    cam_intervals: list[tuple[float, float]],
    b_cam: np.ndarray,
    eps_cam: float,
    delta_lo: float,
    delta_hi: float,
    grid_step_s: float,
    strip_mode: str,  # "none", "single", "all"
    w_max: float,
) -> dict:
    n = len(t_s)
    m_cnt = len(target_indices)
    lo_arr = np.full(m_cnt, np.nan)
    hi_arr = np.full(m_cnt, np.nan)
    acc_arr = np.zeros(m_cnt, dtype=bool)
    feas_arr = np.zeros(m_cnt, dtype=bool)

    grid, h_half = make_covering_grid(delta_lo, delta_hi, grid_step_s)
    delta_mid = 0.5 * (delta_lo + delta_hi)

    if strip_mode == "none":
        A_ub, b_ub, bounds = build_sparse_lp(t_s, y_obs, obs_mask, eta_imu, l_max, [], np.zeros(0), eps_cam, 0.0, 0.0, [])
        for idx_pos, k in enumerate(target_indices):
            c = np.zeros(n)
            c[k] = 1.0
            r1 = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
            r2 = linprog(-c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
            if r1.success and r2.success:
                lo, hi = float(r1.fun), float(-r2.fun)
                lo_arr[idx_pos], hi_arr[idx_pos] = lo, hi
                feas_arr[idx_pos] = True
                acc_arr[idx_pos] = (hi - lo) <= w_max
    elif strip_mode == "all":
        all_strips = list(range(len(cam_intervals)))
        # Prebuild LP per grid point
        lps = [
            build_sparse_lp(t_s, y_obs, obs_mask, eta_imu, l_max, cam_intervals, b_cam, eps_cam, float(d), h_half, all_strips)
            for d in grid
        ]
        # Check feasibility per grid point once (with zero objective)
        feas_lps = []
        c0 = np.zeros(n)
        for A_ub, b_ub, bounds in lps:
            r0 = linprog(c0, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
            if r0.success:
                feas_lps.append((A_ub, b_ub, bounds))
        if feas_lps:
            for idx_pos, k in enumerate(target_indices):
                c = np.zeros(n)
                c[k] = 1.0
                los, his = [], []
                for A_ub, b_ub, bounds in feas_lps:
                    r1 = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
                    r2 = linprog(-c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
                    if r1.success and r2.success:
                        los.append(float(r1.fun))
                        his.append(float(-r2.fun))
                if los:
                    lo, hi = min(los), max(his)
                    lo_arr[idx_pos], hi_arr[idx_pos] = lo, hi
                    feas_arr[idx_pos] = True
                    acc_arr[idx_pos] = (hi - lo) <= w_max
    elif strip_mode == "single":
        # Group target samples by which valid camera strip covers them at delta_mid
        strip_to_targets: dict[int | None, list[tuple[int, int]]] = {}
        for idx_pos, k in enumerate(target_indices):
            tk = float(t_s[k])
            found = None
            for j, (a, b) in enumerate(cam_intervals):
                if (a + delta_mid) <= tk <= (b + delta_mid):
                    found = j
                    break
            strip_to_targets.setdefault(found, []).append((idx_pos, int(k)))
        for j, items in strip_to_targets.items():
            strips = [] if j is None else [j]
            lps = [
                build_sparse_lp(t_s, y_obs, obs_mask, eta_imu, l_max, cam_intervals, b_cam, eps_cam, float(d), h_half, strips)
                for d in (grid if strips else [0.0])
            ]
            feas_lps = []
            c0 = np.zeros(n)
            for A_ub, b_ub, bounds in lps:
                if linprog(c0, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs").success:
                    feas_lps.append((A_ub, b_ub, bounds))
            if not feas_lps:
                continue
            for idx_pos, k in items:
                c = np.zeros(n)
                c[k] = 1.0
                los, his = [], []
                for A_ub, b_ub, bounds in feas_lps:
                    r1 = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
                    r2 = linprog(-c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
                    if r1.success and r2.success:
                        los.append(float(r1.fun))
                        his.append(float(-r2.fun))
                if los:
                    lo, hi = min(los), max(his)
                    lo_arr[idx_pos], hi_arr[idx_pos] = lo, hi
                    feas_arr[idx_pos] = True
                    acc_arr[idx_pos] = (hi - lo) <= w_max
    else:
        raise ValueError(strip_mode)

    mid_arr = 0.5 * (lo_arr + hi_arr)
    return {"lo": lo_arr, "hi": hi_arr, "mid": mid_arr, "feasible": feas_arr, "accepted": acc_arr}


def solve_tikhonov_smoother(
    t_s: np.ndarray,
    y_obs: np.ndarray,
    obs_mask: np.ndarray,
    cam_intervals: list[tuple[float, float]],
    b_cam: np.ndarray,
    delta_mid: float,
    use_camera: bool,
    lam_smooth: float = 1e-3,
    w_imu: float = 1.0 / (0.005**2),
    w_cam: float = 1.0 / (0.0015**2),
) -> np.ndarray:
    """Closed-form two-sided second-difference smoother (B1 if no camera, B4 if joint camera+IMU)."""
    n = len(t_s)
    # Second difference matrix D2
    D2 = np.zeros((n - 2, n))
    for i in range(n - 2):
        D2[i, i] = 1.0
        D2[i, i + 1] = -2.0
        D2[i, i + 2] = 1.0
    A = lam_smooth * (D2.T @ D2)
    rhs = np.zeros(n)
    idx_obs = np.where(obs_mask)[0]
    A[idx_obs, idx_obs] += w_imu
    rhs[idx_obs] += w_imu * y_obs[idx_obs]
    if use_camera and len(cam_intervals) > 0:
        H = build_hold_matrix(t_s, cam_intervals, delta_s=delta_mid)
        A += w_cam * (H.T @ H)
        rhs += w_cam * (H.T @ b_cam)
    return np.linalg.solve(A, rhs)


def eval_metrics(x_true: np.ndarray, pred: np.ndarray, lo: np.ndarray, hi: np.ndarray, feas: np.ndarray, acc: np.ndarray) -> dict:
    n_tot = len(x_true)
    n_feas = int(np.sum(feas))
    n_acc = int(np.sum(acc))
    if n_acc == 0:
        return {
            "n_samples": n_tot,
            "n_feasible": n_feas,
            "n_accepted": 0,
            "acceptance_rate": 0.0,
            "mae": np.nan,
            "rmse": np.nan,
            "containment": np.nan,
            "median_width": np.nan,
            "mean_width": np.nan,
        }
    err = np.abs(pred[acc] - x_true[acc])
    mae = float(np.mean(err))
    rmse = float(np.sqrt(np.mean(err**2)))
    if np.all(np.isfinite(lo[acc])) and np.all(np.isfinite(hi[acc])):
        cont = float(np.mean((x_true[acc] >= lo[acc] - 1e-9) & (x_true[acc] <= hi[acc] + 1e-9)))
        w = hi[acc] - lo[acc]
        med_w = float(np.median(w))
        mean_w = float(np.mean(w))
    else:
        cont, med_w, mean_w = np.nan, np.nan, np.nan
    return {
        "n_samples": n_tot,
        "n_feasible": n_feas,
        "n_accepted": n_acc,
        "acceptance_rate": float(n_acc / n_tot),
        "mae": mae,
        "rmse": rmse,
        "containment": cont,
        "median_width": med_w,
        "mean_width": mean_w,
    }


def run_pilot(delta_lo_ms: float, delta_hi_ms: float, tag: str, grid_step_ms_override: float | None = None) -> pd.DataFrame:
    proto = json.loads((OUT_DIR / "DEV_PILOT_PROTOCOL.json").read_text())
    lock = json.loads((OUT_DIR / "AMENDED_PROTOCOL_LOCK.json").read_text())
    pairs_df = pd.read_csv(OUT_DIR / "TIMING_PAIR_CACHE.csv")
    fp = proto["frozen_parameters"]

    delta_lo = delta_lo_ms / 1000.0
    delta_hi = delta_hi_ms / 1000.0
    delta_mid = 0.5 * (delta_lo + delta_hi)
    grid_step_s = (grid_step_ms_override or fp["grid_step_ms"]) / 1000.0
    eta_imu = fp["eta_imu_rad_s"]
    l_max = fp["l_max_rad_s2"]
    eps_cam = fp["eps_cam_rad"]
    w_max = fp["w_max_abstention_rad_s"]
    inlier_gate = fp["visual_inlier_gate"]
    margin_s = proto["context_margin_s"]

    dmu_cache = {}
    rows = []

    for w in lock["windows"]:
        wid = w["window_id"]
        seq = w["sequence"]
        route = w["route"]
        if seq not in dmu_cache:
            dmu_cache[seq] = load_dmu_down(seq)
        t_all, x_all = dmu_cache[seq]
        t0_cam = w["timestamps_us"][0] / 1e6
        t1_cam = w["timestamps_us"][-1] / 1e6
        t_mid = 0.5 * (t0_cam + t1_cam)

        # Extract local slice [t0_cam - margin, t1_cam + margin]
        m_loc = (t_all >= t0_cam - margin_s) & (t_all <= t1_cam + margin_s)
        t_s = t_all[m_loc]
        x_full = x_all[m_loc]
        assert np.all(np.diff(t_s) < 0.0075), f"Native DMU gap inside {wid}!"

        # Valid camera pairs passing inlier gate
        wp = pairs_df[(pairs_df["window_id"] == wid) & (pairs_df["n_inliers"] >= inlier_gate)].sort_values("pair_idx")
        cam_intervals = [(float(r["t0_s"]), float(r["t1_s"])) for _, r in wp.iterrows()]
        b_cam = wp["phi_down"].to_numpy(dtype=np.float64)

        for dur_ms in proto["dropout_durations_ms"]:
            half_d = (dur_ms / 1000.0) / 2.0
            mask_drop = (t_s >= t_mid - half_d) & (t_s <= t_mid + half_d)
            obs_mask = ~mask_drop
            target_idx = np.where(mask_drop)[0]
            y_obs = np.where(obs_mask, x_full, np.nan)
            x_true = x_full[target_idx]

            # B0: Linear interpolation
            t0_run = time.perf_counter()
            x_b0 = np.interp(t_s[target_idx], t_s[obs_mask], y_obs[obs_mask])
            rt_b0 = (time.perf_counter() - t0_run) * 1000.0
            rows.append({
                "envelope_tag": tag, "window_id": wid, "route": route, "wz_range": w["applanix_wz_range_rad_s"],
                "n_valid_cam_pairs": len(cam_intervals), "duration_ms": dur_ms, "method": "B0_linear",
                "runtime_ms": rt_b0,
                **eval_metrics(x_true, x_b0, np.full_like(x_true, np.nan), np.full_like(x_true, np.nan), np.ones(len(x_true), bool), np.ones(len(x_true), bool)),
            })

            # B1: IMU-only smoother + sensor-only feasible interval
            t0_run = time.perf_counter()
            x_b1_full = solve_tikhonov_smoother(t_s, y_obs, obs_mask, [], np.zeros(0), delta_mid, use_camera=False)
            b1_int = solve_union_samples(t_s, y_obs, obs_mask, target_idx, eta_imu, l_max, [], np.zeros(0), eps_cam, delta_lo, delta_hi, grid_step_s, "none", w_max)
            rt_b1 = (time.perf_counter() - t0_run) * 1000.0
            rows.append({
                "envelope_tag": tag, "window_id": wid, "route": route, "wz_range": w["applanix_wz_range_rad_s"],
                "n_valid_cam_pairs": len(cam_intervals), "duration_ms": dur_ms, "method": "B1_imu_only_smoother",
                "runtime_ms": rt_b1,
                **eval_metrics(x_true, x_b1_full[target_idx], b1_int["lo"], b1_int["hi"], b1_int["feasible"], b1_int["accepted"]),
            })

            # B2: Camera-only b_j / dt_j at delta_mid
            t0_run = time.perf_counter()
            b2_pred = np.full(len(x_true), np.nan)
            b2_lo = np.full(len(x_true), np.nan)
            b2_hi = np.full(len(x_true), np.nan)
            b2_acc = np.zeros(len(x_true), dtype=bool)
            for pos, k in enumerate(target_idx):
                tk = float(t_s[k])
                for j, (a, b) in enumerate(cam_intervals):
                    if (a + delta_mid) <= tk <= (b + delta_mid):
                        dt_j = b - a
                        rate = b_cam[j] / dt_j
                        # Include timing shift margin l_max * |delta_hi - delta_lo|/2
                        half_env = 0.5 * (delta_hi - delta_lo)
                        rad_band = eps_cam / dt_j + l_max * half_env
                        b2_pred[pos] = rate
                        b2_lo[pos] = rate - rad_band
                        b2_hi[pos] = rate + rad_band
                        b2_acc[pos] = (2.0 * rad_band) <= w_max
                        break
            rt_b2 = (time.perf_counter() - t0_run) * 1000.0
            rows.append({
                "envelope_tag": tag, "window_id": wid, "route": route, "wz_range": w["applanix_wz_range_rad_s"],
                "n_valid_cam_pairs": len(cam_intervals), "duration_ms": dur_ms, "method": "B2_camera_div_dt",
                "runtime_ms": rt_b2,
                **eval_metrics(x_true, b2_pred, b2_lo, b2_hi, b2_acc, b2_acc),
            })

            # B3: Single-strip timing-aware union
            t0_run = time.perf_counter()
            b3 = solve_union_samples(t_s, y_obs, obs_mask, target_idx, eta_imu, l_max, cam_intervals, b_cam, eps_cam, delta_lo, delta_hi, grid_step_s, "single", w_max)
            rt_b3 = (time.perf_counter() - t0_run) * 1000.0
            rows.append({
                "envelope_tag": tag, "window_id": wid, "route": route, "wz_range": w["applanix_wz_range_rad_s"],
                "n_valid_cam_pairs": len(cam_intervals), "duration_ms": dur_ms, "method": "B3_single_strip_timing_aware",
                "runtime_ms": rt_b3,
                **eval_metrics(x_true, b3["mid"], b3["lo"], b3["hi"], b3["feasible"], b3["accepted"]),
            })

            # B4: Joint camera+IMU temporal smoother (same info)
            t0_run = time.perf_counter()
            x_b4_full = solve_tikhonov_smoother(t_s, y_obs, obs_mask, cam_intervals, b_cam, delta_mid, use_camera=True)
            # Matched conservative band around B4 using VIBR's half-width? No, use fixed empirical residual band = eps_cam/0.1 + l_max*(delta_hi-delta_lo)/2
            b4_half = eps_cam / 0.1 + l_max * 0.5 * (delta_hi - delta_lo)
            b4_pred = x_b4_full[target_idx]
            b4_acc = np.full(len(x_true), (2.0 * b4_half) <= w_max, dtype=bool)
            rt_b4 = (time.perf_counter() - t0_run) * 1000.0
            rows.append({
                "envelope_tag": tag, "window_id": wid, "route": route, "wz_range": w["applanix_wz_range_rad_s"],
                "n_valid_cam_pairs": len(cam_intervals), "duration_ms": dur_ms, "method": "B4_joint_camera_imu_smoother",
                "runtime_ms": rt_b4,
                **eval_metrics(x_true, b4_pred, b4_pred - b4_half, b4_pred + b4_half, np.ones(len(x_true), bool), b4_acc),
            })

            # VIBR: Multi-interval timing-aware union
            t0_run = time.perf_counter()
            vb = solve_union_samples(t_s, y_obs, obs_mask, target_idx, eta_imu, l_max, cam_intervals, b_cam, eps_cam, delta_lo, delta_hi, grid_step_s, "all", w_max)
            rt_vb = (time.perf_counter() - t0_run) * 1000.0
            rows.append({
                "envelope_tag": tag, "window_id": wid, "route": route, "wz_range": w["applanix_wz_range_rad_s"],
                "n_valid_cam_pairs": len(cam_intervals), "duration_ms": dur_ms, "method": "VIBR_multi_interval_timing_aware",
                "runtime_ms": rt_vb,
                **eval_metrics(x_true, vb["mid"], vb["lo"], vb["hi"], vb["feasible"], vb["accepted"]),
            })

    return pd.DataFrame(rows)


def main() -> None:
    env_rec = json.loads((OUT_DIR / "TIMING_ENVELOPE_RECEIPT.json").read_text())
    d_lo, d_hi = env_rec["frozen_envelope_ms"]

    df_main = run_pilot(d_lo, d_hi, "frozen_empirical_D")
    df_stress = run_pilot(-100.0, 100.0, "stress_100ms", grid_step_ms_override=20.0)
    df_all = pd.concat([df_main, df_stress], ignore_index=True)
    df_all.to_csv(OUT_DIR / "DEV_PILOT_RESULTS.csv", index=False)

    print("=== MAIN PILOT SUMMARY (frozen D = [{:.1f}, {:.1f}] ms, all 5 windows x 4 durations = 20 cases) ===".format(d_lo, d_hi))
    agg = df_main.groupby("method", as_index=False).agg(
        acceptance_rate=("acceptance_rate", "mean"),
        mae=("mae", "mean"),
        rmse=("rmse", "mean"),
        containment=("containment", "mean"),
        median_width=("median_width", "median"),
        mean_width=("mean_width", "mean"),
        mean_runtime_ms=("runtime_ms", "mean"),
    )
    print(agg.to_string(index=False))

    print("\n=== MAIN PILOT BY DURATION (B3 vs B4 vs VIBR) ===")
    sub = df_main[df_main["method"].isin(["B3_single_strip_timing_aware", "B4_joint_camera_imu_smoother", "VIBR_multi_interval_timing_aware"])]
    by_dur = sub.groupby(["duration_ms", "method"], as_index=False).agg(
        acc=("acceptance_rate", "mean"),
        mae=("mae", "mean"),
        cont=("containment", "mean"),
        med_w=("median_width", "median"),
    )
    print(by_dur.to_string(index=False))

    print("\n=== MAIN PILOT BY ROUTE (VIBR vs B3 vs B4) ===")
    by_route = sub.groupby(["route", "method"], as_index=False).agg(
        acc=("acceptance_rate", "mean"),
        mae=("mae", "mean"),
        cont=("containment", "mean"),
        med_w=("median_width", "median"),
    )
    print(by_route.to_string(index=False))

    print("\n=== STRESS TEST SUMMARY (D = [-100, +100] ms) ===")
    agg_s = df_stress.groupby("method", as_index=False).agg(
        acceptance_rate=("acceptance_rate", "mean"),
        mae=("mae", "mean"),
        containment=("containment", "mean"),
        median_width=("median_width", "median"),
    )
    print(agg_s.to_string(index=False))

    # Evaluate predeclared decision rule strictly
    proto = json.loads((OUT_DIR / "DEV_PILOT_PROTOCOL.json").read_text())
    rule = proto["predeclared_decision_rule"]
    m_map = agg.set_index("method").to_dict(orient="index")
    b3_w = m_map["B3_single_strip_timing_aware"]["median_width"]
    vb_w = m_map["VIBR_multi_interval_timing_aware"]["median_width"]
    w_red_pct = float((b3_w - vb_w) / b3_w * 100.0) if b3_w > 0 else np.nan
    b3_cont = m_map["B3_single_strip_timing_aware"]["containment"]
    vb_cont = m_map["VIBR_multi_interval_timing_aware"]["containment"]
    cont_diff = float(vb_cont - b3_cont)
    b4_mae = m_map["B4_joint_camera_imu_smoother"]["mae"]
    vb_mae = m_map["VIBR_multi_interval_timing_aware"]["mae"]
    mae_ratio = float(vb_mae / b4_mae) if b4_mae > 0 else np.nan
    vb_acc = m_map["VIBR_multi_interval_timing_aware"]["acceptance_rate"]

    pass_w = bool(w_red_pct >= rule["min_median_width_reduction_vs_B3_pct"])
    pass_c = bool(cont_diff >= rule["min_containment_diff_vs_B3"])
    pass_e = bool(mae_ratio <= rule["max_point_mae_ratio_vs_B4"])
    pass_a = bool(vb_acc >= rule["min_acceptance_rate"])
    if pass_w and pass_c and pass_e and pass_a:
        n2_decision = "PASS_DEV_FEASIBILITY"
    elif pass_c and pass_a and (w_red_pct > 0.0):
        n2_decision = "INCONCLUSIVE"
    else:
        n2_decision = "FAIL_FEASIBILITY"

    summary = {
        "envelope_ms": [d_lo, d_hi],
        "n_windows": 5,
        "n_durations": 4,
        "n_cases": 20,
        "method_summary": m_map,
        "stress_100ms_summary": agg_s.set_index("method").to_dict(orient="index"),
        "decision_checks": {
            "width_reduction_vs_B3_pct": w_red_pct,
            "pass_width_reduction_ge_10pct": pass_w,
            "containment_diff_vs_B3": cont_diff,
            "pass_containment_ge_minus_0p02": pass_c,
            "mae_ratio_vs_B4": mae_ratio,
            "pass_mae_ratio_le_1p15": pass_e,
            "vibr_acceptance_rate": vb_acc,
            "pass_acceptance_ge_0p60": pass_a,
        },
        "gate_n2_decision": n2_decision,
    }
    (OUT_DIR / "DEV_PILOT_SUMMARY.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("\n=== GATE N2 DECISION ===")
    print(json.dumps(summary["decision_checks"], indent=2))
    print("GATE_N2 =", n2_decision)


if __name__ == "__main__":
    main()
