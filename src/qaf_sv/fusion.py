"""Tune on validation only. Calibrate on a disjoint holdout."""
import numpy as np


def trigger(y, p):
    positive = np.sort(np.asarray(p)[np.asarray(y) == 1])
    if not len(positive):
        raise ValueError("Validation needs crashes")
    return positive[len(positive) // 100]


def fuse(p_i, p_v, q, params=(.7, 0., 1., 1.)):
    cap, b0, b1, b2 = params
    p_i, p_v, q = np.broadcast_arrays(p_i, p_v, q)
    if not 0 < cap <= .7 or not np.all((0 <= q) & (q <= 1)):
        raise ValueError("Invalid cap or quality")
    uncertainty = 1 - abs(2 * p_i - 1)
    logits = b0 + b1 * q + b2 * uncertainty
    alpha = cap * q / (1 + np.exp(-np.clip(logits, -700, 700)))
    return np.where(q == 0, p_i, (1 - alpha) * p_i + alpha * p_v)


def triggered(p_i, threshold, predict_vision, params):
    """Callback receives only indices requiring vision, returns p_v and q."""
    result = np.array(p_i, dtype=float)
    idx = np.flatnonzero(result >= threshold)
    if idx.size:
        result[idx] = fuse(result[idx], *predict_vision(idx), params)
    return result


def naive(p_i, p_v, w=.5):
    return (1 - w) * p_i + w * p_v


def tune_gate(y, p_i, variants, threshold):
    """variants maps clean/dark/occlusion/blur to validation (p_v, q)."""
    from scipy.optimize import minimize
    from .data import VARIANTS

    idx = np.asarray(p_i) >= threshold
    labels = np.asarray(y)[idx]
    if not labels.size:
        raise ValueError("No triggered validation events")

    def loss(params):
        total = 0
        for key in VARIANTS:
            v, q = variants[key]
            p = fuse(np.asarray(p_i)[idx], v[idx], q[idx], params).clip(1e-12, 1-1e-12)
            total -= np.mean(np.where(labels, np.log(p), np.log1p(-p)))
        return total / len(VARIANTS)

    fit = minimize(loss, [.5, 0, 1, 1], bounds=[(.0001, .7)] + [(-30, 30)] * 3)
    if not fit.success:
        raise RuntimeError(fit.message)
    return fit.x


def fallback_thresholds(clean):
    """Half the first percentile of event mean exposure validity and contrast."""
    return .5 * np.percentile(clean[:, :, 1:3].mean(axis=1), 1, axis=0)


def is_fallback(quality, thresholds, dropout=False):
    return np.logical_or(dropout, (quality[:, :, 1:3].mean(axis=1) < thresholds).all(axis=1))


def imu_defects(x):
    a = x[:, :, :4].astype(float)
    jitter = np.mean(np.diff(a, n=2, axis=1)**2, axis=1)
    saturation = (np.abs(a[:, :, :3]) >= 2).mean(axis=(1, 2))
    flat = (np.diff(a, axis=1) == 0).mean(axis=(1, 2))
    return np.column_stack([jitter, saturation, flat])


def imu_quality(x, quantiles):
    low, high = quantiles
    excess = (imu_defects(x) - low) / (high - low + 1e-6)
    return 1 - np.clip(excess, 0, 1).mean(axis=1)


def gate_bounds(kind):
    return [(-10., 10.), (0., 0. if kind == "M5_no_qV" else 20.),
            (0., 0. if kind == "M5_no_qI" else 20.)]


def mix_logits(li, lv, qi, qv, beta):
    from scipy.special import expit
    b0, bv, bi = beta
    if not (-10 <= b0 <= 10 and 0 <= bv <= 20 and 0 <= bi <= 20):
        raise ValueError("Gate coefficient out of bounds")
    weight = expit(b0 + bv*qv - bi*qi)
    return (1 - weight)*li + weight*lv


def fit_router(kind, y, li, lv, qi, qv):
    from scipy.optimize import minimize

    def loss(beta):
        z = mix_logits(li, lv, qi, qv, beta)
        return np.mean(np.logaddexp(0, z) - y*z)

    opt = minimize(loss, np.zeros(3), method="L-BFGS-B", bounds=gate_bounds(kind))
    if not opt.success:
        raise RuntimeError(opt.message)
    return opt.x


def route(pi, pv, qi, qv, fallback, trigger_at, beta, disable=False):
    from scipy.special import expit, logit
    state = np.where(pi < trigger_at, 0, np.where(fallback & (not disable), 1, 2))
    fused = state == 2
    p = pi.copy()
    p[fused] = expit(mix_logits(logit(pi[fused]), logit(pv[fused]),
                                 qi[fused], qv[fused], beta))
    return p, state
