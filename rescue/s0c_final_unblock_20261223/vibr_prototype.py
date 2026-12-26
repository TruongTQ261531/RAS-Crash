#!/usr/bin/env python3
"""Minimal standalone VIBR feasible-set prototype (Gate N1)."""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.optimize import linprog


@dataclass(frozen=True)
class VIBRProblem:
    t_s: np.ndarray                 # (N,) raw gyro timestamps in seconds (strictly increasing)
    y_obs: np.ndarray               # (N,) observed down-axis rates (NaN where missing)
    obs_mask: np.ndarray            # (N,) bool: True where observed
    eta_imu: float                  # admissible IMU observation bound (rad/s)
    l_max: float                    # slew-rate bound |x_{i+1} - x_i| <= l_max * dt_i (rad/s^2)
    cam_intervals: list[tuple[float, float]]  # list of (tau_start, tau_end) in seconds
    b_cam: np.ndarray               # (M,) visual down-axis displacement (rad)
    eps_cam: np.ndarray             # (M,) admissible visual displacement error bound (rad)


def build_hold_matrix(t_s: np.ndarray, cam_intervals: list[tuple[float, float]]) -> np.ndarray:
    """Build exact zero-order-hold intersection matrix H (M x N) in seconds."""
    n = len(t_s)
    m = len(cam_intervals)
    H = np.zeros((m, n), dtype=np.float64)
    # Cell i covers [t_s[i], t_s[i+1]) for i < n-1; last sample has 0 right-cell width
    for j, (a, b) in enumerate(cam_intervals):
        for i in range(n - 1):
            lo = max(a, float(t_s[i]))
            hi = min(b, float(t_s[i + 1]))
            if hi > lo:
                H[j, i] = hi - lo
    return H


def _build_lp_constraints(prob: VIBRProblem) -> tuple[np.ndarray, np.ndarray, list[tuple[float | None, float | None]]]:
    n = len(prob.t_s)
    bounds: list[tuple[float | None, float | None]] = []
    for i in range(n):
        if prob.obs_mask[i]:
            y = float(prob.y_obs[i])
            bounds.append((y - prob.eta_imu, y + prob.eta_imu))
        else:
            bounds.append((None, None))

    A_rows = []
    b_rows = []
    # Slew-rate constraints: |x_{i+1} - x_i| <= l_max * (t_{i+1} - t_i)
    for i in range(n - 1):
        dt = float(prob.t_s[i + 1] - prob.t_s[i])
        lim = prob.l_max * dt
        row_p = np.zeros(n)
        row_p[i + 1] = 1.0
        row_p[i] = -1.0
        A_rows.append(row_p)
        b_rows.append(lim)
        A_rows.append(-row_p)
        b_rows.append(lim)

    # Visual strip constraints: b_j - eps_j <= H_j x <= b_j + eps_j
    if len(prob.cam_intervals) > 0:
        H = build_hold_matrix(prob.t_s, prob.cam_intervals)
        for j in range(len(prob.cam_intervals)):
            A_rows.append(H[j])
            b_rows.append(float(prob.b_cam[j] + prob.eps_cam[j]))
            A_rows.append(-H[j])
            b_rows.append(float(-prob.b_cam[j] + prob.eps_cam[j]))

    A_ub = np.vstack(A_rows) if A_rows else np.zeros((0, n))
    b_ub = np.array(b_rows, dtype=np.float64) if b_rows else np.zeros(0)
    return A_ub, b_ub, bounds


def solve_projection(prob: VIBRProblem, c: np.ndarray, w_max: float | None = None) -> dict:
    """Compute exact min/max projection of c^T x over the VIBR feasible polytope."""
    A_ub, b_ub, bounds = _build_lp_constraints(prob)
    res_min = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
    if not res_min.success:
        return {"feasible": False, "abstain": True, "reason": "empty_feasible_set", "lo": np.nan, "hi": np.nan, "mid": np.nan, "width": np.nan}
    res_max = linprog(-c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
    if not res_max.success:
        return {"feasible": False, "abstain": True, "reason": "unbounded_or_infeasible", "lo": np.nan, "hi": np.nan, "mid": np.nan, "width": np.nan}
    lo = float(res_min.fun)
    hi = float(-res_max.fun)
    width = hi - lo
    abstain = bool(w_max is not None and width > w_max)
    return {
        "feasible": True,
        "abstain": abstain,
        "reason": "low_observability_width" if abstain else "accepted",
        "lo": lo,
        "hi": hi,
        "mid": 0.5 * (lo + hi),
        "width": width,
        "x_min": res_min.x,
        "x_max": res_max.x,
    }


def single_strip_intersection(prob: VIBRProblem, strip_idx: int) -> dict:
    """Control B3: sensor-only feasible projection intersected with a single camera strip."""
    prob_imu = VIBRProblem(
        t_s=prob.t_s,
        y_obs=prob.y_obs,
        obs_mask=prob.obs_mask,
        eta_imu=prob.eta_imu,
        l_max=prob.l_max,
        cam_intervals=[],
        b_cam=np.zeros(0),
        eps_cam=np.zeros(0),
    )
    H = build_hold_matrix(prob.t_s, prob.cam_intervals)
    a, b = prob.cam_intervals[strip_idx]
    dt_j = b - a
    c = H[strip_idx] / dt_j
    imu_res = solve_projection(prob_imu, c)
    if not imu_res["feasible"]:
        return imu_res
    cam_lo = float((prob.b_cam[strip_idx] - prob.eps_cam[strip_idx]) / dt_j)
    cam_hi = float((prob.b_cam[strip_idx] + prob.eps_cam[strip_idx]) / dt_j)
    lo = max(imu_res["lo"], cam_lo)
    hi = min(imu_res["hi"], cam_hi)
    if lo > hi + 1e-12:
        return {"feasible": False, "abstain": True, "reason": "empty_intersection", "lo": np.nan, "hi": np.nan, "mid": np.nan, "width": np.nan}
    lo = min(lo, hi)
    return {"feasible": True, "abstain": False, "reason": "accepted", "lo": lo, "hi": hi, "mid": 0.5 * (lo + hi), "width": hi - lo}
