"""
K-MRDS: Kinematic-Coupled Maximum-Correntropy Multi-Rate Dual-IMU Smoother.

Core mathematical engine for asynchronous heterogeneous-grade dual-IMU rigid-body fusion,
online relative-bias tracking, and two-sensor (M=2) fault isolation and signal restoration.
"""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, Tuple
import numpy as np
from scipy import signal, sparse
from scipy.sparse.linalg import spsolve


@dataclass
class KMRDSConfig:
    """Frozen hyperparameter configuration for K-MRDS (axis-family specific, scale-invariant)."""
    sig1_nom: float = 0.002          # Primary tactical IMU nominal noise std (rad/s or m/s^2)
    sig2_nom: float = 0.0035         # Secondary MEMS IMU nominal noise std
    q_d2_obs: float = 3.0            # Normalized 2nd-diff smoothness when primary IMU is healthy
    q_d2_gap: float = 120.0          # Normalized 2nd-diff smoothness across primary dropout/fault
    q_b: float = 2.0e5               # Normalized 1st-diff smoothness for slow relative bias b(t)
    c_mcc: float = 2.2               # Maximum Correntropy / Welsch kernel bandwidth (in units of sigma_rob)
    nu_student: float = 2.5          # Student-t DOF (used only when kernel='student_t' ablation)
    k_huber: float = 1.345           # Huber threshold (used only when kernel='huber' ablation)
    n_iter: int = 15                 # IRLS half-quadratic iterations
    tol: float = 1e-6                # Relative convergence tolerance
    is_accel: bool = False           # Enables Hampel-safe 12 Hz MEMS roof-vibration pre-suppression
    vib_lp_hz: float = 12.0          # Cutoff Hz for secondary MEMS accel out-of-band vibration
    jump_lp_hz: float = 6.0          # Low-pass cutoff for vibration-immune 2-IMU step-jump detector
    jump_span_samples: int = 12      # Edge comparison span (60 ms at 200 Hz)
    jump_asymmetry_ratio: float = 1.6  # Minimum j_fault / j_healthy ratio to isolate step jump
    kernel: str = "correntropy"      # 'correntropy' (proposed), 'student_t', 'huber', 'gaussian'
    enable_sat: bool = True          # One-sided rail saturation likelihood
    enable_step_fault: bool = True   # Vibration-immune 2-IMU step-jump isolation
    enable_mems_vib_lp: bool = True  # Hampel-safe out-of-band vibration filter on MEMS accel
    enable_bias_track: bool = True   # Online slow random-walk relative bias b(t)
    enable_exact_async: bool = True  # Exact sparse H1/H2 vs nearest-bin ablation
    eps_floor: float = 1e-8          # Numerical floor for IRLS weights


def build_diff_matrices(n: int) -> Tuple[sparse.csc_matrix, sparse.csc_matrix]:
    """Build first-order (D1) and second-order (D2) discrete difference operators."""
    D1 = sparse.diags([-np.ones(n - 1), np.ones(n - 1)], [0, 1], shape=(n - 1, n), format="csc")
    D2 = sparse.diags(
        [np.ones(n - 2), -2.0 * np.ones(n - 2), np.ones(n - 2)],
        [0, 1, 2],
        shape=(n - 2, n),
        format="csc",
    )
    return D1, D2


def build_async_obs_matrix(t_obs: np.ndarray, t_grid: np.ndarray, exact_linear: bool = True) -> sparse.csc_matrix:
    """
    Build sparse M x N observation operator H mapping uniform state grid x(t_grid) -> x(t_obs).
    When exact_linear=True, uses exact piecewise-linear interpolation weights (zero binning jitter).
    When exact_linear=False, uses nearest-grid-point snapping (ablation baseline).
    """
    n = len(t_grid)
    m = len(t_obs)
    if m == 0:
        return sparse.csc_matrix((0, n), dtype=np.float64)
    dt = t_grid[1] - t_grid[0]
    pos = np.clip((t_obs - t_grid[0]) / dt, 0.0, n - 1.0 - 1e-12)
    if not exact_linear:
        idx = np.clip(np.round(pos).astype(int), 0, n - 1)
        return sparse.csc_matrix((np.ones(m), (np.arange(m), idx)), shape=(m, n), dtype=np.float64)
    idx0 = np.floor(pos).astype(int)
    alpha = pos - idx0
    rows = np.concatenate([np.arange(m), np.arange(m)])
    cols = np.concatenate([idx0, idx0 + 1])
    vals = np.concatenate([1.0 - alpha, alpha])
    return sparse.csc_matrix((vals, (rows, cols)), shape=(m, n), dtype=np.float64)


