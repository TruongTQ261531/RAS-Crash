"""VZCrash S1 CPU pilot. Non-commercial academic use. Train/validation only.
Print aggregate evidence, never tokens, row identifiers, raw signals or models.
Source: https://huggingface.co/datasets/vzc-research-chapter/VZCrash
"""
import argparse
import json
import os
import pickle
import resource
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pyarrow
import pyarrow.parquet as pq
import sklearn
from huggingface_hub import hf_hub_download
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

REPO = "vzc-research-chapter/VZCrash"
REVISION = "42e1482d005c0e545379d6cfa4939486c9fe4249"
SHARDS = {"train": "data/train-00000-of-00011.parquet",
          "validation": "data/validation-00000-of-00003.parquet"}
CONDITIONS = ("clean", "clip4", "clip8", "no_gyro", "no_speed")
COLUMNS = ("event_id", "label", "gsensor", "gyro", "gps_speed", "gyro_is_hd")
SEED = 2026
FPR_TARGET = 0.01

def signal(value, width=None):
    if value is None:
        return np.empty((0, width)) if width else np.empty(0)
    a = np.asarray(value, dtype=np.float64)
    if (width and (a.ndim != 2 or a.shape[1] != width)) or (not width and a.ndim != 1):
        if a.size == 0:
            return np.empty((0, width)) if width else np.empty(0)
        raise ValueError("Unexpected sensor shape")
    a[~np.isfinite(a)] = np.nan
    return a

def summary(v):
    v = np.asarray(v, dtype=float)
    v = v[np.isfinite(v)]
    if not v.size:
        return [np.nan] * 5 + [1.0]
    return [float(np.max(np.abs(v))), float(np.sqrt(np.mean(v*v))),
            float(np.quantile(np.abs(v), .95)), float(np.mean(v)),
            float(np.std(v)), 0.0]

def norm(v):
    return np.sqrt(np.sum(v*v, axis=1))

def features(acc, gyro, speed, condition):
    # Accelerometer is in g, gyro in deg/s, speed in km/h.
    # Apply ideal symmetric component-wise virtual rails to existing measurements.
    a = acc
    if condition in ("clip4", "clip8"):
        rail = 4.0 if condition == "clip4" else 8.0
        a = np.clip(a, -rail, rail)
    g = gyro if condition != "no_gyro" else np.empty((0, 3))
    s = speed if condition != "no_speed" else np.empty(0)
    xy = norm(a[:, :2])
    # Physical baseline from VZCrash paper, peak horizontal norm.
    finite_xy = xy[np.isfinite(xy)]
    peak = float(np.max(finite_xy)) if finite_xy.size else -1.0
    # Jerk uses adjacent recorded samples, not gaps bridged by imputation.
    j = norm(np.diff(a, axis=0) * 100.0)
    af = summary(xy) + summary(norm(a)) + summary(j)
    for axis in range(3):
        af += summary(a[:, axis])
    gf = summary(norm(g))
    for axis in range(3):
        gf += summary(g[:, axis])
    sf = summary(s) + summary(np.diff(s))
    sf += [float(s[-1] - s[0]) if s.size >= 2 and np.isfinite(s[[0, -1]]).all() else np.nan]
    return af, af + gf + sf, peak

def load(split, token):
    started = time.perf_counter()
    filename = SHARDS[split]
    path = hf_hub_download(REPO, filename=filename, repo_type="dataset",
                           revision=REVISION, token=token)
    download_seconds = time.perf_counter() - started
    parquet = pq.ParquetFile(path)
    labels, ids, hd = [], set(), []
    matrices = {c: {"acc": [], "fusion": [], "peak": []} for c in CONDITIONS}
    lengths = {c: Counter() for c in ("gsensor", "gyro", "gps_speed")}
    absent = Counter()
    clipped = Counter()
    extraction_seconds = Counter()
    for batch in parquet.iter_batches(batch_size=128, columns=list(COLUMNS)):
        for row in batch.to_pylist():
            label, event = row["label"], row["event_id"]
            if label not in (0, 1, 2):
                raise ValueError("Unexpected label code")
            if event is None or event in ids:
                raise ValueError("Missing or duplicate event ID")
            ids.add(event)
            labels.append(int(label))
            hd.append(row["gyro_is_hd"])
            a, g, s = signal(row["gsensor"], 3), signal(row["gyro"], 3), signal(row["gps_speed"])
            # Negative speed is physically invalid; never fill it with zero.
            s[s < 0] = np.nan
            for name, arr in (("gsensor", a), ("gyro", g), ("gps_speed", s)):
                lengths[name][str(len(arr))] += 1
                absent[name] += int(not np.isfinite(arr).any())
            for rail in (4, 8):
                clipped[str(rail)] += int(np.any(np.abs(a[np.isfinite(a)]) > rail))
            for c in CONDITIONS:
                t = time.perf_counter()
                fa, ff, peak = features(a, g, s, c)
                extraction_seconds[c] += time.perf_counter() - t
                matrices[c]["acc"].append(fa)
                matrices[c]["fusion"].append(ff)
                matrices[c]["peak"].append(peak)
    for m in matrices.values():
        for key in m:
            m[key] = np.asarray(m[key], dtype=float)
    labels = np.asarray(labels, dtype=int)
    if len(labels) != parquet.metadata.num_rows or set(labels) != {0, 1, 2}:
        raise ValueError("Unexpected split size or missing source label class")
    return {"labels": labels, "y": (labels == 0).astype(int), "ids": ids,
            "hd": np.asarray(hd, dtype=object), "x": matrices,
            "meta": {"file": filename, "rows": len(labels),
                     "class_counts": dict(Counter(str(x) for x in labels)),
                     "sensor_lengths": {k: dict(v) for k,v in lengths.items()},
                     "fully_missing": dict(absent), "events_above_rail": dict(clipped),
                     "download_s": download_seconds, "feature_s": dict(extraction_seconds)}}

