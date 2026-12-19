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
        x = degrade_imu(x, seed)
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


def bootstrap_counts(y, seed, repeats=1000):
    """One stratified draw matrix shared by all predictors on a test split."""
    rng = np.random.default_rng(seed)
    counts = np.zeros((repeats, len(y)), dtype=np.int32)
    for label in (0, 1):
        ids = np.flatnonzero(y == label)
        if not len(ids):
            raise ValueError("Bootstrap requires both classes")
        counts[:, ids] = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), repeats)
    return counts


def bootstrap_metrics(y, p, thresholds, counts):
    """Group tied scores before computing AP and trapezoidal ROC area."""
    order = np.argsort(-p)
    starts = np.r_[0, 1 + np.flatnonzero(np.diff(p[order]))]
    w = counts[:, order]
    positives = np.add.reduceat(w * y[order], starts, axis=1)
    negatives = np.add.reduceat(w * (1 - y[order]), starts, axis=1)
    tp = positives.cumsum(axis=1)
    fp = negatives.cumsum(axis=1)
    n1, n0 = tp[:, -1], fp[:, -1]
    samples = {
        "AP": (positives * tp / np.maximum(tp + fp, 1)).sum(axis=1) / n1,
        "ROC": ((tp - positives / 2) * negatives).sum(axis=1) / (n1 * n0),
    }
    for a, t in thresholds.items():
        samples[f"Recall@{a:.0%}"] = counts[:, (p > t) & (y == 1)].sum(axis=1) / n1
        samples[f"FPR@{a:.0%}"] = counts[:, (p > t) & (y == 0)].sum(axis=1) / n0
    return samples


ALPHAS = (.01, .02, .05)


def budget(n0, alpha):
    return max(0, n0 - ceil((n0 + 1) * (1 - alpha)))


def routed_threshold(y, p, state, tau_i, alpha):
    neg = y == 0
    fixed = np.count_nonzero(neg & (state != 2) & (p > tau_i))
    rem = budget(neg.sum(), alpha) - fixed
    if rem < 0:
        raise ValueError("IMU branch exceeds calibration budget")
    scores = np.sort(p[neg & (state == 2)])
    if rem == 0 or not scores.size:
        return np.inf
    if rem >= scores.size:
        return -np.inf
    return scores[scores.size - rem - 1]


def alarms(p, state, tau_i, tau):
    return p > (tau if state is None else np.where(state == 2, tau, tau_i))


def degrade_imu(x, seed):
    rng = np.random.default_rng(seed)
    scale = np.sqrt(np.mean(x ** 2, axis=1, keepdims=True) / 10)
    x = x + rng.normal(size=x.shape) * scale
    x[:, :, :3] = x[:, :, :3].clip(-2, 2)
    return x
