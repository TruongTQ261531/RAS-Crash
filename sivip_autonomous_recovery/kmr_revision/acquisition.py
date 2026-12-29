"""Prospective, sealed accelerometer-only screen for a nominal eight-corner rig."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path

import numpy as np
from kmr_select import filt, geometry, P
from kmr_final import run


def screen(path, expected, hz):
    payload = Path(path).read_bytes()
    if hashlib.sha256(payload).hexdigest() != expected:
        raise ValueError("unverified recording")
    if not np.isfinite(hz) or hz <= 8:
        raise ValueError("rate must exceed 8 Hz")
    with np.load(BytesIO(payload), allow_pickle=False) as data:
        if set(data.files) != {"rest", "motion", "r", "t"}:
            raise ValueError("only rest, motion, r and t allowed")
        rest, motion, r, t = (data[k].astype(float) for k in ("rest", "motion", "r", "t"))
    if any(not np.isfinite(x).all() for x in (rest, motion, r, t)):
        raise ValueError("nonfinite data")
    if r.shape != (8, 3) or (np.abs(r) == 0).any() or not np.allclose(
            r, np.sign(geometry(1)) * np.abs(r[0]), atol=1e-10, rtol=0):
        raise ValueError("expected centered rectangular rig in nominal row order")
    if any(x.ndim != 3 or x.shape[1:] != (8, 3) for x in (rest, motion)):
        raise ValueError("expected eight 3-axis sensors")
    if len(rest) < 8 * hz or len(motion) < max(hz, 32):
        raise ValueError("short acquisition")
    if t.shape != (len(motion),) or not np.allclose(np.diff(t), 1/hz, atol=1e-6, rtol=0):
        raise ValueError("irregular clock")
    rows = run(rest, filt(motion - rest.mean(0), hz), r, hz)
    for row in rows.values():
        row.pop("top")
        if row["label"] >= 0:
            row["slots"] = P[row["label"]].tolist()
    return dict(sha256=expected, hz=hz, decisions=rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path")
    p.add_argument("--sha256", required=True)
    p.add_argument("--hz", type=float, required=True)
    a = p.parse_args()
    print(json.dumps(screen(a.path, a.sha256, a.hz), indent=2, allow_nan=False))