def compute_lever_arm_accel(
    t_grid: np.ndarray,
    t_w: np.ndarray,
    w_xyz: np.ndarray,
    r_b_minus_a: np.ndarray,
    lp_hz: float = 10.0,
) -> np.ndarray:
    """
    Exact 3D rigid-body specific-force transport term from frame A to frame B (expressed in common frame):
        Delta_a(t) = w_dot(t) x r_{B|A} + w(t) x (w(t) x r_{B|A})
    Uses zero-phase Butterworth smoothing before central differentiation to avoid noise amplification.
    Returns array of shape (len(t_grid), 3).
    """
    fs = 1.0 / (t_grid[1] - t_grid[0])
    w_g = np.column_stack([np.interp(t_grid, t_w, w_xyz[:, i]) for i in range(3)])
    if len(t_grid) >= 24 and lp_hz > 0 and lp_hz < 0.45 * fs:
        b, a = signal.butter(4, lp_hz / (0.5 * fs), btype="low")
        w_sm = signal.filtfilt(b, a, w_g, axis=0)
    else:
        w_sm = w_g
    dt = t_grid[1] - t_grid[0]
    dw_sm = np.gradient(w_sm, dt, axis=0)
    r = np.asarray(r_b_minus_a, dtype=np.float64).reshape(1, 3)
    tangential = np.cross(dw_sm, r)
    centripetal = np.cross(w_sm, np.cross(w_sm, r))
    return tangential + centripetal


def robust_mad_diff2(vals: np.ndarray) -> float:
    """Intrinsic sample-to-sample roughness estimate via MAD of 2nd differences (normalized by sqrt(6))."""
    if len(vals) < 10:
        return 1e-4
    return float(np.median(np.abs(np.diff(vals, n=2))) * 1.4826 / np.sqrt(6.0))


def _m_estimator_weight(u: np.ndarray, cfg: KMRDSConfig) -> np.ndarray:
    """Half-quadratic IRLS weight function w(u) for normalized residual u = r / sigma_rob."""
    if cfg.kernel == "correntropy":
        # Welsch / Maximum Correntropy Criterion (MCC): exponential decay -> logarithmic breakdown in 1/alpha!
        return np.exp(-0.5 * (u / cfg.c_mcc) ** 2)
    elif cfg.kernel == "student_t":
        nu = cfg.nu_student
        return (nu + 1.0) / (nu + u ** 2)
    elif cfg.kernel == "huber":
        k = cfg.k_huber
        au = np.abs(u)
        return np.where(au <= k, 1.0, k / np.maximum(au, 1e-12))
    elif cfg.kernel == "gaussian":
        return np.ones_like(u)
    raise ValueError(f"Unknown kernel: {cfg.kernel}")


def theoretical_isolation_threshold(alpha: float, kernel: str, c_mcc: float = 2.2, nu: float = 2.5, k_huber: float = 1.345) -> float:
    """
    Proposition 1: Closed-form normalized fault magnitude u_iso(alpha) required for IRLS weight
    w(u) < alpha = (sig1 / sig2)^2 (so healthy lower-precision IMU 2 dominates faulty high-precision IMU 1).
    """
    if not (0.0 < alpha < 1.0):
        raise ValueError("alpha must lie in (0, 1)")
    if kernel == "correntropy":
        return float(c_mcc * np.sqrt(2.0 * np.log(1.0 / alpha)))
    elif kernel == "student_t":
        return float(np.sqrt((nu + 1.0) / alpha - nu))
    elif kernel == "huber":
        return float(k_huber / alpha)
    raise ValueError(kernel)


