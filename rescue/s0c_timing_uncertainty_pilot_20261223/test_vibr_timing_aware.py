#!/usr/bin/env python3
"""Gate U: Synthetic verification suite (7 required scenarios) + independent vertex checker."""
from __future__ import annotations

import itertools
import numpy as np
import pytest

from vibr_timing_aware import (
    TimingAwareVIBRProblem,
    build_hold_matrix,
    make_covering_grid,
    solve_single_strip_timing_aware,
    solve_timing_aware_projection,
)


def independent_union_vertex_checker(
    prob: TimingAwareVIBRProblem,
    c: np.ndarray,
    delta_lo: float,
    delta_hi: float,
    grid_step_s: float,
) -> tuple[bool, float, float]:
    """Independent brute-force vertex enumeration across the covering grid (no scipy.linprog)."""
    n = len(prob.t_s)
    grid, h_half = make_covering_grid(delta_lo, delta_hi, grid_step_s)
    all_vals = []
    for d in grid:
        A_rows, b_rows = [], []
        for i in range(n):
            if prob.obs_mask[i]:
                e = np.zeros(n)
                e[i] = 1.0
                A_rows.append(e)
                b_rows.append(float(prob.y_obs[i] + prob.eta_imu))
                A_rows.append(-e)
                b_rows.append(float(-prob.y_obs[i] + prob.eta_imu))
        for i in range(n - 1):
            dt = float(prob.t_s[i + 1] - prob.t_s[i])
            row = np.zeros(n)
            row[i + 1] = 1.0
            row[i] = -1.0
            A_rows.append(row)
            b_rows.append(prob.l_max * dt)
            A_rows.append(-row)
            b_rows.append(prob.l_max * dt)
        H = build_hold_matrix(prob.t_s, prob.cam_intervals, delta_s=float(d))
        for j in range(len(prob.cam_intervals)):
            dt_j = prob.cam_intervals[j][1] - prob.cam_intervals[j][0]
            eps_tot = float(prob.eps_cam[j]) + prob.l_max * dt_j * h_half
            A_rows.append(H[j])
            b_rows.append(float(prob.b_cam[j]) + eps_tot)
            A_rows.append(-H[j])
            b_rows.append(float(-prob.b_cam[j]) + eps_tot)
        A = np.vstack(A_rows)
        b = np.array(b_rows)
        for idxs in itertools.combinations(range(len(b)), n):
            sub_A = A[list(idxs)]
            if abs(np.linalg.det(sub_A)) < 1e-12:
                continue
            x = np.linalg.solve(sub_A, b[list(idxs)])
            if np.all(A @ x <= b + 1e-9):
                all_vals.append(float(c @ x))
    if not all_vals:
        return False, np.nan, np.nan
    return True, min(all_vals), max(all_vals)


def test_1_known_nonzero_offset_and_independent_checker():
    """Known nonzero offset delta_true = -20 ms: union over [-30, 0] ms contains truth and matches vertex checker."""
    t_s = np.array([0.0, 0.1, 0.2, 0.3])
    x_true = np.array([0.0, 0.12, 0.24, 0.12])
    obs_mask = np.array([True, False, False, True])
    y_obs = np.where(obs_mask, x_true, np.nan)
    cam_intervals = [(0.05, 0.15), (0.15, 0.25)]
    delta_true = -0.020
    H_true = build_hold_matrix(t_s, cam_intervals, delta_s=delta_true)
    b_cam = H_true @ x_true
    prob = TimingAwareVIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.002, l_max=1.5, cam_intervals=cam_intervals, b_cam=b_cam, eps_cam=np.array([0.001, 0.001]))

    c = np.array([0.0, 1.0, 0.0, 0.0])
    res = solve_timing_aware_projection(prob, c, delta_lo=-0.030, delta_hi=0.0, grid_step_s=0.010)
    chk_ok, chk_lo, chk_hi = independent_union_vertex_checker(prob, c, delta_lo=-0.030, delta_hi=0.0, grid_step_s=0.010)
    assert res["feasible"] and chk_ok
    assert res["lo"] - 1e-9 <= x_true[1] <= res["hi"] + 1e-9
    assert np.isclose(res["lo"], chk_lo, atol=1e-6)
    assert np.isclose(res["hi"], chk_hi, atol=1e-6)


