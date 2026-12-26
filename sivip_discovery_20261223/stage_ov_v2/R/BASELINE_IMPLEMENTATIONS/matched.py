import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve
from kmrds.solver import KMRDSConfig,build_diff_matrices,build_async_obs_matrix,_hampel_safe_lp,_coverage_mask
from kmrds.baselines import b7_bac_innovation_switch
def b4_matched_viblp_qgap(t_grid, t1, y1, t2, y2, cfg_base: KMRDSConfig) -> np.ndarray:
    """
    Post-hoc matched-preprocessing Gaussian Dual-RTS control:
    Gives Gaussian Dual-RTS the EXACT SAME Hampel-safe 12 Hz MEMS vibration pre-filter
    (and sig2_eff = max(0.55*sig2, 0.15)) AND adaptive q_d2_gap across primary dropouts
    that B5, B6, and K-MRDS received.
    """
    n = len(t_grid)
    m1_n, m2_n = len(t1), len(t2)
    if m1_n == 0 and m2_n == 0:
        return np.zeros(n)
    D1, D2 = build_diff_matrices(n)
    H1 = build_async_obs_matrix(t1, t_grid, exact_linear=True)
    H2 = build_async_obs_matrix(t2, t_grid, exact_linear=True)

    y2_use = y2.copy()
    sig2_eff = cfg_base.sig2_nom
    if cfg_base.enable_mems_vib_lp and cfg_base.is_accel and m2_n >= 25:
        y2_use, _ = _hampel_safe_lp(t2, y2, cfg_base.vib_lp_hz)
        sig2_eff = max(0.55 * cfg_base.sig2_nom, 0.15)
    alpha = (cfg_base.sig1_nom / max(sig2_eff, 1e-9)) ** 2

    cov1 = _coverage_mask(t1, t_grid, max_gap_s=0.015)
    cov2 = _coverage_mask(t2, t_grid, max_gap_s=0.025)
    y1_g = np.interp(t_grid, t1, y1) if m1_n > 0 else np.zeros(n)
    y2_g = np.interp(t_grid, t2, y2_use) if m2_n > 0 else np.zeros(n)
    both = cov1 & cov2
    b0 = float(np.median(y2_g[both] - y1_g[both])) if np.sum(both) >= 5 else 0.0

    q_d2_vec = np.where(~cov1[1:-1], cfg_base.q_d2_gap, cfg_base.q_d2_obs)
    Px = D2.T @ sparse.diags(q_d2_vec, 0, shape=(n - 2, n - 2), format="csc") @ D2
    Pb = cfg_base.q_b * (D1.T @ D1) + 1e-8 * sparse.eye(n, format="csc")

    W1 = sparse.eye(m1_n, format="csc")
    W2 = alpha * sparse.eye(m2_n, format="csc")
    H1tW1 = H1.T @ W1
    H2tW2 = H2.T @ W2
    if m2_n > 0:
        A11 = H1tW1 @ H1 + H2tW2 @ H2 + Px + 1e-9 * sparse.eye(n, format="csc")
        A12 = H2tW2 @ H2
        A22 = H2tW2 @ H2 + Pb + 1e-4 * sparse.eye(n, format="csc")
        A = sparse.bmat([[A11, A12], [A12, A22]], format="csc")
        rhs = np.concatenate([H1tW1 @ y1 + H2tW2 @ y2_use, H2tW2 @ y2_use + 1e-4 * b0])
        sol = spsolve(A, rhs)
        return sol[:n]
    A = H1tW1 @ H1 + Px + 1e-9 * sparse.eye(n, format="csc")
    return spsolve(A, H1tW1 @ y1)


def b7_matched_viblp(t_grid, t1, y1, t2, y2, cfg_base: KMRDSConfig) -> np.ndarray:
    """Post-hoc matched-preprocessing B7 control: applies Hampel-safe 12 Hz MEMS vib LP to y2 on accel."""
    y2_use = y2.copy()
    sig2_eff = cfg_base.sig2_nom
    if cfg_base.is_accel and len(t2) >= 25:
        y2_use, _ = _hampel_safe_lp(t2, y2, cfg_base.vib_lp_hz)
        sig2_eff = max(0.55 * cfg_base.sig2_nom, 0.15)
    return b7_bac_innovation_switch(t_grid, t1, y1, cfg_base.sig1_nom, t2, y2_use, sig2_eff)