def _coverage_mask(t_obs: np.ndarray, t_grid: np.ndarray, max_gap_s: float) -> np.ndarray:
    n = len(t_grid)
    if len(t_obs) == 0:
        return np.zeros(n, dtype=bool)
    pos = np.searchsorted(t_obs, t_grid)
    d_left = np.where(pos > 0, np.abs(t_grid - t_obs[np.clip(pos - 1, 0, len(t_obs) - 1)]), 1e9)
    d_right = np.where(pos < len(t_obs), np.abs(t_obs[np.clip(pos, 0, len(t_obs) - 1)] - t_grid), 1e9)
    return np.minimum(d_left, d_right) < max_gap_s


def _hampel_safe_lp(t_obs: np.ndarray, y_obs: np.ndarray, lp_hz: float) -> Tuple[np.ndarray, np.ndarray]:
    """
    Despike secondary MEMS stream with a 7-tap Hampel median before zero-phase Butterworth LP
    so impulsive spikes are NEVER smeared into neighbors, while restoring raw values at detected
    spike indices so the IRLS stage explicitly flags and downweights them!
    """
    m = len(y_obs)
    if m < 25:
        return y_obs.copy(), np.zeros(m, dtype=bool)
    fs_obs = 1.0 / max(float(np.median(np.diff(t_obs))), 1e-4)
    if lp_hz >= 0.45 * fs_obs:
        return y_obs.copy(), np.zeros(m, dtype=bool)
    y_med = signal.medfilt(y_obs, kernel_size=7)
    mad = float(np.median(np.abs(y_obs - y_med)) * 1.4826) + 1e-6
    is_sp = np.abs(y_obs - y_med) > 4.0 * mad
    y_clean = np.where(is_sp, y_med, y_obs)
    b, a = signal.butter(4, lp_hz / (0.5 * fs_obs), btype="low")
    y_lp = signal.filtfilt(b, a, y_clean)
    return np.where(is_sp, y_obs, y_lp), is_sp