def test_2_true_offset_between_discrete_grid_points():
    """True offset strictly midway between grid points is still contained via Lipschitz between-grid inflation."""
    t_s = np.linspace(0.0, 0.6, 121)  # 5 ms grid
    x_true = 0.25 * np.sin(2.0 * np.pi * t_s)
    obs_mask = np.ones(len(t_s), dtype=bool)
    obs_mask[30:90] = False  # 300 ms dropout
    y_obs = np.where(obs_mask, x_true, np.nan)
    cam_intervals = [(0.10, 0.20), (0.20, 0.30), (0.30, 0.40), (0.40, 0.50)]
    # Grid [-0.030, 0.000] with step 0.010 has centers -0.025, -0.015, -0.005; pick off-grid delta_true = -0.020!
    delta_true = -0.020
    H_true = build_hold_matrix(t_s, cam_intervals, delta_s=delta_true)
    b_cam = H_true @ x_true
    prob = TimingAwareVIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.005, l_max=2.0, cam_intervals=cam_intervals, b_cam=b_cam, eps_cam=np.full(4, 0.0005))

    for k in [40, 60, 80]:
        c = np.zeros(len(t_s))
        c[k] = 1.0
        res = solve_timing_aware_projection(prob, c, delta_lo=-0.030, delta_hi=0.0, grid_step_s=0.010)
        assert res["feasible"]
        assert res["lo"] - 1e-9 <= x_true[k] <= res["hi"] + 1e-9


def test_3_variable_plausible_offsets_across_windows():
    """Different windows with different true offsets inside D are all contained without refitting."""
    t_s = np.linspace(0.0, 0.5, 101)
    x_true = 0.3 * t_s
    obs_mask = np.ones(len(t_s), dtype=bool)
    obs_mask[25:75] = False
    y_obs = np.where(obs_mask, x_true, np.nan)
    cam_intervals = [(0.10, 0.20), (0.20, 0.30), (0.30, 0.40)]
    c = np.zeros(len(t_s))
    c[50] = 1.0
    for delta_true in [-0.028, -0.012, 0.003]:
        H_true = build_hold_matrix(t_s, cam_intervals, delta_s=delta_true)
        prob = TimingAwareVIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.002, l_max=1.0, cam_intervals=cam_intervals, b_cam=H_true @ x_true, eps_cam=np.full(3, 0.0005))
        res = solve_timing_aware_projection(prob, c, delta_lo=-0.030, delta_hi=0.005, grid_step_s=0.005)
        assert res["feasible"]
        assert res["lo"] - 1e-9 <= x_true[50] <= res["hi"] + 1e-9


def test_4_containment_under_conservative_propagation_never_intersects_offsets():
    """Union widens as D widens (monotone outer enclosure) and never collapses by intersecting offsets."""
    t_s = np.linspace(0.0, 0.5, 51)
    x_true = 0.4 * t_s
    obs_mask = np.ones(len(t_s), dtype=bool)
    obs_mask[15:35] = False
    y_obs = np.where(obs_mask, x_true, np.nan)
    cam_intervals = [(0.10, 0.20), (0.20, 0.30), (0.30, 0.40)]
    H_true = build_hold_matrix(t_s, cam_intervals, delta_s=-0.015)
    prob = TimingAwareVIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.002, l_max=1.0, cam_intervals=cam_intervals, b_cam=H_true @ x_true, eps_cam=np.full(3, 0.0005))
    c = np.zeros(len(t_s))
    c[25] = 1.0
    r_narrow = solve_timing_aware_projection(prob, c, delta_lo=-0.020, delta_hi=-0.010, grid_step_s=0.005)
    r_wide = solve_timing_aware_projection(prob, c, delta_lo=-0.040, delta_hi=0.010, grid_step_s=0.005)
    assert r_narrow["feasible"] and r_wide["feasible"]
    assert r_wide["width"] >= r_narrow["width"] - 1e-9
    assert r_wide["lo"] - 1e-9 <= x_true[25] <= r_wide["hi"] + 1e-9


