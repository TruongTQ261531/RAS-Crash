"""CPU Phase 1 only. No test inference or approval handling."""
import csv
import hashlib
from importlib.metadata import version
import io
import json
import multiprocessing as mp
import pickle
import sys
import unittest
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score
from threadpoolctl import threadpool_limits

from . import data, eval as ev, preflight_v3_1 as pf, v3_1 as v, v22
from .preflight_v3_1 import CACHE, ROOT, check, digest, log

# Fixed before fitting. FPR differences are fractions, not percentages.
GATE_B = {
    "scope": "Internal exploratory SynSHRP2 only. M1 remains default. PDF v1 HOLD.",
    "mode": "post_event_verification", "supplement": "prior_start_ablation",
    "alpha": .02, "scenarios": ev.SCENARIOS,
    "estimand": "equal fold means of realized recall, FPR and AP",
    "bootstrap": {"level": .95, "repeats": 1000, "seed": "4000+fold",
                  "unit": "scene_cluster_id", "method": "percentile, paired identical cluster draws "
                  "with replacement within each fold across all models, thresholds fixed, mean fold deltas"},
    "contrast": "M6_QREF_jitter minus comparator",
    "degraded": {"scenario": "imu_degraded", "protocol": "cal_shifted",
                 "primary_marginal_value_vs": v.NO_QI, "co_primary_1_vs": [v.M1, v.M4],
                 "rule_per_comparator": "recall delta CI lower > 0 AND realized FPR delta <= 0.0025 "
                 "AND realized M6 FPR <= 0.025. System claim requires both M1 and M4.",
                 "context_only": "Include B1_EarlyConcat in same table with paired Recall, FPR, AP "
                 "differences. Report actual Recall and FPR. Keep calibration protocols separate."},
    "co_primary_2": {"protocol": "cal_clean", "requires_both": True,
                     "cam_dropout": "zero element-wise decision mismatches vs M1 for M6 and M6_no_qI",
                     "occlusion": "vs B1_EarlyConcat: realized FPR delta < 0 AND recall delta >= -0.02 "
                     "AND AP delta >= 0"},
    "non_inferiority": {"protocol": "cal_clean", "scenarios": ["clean", "blur"],
                         "rule": "each vs M1: AP and recall CI lower bounds both >= -0.005 "
                         "AND realized FPR delta <= 0.0025"},
    "shuffle": {"descriptive_only": True, "models": [v.M6, v.NO_QI, v.B1],
                "scenarios": ["clean", "imu_degraded"], "derangement": ["global", "within_class"],
                "seeds": [42, 43, 44], "report": "point estimates and paired cluster 95% CIs"},
}
CONFIG = {
    "models": v.MODELS, "modes": data.MODES, "folds": list(range(5)), "alphas": ev.ALPHAS,
    "protocols": v.PROTOCOLS, "mixed_tune_equal_blocks": v.MIX, "lr_grid": v22.GRID,
    "tree_grid_order": ["max_leaf_nodes", "min_samples_leaf", "l2_regularization"],
    "tree_grid": v.GRID, "early_stopping": False, "iterations": 100,
    "tune": "Maximize AP on shared mixed-tune branch 2, first grid entry on ties, "
            "then independently minimize log loss for temperature in [0.05,20].",
    "features": "64 standardized IMU statistics, mean of frame PCA-64 vectors, qV, optional qI.",
    "quality_columns": ["log1p(Laplacian variance)", "1-abs(gray mean-127.5)/127.5", "gray std"],
    "jitter": "0:16 float64 acceleration second differences, mean square; train-clean p50,p95. "
              "exp(-max(0,(jitter-p50)/max(p95-p50,1e-6))). Retrospective proxy only.",
    "augmentation": "clean + degraded + pack blur and occlusion on complementary halves "
                    "of one train permutation (odd extra to blur); identical for both heads",
    "seed_plus_fold": {"model": 42, "train_noise": 5000, "half_split": 6000, "tune": 1000,
                       "cal_shifted": 2000, "future_shift": 3000},
    "fallback": "v2.2 exposure AND contrast below half train clean first percentile, or dropout, "
                "or qV strictly below 2% lower order quantile on triggered clean tune",
    "routing": "pi >= trigger from clean tune. Shared M1 probability and decisions on branches 0/1. "
               "Separate routed_threshold per model; all alarms strictly > threshold.",
    "baselines": "Fresh v2.2 HistGB, temporal PCA/logistic, 50:50, early concat HistGB, "
                 "three-way grouped OOF stacking and entropy weighting. No old metrics.",
    "gate_b": GATE_B,
}


