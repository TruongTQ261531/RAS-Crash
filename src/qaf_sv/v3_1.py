"""v3.1 retrospective jitter-only design. Inputs are already partitioned."""
from dataclasses import dataclass

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score
from sklearn.preprocessing import StandardScaler

from . import data, eval as ev, fusion, imu_models as im, vision_models as vm, v22
from .preflight_v3_1 import check, quality

M1, M3, M4 = v22.M1, v22.M3, v22.M4
B1, B2, B4 = v22.B1, v22.B2, v22.B4
M6 = "M6_QREF_jitter"
NO_QI, NO_OOD, NO_AUG = "M6_no_qI", "M6_no_ood_fallback", "M6_no_aug"
SHARED = (M6, NO_QI, NO_AUG)
ROUTED = (*SHARED, NO_OOD)
MODELS = (M1, M3, M4, B1, B2, B4, *ROUTED)
GRID = ((15, 40, 1.), (31, 20, .1), (15, 20, 0.), (31, 40, 1.))
PROTOCOLS = v22.PROTOCOLS
MIX = v22.MIX


def augment(x, vision, train, mode, fold):
    """One ordered training plan for both heads. Half variants partition a permutation."""
    rng = np.random.default_rng(6000 + fold)
    blur, occlusion = np.array_split(rng.permutation(train), 2)
    plan = dict(clean=train, imu_degraded=train, blur=blur, occlusion=occlusion)
    batches = [v22.batch(x, vision, ids, mode, key, 5000 + fold) for key, ids in plan.items()]
    return plan, batches


@dataclass(frozen=True)
class Router:
    trigger: float
    cut: tuple
    ood: float

    def states(self, pi, qv, image_quality, dropout=False):
        base = fusion.is_fallback(image_quality, self.cut, dropout=dropout)
        active = pi >= self.trigger
        shared = np.where(active, np.where(base | (qv < self.ood), 1, 2), 0)
        base_only = np.where(active, np.where(base, 1, 2), 0)
        return {**dict.fromkeys(SHARED, shared), NO_OOD: base_only}


def lock_router(pi, qv, trigger, cut, image_quality):
    active = pi >= trigger
    n = int(active.sum())
    check(n > 0, "No clean tune triggers")
    tau = float(np.quantile(qv[active], .02, method="lower"))
    router = Router(float(trigger), tuple(map(float, cut)), tau)
    state = router.states(pi, qv, image_quality)[M6]
    count = int((state == 1).sum())
    check(count * 100 <= 2 * n, "Shared fallback exceeds 2% on triggered clean tune")
    return router, dict(tau_trigger=router.trigger, tau_ood_shared=tau, exposure_cut=router.cut[0],
                        contrast_cut=router.cut[1], fallback_count=count, triggered_denominator=n,
                        full_tune_denominator=len(pi), triggered_rate_fallback=count/n,
                        full_rate_fallback=count/len(pi))


def tune_tree(train, y, tune, yt, seed):
    best = -np.inf
    grid_ap = []
    for leaves, minimum, l2 in GRID:
        model = HistGradientBoostingClassifier(max_leaf_nodes=leaves, min_samples_leaf=minimum,
            l2_regularization=l2, early_stopping=False, random_state=seed).fit(train, y)
        logits = model.decision_function(tune)
        ap = float(average_precision_score(yt, logits))
        grid_ap.append(ap)
        if ap > best:
            best, winner, selected = ap, model, logits
    return winner, float(v22.temperature(selected, yt)), grid_ap


