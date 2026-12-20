"""Locked QREF preflight. No model training, predictions or test transforms."""
from hashlib import file_digest
from itertools import combinations
import json
from pathlib import Path
from shutil import copyfileobj
from zipfile import ZipFile

import numpy as np

from . import data
from .eval import degrade_imu

OUT = Path("reports/qaf_sv_v3")
CACHE = Path("data_features/v3")
SOURCE = Path("data_features/v22/split.npz")
ARCHIVE = Path("data_features/synshrp2_features_pack.zip")
ARCHIVE_SHA = "10a2904000f4348a665a6ede1aa05caf1bedfb9594b311f86846104261ecb929"
SPLIT_SHA = "965bd8248d7c823ac0df1097acc91039352d3a09c5d8e2f0f149550f16648967"
PARTS = ("train", "tune", "cal", "test")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def snapshot():
    result = {}
    for root in (Path("reports/qaf_sv_lite"), Path("reports/qaf_sv_v2")):
        if not root.is_dir():
            raise FileNotFoundError(root)
        for path in sorted(root.rglob("*")):
            if path.is_file():
                result[str(path)] = digest(path)
    return result


def kinematics(x):
    early = x[:, 0:16, :4].astype(np.float64)
    dv = np.diff(early[:, :, 3] / 3.6, axis=1)
    acceleration = 9.80665 * early[:, 0:15, 0]
    return early, dv, acceleration


def components(x, sign):
    early, dv, acceleration = kinematics(x)
    jitter = np.mean(np.diff(early[:, :, :3], n=2, axis=1)**2, axis=(1, 2))
    flatline = np.mean(np.diff(early, axis=1) == 0, axis=(1, 2))
    kin_res = np.mean(np.abs(dv - sign * 0.1 * acceleration), axis=1)
    return np.column_stack((jitter, flatline, kin_res))


def fit_proxy(train):
    _, dv, acceleration = kinematics(train)
    errors = {s: float(np.median(np.abs(dv - s * 0.1 * acceleration))) for s in (1, -1)}
    sign = min(errors, key=errors.get)
    quantiles = np.percentile(components(train, sign), [50, 95], axis=0)
    return sign, quantiles, errors


def quality(x, sign, quantiles):
    p50, p95 = quantiles
    z = np.maximum(0., (components(x, sign) - p50) / np.maximum(p95 - p50, 1e-6))
    return np.exp(-z.mean(axis=1))


def verify_split(split, y):
    groups = split["groups"]
    if groups.shape != y.shape:
        raise ValueError("Invalid cluster vector")
    all_ids = np.arange(len(y))
    counts, tests = [], []
    for f in range(5):
        parts = {k: split[f"{f}_{k}"] for k in PARTS}
        if not np.array_equal(np.sort(np.concatenate(list(parts.values()))), all_ids):
            raise ValueError(f"Partition coverage fold {f}")
        for a, b in combinations(parts.values(), 2):
            if np.intersect1d(groups[a], groups[b]).size:
                raise ValueError(f"Cluster overlap fold {f}")
        if any(set(y[i]) != {0, 1} for i in parts.values()):
            raise ValueError(f"Missing class fold {f}")
        counts.append({k: np.bincount(y[i], minlength=2).tolist() for k, i in parts.items()})
        tests.append(parts["test"])
    if not np.array_equal(np.sort(np.concatenate(tests)), all_ids):
        raise ValueError("Outer coverage")
    return counts


def run(audit):
    audit["status"] = "BLOCKED_ARCHIVE"
    audit["size"] = ARCHIVE.stat().st_size
    audit["zip_sha256"] = digest(ARCHIVE)
    if audit["size"] != 115437356 or audit["zip_sha256"] != ARCHIVE_SHA:
        raise ValueError("Unexpected archive")
    with ZipFile(ARCHIVE) as z:
        entries = z.read("manifest_sha256.txt").decode().splitlines()
        names = [line.split()[1] for line in entries]
        if len(set(names)) != 4 or len(entries) != 4 or sorted(names + ["manifest_sha256.txt"]) != sorted(z.namelist()):
            raise ValueError("Manifest coverage")
    meta, x, _, _report = data.load_pack("data_features", oversize_sha256=ARCHIVE_SHA)
    if x.shape != (6528, 80, 8):
        raise ValueError("Invalid cohort")
    audit["manifest_verified"] = names
    y = (meta.Event_type == "Crash").to_numpy(dtype=int)
    audit["status"] = "BLOCKED_SPLIT"
    audit["split_sha256"] = digest(SOURCE)
    if audit["split_sha256"] != SPLIT_SHA:
        raise ValueError("Unexpected locked split")
    CACHE.mkdir(parents=True, exist_ok=True)
    target = CACHE/"split.npz"
    with SOURCE.open("rb") as src, target.open("xb") as dst:
        copyfileobj(src, dst)
    if digest(target) != SPLIT_SHA:
        raise ValueError("Copy digest mismatch")
    with np.load(target, allow_pickle=False) as split:
        audit["class_order"] = ["Near-Crash", "Crash"]
        audit["class_counts"] = verify_split(split, y)
        audit["cluster_overlap"] = 0
        audit["status"] = "BLOCKED_QI_CONFOUNDING"
        audit["limits"] = dict(max_gap=.05, min_sep=.15)
        audit["component_order"] = ["jitter", "flatline", "kin_res"]
        audit["folds"] = []
        for f in range(5):
            tr, tu = split[f"{f}_train"], split[f"{f}_tune"]
            sign, q, errors = fit_proxy(x[tr])
            clean = quality(x[tu], sign, q)
            shifted = quality(degrade_imu(x[tu], 1000 + f), sign, q)
            crash = float(clean[y[tu] == 1].mean())
            near = float(clean[y[tu] == 0].mean())
            gap = abs(crash - near)
            sep = float(clean.mean() - shifted.mean())
            audit["folds"].append(dict(fold=f, sign=sign, median_errors=errors,
                train_quantiles=q.tolist(), tune_seed=1000+f, clean_crash=crash, clean_near=near,
                clean=float(clean.mean()), degraded=float(shifted.mean()), gap=gap, sep=sep,
                passed=gap <= .05 and sep >= .15))
        if all(row["passed"] for row in audit["folds"]):
            audit["status"] = "PASS"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT/"audit.json").exists() or (CACHE/"test.opened").exists():
        raise SystemExit("Existing v3 run. Refusing to overwrite.")
    audit = dict(status="BLOCKED", stage="preflight", before=snapshot(),
                 scope="Internal exploratory analysis of the same 6528 SynSHRP2 events.",
                 proxy="Retrospective 0:16. Bidirectional interpolation and full-window degradation RMS.",
                 test_inference=False)
    try:
        run(audit)
    except Exception as exc:
        audit["error"] = str(exc)
    finally:
        audit["after"] = snapshot()
        audit["unchanged"] = audit["before"] == audit["after"]
        if not audit["unchanged"]:
            audit["status"] = "BLOCKED_OVERWRITE"
        (OUT/"audit.json").write_text(json.dumps(audit, indent=2, allow_nan=False) + "\n")
    for row in audit.get("folds", []):
        print(row["fold"], row["sign"], row["gap"], row["sep"], row["passed"])
    print(audit["status"], audit.get("error", ""), "unchanged", audit["unchanged"],
          "files", len(audit["before"]), "members", len(audit.get("manifest_verified", [])))
    if audit["status"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
