"""M3 and quality scoring. Input frames must be in chronological order."""
import numpy as np


def aggregate(frames):
    e = frames.astype(np.float32)
    return np.hstack([e.mean(1), e.max(1), e[:, -1] - e[:, 0]])


def classifier():
    """Fit on aggregate(clean[train]). Use AdamW for L2 regularization."""
    from torch import nn
    return nn.Sequential(nn.Linear(1728, 128), nn.ReLU(), nn.Dropout(.3), nn.Linear(128, 1))


def vision_scaler(clean_train):
    from sklearn.preprocessing import StandardScaler
    return StandardScaler().fit(aggregate(clean_train))


def quality_scorer(clean_train):
    low, high = np.percentile(clean_train, [5, 95], axis=(0, 1))

    def score(raw, dropout=False):
        if dropout:
            return np.zeros(len(raw))
        scaled = (raw - low) / np.maximum(high - low, 1e-8)
        return np.clip(scaled, 0, 1).mean(axis=(1, 2))
    return score
