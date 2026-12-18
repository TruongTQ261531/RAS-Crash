"""Evaluation helpers. Pass only the designated split to each operation."""
from math import ceil
import numpy as np
from .data import VARIANTS

SCENARIOS = (*VARIANTS, "cam_dropout", "imu_degraded")


def scenario(name, x, vision, scorer, seed=42):
    """Apply before IMU standardization, with vision sliced to the same test IDs."""
    if name not in SCENARIOS:
        raise ValueError(name)
    key = name if name in VARIANTS else "clean"
    frames = vision[key]
    if name == "imu_degraded":
        rng = np.random.default_rng(seed)
        scale = np.sqrt(np.mean(x ** 2, axis=1, keepdims=True) / 10)
        x = x + rng.normal(size=x.shape) * scale
        x[:, :, :3] = x[:, :, :3].clip(-2, 2)
    if name == "cam_dropout":
        frames = np.zeros_like(frames)
    return x, frames, scorer(vision[key + "_quality"], dropout=name == "cam_dropout")


def shuffle(y, within_class, seed):
    """Use the returned permutation for both embeddings and quality."""
    rng = np.random.default_rng(seed)
    indices = np.arange(len(y))
    result = indices.copy()
    for group in (np.unique(y) if within_class else [None]):
        members = indices if group is None else indices[np.asarray(y) == group]
        if len(members) < 2:
            raise ValueError("No derangement for a singleton group")
        order = rng.permutation(members)
        result[order] = np.roll(order, 1)
    return result


def calibrate(y, p):
    neg = np.sort(np.asarray(p)[np.asarray(y) == 0])
    if not len(neg):
        raise ValueError("Calibration needs Near-Crash")
    # Strict exceedance handles ties. Unattainable ranks imply no alarms.
    n = len(neg)
    return {a: neg[k - 1] if k <= n else np.inf for a in (.01, .02, .05)
            for k in [ceil((n + 1) * (1 - a))]}


def metrics(y, p, thresholds):
    from sklearn.metrics import average_precision_score, roc_auc_score
    y, p = np.asarray(y), np.asarray(p)
    scores = dict(AP=average_precision_score(y, p), ROC=roc_auc_score(y, p))
    for a, t in thresholds.items():
        scores[f"Recall@{a:.0%}"] = (p[y == 1] > t).mean()
        scores[f"FPR@{a:.0%}"] = (p[y == 0] > t).mean()
    return scores


def paired_ci(y, matched, control, seed=42, repeats=1000):
    """Stratified paired bootstrap for the difference in AP."""
    from sklearn.metrics import average_precision_score as ap
    rng = np.random.default_rng(seed)
    y, matched, control = map(np.asarray, (y, matched, control))
    groups = [np.flatnonzero(y == label) for label in (0, 1)]
    diffs = []
    for _ in range(repeats):
        idx = np.concatenate([rng.choice(g, len(g)) for g in groups])
        diffs.append(ap(y[idx], matched[idx]) - ap(y[idx], control[idx]))
    return np.percentile(diffs, [2.5, 97.5])