def _detect_step_faults_2imu(
    t_grid: np.ndarray,
    y1_med: np.ndarray,
    y2_med: np.ndarray,
    cov1: np.ndarray,
    cov2: np.ndarray,
    sig1_nom: float,
    sig2_eff: float,
    cfg: KMRDSConfig,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Vibration-immune 2-IMU Step-Jump / Frozen-Sensor Parity Symmetry Breaker.
    Uses low-pass filtered edge-transition asymmetry (j1 vs j2) and interior temporal-variance
    collapse across sustained inter-sensor disagreement segments to break M=2 parity symmetry.
    """
    n = len(t_grid)
    f1 = np.zeros(n, dtype=bool)
    f2 = np.zeros(n, dtype=bool)
    if not cfg.enable_step_fault or n < 40 or not (np.any(cov1) and np.any(cov2)):
        return f1, f2

    fs = 1.0 / (t_grid[1] - t_grid[0])
    wn = min(cfg.jump_lp_hz / (0.5 * fs), 0.45)
    b_s, a_s = signal.butter(2, wn, btype="low")
    y1_lp = signal.filtfilt(b_s, a_s, y1_med)
    y2_lp = signal.filtfilt(b_s, a_s, y2_med)

    diff_lp = y1_lp - y2_lp
    both = cov1 & cov2
    if np.sum(both) < 20:
        return f1, f2
    base_diff = float(np.median(diff_lp[both]))
    mad_diff = float(np.median(np.abs(diff_lp[both] - base_diff)) * 1.4826)
    sig_diff = max(np.sqrt(sig1_nom ** 2 + sig2_eff ** 2), mad_diff)
    disagree = both & (np.abs(diff_lp - base_diff) > max(4.0 * sig_diff, 6.0 * sig1_nom))
    if not np.any(disagree):
        return f1, f2

    k_st = cfg.jump_span_samples
    d_y1 = np.zeros(n)
    d_y2 = np.zeros(n)
    d_y1[k_st:-k_st] = np.abs(y1_lp[2 * k_st:] - y1_lp[:-2 * k_st])
    d_y2[k_st:-k_st] = np.abs(y2_lp[2 * k_st:] - y2_lp[:-2 * k_st])

    padded = np.concatenate([[False], disagree, [False]])
    starts = np.where(padded[1:] & ~padded[:-1])[0]
    ends = np.where(~padded[1:] & padded[:-1])[0]

    for st_i, en_i in zip(starts, ends):
        if en_i - st_i < 15:
            continue
        s_pad = max(0, st_i - 5)
        e_pad = min(n, en_i + 5)

        # 1) Frozen / stuck-sensor signature on interior (trimmed by 6 samples to avoid LP edge ringing)
        trim = min(6, (en_i - st_i) // 4)
        sl = slice(st_i + trim, en_i - trim)
        std1_raw = float(np.std(y1_med[sl]))
        std2_raw = float(np.std(y2_med[sl]))
        if std1_raw < 0.08 * max(std2_raw, sig_diff) and std2_raw > 1.5 * sig_diff:
            f1[s_pad:e_pad] = True
            continue
        if std2_raw < 0.08 * max(std1_raw, sig_diff) and std1_raw > 1.5 * sig_diff:
            f2[s_pad:e_pad] = True
            continue

        # 2) Edge jump asymmetry (isolates sudden step bias jumps on IMU 1 vs IMU 2)
        j1_list, j2_list = [], []
        for edge in (st_i, en_i):
            if k_st <= edge <= n - k_st - 1:
                lo = max(k_st, edge - k_st)
                hi = min(n - k_st - 1, edge + k_st)
                if hi > lo:
                    j1_list.append(float(np.max(d_y1[lo:hi])))
                    j2_list.append(float(np.max(d_y2[lo:hi])))
        if not j1_list:
            continue
        j1, j2 = max(j1_list), max(j2_list)
        if j1 > cfg.jump_asymmetry_ratio * j2 and j1 > 3.0 * sig_diff:
            f1[s_pad:e_pad] = True
        elif j2 > cfg.jump_asymmetry_ratio * j1 and j2 > 3.0 * sig_diff:
            f2[s_pad:e_pad] = True

    return f1, f2


def solve_kmrds_1d(
    t_grid: np.ndarray,
    t1: np.ndarray,
    y1: np.ndarray,
    t2: np.ndarray,
    y2: np.ndarray,
    cfg: KMRDSConfig,
    tau1: Optional[float] = None,
    tau2: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Solve 1D asynchronous heterogeneous-grade dual-IMU restoration and fault isolation via K-MRDS.

    Returns dict with:
      - 'x': restored primary-referenced vehicle motion signal on t_grid (N,)
      - 'b': estimated slowly varying relative MEMS bias on t_grid (N,)
      - 'w1': final normalized reliability weights on IMU 1 observations (M1,)
      - 'w2': final normalized reliability weights on IMU 2 observations (M2,)
      - 'fault1_flag': boolean isolated fault indicator on IMU 1 observations (M1,)
      - 'fault2_flag': boolean isolated fault indicator on IMU 2 observations (M2,)
      - 'n_iter_used': number of IRLS iterations executed
    """
    n = len(t_grid)
    m1_n, m2_n = len(t1), len(t2)
    D1, D2 = build_diff_matrices(n)

    # Graceful limiting case: both sensors empty
    if m1_n == 0 and m2_n == 0:
        return {
            "x": np.zeros(n), "b": np.zeros(n),
            "w1": np.zeros(0), "w2": np.zeros(0),
            "fault1_flag": np.zeros(0, dtype=bool), "fault2_flag": np.zeros(0, dtype=bool),
            "n_iter_used": 0,
        }

    H1 = build_async_obs_matrix(t1, t_grid, exact_linear=cfg.enable_exact_async)
    H2 = build_async_obs_matrix(t2, t_grid, exact_linear=cfg.enable_exact_async)

    # Rail saturation flags strictly from sensor datasheet limits tau1, tau2
    sat1_pos = np.zeros(m1_n, dtype=bool); sat1_neg = np.zeros(m1_n, dtype=bool)
    sat2_pos = np.zeros(m2_n, dtype=bool); sat2_neg = np.zeros(m2_n, dtype=bool)
    if cfg.enable_sat and tau1 is not None and m1_n > 0:
        tol1 = 1e-5 * tau1
        sat1_pos = y1 >= tau1 - tol1
        sat1_neg = y1 <= -tau1 + tol1
    if cfg.enable_sat and tau2 is not None and m2_n > 0:
        tol2 = 1e-5 * tau2
        sat2_pos = y2 >= tau2 - tol2
        sat2_neg = y2 <= -tau2 + tol2
    sat1 = sat1_pos | sat1_neg
    sat2 = sat2_pos | sat2_neg

    # Hampel-safe out-of-band vibration suppression for secondary MEMS accelerometer
    y2_use = y2.copy()
    sig2_eff = cfg.sig2_nom
    if cfg.kernel != "gaussian" and cfg.enable_mems_vib_lp and cfg.is_accel and m2_n >= 25:
        y2_use, _ = _hampel_safe_lp(t2, y2, cfg.vib_lp_hz)
        sig2_eff = max(0.55 * cfg.sig2_nom, 0.15)

    # Physical precision ratio alpha = (sig1_nom / sig2_eff)^2 (NEVER inverted by signal roughness!)
    alpha = (cfg.sig1_nom / max(sig2_eff, 1e-9)) ** 2
    # Roughness-aware M-estimator tail scales (protect genuine broadband bumps on healthy DMU41)
    sig1_rob = max(cfg.sig1_nom, 3.0 * robust_mad_diff2(y1[~sat1])) if np.sum(~sat1) > 10 else cfg.sig1_nom
    sig2_rob = max(sig2_eff, 2.5 * robust_mad_diff2(y2_use[~sat2])) if np.sum(~sat2) > 10 else sig2_eff

    Pb = cfg.q_b * (D1.T @ D1) + 1e-8 * sparse.eye(n, format="csc")

    # ---- Limiting case: Gaussian L2 multi-rate smoother ----
    if cfg.kernel == "gaussian":
        Px = cfg.q_d2_obs * (D2.T @ D2)
        W1 = sparse.eye(m1_n, format="csc")
        W2 = alpha * sparse.eye(m2_n, format="csc")
        H1tW1 = H1.T @ W1
        H2tW2 = H2.T @ W2
        if cfg.enable_bias_track and m2_n > 0:
            A11 = H1tW1 @ H1 + H2tW2 @ H2 + Px + 1e-9 * sparse.eye(n, format="csc")
            A12 = H2tW2 @ H2
            A22 = H2tW2 @ H2 + Pb + 1e-6 * sparse.eye(n, format="csc")
            A = sparse.bmat([[A11, A12], [A12, A22]], format="csc")
            rhs = np.concatenate([H1tW1 @ y1 + H2tW2 @ y2, H2tW2 @ y2])
            sol = spsolve(A, rhs)
            x, b = sol[:n], sol[n:]
        else:
            A = H1tW1 @ H1 + H2tW2 @ H2 + Px + 1e-9 * sparse.eye(n, format="csc")
            x = spsolve(A, H1tW1 @ y1 + H2tW2 @ y2)
            b = np.zeros(n)
        return {
            "x": x, "b": b,
            "w1": np.ones(m1_n), "w2": np.full(m2_n, alpha),
            "fault1_flag": np.zeros(m1_n, dtype=bool), "fault2_flag": np.zeros(m2_n, dtype=bool),
            "n_iter_used": 1,
        }

    # ---- Step 1: Robust initial relative bias b0 & sensor coverage ----
    cov1 = _coverage_mask(t1[~sat1], t_grid, max_gap_s=0.015)
    cov2 = _coverage_mask(t2[~sat2], t_grid, max_gap_s=0.025)
    y1_g = np.interp(t_grid, t1[~sat1], y1[~sat1]) if np.any(~sat1) else np.zeros(n)
    y2_g = np.interp(t_grid, t2[~sat2], y2_use[~sat2]) if np.any(~sat2) else np.zeros(n)

    both_cov = cov1 & cov2
    if cfg.enable_bias_track and np.sum(both_cov) >= 5:
        b0 = float(np.median(y2_g[both_cov] - y1_g[both_cov]))
    else:
        b0 = 0.0

    # ---- Step 2: Vibration-immune 2-IMU Step-Jump / Frozen-Sensor Isolation ----
    y1_med = signal.medfilt(y1_g, kernel_size=9) if n >= 9 else y1_g.copy()
    y2_med = signal.medfilt(y2_g - b0, kernel_size=9) if n >= 9 else (y2_g - b0).copy()
    f1_grid, f2_grid = _detect_step_faults_2imu(
        t_grid, y1_med, y2_med, cov1, cov2, cfg.sig1_nom, sig2_eff, cfg
    )
    f1_obs = (H1 @ f1_grid.astype(float)) > 0.5 if m1_n > 0 else np.zeros(0, dtype=bool)
    f2_obs = (H2 @ f2_grid.astype(float)) > 0.5 if m2_n > 0 else np.zeros(0, dtype=bool)

    # Re-estimate clean initial bias b0 excluding isolated step-fault intervals
    both_clean = both_cov & (~f1_grid) & (~f2_grid)
    if cfg.enable_bias_track and np.sum(both_clean) >= 5:
        b0 = float(np.median(y2_g[both_clean] - y1_g[both_clean]))
        y2_med = signal.medfilt(y2_g - b0, kernel_size=9) if n >= 9 else (y2_g - b0).copy()

    # Robust initialization preserving tactical IMU1 sharp bandwidth where healthy
    y1_hampel = np.where(np.abs(y1_g - y1_med) > 4.0 * sig1_rob, y1_med, y1_g)
    if m1_n > 0 and m2_n > 0:
        x = np.where(cov1 & (~f1_grid), y1_hampel, y2_med)
    elif m1_n > 0:
        x = y1_hampel.copy()
    else:
        x = y2_med.copy()
    b = np.full(n, b0 if cfg.enable_bias_track else 0.0)

    # Adaptive smoothness penalty q_d2(t): preserves full bandwidth on healthy tactical IMU1,
    # smoothly regularizes bridged secondary MEMS intervals during primary dropout/saturation/fault!
    d2_primary_missing = (~cov1[1:-1]) | f1_grid[1:-1]
    q_d2_vec = np.where(d2_primary_missing, cfg.q_d2_gap, cfg.q_d2_obs)
    Px = D2.T @ sparse.diags(q_d2_vec, 0, shape=(n - 2, n - 2), format="csc") @ D2

    # Self-healing dual-scale residual normalization:
    # - Broadband roughness scale (sig1_rob / sig2_rob) outside parity-flagged segments protects genuine
    #   sharp road bumps on healthy tactical DMU41 from false outlier rejection.
    # - Low-frequency nominal parity scale (sig_lf) inside sustained step/frozen fault segments guarantees
    #   Proposition-1 Correntropy basin stability even under high road vibration, while self-healing to w~1
    #   automatically if a parity flag were ever triggered on a healthy sample (residual ~ 0).
    sig_lf = float(np.sqrt(cfg.sig1_nom ** 2 + sig2_eff ** 2))
    sig1_vec = np.where(f1_obs, min(sig1_rob, sig_lf), sig1_rob) if m1_n > 0 else np.zeros(0)
    sig2_vec = np.where(f2_obs, min(sig2_rob, sig_lf), sig2_rob) if m2_n > 0 else np.zeros(0)

    # ---- Step 3: Half-Quadratic / IRLS Multi-Rate Joint State & Bias Optimization ----
    w1 = np.ones(m1_n)
    w2 = np.full(m2_n, alpha)
    n_used = 0
    for it in range(cfg.n_iter):
        n_used = it + 1
        x_prev = x.copy()
        x1_pred = H1 @ x if m1_n > 0 else np.zeros(0)
        x2_pred = H2 @ (x + b) if m2_n > 0 else np.zeros(0)

        # Unsaturated robust M-estimator weights
        if m1_n > 0:
            u1 = (y1 - x1_pred) / sig1_vec
            m1_w = _m_estimator_weight(u1, cfg)
            w1 = np.where(~sat1, m1_w, 0.0)
            # During warm-start iterations, enforce step-jump isolation so half-quadratic optimization
            # converges to the true global basin (and under Welsch/Correntropy, stays locked there!).
            if it < 4 and np.any(f1_obs):
                w1[f1_obs] *= 1e-5
            # Outlier-tolerant one-sided saturation likelihood (active only on rail violation)
            if cfg.enable_sat and tau1 is not None and np.any(sat1):
                v1_p = np.maximum(0.0, tau1 - x1_pred)
                v1_n = np.maximum(0.0, x1_pred - (-tau1))
                sat_sc1 = max(0.20 * tau1, 3.0 * sig1_rob)
                w1 += np.where(sat1_pos & (v1_p > 0), _m_estimator_weight(v1_p / sat_sc1, cfg), 0.0)
                w1 += np.where(sat1_neg & (v1_n > 0), _m_estimator_weight(v1_n / sat_sc1, cfg), 0.0)
            w1 = np.maximum(w1, 0.0)

        if m2_n > 0:
            u2 = (y2_use - x2_pred) / sig2_vec
            m2_w = _m_estimator_weight(u2, cfg)
            w2 = np.where(~sat2, alpha * m2_w, 0.0)
            if it < 4 and np.any(f2_obs):
                w2[f2_obs] *= 1e-5
            if cfg.enable_sat and tau2 is not None and np.any(sat2):
                v2_p = np.maximum(0.0, tau2 - x2_pred)
                v2_n = np.maximum(0.0, x2_pred - (-tau2))
                sat_sc2 = max(0.20 * tau2, 3.0 * sig2_rob)
                w2 += np.where(sat2_pos & (v2_p > 0), alpha * _m_estimator_weight(v2_p / sat_sc2, cfg), 0.0)
                w2 += np.where(sat2_neg & (v2_n > 0), alpha * _m_estimator_weight(v2_n / sat_sc2, cfg), 0.0)
            w2 = np.maximum(w2, 0.0)

        W1 = sparse.diags(w1, 0, format="csc")
        W2 = sparse.diags(w2, 0, format="csc")
        H1tW1 = H1.T @ W1
        H2tW2 = H2.T @ W2

        if cfg.enable_bias_track and m2_n > 0:
            A11 = H1tW1 @ H1 + H2tW2 @ H2 + Px + 1e-9 * sparse.eye(n, format="csc")
            A12 = H2tW2 @ H2
            A22 = H2tW2 @ H2 + Pb + 1e-4 * sparse.eye(n, format="csc")
            A = sparse.bmat([[A11, A12], [A12, A22]], format="csc")
            rhs = np.concatenate([H1tW1 @ y1 + H2tW2 @ y2_use, H2tW2 @ y2_use + 1e-4 * b0])
            sol = spsolve(A, rhs)
            x, b = sol[:n], sol[n:]
        else:
            A = H1tW1 @ H1 + H2tW2 @ H2 + Px + 1e-9 * sparse.eye(n, format="csc")
            x = spsolve(A, H1tW1 @ y1 + H2tW2 @ y2_use)
            b = np.zeros(n)

        if it >= 5 and np.linalg.norm(x - x_prev) / (np.linalg.norm(x_prev) + 1e-12) < cfg.tol:
            break

    # Final interpretable fault flags: samples strongly downweighted (< 0.15 of nominal) or rail-saturated
    fault1_flag = ((w1 < 0.15) | sat1) if m1_n > 0 else np.zeros(0, dtype=bool)
    fault2_flag = ((w2 < 0.15 * alpha) | sat2) if m2_n > 0 else np.zeros(0, dtype=bool)
    return {
        "x": x, "b": b,
        "w1": w1, "w2": w2,
        "fault1_flag": fault1_flag, "fault2_flag": fault2_flag,
        "n_iter_used": n_used,
    }