def threshold(y, scores):
    negatives = np.sort(scores[y == 0])[::-1]
    k = min(int(FPR_TARGET * len(negatives)), len(negatives)-1)
    return float(np.nextafter(negatives[k], np.inf))

def metrics(y, labels, scores, t):
    decisions = scores >= t
    return {"ap": float(average_precision_score(y, scores)),
            "roc_auc": float(roc_auc_score(y, scores)),
            "recall": float(np.mean(decisions[y == 1])),
            "fpr": float(np.mean(decisions[y == 0])),
            "near_miss_fpr": float(np.mean(decisions[labels == 1])),
            "normal_fpr": float(np.mean(decisions[labels == 2]))}

def make_model(kind):
    if kind == "logistic":
        return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                             StandardScaler(),
                             LogisticRegression(C=1.0, max_iter=500, random_state=SEED))
    return HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15,
                                          l2_regularization=1.0,
                                          early_stopping=False, random_state=SEED)

def compare(train, val):
    y, labels = val["y"], val["labels"]
    base = {c: val["x"][c]["peak"] for c in CONDITIONS}
    bt = threshold(y, base["clean"])
    results = [{"model": "physical_peak_xy", "threshold": bt,
                "conditions": {c: metrics(y, labels, base[c], bt) for c in CONDITIONS}}]
    for kind in ("logistic", "hist_tree"):
        for view in ("acc", "fusion"):
            for augmented in (False, True):
                # Acc-only augmentation excludes identical copies caused by removing
                # a modality it does not observe. Fusion uses all five conditions.
                aug = ("clean", "clip4", "clip8") if view == "acc" else CONDITIONS
                tc = aug if augmented else ("clean",)
                X = np.concatenate([train["x"][c][view] for c in tc], axis=0)
                Y = np.tile(train["y"], len(tc))
                t0 = time.perf_counter()
                model = make_model(kind).fit(X, Y)
                train_s = time.perf_counter() - t0
                scores, latency = {}, {}
                for c in CONDITIONS:
                    t0 = time.perf_counter()
                    scores[c] = model.predict_proba(val["x"][c][view])[:, 1]
                    latency[c] = 1000 * (time.perf_counter()-t0)/len(y)
                t = threshold(y, scores["clean"])
                results.append({"model": kind, "view": view, "augmentation": augmented,
                                "training_rows_with_variants": len(Y), "fit_s": train_s,
                                "serialized_bytes_internal_estimate": len(pickle.dumps(model, protocol=5)),
                                "batch_predict_ms_per_event": latency, "threshold": t,
                                "conditions": {c: metrics(y, labels, scores[c], t) for c in CONDITIONS}})
    return results

def selftest():
    a = np.array([[0.,0.,1.],[10.,0.,1.],[0.,0.,1.]])
    g = np.ones((3,3))
    s = np.array([30.,20.,0.])
    af, ff, p = features(a,g,s,"clean")
    ac, fc, pc = features(a,g,s,"clip4")
    am, fm, pm = features(a,g,s,"no_gyro")
    assert p == 10 and pc == 4 and pm == p
    np.testing.assert_equal(am, af)
    assert len(af) == len(ac) and len(ff) == len(fc) == len(fm)
    assert np.isnan(fm[len(af)])
    y = np.array([0,0,0,1])
    score = np.array([.1,.2,.3,.9])
    assert metrics(y, np.array([1,2,2,0]), score, threshold(y, score))["fpr"] == 0
    assert signal(None,3).shape == (0,3)
    assert signal(None).shape == (0,)
    print("SYNTHETIC_FEATURE_TESTS_OK")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    selftest()
    if args.selftest:
        return 0
    token = os.environ.get("HF_TOKEN")
    if not token:
        print("HF_TOKEN unavailable")
        return 2
    start = time.perf_counter()
    try:
        train, val = load("train", token), load("validation", token)
        if train["ids"] & val["ids"]:
            raise ValueError("Train/validation event IDs overlap")
        results = compare(train, val)
        report = {"study": "S1 exploratory pilot, not final evaluation",
                  "dataset": REPO, "revision": REVISION, "license": "CC BY-NC 4.0",
                  "source_label_mapping": {"0":"crash","1":"near_miss","2":"normal_driving"},
                  "units": {"gsensor":"g","gyro":"deg/s","gps_speed":"km/h"},
                  "versions": {"numpy":np.__version__, "pyarrow":pyarrow.__version__,
                               "sklearn":sklearn.__version__, "python":sys.version.split()[0]},
                  "train": train["meta"], "validation": val["meta"],
                  "event_id_overlap": 0, "test_access": False,
                  "fpr_target": FPR_TARGET, "threshold_note":"selected on clean validation; same threshold all conditions; exploratory",
                  "results": results, "elapsed_s":time.perf_counter()-start,
                  "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
        out = Path("s1-aggregate.json")
        out.write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
        print("S1_AGGREGATE_BEGIN")
        print(out.read_text())
        print("S1_AGGREGATE_END")
        return 0
    except Exception as exc:
        # Avoid signed URLs or row data in log errors.
        status = getattr(getattr(exc, "response", None), "status_code", None)
        print("PILOT_FAILED", type(exc).__name__, "HTTP", status)
        # Our explicit validation errors use fixed messages.
        if isinstance(exc, ValueError) and str(exc) in {
            "Unexpected sensor shape", "Unexpected label code", "Missing or duplicate event ID",
            "Unexpected split size or missing source label class", "Train/validation event IDs overlap"}:
            print(str(exc))
        return 1

if __name__ == "__main__":
    sys.exit(main())
