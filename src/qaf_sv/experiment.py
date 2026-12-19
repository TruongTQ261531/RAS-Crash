"""Run the fixed CPU comparison from the repository root with python -m qaf_sv.experiment."""
import argparse
from copy import deepcopy
from hashlib import file_digest
from importlib.metadata import version
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score
from threadpoolctl import threadpool_limits
import torch

from . import data, eval as evaluation, fusion, imu_models, plots, vision_models

SEEDS = (42, 43, 44)
MODELS = ("M1 HistGB", "M2 CNN", "M3 Vision", "M4 Naive", "M5 QAF-SV")


def fit_net(net, x, labels, train, tune, epochs):
    """Select checkpoint by tuning BCE, never using calibration or test labels."""
    x = torch.as_tensor(x, dtype=torch.float32)
    y = torch.as_tensor(labels, dtype=torch.float32)
    optimizer = torch.optim.AdamW(net.parameters(), lr=.001, weight_decay=.01)
    loss = torch.nn.BCEWithLogitsLoss()
    best = np.inf
    for epoch in range(1, epochs + 1):
        net.train()
        for idx in torch.as_tensor(train)[torch.randperm(len(train))].split(128):
            optimizer.zero_grad()
            loss(net(x[idx]).flatten(), y[idx]).backward()
            optimizer.step()
        net.eval()
        with torch.no_grad():
            score = loss(net(x[tune]).flatten(), y[tune]).item()
        if not np.isfinite(score):
            raise ValueError("Nonfinite tuning loss")
        if score < best:
            best, checkpoint, selected = score, deepcopy(net.state_dict()), epoch
    net.load_state_dict(checkpoint)
    return selected


@torch.inference_mode()
def predict(net, x):
    logits = net(torch.as_tensor(x, dtype=torch.float32)).flatten()
    return logits.double().sigmoid().numpy()


class Pipeline:
    def __init__(self, x, vision, y, train, tune, seed):
        torch.manual_seed(seed)
        self.scale = imu_models.channel_scaler(x[train])
        x_std = self.scale(x)
        self.hist = imu_models.histgb(seed).fit(x_std[train], y[train])
        self.cnn = imu_models.cnn()
        self.cnn_epoch = fit_net(self.cnn, x_std, y, train, tune, 20)
        self.vscale = vision_models.vision_scaler(vision["clean"][train])
        self.quality = vision_models.quality_scorer(vision["clean_quality"][train])
        self.mlp = vision_models.classifier()
        self.mlp_epoch = fit_net(self.mlp, self.transform(vision["clean"]), y, train, tune, 10)
        pi = self.hist.predict_proba(x_std[tune])[:, 1]
        self.threshold = fusion.trigger(y[tune], pi)
        self.tune_recall = float((pi[y[tune] == 1] >= self.threshold).mean())
        variants = {k: (self.camera(vision[k][tune]), self.quality(vision[k + "_quality"][tune]))
                    for k in data.VARIANTS}
        self.params = fusion.tune_gate(y[tune], pi, variants, self.threshold)

    def transform(self, frames):
        return self.vscale.transform(vision_models.aggregate(frames))

    def camera(self, frames):
        return predict(self.mlp, self.transform(frames))

    def forward(self, number, x, frames, quality):
        """Run one method independently from raw IMU and frozen features."""
        if number == 3:
            return self.camera(frames)
        scaled = self.scale(x)
        if number == 2:
            return predict(self.cnn, scaled)
        pi = self.hist.predict_proba(scaled)[:, 1]
        if number == 1:
            return pi
        if number == 4:
            return fusion.naive(pi, self.camera(frames))
        if number != 5:
            raise ValueError(number)
        if quality is None:
            return pi
        return fusion.triggered(pi, self.threshold,
                                lambda idx: (self.camera(frames[idx]), self.quality(quality[idx])),
                                self.params)


def benchmark(model, seed, x, v):
    # Single events, warm in-memory CPU inference from the feature pack.
    for number, name in enumerate(MODELS, 1):
        times = []
        for i in range(110):
            args = x[i:i+1], v["clean"][i:i+1], v["clean_quality"][i:i+1]
            start = perf_counter()
            model.forward(number, *args)
            times.append((perf_counter() - start) * 1000)
        yield dict(seed=seed, model=name, n=100, mean_ms=np.mean(times[10:]),
                   median_ms=np.median(times[10:]), p95_ms=np.percentile(times[10:], 95))


def interval(draws):
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return dict(low=lo, high=hi)


