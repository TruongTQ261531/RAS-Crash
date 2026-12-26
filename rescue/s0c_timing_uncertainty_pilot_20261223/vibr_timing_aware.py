#!/usr/bin/env python3
"""Gate U: Timing-uncertainty-aware VIBR feasible-set prototype."""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.optimize import linprog


@dataclass(frozen=True)
class TimingAwareVIBRProblem:
    t_s: np.ndarray                           # (N,) raw gyro timestamps in seconds (strictly increasing)
    y_obs: np.ndarray                         # (N,) observed down-axis rates (NaN where missing)
    obs_mask: np.ndarray                      # (N,) bool: True where observed
    eta_imu: float                            # admissible IMU observation bound (rad/s)
    l_max: float                              # slew-rate bound |x_{i+1}-x_i| <= l_max * dt_i (rad/s^2)
    cam_intervals: list[tuple[float, float]]  # raw camera intervals (tau_start, tau_end) in seconds
    b_cam: np.ndarray                         # (M,) visual down-axis displacement (rad)
    eps_cam: np.ndarray                       # (M,) base admissible visual displacement error bound (rad)


def build_hold_matrix(
    t_s: np.ndarray,
    cam_intervals: list[tuple[float, float]],
    delta_s: float = 0.0,
) -> np.ndarray:
    """Zero-order-hold intersection matrix H(delta) for shifted intervals [a+delta, b+delta]."""
    n = len(t_s)
    m = len(cam_intervals)
    H = np.zeros((m, n), dtype=np.float64)
    for j, (a, b) in enumerate(cam_intervals):
        sa, sb = a + delta_s, b + delta_s
        for i in range(n - 1):
            lo = max(sa, float(t_s[i]))
            hi = min(sb, float(t_s[i + 1]))
            if hi > lo:
                H[j, i] = hi - lo
    return H


def make_covering_grid(delta_lo: float, delta_hi: float, grid_step_s: float) -> tuple[np.ndarray, float]:
    """Return grid points covering [delta_lo, delta_hi] and exact max half-spacing h_half."""
    assert delta_hi >= delta_lo - 1e-12
    span = delta_hi - delta_lo
    if span <= 1e-12:
        return np.array([delta_lo], dtype=np.float64), 0.0
    n_cells = max(1, int(np.ceil(span / grid_step_s)))
    # Cell centers cover [delta_lo, delta_hi] with worst-case distance exactly span / (2 * n_cells)
    cell_w = span / n_cells
    grid = delta_lo + (np.arange(n_cells) + 0.5) * cell_w
    return grid, 0.5 * cell_w


def _build_lp_at_delta(
    prob: TimingAwareVIBRProblem,
    delta_s: float,
    h_half_s: float,
    strip_indices: list[int] | None = None,
) -> tuple[np.ndarray, np.ndarray, list[tuple[float | None, float | None]]]:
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
    for i in range(n - 1):
        dt = float(prob.t_s[i + 1] - prob.t_s[i])
        lim = prob.l_max * dt
        row = np.zeros(n)
        row[i + 1] = 1.0
        row[i] = -1.0
        A_rows.append(row)
        b_rows.append(lim)
        A_rows.append(-row)
        b_rows.append(lim)

    if len(prob.cam_intervals) > 0:
        idxs = list(range(len(prob.cam_intervals))) if strip_indices is None else strip_indices
        if idxs:
            H = build_hold_matrix(prob.t_s, prob.cam_intervals, delta_s=delta_s)
            for j in idxs:
                dt_j = prob.cam_intervals[j][1] - prob.cam_intervals[j][0]
                # Exact conservative Lipschitz between-grid enclosure margin:
                # |H_j(delta) x - H_j(delta_m) x| <= l_max * dt_j * h_half_s
                eps_tot = float(prob.eps_cam[j]) + prob.l_max * dt_j * h_half_s
                A_rows.append(H[j])
                b_rows.append(float(prob.b_cam[j]) + eps_tot)
                A_rows.append(-H[j])
                b_rows.append(float(-prob.b_cam[j]) + eps_tot)

    A_ub = np.vstack(A_rows) if A_rows else np.zeros((0, n))
    b_ub = np.array(b_rows, dtype=np.float64) if b_rows else np.zeros(0)
    return A_ub, b_ub, bounds


def solve_fixed_delta_projection(
    prob: TimingAwareVIBRProblem,
    c: np.ndarray,
    delta_s: float = 0.0,
    h_half_s: float = 0.0,
    strip_indices: list[int] | None = None,
) -> dict:
    A_ub, b_ub, bounds = _build_lp_at_delta(prob, delta_s=delta_s, h_half_s=h_half_s, strip_indices=strip_indices)
    r_min = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
    if not r_min.success:
        return {"feasible": False, "lo": np.nan, "hi": np.nan}
    r_max = linprog(-c, A_ub=A_ub, b_ub=b_ub, bounds=bounds, method="highs")
    if not r_max.success:
        return {"feasible": False, "lo": np.nan, "hi": np.nan}
    return {"feasible": True, "lo": float(r_min.fun), "hi": float(-r_max.fun)}


def solve_timing_aware_projection(
    prob: TimingAwareVIBRProblem,
    c: np.ndarray,
    delta_lo: float,
    delta_hi: float,
    grid_step_s: float = 0.005,
    w_max: float | None = None,
    strip_indices: list[int] | None = None,
) -> dict:
    """Exact outer enclosure of union_{delta in [delta_lo, delta_hi]} F(delta)."""
    grid, h_half = make_covering_grid(delta_lo, delta_hi, grid_step_s)
    los, his = [], []
    feasible_deltas = []
    for d in grid:
        res = solve_fixed_delta_projection(prob, c, delta_s=float(d), h_half_s=h_half, strip_indices=strip_indices)
        if res["feasible"]:
            los.append(res["lo"])
            his.append(res["hi"])
            feasible_deltas.append(float(d))

    if not los:
        return {
            "feasible": False,
            "abstain": True,
            "reason": "empty_union_all_offsets",
            "lo": np.nan,
            "hi": np.nan,
            "mid": np.nan,
            "width": np.nan,
            "n_grid": len(grid),
            "n_feasible_grid": 0,
            "h_half_s": h_half,
        }
    lo = float(min(los))
    hi = float(max(his))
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
        "n_grid": len(grid),
        "n_feasible_grid": len(feasible_deltas),
        "h_half_s": h_half,
    }


def solve_single_strip_timing_aware(
    prob: TimingAwareVIBRProblem,
    c: np.ndarray,
    strip_idx: int,
    delta_lo: float,
    delta_hi: float,
    grid_step_s: float = 0.005,
    w_max: float | None = None,
) -> dict:
    """Control B3: union over delta in D of single-strip constrained feasible set."""
    return solve_timing_aware_projection(
        prob=prob,
        c=c,
        delta_lo=delta_lo,
        delta_hi=delta_hi,
        grid_step_s=grid_step_s,
        w_max=w_max,
        strip_indices=[strip_idx],
    )
