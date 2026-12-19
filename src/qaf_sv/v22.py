"""Locked QAF-SV v2.2 CPU pilot. The fitter receives only train and tune arrays."""
from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize_scalar
from scipy.special import expit, logit
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
import torch
from torch import nn

from . import data, eval as ev, fusion as fu, imu_models as im, vision_models as vm
from .experiment import fit_net, predict

M1, M2, M3, M4 = "M1_IMU_HistGB", "M2_IMU_CNN", "M3_Vision_v2", "M4_NaiveAvg"
B1, B2, B3, B4 = "B1_EarlyConcat", "B2_StackedLogit", "B3_GMU", "B4_EntropyWeighted"
M5 = "M5_QAF_SV_v2"
ROUTED = (M5, "M5_no_qI", "M5_no_qV", "M5_no_fallback")
MODELS = (M1, M2, M3, M4, B1, B2, B3, B4, *ROUTED)
MIX = ("clean", "blur", "occlusion", "imu_degraded")
PROTOCOLS = {"cal_clean": "clean", "cal_shifted": "imu_degraded"}
GRID = (1e-4, 1e-3, 1e-2, 1e-1, 1., 10.)


@dataclass
class Batch:
    x: np.ndarray
    frames: np.ndarray
    quality: np.ndarray
    dropout: bool = False
    dark: bool = False

    def shuffle(self, idx):
        return Batch(self.x, self.frames[idx], self.quality[idx], self.dropout, self.dark)


def batch(raw, v, idx, mode, name, seed):
    x = raw[idx]
    if name == "imu_degraded":
        x = ev.degrade_imu(x, seed)
    key = name if name in data.VARIANTS else "clean"
    frames = data.select_frames(v[key][idx], mode)
    quality = data.select_frames(v[key + "_quality"][idx], mode)
    if name == "cam_dropout":
        return Batch(x, np.zeros_like(frames), np.zeros_like(quality), True)
    return Batch(x, frames, quality, dark=name == "dark")


def mixed(batches):
    return Batch(*(np.concatenate([getattr(b, attr) for b in batches])
                   for attr in ("x", "frames", "quality")))


def tune_lr(train, y, tune, yt):
    candidates = [LogisticRegression(C=c, max_iter=2000).fit(train, y) for c in GRID]
    return max(candidates, key=lambda m: average_precision_score(yt, m.decision_function(tune)))


def temperature(z, y):
    def loss(t):
        logits = z / t
        return np.mean(np.logaddexp(0, logits) - y * logits)
    opt = minimize_scalar(loss, bounds=(.05, 20.), method="bounded")
    if not opt.success:
        raise RuntimeError(opt.message)
    return opt.x


def prob(z, t):
    return expit(z / t).clip(1e-12, 1 - 1e-12)


def stacking_oof(b, y, groups, c, seed):
    oof = np.full((len(y), 2), np.nan)
    for train, held in StratifiedGroupKFold(3, shuffle=True, random_state=seed).split(y, y, groups):
        if np.intersect1d(groups[train], groups[held]).size:
            raise ValueError("OOF overlap")
        scale = im.channel_scaler(b.x[train])
        tree = im.histgb(seed).fit(scale(b.x[train]), y[train])
        camera = vm.TemporalVision(b.frames[train])
        lr = LogisticRegression(C=c, max_iter=2000).fit(camera.transform(b.frames[train])[0], y[train])
        oof[held, 0] = tree.decision_function(scale(b.x[held]))
        oof[held, 1] = lr.decision_function(camera.transform(b.frames[held])[0])
    if not np.isfinite(oof).all():
        raise ValueError("Incomplete OOF predictions")
    return oof


class GMU(nn.Module):
    def __init__(self, dim):
        super().__init__()
        self.imu = nn.Linear(64, 32)
        self.image = nn.Linear(dim - 64, 32)
        self.gate = nn.Linear(dim, 32)
        self.out = nn.Linear(32, 1)

    def forward(self, x):
        w = self.gate(x).sigmoid()
        return self.out(w * self.image(x[:, 64:]).tanh() + (1-w) * self.imu(x[:, :64]).tanh())


def entropy_weight(p):
    return 1 + (p*np.log(p) + (1-p)*np.log1p(-p)) / np.log(2) + 1e-12