def run_seed(meta, x, vision, seed, tables):
    train, tune, cal, test = data.split(meta, seed)
    y = (meta.Event_type == "Crash").to_numpy(dtype=int)
    model = Pipeline(x, vision, y, train, tune, seed)
    tables["fit"].append(dict(seed=seed, train=len(train), tune=len(tune), calibration=len(cal),
                              test=len(test), test_crash=y[test].sum(), cnn_epoch=model.cnn_epoch,
                              mlp_epoch=model.mlp_epoch, trigger=model.threshold,
                              tune_recall=model.tune_recall, cap=model.params[0],
                              b0=model.params[1], b1=model.params[2], b2=model.params[3]))
    thresholds = {}
    for number, name in enumerate(MODELS, 1):
        p = model.forward(number, x[cal], vision["clean"][cal], vision["clean_quality"][cal])
        thresholds[name] = evaluation.calibrate(y[cal], p)
        tables["calibration"].append(dict(seed=seed, model=name, negatives=(y[cal] == 0).sum(),
                                          **{f"tau_{a:.0%}": t for a, t in thresholds[name].items()}))

    labels = y[test]
    v = {k: arr[test] for k, arr in vision.items()}
    draws = evaluation.bootstrap_counts(labels, seed)
    for scenario in evaluation.SCENARIOS:
        imu, frames, q = evaluation.scenario(scenario, x[test], v, model.quality)
        key = scenario if scenario in data.VARIANTS else "clean"
        raw = None if scenario == "cam_dropout" else v[key + "_quality"]
        preds = {name: model.forward(i, imu, frames, raw) for i, name in enumerate(MODELS, 1)}
        pi, pv, matched = preds[MODELS[0]], preds[MODELS[2]], preds[MODELS[4]]
        if raw is None:
            np.testing.assert_array_equal(matched, pi)
        active = pi >= model.threshold
        tables["routing"].append(dict(seed=seed, scenario=scenario, mean_quality=q.mean(),
                                      trigger_rate=active.mean(), crash_trigger=active[labels == 1].mean(),
                                      camera_used=active.mean() if raw is not None else 0.))
        ap, samples = {}, {}
        for name, p in preds.items():
            row = dict(seed=seed, scenario=scenario, model=name)
            scores = evaluation.metrics(labels, p, thresholds[name])
            tables["metrics"].append({**row, **scores})
            ap[name] = scores["AP"]
            boot = evaluation.bootstrap_metrics(labels, p, thresholds[name], draws)
            samples[name] = boot["AP"]
            for metric, distribution in boot.items():
                tables["intervals"].append(dict(**row, metric=metric, estimate=scores[metric],
                                                **interval(distribution)))
        for name in MODELS[:-1]:
            tables["paired"].append(dict(seed=seed, scenario=scenario, comparator=name,
                                        delta_ap=ap[MODELS[4]] - ap[name],
                                        **interval(samples[MODELS[4]] - samples[name])))
        if scenario != "clean":
            continue
        for within in (False, True):
            for control_seed in SEEDS:
                idx = evaluation.shuffle(labels, within, control_seed)
                control = fusion.triggered(pi, model.threshold,
                                           lambda i: (pv[idx[i]], q[idx[i]]), model.params)
                control_ap = average_precision_score(labels, control)
                control_draws = evaluation.bootstrap_metrics(labels, control, {}, draws)["AP"]
                tables["shuffle"].append(dict(seed=seed, shuffle_seed=control_seed,
                                               mode="within_class" if within else "global",
                                               matched_ap=ap[MODELS[4]], shuffled_ap=control_ap,
                                               delta_ap=ap[MODELS[4]] - control_ap,
                                               **interval(samples[MODELS[4]] - control_draws)))
    tables["latency"].extend(benchmark(model, seed, x[test], v))
    print(f"Seed {seed} complete", flush=True)


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--oversize-sha256", help="Explicit exception for exploratory runs only")
    parser.add_argument("--out", type=Path, default=Path("reports/qaf_sv_lite"))
    args = parser.parse_args()
    meta, x, vision, report = data.load_pack(oversize_sha256=args.oversize_sha256)
    source = Path("data_features/synshrp2_features_pack.zip")
    audit = dict(sha256=digest(source), size=source.stat().st_size,
                 size_pass=source.stat().st_size < 100_000_000,
                 labels=meta.Event_type.value_counts().to_dict(), frames=report["frames"],
                 rates=report["rates"], doi=report["doi"], version=report["version"],
                 duplicate_timestamp_events=len(report.get("imu_duplicate_rows_merged", {})),
                 zero_fills=report.get("imu_zero_filled_events_by_channel"),
                 versions={k: version(k) for k in ("numpy", "pandas", "torch", "scikit-learn", "scipy", "pyarrow")})
    print(json.dumps(audit), flush=True)
    tables = {k: [] for k in ("metrics", "paired", "intervals", "shuffle", "routing",
                               "calibration", "fit", "latency")}
    torch.set_num_threads(1)
    with threadpool_limits(limits=1):
        for seed in SEEDS:
            run_seed(meta, x, vision, seed, tables)
    out = args.out
    out.mkdir(exist_ok=True, parents=True)
    scores = pd.DataFrame(tables.pop("metrics"))
    plots.export(scores, out)
    scores.groupby(["scenario", "model"]).mean().drop(columns="seed").to_csv(out / "means.csv")
    for name, rows in tables.items():
        pd.DataFrame(rows).to_csv(out / f"{name}.csv", index=False)
    (out / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    artifacts = sorted(p for p in out.iterdir() if p.suffix in (".csv", ".png", ".json"))
    (out / "evidence.sha256").write_text("".join(f"{digest(p)}  {p.name}\n" for p in artifacts))


if __name__ == "__main__":
    main()