def write_json(path, obj):
    with path.open("x") as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write("\n")


def write_table(name, rows):
    with (ROOT/name).open("x", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def manifest(folder, name):
    files = sorted(p for p in folder.rglob("*") if p.is_file() and p != folder/name)
    with (folder/name).open("x") as f:
        for p in files:
            f.write(f"{digest(p)}  {p.relative_to(folder)}\n")
    for line in (folder/name).read_text().splitlines():
        sha, rel = line.split("  ")
        check(digest(folder/rel) == sha, rel)


def gate_tests(audit):
    suite = unittest.TestSuite(unittest.defaultTestLoader.discover("tests", pattern=p)
                               for p in ("test_qaf_sv.py", "test_qaf_v3_1.py"))
    text = io.StringIO()
    result = unittest.TextTestRunner(stream=text, verbosity=2, failfast=True).run(suite)
    log(text.getvalue().rstrip())
    audit["tests"] = dict(run=result.testsRun, failures=len(result.failures),
                          errors=len(result.errors), skipped=len(result.skipped))
    check(result.wasSuccessful() and not result.skipped and result.testsRun >= 27, "Gate A tests")


def encode_limits(limits):
    return {protocol: {model: {str(a): float(t) if np.isfinite(t) else str(float(t))
                                for a, t in alphas.items()} for model, alphas in models.items()}
            for protocol, models in limits.items()}


def read_limits(path):
    return {protocol: {model: {float(a): float(t) for a, t in alphas.items()}
                       for model, alphas in models.items()}
            for protocol, models in json.loads(path.read_text()).items()}


def fit_one(task):
    # Shared by fork, read only. Only these three index arrays enter the pipeline.
    mode, fold, quantiles = task
    y, x, vision = INPUT
    with np.load(pf.SPLIT, allow_pickle=False) as split:
        tr, tu, ca = [split[f"{fold}_{key}"] for key in ("train", "tune", "cal")]
        groups = split["groups"][tr]
    plan, batches = v.augment(x, vision, tr, mode, fold)
    check(all(np.isin(ids, tr).all() for ids in plan.values()), "Augmentation leakage")
    ids = np.concatenate(list(plan.values()))
    tune = v22.mixed([v22.batch(x, vision, tu, mode, key, 1000+fold) for key in v.MIX])
    yt = np.tile(y[tu], len(v.MIX))
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message="'C' was deprecated", category=FutureWarning)
        pilot = v.LockedModels(batches, y[ids], groups, tune, yt, quantiles, fold)
    folder = CACHE/mode/str(fold)
    folder.mkdir(parents=True, exist_ok=False)
    pilot.config["augmentation"] = {k: dict(count=len(i), order_sha256=hashlib.sha256(i.tobytes()).hexdigest())
                                    for k, i in plan.items()}
    write_json(folder/"config.json", pilot.config)
    checkpoint = folder/"models.pkl"
    with checkpoint.open("xb") as f:
        pickle.dump(pilot, f, protocol=5)
    fingerprint = digest(checkpoint)
    context = dict(mode=mode, fold=fold)
    diagnostics = []
    for key, (p, state) in pilot.score(tune).items():
        diagnostics.append(dict(**context, model=key, partition="mixed_tune_only_non_test",
                                n=len(yt), ap=average_precision_score(yt, p),
                                branch2_n="" if state is None else int((state == 2).sum())))
    limits = {}
    for protocol, variant in v.PROTOCOLS.items():
        b = v22.batch(x, vision, ca, mode, variant, 2000+fold)
        limits[protocol] = v.lock(y[ca], pilot.score(b))
    write_json(folder/"thresholds.json", encode_limits(limits))
    # Verify independently after reloading the just-created private checkpoints.
    check(digest(checkpoint) == fingerprint, "Checkpoint changed")
    with checkpoint.open("rb") as f:
        restored = pickle.load(f)
    restored_limits = read_limits(folder/"thresholds.json")
    check(restored_limits == limits, "Threshold serialization")
    checks = []
    for protocol, variant in v.PROTOCOLS.items():
        b = v22.batch(x, vision, ca, mode, variant, 2000+fold)
        locked = restored_limits[protocol]
        rows = list(v.verify(y[ca], restored.score(b), locked))
        off = v22.Batch(b.x, np.zeros_like(b.frames), np.zeros_like(b.quality), True)
        outage = list(v.verify(y[ca], restored.score(off), locked, forced=True))
        for row, replay in zip(rows, outage, strict=True):
            check((row["model"], row["alpha"]) == (replay["model"], replay["alpha"]), "Ordering")
            checks.append(dict(**context, protocol=protocol, **row,
                               outage_fallback_count=replay["fallback_count"],
                               outage_unequal=replay["unequal"]))
    return dict(**context, **pilot.routing), diagnostics, checks


