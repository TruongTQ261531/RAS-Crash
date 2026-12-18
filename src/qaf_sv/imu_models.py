"""M1/M2. Standardize channels before either model."""
import numpy as np


def channel_scaler(train):
    from sklearn.preprocessing import StandardScaler

    scaler = StandardScaler().fit(train.reshape(-1, 8))

    def transform(x):
        return scaler.transform(x.reshape(-1, 8)).reshape(-1, 80, 8).astype("float32")
    return transform


def statistics(x):
    jerk = np.diff(x, axis=1) * 10
    spectrum = abs(np.fft.rfft(x, axis=1)) ** 2
    return np.hstack([x.mean(1), x.std(1), x.min(1), x.max(1),
                      abs(jerk).max(1), jerk.std(1),
                      spectrum[:, 1:9].sum(1), spectrum[:, 9:].sum(1)])


def histgb(seed=42):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import FunctionTransformer

    return make_pipeline(FunctionTransformer(statistics),
                         HistGradientBoostingClassifier(random_state=seed))


def cnn():
    """Input (N,80,8). Apply sigmoid to logits at inference."""
    from torch import nn

    class ChannelsFirst(nn.Module):
        def forward(self, x):
            return x.transpose(1, 2)

    return nn.Sequential(ChannelsFirst(), nn.Conv1d(8, 32, 5, padding=2),
                         nn.ReLU(), nn.MaxPool1d(2), nn.Conv1d(32, 64, 3, padding=1),
                         nn.ReLU(), nn.AdaptiveAvgPool1d(1), nn.Flatten(), nn.Linear(64, 1))
