#!/usr/bin/env python3
"""Gate N1: Synthetic verification and independent vertex-enumeration checker for VIBR."""
from __future__ import annotations

import itertools
import json
from pathlib import Path
import numpy as np
import pytest

from vibr_prototype import (
    VIBRProblem,
    build_hold_matrix,
    single_strip_intersection,
    solve_projection,
)


def independent_vertex_checker(prob: VIBRProblem, c: np.ndarray) -> tuple[bool, float, float]:
    """Independent brute-force vertex enumeration on small polytopes (no scipy.linprog)."""
    n = len(prob.t_s)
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
    if len(prob.cam_intervals) > 0:
        H = build_hold_matrix(prob.t_s, prob.cam_intervals)
        for j in range(len(prob.cam_intervals)):
            A_rows.append(H[j])
            b_rows.append(float(prob.b_cam[j] + prob.eps_cam[j]))
            A_rows.append(-H[j])
            b_rows.append(float(-prob.b_cam[j] + prob.eps_cam[j]))
    A = np.vstack(A_rows)
    b = np.array(b_rows)
    vals = []
    for idxs in itertools.combinations(range(len(b)), n):
        sub_A = A[list(idxs)]
        if abs(np.linalg.det(sub_A)) < 1e-12:
            continue
        x = np.linalg.solve(sub_A, b[list(idxs)])
        if np.all(A @ x <= b + 1e-9):
            vals.append(float(c @ x))
    if not vals:
        return False, np.nan, np.nan
    return True, min(vals), max(vals)


def test_1_exact_recovery_and_independent_checker():
    """Exact recovery under zero-noise admissible constraints + independent vertex checker."""
    t_s = np.array([0.0, 0.1, 0.2, 0.3])
    x_true = np.array([0.1, 0.2, 0.3, 0.2])
    obs_mask = np.array([True, False, False, True])
    y_obs = np.where(obs_mask, x_true, np.nan)
    cam_intervals = [(0.0, 0.1), (0.1, 0.2), (0.2, 0.3)]
    H = build_hold_matrix(t_s, cam_intervals)
    b_cam = H @ x_true
    prob = VIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.0, l_max=2.0, cam_intervals=cam_intervals, b_cam=b_cam, eps_cam=np.zeros(3))

    for k in [1, 2]:
        c = np.zeros(4)
        c[k] = 1.0
        res = solve_projection(prob, c)
        chk_ok, chk_lo, chk_hi = independent_vertex_checker(prob, c)
        assert res["feasible"] and chk_ok
        assert np.isclose(res["lo"], x_true[k], atol=1e-9)
        assert np.isclose(res["hi"], x_true[k], atol=1e-9)
        assert np.isclose(res["lo"], chk_lo, atol=1e-7)
        assert np.isclose(res["hi"], chk_hi, atol=1e-7)


def test_2_known_feasible_solution_retained():
    """True waveform under admissible noise is always contained in [lo, hi]."""
    t_s = np.linspace(0.0, 0.5, 11)
    x_true = 0.2 * np.sin(2.0 * np.pi * t_s)
    obs_mask = np.ones(11, dtype=bool)
    obs_mask[3:8] = False
    rng = np.random.default_rng(7)
    eta = 0.01
    y_obs = np.where(obs_mask, x_true + rng.uniform(-eta, eta, 11), np.nan)
    cam_intervals = [(0.1, 0.2), (0.2, 0.3), (0.3, 0.4)]
    H = build_hold_matrix(t_s, cam_intervals)
    eps = np.full(3, 0.005)
    b_cam = H @ x_true + rng.uniform(-0.005, 0.005, 3)
    prob = VIBRProblem(t_s, y_obs, obs_mask, eta_imu=eta, l_max=2.5, cam_intervals=cam_intervals, b_cam=b_cam, eps_cam=eps)
    for k in range(3, 8):
        c = np.zeros(11)
        c[k] = 1.0
        res = solve_projection(prob, c)
        assert res["feasible"]
        assert res["lo"] - 1e-9 <= x_true[k] <= res["hi"] + 1e-9


def test_3_redundant_constraints():
    """Very loose camera bounds leave IMU-only projection unchanged."""
    t_s = np.array([0.0, 0.1, 0.2, 0.3])
    obs_mask = np.array([True, False, False, True])
    y_obs = np.array([0.0, np.nan, np.nan, 0.0])
    cam_intervals = [(0.1, 0.2)]
    prob_imu = VIBRProblem(t_s, y_obs, obs_mask, 0.01, 1.0, [], np.zeros(0), np.zeros(0))
    prob_cam = VIBRProblem(t_s, y_obs, obs_mask, 0.01, 1.0, cam_intervals, np.array([0.0]), np.array([10.0]))
    c = np.array([0.0, 1.0, 0.0, 0.0])
    r0 = solve_projection(prob_imu, c)
    r1 = solve_projection(prob_cam, c)
    assert np.isclose(r0["lo"], r1["lo"], atol=1e-9)
    assert np.isclose(r0["hi"], r1["hi"], atol=1e-9)