def phase1(audit):
    global INPUT
    check(pf.snapshot() == audit["before"] and not pf.MARKER.exists(), "Records changed")
    check(digest(pf.SPLIT) == digest(pf.SOURCE) == pf.SPLIT_SHA, "BLOCKED_SPLIT")
    audit["gate_b_preregistered"] = GATE_B
    audit["status"] = "BLOCKED_GATE_A"
    audit["versions"] = {k: version(k) for k in ("numpy", "scikit-learn", "scipy", "pandas", "pyarrow")}
    log("Step 1: fixed M6 definitions, tuning grid, routing, inputs and Phase 2 decision rules.")
    gate_tests(audit)
    log("Step 2: Gate A unit tests passed. Starting fresh train/tune/cal fits.")
    audit["status"] = "BLOCKED_LOCK"
    write_json(CACHE/"design.json", dict(**CONFIG, versions=audit["versions"]))
    INPUT = pf.load()
    tasks = [(mode, row["fold"], row["quantiles"]) for mode in data.MODES for row in audit["replay"]]
    routes, tune, cal = [], [], []
    with threadpool_limits(limits=1), ProcessPoolExecutor(
            max_workers=4, mp_context=mp.get_context("fork")) as pool:
        for router, diagnostics, checks in pool.map(fit_one, tasks):
            routes.append(router)
            tune.extend(diagnostics)
            cal.extend(checks)
            log(f"Verified restored lock: {router['mode']} fold {router['fold']}, {len(checks)} rows")
    expected = len(tasks)*len(v.MODELS)*len(v.PROTOCOLS)*len(ev.ALPHAS)
    check(len(cal) == expected and len(tune) == len(tasks)*len(v.MODELS), "Incomplete lock")
    write_table("tune_diagnostics.csv", tune)
    write_table("calibration.csv", cal)
    manifest(CACHE, "phase1_manifest.sha256")
    audit["private_manifest_sha256"] = digest(CACHE/"phase1_manifest.sha256")
    audit["routers"] = routes
    audit["calibration"] = dict(expected=expected, actual=len(cal),
        over_budget=sum(r["fp"] > r["budget"] for r in cal),
        unequal_decision_checks=sum(r["unequal"]+r["outage_unequal"] for r in cal),
        outage_checks=sum(r["model"] in v.ROUTED for r in cal),
        min_forced_fallback=min(r["outage_fallback_count"] for r in cal if r["model"] in v.ROUTED))
    log("Step 2: recorded calibration, tuning diagnostics and verified private SHA-256 manifest.")
    audit["status"] = "LOCKED_PENDING_VERIFICATION"


if __name__ == "__main__":
    record = json.loads(pf.AUDIT.read_text())
    check(record["status"] == "PREFLIGHT_PASS" and not pf.MARKER.exists(), "No fresh preflight")
    try:
        phase1(record)
    except Exception as exc:
        record["error"] = str(exc)
        log(f"Stopped: {exc}")
        raise
    finally:
        pf.save(record)