class LockedModels:
    """One fitted object per mode and fold. Does not retain training or tuning arrays."""

    def scale(self, x):
        return self.channels.transform(x.reshape(-1, 8)).reshape(x.shape).astype(np.float32)

    def features(self, batch):
        x = self.scale(batch.x)
        stats = self.tabular.transform(im.statistics(x))
        z, qv = self.camera.transform(batch.frames, batch.dropout)
        pc64 = self.camera.project(batch.frames).mean(axis=1)
        if batch.dropout:
            pc64.fill(0)
        qi = quality(batch.x, self.quantiles)
        return x, z, qv, np.column_stack([stats, z]), np.column_stack([stats, pc64, qv, qi])

    def __init__(self, batches, y_aug, groups, tune, yt, quantiles, fold):
        seed = 42 + fold
        clean = batches[0]
        n = len(clean.x)
        y = y_aug[:n]
        self.quantiles = quantiles
        self.channels = StandardScaler().fit(clean.x.reshape(-1, 8))
        self.tabular = StandardScaler().fit(im.statistics(self.scale(clean.x)))
        self.camera = vm.TemporalVision(clean.frames)
        x, z, _, early, core = self.features(clean)
        xt, zt, qvt, _, core_t = self.features(tune)
        self.hist = im.histgb(seed).fit(x, y)
        zi = self.hist.decision_function(xt)
        self.ti = float(v22.temperature(zi, yt))
        pi = v22.prob(zi, self.ti)
        nc = len(yt) // len(MIX)
        trigger = fusion.trigger(yt[:nc], pi[:nc])
        self.router, self.routing = lock_router(pi[:nc], qvt[:nc], trigger,
            fusion.fallback_thresholds(clean.quality), tune.quality[:nc])
        self.lr = v22.tune_lr(z, y, zt, yt)
        zv = self.lr.decision_function(zt)
        self.tv = float(v22.temperature(zv, yt))
        self.early = HistGradientBoostingClassifier(random_state=seed).fit(early, y)
        oof = v22.stacking_oof(clean, y, groups, self.lr.C, seed)
        self.stack = v22.tune_lr(oof, y, np.column_stack([zi, zv]), yt)

        eligible = self.router.states(pi, qvt, tune.quality)[M6] == 2
        check(set(yt[eligible]) == {0, 1}, "Single-class tune branch 2")
        augmented = np.vstack([core] + [self.features(b)[-1] for b in batches[1:]])
        self.heads = {}
        self.config = dict(router=self.routing, jitter_p50_p95=quantiles, seed=seed,
                           ti=self.ti, tv=self.tv, vision_C=self.lr.C, stack_C=self.stack.C,
                           mixed_tune_fused=int(eligible.sum()), heads={})
        for name in SHARED:
            stop = -1 if name == NO_QI else None
            inputs, labels = (core, y) if name == NO_AUG else (augmented, y_aug)
            tree, temp, aps = tune_tree(inputs[:, :stop], labels, core_t[eligible, :stop],
                                        yt[eligible], seed)
            self.heads[name] = tree, temp
            self.config["heads"][name] = dict(temperature=temp, grid_ap=aps,
                winner=GRID[int(np.argmax(aps))], n_train=len(labels), width=tree.n_features_in_)
        # Isolate the OOD switch. Use exactly the same fitted head as the candidate.
        self.heads[NO_OOD] = self.heads[M6]
        self.config["heads"][NO_OOD] = dict(reuses=M6, ood=False)

    def score(self, batch):
        x, z, qv, early, core = self.features(batch)
        zi, zv = self.hist.decision_function(x), self.lr.decision_function(z)
        pi, pv = v22.prob(zi, self.ti), v22.prob(zv, self.tv)
        wi, wv = v22.entropy_weight(pi), v22.entropy_weight(pv)
        base = {M1: pi, M3: pv, M4: (pi+pv)/2, B1: self.early.predict_proba(early)[:, 1],
                B2: self.stack.predict_proba(np.column_stack([zi, zv]))[:, 1],
                B4: (wi*pi + wv*pv)/(wi+wv)}
        out = {key: (value, None) for key, value in base.items()}
        states = self.router.states(pi, qv, batch.quality, batch.dropout)
        for key, state in states.items():
            tree, temp = self.heads[key]
            idx = state == 2
            p = pi.copy()
            if idx.any():
                p[idx] = v22.prob(tree.decision_function(core[idx, :tree.n_features_in_]), temp)
            out[key] = p, state
        check(all(np.isfinite(p).all() for p, _ in out.values()), "Nonfinite scores")
        return out


def lock(y, out):
    limits = {k: ev.calibrate(y, p) for k, (p, s) in out.items() if s is None}
    for k in ROUTED:
        limits[k] = {a: ev.routed_threshold(y, *out[k], limits[M1][a], a) for a in ev.ALPHAS}
    return limits


def verify(y, out, limits, forced=False):
    """Recompute decisions from a persisted lock. Forced replay checks routing only."""
    n0 = int((y == 0).sum())
    for key in SHARED:
        check(np.array_equal(out[key][1], out[M6][1]), "Shared branch mismatch")
    for a in ev.ALPHAS:
        budget = ev.budget(n0, a)
        tau_i = limits[M1][a]
        m1 = out[M1][0] > tau_i
        for key in MODELS:
            p, state = out[key]
            tau = limits[key][a]
            alarm = ev.alarms(p, state, tau_i, tau)
            fp = int((alarm & (y == 0)).sum())
            mask = state != 2 if state is not None else np.zeros(len(y), bool)
            check(np.array_equal(p[mask], out[M1][0][mask]), "IMU scores differ")
            check(np.array_equal(alarm[mask], m1[mask]), "IMU decisions differ")
            fixed = int((alarm & mask & (y == 0)).sum())
            fallback = int((state == 1).sum()) if state is not None else 0
            if forced and key in ROUTED:
                check(mask.all() and fallback > 0, "Empty or incomplete outage fallback")
            if not forced:
                check(fp <= budget, f"Exceeded FP budget {key} {a}")
                if key in ROUTED:
                    check(tau == ev.routed_threshold(y, p, state, tau_i, a), "Threshold mismatch")
                else:
                    check(tau == ev.calibrate(y, p)[a], "Base threshold mismatch")
            yield dict(model=key, alpha=a, n0=n0, budget=budget, fp=fp,
                       tau=tau, tau_i=tau_i, fixed_fp=fixed, m_rem=budget-fixed,
                       imu_rows=int(mask.sum()), fallback_count=fallback, unequal=0)