def test_4_genuine_inter_window_tightening_over_single_strip():
    """Neighboring camera strips coupled by L_max strictly narrow interval j beyond B3 single-strip intersection."""
    t_s = np.array([0.0, 0.1, 0.2, 0.3, 0.4])
    obs_mask = np.array([True, False, False, False, True])
    y_obs = np.array([0.0, np.nan, np.nan, np.nan, 0.0])
    # Adjacent camera intervals: interval 0 is near 0, interval 1 has wide eps, interval 2 is near 0
    cam_intervals = [(0.0, 0.1), (0.1, 0.2), (0.2, 0.3)]
    b_cam = np.array([0.0, 0.02, 0.0])
    eps_cam = np.array([0.001, 0.03, 0.001])  # wide strip on interval 1, tight neighbors on 0 and 2
    prob = VIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.05, l_max=0.5, cam_intervals=cam_intervals, b_cam=b_cam, eps_cam=eps_cam)

    H = build_hold_matrix(t_s, cam_intervals)
    c_mid = H[1] / 0.1
    b3 = single_strip_intersection(prob, 1)
    vibr = solve_projection(prob, c_mid)
    chk_ok, chk_lo, chk_hi = independent_vertex_checker(prob, c_mid)

    assert b3["feasible"] and vibr["feasible"] and chk_ok
    assert vibr["width"] < b3["width"] - 1e-3, f"Expected strict tightening: vibr={vibr['width']} vs b3={b3['width']}"
    assert np.isclose(vibr["lo"], chk_lo, atol=1e-7)
    assert np.isclose(vibr["hi"], chk_hi, atol=1e-7)


def test_5_non_identifiable_and_low_observability_abstention():
    """Wide unconstrained gap triggers observability-aware width abstention."""
    t_s = np.array([0.0, 0.1, 0.2, 0.3, 0.4])
    obs_mask = np.array([True, False, False, False, True])
    y_obs = np.array([0.0, np.nan, np.nan, np.nan, 0.0])
    prob = VIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.01, l_max=10.0, cam_intervals=[], b_cam=np.zeros(0), eps_cam=np.zeros(0))
    c = np.array([0.0, 0.0, 1.0, 0.0, 0.0])
    res = solve_projection(prob, c, w_max=0.5)
    assert res["feasible"] and res["abstain"] and res["reason"] == "low_observability_width"


def test_6_contradictory_and_empty_set_abstention():
    """Contradictory camera strip produces empty feasible set and clean abstention."""
    t_s = np.array([0.0, 0.1, 0.2, 0.3])
    obs_mask = np.array([True, False, False, True])
    y_obs = np.array([0.0, np.nan, np.nan, 0.0])
    cam_intervals = [(0.1, 0.2)]
    prob = VIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.01, l_max=0.5, cam_intervals=cam_intervals, b_cam=np.array([0.5]), eps_cam=np.array([0.001]))
    c = np.array([0.0, 1.0, 0.0, 0.0])
    res = solve_projection(prob, c)
    chk_ok, _, _ = independent_vertex_checker(prob, c)
    assert not res["feasible"] and res["abstain"] and res["reason"] == "empty_feasible_set"
    assert not chk_ok


def test_7_timing_and_axis_perturbation_sensitivity():
    """Unmodeled timing shift or wrong axis sign breaks containment unless explicitly bounded."""
    t_s = np.linspace(0.0, 0.4, 9)
    # Ramping angular velocity: x(t) = 1.0 * t
    x_true = 1.0 * t_s
    obs_mask = np.array([True, True, False, False, False, False, False, True, True])
    y_obs = np.where(obs_mask, x_true, np.nan)
    cam_intervals = [(0.1, 0.2), (0.2, 0.3)]
    H = build_hold_matrix(t_s, cam_intervals)
    # Wrong-sign camera perturbation
    b_wrong_sign = -(H @ x_true)
    prob_wrong = VIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.005, l_max=1.2, cam_intervals=cam_intervals, b_cam=b_wrong_sign, eps_cam=np.array([0.002, 0.002]))
    res_wrong = solve_projection(prob_wrong, np.array([0, 0, 0, 0, 1.0, 0, 0, 0, 0]))
    assert not res_wrong["feasible"] and res_wrong["abstain"]

    # Timing shift of +35 ms on ramping rate shifts b_cam by ~0.0035 rad; inflating eps_cam conservatively restores containment
    delta_s = 0.035
    b_shifted = np.array([np.trapezoid([1.0 * (a + delta_s), 1.0 * (b + delta_s)], [a, b]) for a, b in cam_intervals])
    conservative_margin = np.array([0.006, 0.006])
    prob_cons = VIBRProblem(t_s, y_obs, obs_mask, eta_imu=0.005, l_max=1.2, cam_intervals=cam_intervals, b_cam=b_shifted, eps_cam=conservative_margin)
    res_cons = solve_projection(prob_cons, np.array([0, 0, 0, 0, 1.0, 0, 0, 0, 0]))
    assert res_cons["feasible"]
    assert res_cons["lo"] - 1e-9 <= x_true[4] <= res_cons["hi"] + 1e-9