def test_5_inter_window_coupling_vs_single_strip_with_timing_uncertainty():
    """Even under timing uncertainty D, multi-interval coupling strictly narrows projection vs timing-aware B3."""
    t_s = np.linspace(0.0, 0.5, 51)
    obs_mask = np.ones(len(t_s), dtype=bool)
    obs_mask[5:45] = False
    y_obs = np.where(obs_mask, 0.0, np.nan)
    cam_intervals = [(0.10, 0.20), (0.20, 0.30), (0.30, 0.40)]
    # Tight neighboring strips 0 and 2, wide middle strip 1
    b_cam = np.array([0.0, 0.015, 0.0])
    eps_cam = np.array([0.001, 0.025, 0.001])
    prob = TimingAwareVIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.02, l_max=0.6, cam_intervals=cam_intervals, b_cam=b_cam, eps_cam=eps_cam)
    c = np.zeros(len(t_s))
    c[25] = 1.0
    b3 = solve_single_strip_timing_aware(prob, c, strip_idx=1, delta_lo=-0.025, delta_hi=0.0, grid_step_s=0.005)
    vibr = solve_timing_aware_projection(prob, c, delta_lo=-0.025, delta_hi=0.0, grid_step_s=0.005)
    assert b3["feasible"] and vibr["feasible"]
    assert vibr["width"] < b3["width"] - 1e-2


def test_6_bad_camera_geometry_inconsistent_and_wide_abstention():
    """Grossly inconsistent camera outlier produces empty union across all offsets -> abstention."""
    t_s = np.linspace(0.0, 0.4, 41)
    obs_mask = np.ones(len(t_s), dtype=bool)
    obs_mask[10:30] = False
    y_obs = np.where(obs_mask, 0.0, np.nan)
    cam_intervals = [(0.10, 0.20), (0.20, 0.30)]
    prob_bad = TimingAwareVIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.005, l_max=0.5, cam_intervals=cam_intervals, b_cam=np.array([0.5, -0.5]), eps_cam=np.array([0.001, 0.001]))
    c = np.zeros(len(t_s))
    c[20] = 1.0
    r_bad = solve_timing_aware_projection(prob_bad, c, delta_lo=-0.030, delta_hi=0.010, grid_step_s=0.005)
    assert not r_bad["feasible"] and r_bad["abstain"] and r_bad["reason"] == "empty_union_all_offsets"

    # Low observability / loose bounds -> width abstention
    prob_wide = TimingAwareVIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.01, l_max=10.0, cam_intervals=[], b_cam=np.zeros(0), eps_cam=np.zeros(0))
    r_wide = solve_timing_aware_projection(prob_wide, c, delta_lo=-0.030, delta_hi=0.010, grid_step_s=0.005, w_max=0.5)
    assert r_wide["feasible"] and r_wide["abstain"] and r_wide["reason"] == "low_observability_width"


def test_7_wrong_sign_axis_and_offset_outside_assumed_envelope():
    """Wrong sign triggers empty union; true offset outside assumed D breaks containment (honest failure)."""
    t_s = np.linspace(0.0, 0.5, 51)
    x_true = 0.8 * t_s
    obs_mask = np.ones(len(t_s), dtype=bool)
    obs_mask[10:40] = False
    y_obs = np.where(obs_mask, x_true, np.nan)
    cam_intervals = [(0.10, 0.20), (0.20, 0.30), (0.30, 0.40)]
    H_true = build_hold_matrix(t_s, cam_intervals, delta_s=0.0)
    c = np.zeros(len(t_s))
    c[25] = 1.0

    # Wrong sign
    prob_ws = TimingAwareVIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.005, l_max=1.0, cam_intervals=cam_intervals, b_cam=-(H_true @ x_true), eps_cam=np.full(3, 0.001))
    r_ws = solve_timing_aware_projection(prob_ws, c, delta_lo=-0.030, delta_hi=0.010, grid_step_s=0.005)
    assert not r_ws["feasible"] and r_ws["abstain"]

    # True offset = -80 ms outside assumed D = [-20, 0] ms -> either infeasible or misses truth
    H_far = build_hold_matrix(t_s, cam_intervals, delta_s=-0.080)
    prob_far = TimingAwareVIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.002, l_max=1.0, cam_intervals=cam_intervals, b_cam=H_far @ x_true, eps_cam=np.full(3, 0.0005))
    r_far = solve_timing_aware_projection(prob_far, c, delta_lo=-0.020, delta_hi=0.0, grid_step_s=0.005)
    assert (not r_far["feasible"]) or (not (r_far["lo"] <= x_true[25] <= r_far["hi"]))