class Pilot:
    def __init__(self, train, y, groups, tune, yt, seed):
        torch.manual_seed(seed)
        self.scale = im.channel_scaler(train.x)
        x, xt = self.scale(train.x), self.scale(tune.x)
        self.hist = im.histgb(seed).fit(x, y)
        zi = self.hist.decision_function(xt)
        self.ti = temperature(zi, yt)
        pi = prob(zi, self.ti)
        self.trigger = fu.trigger(yt[:len(yt) // len(MIX)], pi[:len(pi) // len(MIX)])
        self.camera = vm.TemporalVision(train.frames)
        z, _ = self.camera.transform(train.frames)
        zt, qv = self.camera.transform(tune.frames)
        self.lr = tune_lr(z, y, zt, yt)
        zv = self.lr.decision_function(zt)
        self.tv = temperature(zv, yt)
        self.cut = fu.fallback_thresholds(train.quality)
        self.quant = np.percentile(fu.imu_defects(train.x), [50, 95], axis=0)
        qi = fu.imu_quality(tune.x, self.quant)
        fallback = fu.is_fallback(tune.quality, self.cut)
        self.tune_rates = dict(zip(MIX, [float(part.mean()) for part in np.split(fallback, len(MIX))]))
        self.gates = {}
        for kind in ROUTED:
            mask = (pi >= self.trigger) & (~fallback | (kind == "M5_no_fallback"))
            # Hard fallback is disabled in the ablation. Low-quality detections get zero qV.
            self.gates[kind] = fu.fit_router(kind, yt[mask], logit(pi[mask]),
                logit(prob(zv, self.tv)[mask]), qi[mask], np.where(fallback, 0., qv)[mask])

        self.stack = tune_lr(stacking_oof(train, y, groups, self.lr.C, seed), y,
                             np.column_stack([zi, zv]), yt)
        self.iscale = StandardScaler().fit(im.statistics(x))
        early = self.join(x, z)
        self.early = HistGradientBoostingClassifier(random_state=seed).fit(early, y)
        self.cnn, self.gmu = im.cnn(), GMU(early.shape[1])
        args = np.r_[y, yt], np.arange(len(y)), np.arange(len(yt)) + len(y)
        self.epochs = [fit_net(self.cnn, np.vstack([x, xt]), *args, 20),
                       fit_net(self.gmu, np.vstack([early, self.join(xt, zt)]), *args, 12)]

    def join(self, x, z):
        return np.column_stack([self.iscale.transform(im.statistics(x)), z])

    def imu(self, x):
        return prob(self.hist.decision_function(self.scale(x)), self.ti)

    def score(self, b, only_m5=False):
        x = self.scale(b.x)
        zi = self.hist.decision_function(x)
        pi = prob(zi, self.ti)
        z, qv = self.camera.transform(b.frames, b.dropout)
        zv = self.lr.decision_function(z)
        pv = prob(zv, self.tv)
        fallback = fu.is_fallback(b.quality, self.cut, b.dropout)
        qv[fallback] = 0
        qi = fu.imu_quality(b.x, self.quant)
        outputs = {}
        for kind in ((M5,) if only_m5 else ROUTED):
            disable = kind == "M5_no_fallback"
            value = np.zeros_like(qv) if disable and (b.dark or b.dropout) else qv
            outputs[kind] = fu.route(pi, pv, qi, value, fallback, self.trigger, self.gates[kind], disable)
        if not only_m5:
            early = self.join(x, z)
            wi, wv = entropy_weight(pi), entropy_weight(pv)
            scores = {M1: pi, M2: predict(self.cnn, x), M3: pv, M4: (pi + pv)/2,
                      B1: self.early.predict_proba(early)[:, 1],
                      B2: self.stack.predict_proba(np.column_stack([zi, zv]))[:, 1],
                      B3: predict(self.gmu, early), B4: (wi*pi + wv*pv)/(wi + wv)}
            outputs.update({k: (p, None) for k, p in scores.items()})
        return outputs, qi, qv, fallback


def lock(y, outputs):
    base = {k: ev.calibrate(y, p) for k, (p, s) in outputs.items() if s is None}
    for k in ROUTED:
        base[k] = {a: ev.routed_threshold(y, *outputs[k], base[M1][a], a) for a in ev.ALPHAS}
    return base


def decisions(outputs, thresholds, k, a):
    return ev.alarms(*outputs[k], thresholds[M1][a], thresholds[k][a])
