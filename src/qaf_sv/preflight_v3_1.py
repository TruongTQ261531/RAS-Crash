"""Integrity and exact diagnostic replay for the separate v3.1 design."""
import csv
import hashlib
import json
from itertools import combinations
from pathlib import Path
from shutil import copyfileobj
from zipfile import ZipFile

import numpy as np

from . import data, eval as ev

ROOT = Path("reports/qaf_sv_v3_1")
CACHE = Path("data_features/v3_1")
SOURCE = Path("data_features/v22/split.npz")
SPLIT = CACHE / "split.npz"
ZIP = Path("data_features/synshrp2_features_pack.zip")
ZIP_SHA = "10a2904000f4348a665a6ede1aa05caf1bedfb9594b311f86846104261ecb929"
SPLIT_SHA = "965bd8248d7c823ac0df1097acc91039352d3a09c5d8e2f0f149550f16648967"
DIAG = Path("reports/qaf_sv_v3/diagnostics")
AUDIT = ROOT / "audit.json"
ORDER = ROOT / "run_order.txt"
MARKER = CACHE / "test.opened"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def snapshot():
    records = {}
    for key in ("lite", "v2", "v3"):
        root = Path("reports/qaf_sv_" + key)
        check(root.is_dir(), str(root))
        for path in sorted(root.rglob("*")):
            if path.is_file():
                records[str(path)] = digest(path)
    return records


def log(message):
    print(message, flush=True)
    with ORDER.open("a") as f:
        print(message, file=f)


def save(audit):
    audit["after"] = snapshot()
    audit["unchanged"] = audit["before"] == audit["after"]
    audit["test_opened"] = MARKER.exists()
    AUDIT.write_text(json.dumps(audit, indent=2, allow_nan=False) + "\n")
    check(audit["unchanged"] and not audit["test_opened"], "Protected records/marker changed")


def jitter(x):
    a = x[:, :16, :4].astype(np.float64)
    return np.mean(np.diff(a[:, :, :3], n=2, axis=1)**2, axis=(1, 2))


def quality(x, quantiles):
    p50, p95 = quantiles
    z = np.maximum(0., (jitter(x) - p50) / max(p95 - p50, 1e-6))
    return np.exp(-z)


def load():
    check(ZIP.stat().st_size == 115437356 and digest(ZIP) == ZIP_SHA, "BLOCKED_ARCHIVE")
    with ZipFile(ZIP) as archive:
        members = archive.read("manifest_sha256.txt").decode().splitlines()
        names = [line.split()[1] for line in members]
        check(len(members) == len(set(names)) == 4 and
              sorted(names + ["manifest_sha256.txt"]) == sorted(archive.namelist()), "Manifest coverage")
    meta, x, vision, report = data.load_pack("data_features", oversize_sha256=ZIP_SHA)
    check(x.shape == (6528, 80, 8) and report["frames"] ==
          ["Prior.jpg", "Start.jpg", "Impact.jpg", "End.jpg"], "Unexpected pack layout")
    return (meta.Event_type == "Crash").to_numpy(dtype=int), x, vision


def coverage(s, y):
    counts, outer = [], []
    groups = s["groups"]
    for f in range(5):
        parts = {k: s[f"{f}_{k}"] for k in ("train", "tune", "cal", "test")}
        check(np.array_equal(np.sort(np.concatenate(list(parts.values()))), np.arange(len(y))),
              "Invalid coverage")
        check(all(set(y[idx]) == {0, 1} for idx in parts.values()), "Missing class")
        for a, b in combinations(parts.values(), 2):
            check(not np.intersect1d(groups[a], groups[b]).size, "Overlapping clusters")
        counts.append({k: np.bincount(y[idx]).tolist() for k, idx in parts.items()})
        outer.append(parts["test"])
    check(np.array_equal(np.sort(np.concatenate(outer)), np.arange(len(y))), "Outer coverage")
    return counts


