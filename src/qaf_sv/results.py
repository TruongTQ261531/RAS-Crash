"""Summarize sealed outputs only. No model fitting or test inference."""
import hashlib

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from . import data, eval as ev, preflight as pf, v22 as v
from .micro import BRANCH


def cluster_weights(groups, fold, repeats=1000):
    _, inv = np.unique(groups, return_inverse=True)
    n = inv.max()+1
    draws = np.random.default_rng(4000+fold).multinomial(n, np.full(n, 1/n), size=repeats)
    return draws[:, inv].astype(np.int32)


def rates(y, alarm):
    return alarm[y == 1].mean(), alarm[y == 0].mean()


def recall_draws(y, alarm, weights):
    pos = weights[:, y == 1]
    return pos[:, alarm[y == 1]].sum(axis=1)/pos.sum(axis=1)


def scores(z, context, tables, paired, w):
    y = z["y"]
    s = z[v.M5+"_state"]
    branch = {label: (s == i).mean() for i, label in enumerate(BRANCH)}
    routing = dict(**context, **branch, fallback_detection=z["fallback"].mean(),
                   triggered=s.astype(bool).mean(), mean_qV=z["qv"].mean())
    for label, name in enumerate(("near_crash", "crash")):
        q = z["qi"][y == label]
        routing["qi_mean_"+name] = q.mean()
        routing["qi_std_"+name] = q.std()
    tables["routing"].append(routing)
    base = {}
    for k in v.MODELS:
        ap = average_precision_score(y, z[k])
        roc = roc_auc_score(y, z[k])
        for protocol in v.PROTOCOLS:
            alarms = z[k+protocol]
            if k in v.ROUTED:
                mask = z[k+"_state"] != 2
                if not np.array_equal(alarms[:, mask], z[v.M1+protocol][:, mask]):
                    raise ValueError("IMU decision mismatch")
            for a, alarm in zip(ev.ALPHAS, alarms):
                recall, fpr = rates(y, alarm)
                tables["metrics"].append(dict(**context, protocol=protocol, model=k, alpha=a,
                    ap=ap, roc=roc, recall=recall, fpr=fpr, tp=(alarm & (y == 1)).sum(),
                    fp=(alarm & (y == 0)).sum(), n1=y.sum(), n0=len(y)-y.sum()))
        if context["scenario"] in ("clean", "blur", "imu_degraded"):
            base[k] = (ap, ev.bootstrap_metrics(y, z[k], {}, w)["AP"])
    if not base:
        return
    mode, name = context["mode"], context["scenario"]
    for protocol in v.PROTOCOLS:
        alarm = z[v.M5+protocol][1]
        point = rates(y, alarm)[0]
        boot = recall_draws(y, alarm, w)
        for k in v.MODELS:
            if k == v.M5:
                continue
            other = z[k+protocol][1]
            paired.setdefault((mode, name, protocol, k, "recall"), []).append(
                (point - rates(y, other)[0], boot - recall_draws(y, other, w)))
            if protocol == "cal_clean":
                paired.setdefault((mode, name, protocol, k, "AP"), []).append(
                    (base[v.M5][0] - base[k][0], base[v.M5][1] - base[k][1]))
    if name == "blur":
        return
    for how in ("global", "within_class"):
        for seed in (42, 43, 44):
            key = how + str(seed)
            ap = average_precision_score(y, z[key])
            ap_draw = ev.bootstrap_metrics(y, z[key], {}, w)["AP"]
            for protocol in v.PROTOCOLS:
                real = z[v.M5+protocol][1]
                perm = z[key+protocol]
                rm, fm = rates(y, real)
                rs, fs = rates(y, perm)
                dl, dh = np.percentile(recall_draws(y, real, w) - recall_draws(y, perm, w), [2.5, 97.5])
                al, ah = np.percentile(base[v.M5][1] - ap_draw, [2.5, 97.5])
                tables["shuffle"].append(dict(**context, protocol=protocol, how=how, seed=seed,
                    ap=base[v.M5][0], shuffled_ap=ap, delta_ap_low=al, delta_ap_high=ah,
                    recall=rm, fpr=fm, shuffled_recall=rs, shuffled_fpr=fs, delta_recall_low=dl,
                    delta_recall_high=dh))


def latencies(routing):
    runs = pd.read_csv(pf.OUT/"benchmark_runs.csv")
    summaries = []
    for mode, group in runs.groupby("mode"):
        samples = {}
        for label, subset in group.groupby("branch"):
            samples[label] = subset.ms.to_numpy()
            q = np.percentile(samples[label], [50, 95, 99])
            summaries.append(dict(mode=mode, scenario="all", branch=label, n=len(subset),
                                  p50=q[0], p95=q[1], p99=q[2]))
        for name in ev.SCENARIOS:
            # Assign each observed event one complete run from its branch, cycling
            # through measurements. No component or branch percentiles are added.
            arrays = [np.load(pf.CACHE/f"{mode}-{fold}-{name}.npz")[v.M5+"_state"] for fold in range(5)]
            s = np.concatenate(arrays)
            mixture = np.concatenate([np.resize(samples[label], (s == i).sum())
                                      for i, label in enumerate(BRANCH)])
            q = np.percentile(mixture, [50, 95, 99])
            summaries.append(dict(mode=mode, scenario=name, branch="overall", n=len(s),
                p50=q[0], p95=q[1], p99=q[2], **{k: (s == i).mean() for i,k in enumerate(BRANCH)}))
    return summaries


def main():
    tables = {t: [] for t in ("metrics", "routing", "shuffle", "paired")}
    paired = {}
    for f in range(5):
        for mode in data.MODES:
            for name in ev.SCENARIOS:
                with np.load(pf.CACHE/f"{mode}-{f}-{name}.npz") as archive:
                    z = dict(archive)
                w = cluster_weights(z["groups"], f)
                scores(z, dict(fold=f, mode=mode, scenario=name), tables, paired, w)
    for key, vals in paired.items():
        if len(vals) != 5:
            raise ValueError("Incomplete pairing")
        delta, draws = zip(*vals)
        lo, hi = np.percentile(np.mean(draws, axis=0), [2.5, 97.5])
        mode, name, protocol, comparator, metric = key
        tables["paired"].append(dict(mode=mode, scenario=name, protocol=protocol,
            comparator=comparator, metric=metric, delta=np.mean(delta), low=lo, high=hi))
    tables["benchmark"] = latencies(tables["routing"])
    for name, rows in tables.items():
        pd.DataFrame(rows).to_csv(pf.OUT/f"{name}.csv", index=False)
    df = pd.DataFrame(tables["metrics"])
    keys = ["mode", "scenario", "protocol", "alpha", "model"]
    df.groupby(keys)[["ap", "roc", "recall", "fpr"]].mean().to_csv(pf.OUT/"means.csv")


if __name__ == "__main__":
    main()
