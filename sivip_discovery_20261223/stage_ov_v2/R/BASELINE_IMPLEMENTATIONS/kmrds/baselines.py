"""
Matched strong baseline implementations for fair dual-IMU & single-IMU comparison.
Every comparator receives identical sensor timestamps, extrinsics, lever-arm transport, and lag alignment.
"""
from dataclasses import replace
from typing import Optional
import numpy as np
from scipy import signal, sparse
from scipy.sparse.linalg import spsolve

from kmrds.solver import (
    KMRDSConfig,
    build_diff_matrices,
    build_async_obs_matrix,
    robust_mad_diff2,
    solve_kmrds_1d,
)


def b0_dmu_linear(t_grid: np.ndarray, t1: np.ndarray, y1: np.ndarray) -> np.ndarray:
    """B0: Primary tactical IMU only with linear interpolation across dropouts."""
    if len(t1) == 0:
        return np.zeros_like(t_grid)
    return np.interp(t_grid, t1, y1)


def b1_dmu_student_t_rts(
    t_grid: np.ndarray, t1: np.ndarray, y1: np.ndarray, sig1_nom: float, q_d2: float = 3.0, nu: float = 2.5, n_iter: int = 12
) -> np.ndarray:
    """B1: Single-IMU robust Student-t RTS smoother (Huang et al., IEEE TAES 2020 style)."""
    n = len(t_grid)
    if len(t1) == 0:
        return np.zeros(n)
    _, D2 = build_diff_matrices(n)
    P = q_d2 * (D2.T @ D2)
    H1 = build_async_obs_matrix(t1, t_grid, exact_linear=True)
    sig_rob = max(sig1_nom, 3.0 * robust_mad_diff2(y1))
    x = signal.medfilt(np.interp(t_grid, t1, y1), kernel_size=9) if n >= 9 else np.interp(t_grid, t1, y1)
    for _ in range(n_iter):
        r = y1 - (H1 @ x)
        w = (nu + 1.0) / (nu + (r / sig_rob) ** 2)
        W = sparse.diags(w, 0, format="csc")
        x = spsolve(H1.T @ W @ H1 + P + 1e-9 * sparse.eye(n, format="csc"), H1.T @ (w * y1))
    return x


def b2_aeva_cal_lp(
    t_grid: np.ndarray, t1: np.ndarray, y1: np.ndarray, t2: np.ndarray, y2: np.ndarray, lp_hz: float = 10.0
) -> np.ndarray:
    """B2: Secondary MEMS IMU only, locally bias-aligned to primary median + zero-phase Butterworth LP."""
    if len(t2) == 0:
        return np.zeros_like(t_grid)
    b_loc = float(np.median(np.interp(t1, t2, y2) - y1)) if len(t1) >= 5 else 0.0
    y2_g = np.interp(t_grid, t2, y2 - b_loc)
    fs = 1.0 / (t_grid[1] - t_grid[0])
    if len(t_grid) >= 24 and lp_hz < 0.45 * fs:
        b, a = signal.butter(4, lp_hz / (0.5 * fs), btype="low")
        return signal.filtfilt(b, a, y2_g)
    return y2_g


def b3_naive_precision_avg(
    t_grid: np.ndarray, t1: np.ndarray, y1: np.ndarray, sig1_nom: float, t2: np.ndarray, y2: np.ndarray, sig2_nom: float
) -> np.ndarray:
    """B3: Classical inverse-variance weighted virtual IMU fusion without online relative bias tracking."""
    cfg_g = KMRDSConfig(
        sig1_nom=sig1_nom, sig2_nom=sig2_nom, q_d2_obs=0.5,
        kernel="gaussian", enable_bias_track=False, enable_exact_async=True,
    )
    return solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg_g)["x"]


def b4_gauss_mr_dual_rts(
    t_grid: np.ndarray, t1: np.ndarray, y1: np.ndarray, t2: np.ndarray, y2: np.ndarray, cfg_base: KMRDSConfig
) -> np.ndarray:
    """B4: Asynchronous Gaussian Multi-Rate Dual-IMU RTS smoother (with online bias tracking + exact async)."""
    cfg_g = replace(cfg_base, kernel="gaussian", enable_sat=False, enable_step_fault=False, enable_mems_vib_lp=False)
    return solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg_g)["x"]


def b5_huber_mr_dual_rts(
    t_grid: np.ndarray, t1: np.ndarray, y1: np.ndarray, t2: np.ndarray, y2: np.ndarray, cfg_base: KMRDSConfig
) -> np.ndarray:
    """B5: Asynchronous Huber M-Estimator Multi-Rate Dual-IMU RTS smoother (Aravkin 2017 / ARTSS 2025)."""
    cfg_h = replace(cfg_base, kernel="huber", enable_sat=False, enable_step_fault=False)
    return solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg_h)["x"]


def b6_student_t_mr_dual_rts(
    t_grid: np.ndarray, t1: np.ndarray, y1: np.ndarray, t2: np.ndarray, y2: np.ndarray, cfg_base: KMRDSConfig
) -> np.ndarray:
    """B6: Asynchronous Student-t Multi-Rate Dual-IMU RTS smoother (Huang et al. 2020 extended to dual-IMU)."""
    cfg_t = replace(cfg_base, kernel="student_t", enable_sat=False, enable_step_fault=False)
    return solve_kmrds_1d(t_grid, t1, y1, t2, y2, cfg_t)["x"]


def b7_bac_innovation_switch(
    t_grid: np.ndarray, t1: np.ndarray, y1: np.ndarray, sig1_nom: float, t2: np.ndarray, y2: np.ndarray, sig2_nom: float
) -> np.ndarray:
    """
    B7: Best-Axes / Innovation-Switching Dual-IMU baseline (inspired by BAC-MIMU, arXiv:2209.08895).
    Dynamically selects IMU 1 vs bias-aligned IMU 2 per sliding window based on local smoothness innovation.
    """
    n = len(t_grid)
    y1_g = np.interp(t_grid, t1, y1) if len(t1) else np.zeros(n)
    b_loc = float(np.median(np.interp(t1, t2, y2) - y1)) if (len(t1) >= 5 and len(t2) >= 5) else 0.0
    y2_g = np.interp(t_grid, t2, y2 - b_loc) if len(t2) else np.zeros(n)
    # Coverage check for primary dropout
    cov1 = np.zeros(n, dtype=bool)
    if len(t1) > 0:
        pos = np.searchsorted(t1, t_grid)
        dl = np.where(pos > 0, np.abs(t_grid - t1[np.clip(pos - 1, 0, len(t1) - 1)]), 1e9)
        dr = np.where(pos < len(t1), np.abs(t1[np.clip(pos, 0, len(t1) - 1)] - t_grid), 1e9)
        cov1 = np.minimum(dl, dr) < 0.015
    # Local 2nd-difference roughness normalized by nominal sigma over 21-sample windows
    d2_1 = np.abs(np.concatenate([[0], np.diff(y1_g, n=2), [0]])) / max(sig1_nom, 1e-6)
    d2_2 = np.abs(np.concatenate([[0], np.diff(y2_g, n=2), [0]])) / max(sig2_nom, 1e-6)
    kern = np.ones(11) / 11.0
    r1 = np.convolve(d2_1, kern, mode="same")
    r2 = np.convolve(d2_2, kern, mode="same")
    # Pick IMU 1 when covered and not dramatically rougher than IMU 2; else switch to IMU 2
    use1 = cov1 & (r1 <= 2.5 * np.maximum(r2, 1.0))
    return np.where(use1, y1_g, y2_g)
