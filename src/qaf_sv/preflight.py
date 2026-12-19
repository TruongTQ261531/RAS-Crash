"""Input, dependency and split checks only. No training or scoring."""
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.model_selection import StratifiedGroupKFold

from . import data

OUT = Path("reports/qaf_sv_v2")
ZIP = Path("data_features/synshrp2_features_pack.zip")
SHA = "10a2904000f4348a665a6ede1aa05caf1bedfb9594b311f86846104261ecb929"
CACHE = Path("data_features/v22")
NAMES = ("train", "tune", "cal", "test")


def load():
    with ZIP.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
            raise ValueError("Input digest mismatch")
    meta, x, v, report = data.load_pack("data_features", oversize_sha256=SHA)
    if x.shape != (6528, 80, 8) or report["frames"] != ["Prior.jpg", "Start.jpg", "Impact.jpg", "End.jpg"]:
        raise ValueError("Unexpected dimensions or frame order")
    return (meta.Event_type == "Crash").to_numpy(dtype=int), x, v


def verify(parts, y, groups):
    if not np.array_equal(np.sort(np.concatenate(parts)), np.arange(len(y))):
        raise ValueError("Incomplete partition")
    if any(set(y[i]) != {0, 1} for i in parts):
        raise ValueError("Single-class partition")
    if any(np.intersect1d(groups[a], groups[b]).size for a, b in itertools.combinations(parts, 2)):
        raise ValueError("Cluster overlap")


def splits(y, groups):
    outer = StratifiedGroupKFold(5, shuffle=True, random_state=42)
    for f, (dev, test) in enumerate(outer.split(y, y, groups)):
        inner = StratifiedGroupKFold(8, shuffle=True, random_state=142 + f)
        chunks = [dev[i] for _, i in inner.split(dev, y[dev], groups[dev])]
        yield np.concatenate(chunks[2:]), chunks[0], chunks[1], test


def check(audit):
    y, x, v = load()
    audit["input"].update(verified=True, imu=list(x.shape), frames=list(v["clean"].shape),
                          quality=list(v["clean_quality"].shape))
    import torch
    audit["deps"]["torch"] = torch.__version__
    import torchvision
    audit["deps"]["torchvision"] = torchvision.__version__
    torchvision.models.mobilenet_v3_small(weights=None)
    audit["deps"]["offline_constructor"] = True
    import cv2
    audit["deps"]["cv2"] = cv2.__version__
    ok, buf = cv2.imencode(".jpg", np.zeros((32, 32, 3), np.uint8))
    if not ok or cv2.imdecode(buf, cv2.IMREAD_COLOR) is None:
        raise RuntimeError("JPEG decoder unavailable")
    audit["deps"]["jpeg"] = "cv2.imdecode verified"
    prior = v["clean"][:, 0].astype(float)
    norms = np.linalg.norm(prior, axis=1)
    if np.any(norms == 0):
        raise ValueError("Missing direction for prior")
    prior /= norms[:, None]
    cos = prior @ prior.T
    for t in (.85, .92, .90):
        n, groups = connected_components(csr_matrix(cos >= t), directed=False)
        sizes = np.bincount(groups)
        audit["clusters"][f"{t:.2f}"] = dict(total=int(n), largest=int(max(sizes)),
            pct_events_multi=float(100 * np.mean(sizes[groups] >= 2)),
            containing_crash=len(np.unique(groups[y == 1])),
            containing_near_crash=len(np.unique(groups[y == 0])))
    lock = {"groups": groups}
    for f, parts in enumerate(splits(y, groups)):
        audit["folds"].append({key: np.bincount(y[i], minlength=2).tolist()
                               for key, i in zip(NAMES, parts)})
        verify(parts, y, groups)
        lock.update({f"{f}_{k}": i for k, i in zip(NAMES, parts)})
    tests = np.concatenate([lock[f"{f}_test"] for f in range(5)])
    if not np.array_equal(np.sort(tests), np.arange(len(y))):
        raise ValueError("Invalid test coverage")
    CACHE.mkdir(exist_ok=True)
    np.savez(CACHE / "split.npz", **lock)
    audit["split_sha256"] = hashlib.sha256((CACHE / "split.npz").read_bytes()).hexdigest()
    audit["status"] = "PASS"


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    audit = dict(status="BLOCKED", input=dict(sha256=SHA, gate1_size_exception=True,
                 bytes=ZIP.stat().st_size if ZIP.exists() else None), deps={}, clusters={},
                 locked="Prior.jpg cosine >= 0.90 connected components", folds=[],
                 class_order=["Near-Crash", "Crash"])
    try:
        check(audit)
    except Exception as error:
        audit["reason"] = str(error)
        raise
    finally:
        (OUT / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
        print(audit)
