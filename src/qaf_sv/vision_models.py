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


class TemporalVision:
    """Train-clean per-frame PC space and event-level transition descriptors."""

    def __init__(self, frames):
        from sklearn.decomposition import PCA
        from sklearn.preprocessing import StandardScaler

        self.pca = PCA(64, svd_solver="covariance_eigh").fit(frames.reshape(-1, 576).astype(float))
        z = self.project(frames)
        self.scale = StandardScaler().fit(self.descriptors(z))
        self.p50, self.p95 = np.percentile(self.distance(z), [50, 95])

    def project(self, frames):
        return self.pca.transform(frames.reshape(-1, 576).astype(float)).reshape(*frames.shape[:2], 64)

    @staticmethod
    def descriptors(z):
        delta = np.diff(z, axis=1)
        norms = np.linalg.norm(z, axis=2)
        cos = (z[:, 1:]*z[:, :-1]).sum(axis=2) / np.maximum(norms[:, 1:]*norms[:, :-1], 1e-12)
        return np.column_stack([z.reshape(len(z), -1), delta.reshape(len(z), -1),
                                cos, np.linalg.norm(delta, axis=2)])

    def distance(self, z):
        # PCA diagonalizes the frame covariance. Average frame distances per event.
        return np.sqrt((z**2 / np.maximum(self.pca.explained_variance_, 1e-12)).sum(axis=2)).mean(axis=1)

    def transform(self, frames, dropout=False):
        z = self.project(frames)
        d = self.distance(z)
        q = np.exp(-np.maximum(0, (d - self.p50) / (self.p95 - self.p50 + 1e-6)))
        features = self.scale.transform(self.descriptors(z))
        if dropout:
            features.fill(0)
            q.fill(0)
        return features, q