def mmcc_dual_rts_noparity(t_grid, t1, y1, t2, y2, cfg_base: KMRDSConfig, p_mix: float = 0.5, c1: float = 2.0, c2: float = 5.0) -> np.ndarray:
    """
    Closest prior-art baseline: Maximum Mixture Correntropy (MMCC, Lu et al., Signal Processing 2021 style)
    dual-IMU smoother with two kernel bandwidths (c1=2.0, c2=5.0) and matched preprocessing
    (same vib LP, bias tracking, exact H1/H2, q_d2_gap), WITHOUT K-MRDS's M=2 step-parity breaker or sat rail.
    """
    n = len(t_grid)
    m1_n, m2_n = len(t1), len(t2)
    if m1_n == 0 and m2_n == 0:
        return np.zeros(n)
    D1, D2 = build_diff_matrices(n)
    H1 = build_async_obs_matrix(t1, t_grid, exact_linear=True)
    H2 = build_async_obs_matrix(t2, t_grid, exact_linear=True)

    y2_use = y2.copy()
    sig2_eff = cfg_base.sig2_nom
    if cfg_base.enable_mems_vib_lp and cfg_base.is_accel and m2_n >= 25:
        y2_use, _ = _hampel_safe_lp(t2, y2, cfg_base.vib_lp_hz)
        sig2_eff = max(0.55 * cfg_base.sig2_nom, 0.15)
    alpha = (cfg_base.sig1_nom / max(sig2_eff, 1e-9)) ** 2

    from kmrds.solver import robust_mad_diff2
    sig1_rob = max(cfg_base.sig1_nom, 3.0 * robust_mad_diff2(y1)) if m1_n > 10 else cfg_base.sig1_nom
    sig2_rob = max(sig2_eff, 2.5 * robust_mad_diff2(y2_use)) if m2_n > 10 else sig2_eff

    cov1 = _coverage_mask(t1, t_grid, 0.015)
    cov2 = _coverage_mask(t2, t_grid, 0.025)
    y1_g = np.interp(t_grid, t1, y1) if m1_n > 0 else np.zeros(n)
    y2_g = np.interp(t_grid, t2, y2_use) if m2_n > 0 else np.zeros(n)
    both = cov1 & cov2
    b0 = float(np.median(y2_g[both] - y1_g[both])) if np.sum(both) >= 5 else 0.0
    x = np.where(cov1, y1_g, y2_g - b0)
    b = np.full(n, b0)

    q_d2_vec = np.where(~cov1[1:-1], cfg_base.q_d2_gap, cfg_base.q_d2_obs)
    Px = D2.T @ sparse.diags(q_d2_vec, 0, shape=(n - 2, n - 2), format="csc") @ D2
    Pb = cfg_base.q_b * (D1.T @ D1) + 1e-8 * sparse.eye(n, format="csc")

    # Normalized MMCC weight so w(0) = 1
    denom0 = p_mix / (c1 ** 2) + (1.0 - p_mix) / (c2 ** 2)
    def mmcc_w(u):
        num = (p_mix / (c1 ** 2)) * np.exp(-0.5 * (u / c1) ** 2) + ((1.0 - p_mix) / (c2 ** 2)) * np.exp(-0.5 * (u / c2) ** 2)
        return num / denom0

    for it in range(cfg_base.n_iter):
        x_prev = x.copy()
        w1 = mmcc_w((y1 - H1 @ x) / sig1_rob) if m1_n > 0 else np.zeros(0)
        w2 = alpha * mmcc_w((y2_use - H2 @ (x + b)) / sig2_rob) if m2_n > 0 else np.zeros(0)
        W1 = sparse.diags(w1, 0, format="csc")
        W2 = sparse.diags(w2, 0, format="csc")
        H1tW1 = H1.T @ W1
        H2tW2 = H2.T @ W2
        A11 = H1tW1 @ H1 + H2tW2 @ H2 + Px + 1e-9 * sparse.eye(n, format="csc")
        A12 = H2tW2 @ H2
        A22 = H2tW2 @ H2 + Pb + 1e-4 * sparse.eye(n, format="csc")
        A = sparse.bmat([[A11, A12], [A12, A22]], format="csc")
        rhs = np.concatenate([H1tW1 @ y1 + H2tW2 @ y2_use, H2tW2 @ y2_use + 1e-4 * b0])
        sol = spsolve(A, rhs)
        x, b = sol[:n], sol[n:]
        if it >= 5 and np.linalg.norm(x - x_prev) / (np.linalg.norm(x_prev) + 1e-12) < cfg_base.tol:
            break
    return x
