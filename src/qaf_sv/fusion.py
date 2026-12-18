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