def replay(s, y, x, audit):
    for line in (DIAG/"evidence.sha256").read_text().splitlines():
        expected, name = line.split("  ")
        check(digest(DIAG/name) == expected, f"Diagnostic changed: {name}")
    diag = json.loads((DIAG/"qi_component_diagnostics.json").read_text())
    check(diag["status"] == "BLOCKED_QI_CONFOUNDING" and diag["split_sha256"] == SPLIT_SHA
          and diag["archive_sha256"] == ZIP_SHA, "Diagnostic provenance")
    check(digest(Path(ev.__file__)) == diag["source_sha256"]["eval.py"], "Degradation code changed")
    with (DIAG/"qi_component_summary.csv").open() as stream:
        refs = {int(r["fold"]): r for r in csv.DictReader(stream) if r["subset"] == "jitter"}
    for f in range(5):
        cfg = diag["folds"][f]
        tr, tu = s[f"{f}_train"], s[f"{f}_tune"]
        check(cfg["fold"] == f and cfg["seed"] == 1000+f, "Seed or fold mismatch")
        for key, idx in (("train", tr), ("tune", tu)):
            check(hashlib.sha256(idx.tobytes()).hexdigest() == cfg[key+"_order_sha256"], "Changed order")
        q = np.percentile(jitter(x[tr]), [50, 95])
        clean = quality(x[tu], q)
        shifted = quality(ev.degrade_imu(x[tu], cfg["seed"]), q)
        gap = float(abs(clean[y[tu] == 1].mean() - clean[y[tu] == 0].mean()))
        sep = float(clean.mean() - shifted.mean())
        errors = [abs(value - float(refs[f][key])) for key, value in (("gap", gap), ("sep", sep))]
        audit["replay"].append(dict(fold=f, seed=cfg["seed"], order_verified=True,
                                    quantiles=q.tolist(), gap=gap, sep=sep,
                                    gap_error=errors[0], sep_error=errors[1]))
        check(max(errors) <= 1e-12, f"Replay mismatch fold {f}")
        if not (gap <= .05 and sep >= .15):
            audit["status"] = "BLOCKED_QI_CONFOUNDING"
            raise ValueError(f"Confounding fold {f}")


def main():
    check(not ROOT.exists() and not CACHE.exists(), "Refusing to replace a run")
    before = snapshot()
    ROOT.mkdir()
    audit = dict(status="BLOCKED_SPLIT", before=before, replay=[], phase=1,
                 design="Exploratory v3.1 on the same 6528 SynSHRP2 events. M1 default. PDF v1 HOLD.")
    try:
        check(SOURCE.is_file() and digest(SOURCE) == SPLIT_SHA, "BLOCKED_SPLIT")
        CACHE.mkdir()
        with SOURCE.open("rb") as src, SPLIT.open("xb") as dst:
            copyfileobj(src, dst)
        check(digest(SPLIT) == SPLIT_SHA, "BLOCKED_SPLIT")
        audit["split_sha256"] = SPLIT_SHA
        log("Step 0: verified read-only v22 split and byte-identical private copy.")
        audit["status"] = "BLOCKED_ARCHIVE"
        y, x, _ = load()
        audit["archive"] = dict(bytes=ZIP.stat().st_size, sha256=ZIP_SHA,
                                verified_members=4, oversize_exception=True)
        with np.load(SPLIT, allow_pickle=False) as s:
            audit["status"] = "BLOCKED_SPLIT"
            audit["class_counts_near_crash_then_crash"] = coverage(s, y)
            audit["cluster_overlap"] = 0
            audit["status"] = "BLOCKED_REPLAY_MISMATCH"
            replay(s, y, x, audit)
        audit["status"] = "PREFLIGHT_PASS"
        log("Step 0: archive, coverage, cluster separation and all five replay checks passed.")
    except Exception as exc:
        audit["error"] = str(exc)
        log(audit["status"] + " " + str(exc))
        raise SystemExit(audit["status"]) from exc
    finally:
        save(audit)


if __name__ == "__main__":
    main()
