"""Screen one pre-aligned acquisition without access to reference labels."""
import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path
import numpy as np
from ig_cfd import Diagnostic, P

def screen(path, expected, hz):
    raw = Path(path).read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    if actual != expected:
        raise ValueError("record hash mismatch, no scoring")
    if not np.isfinite(hz) or hz <= 8:
        raise ValueError("sampling rate must exceed 8 Hz")
    with np.load(BytesIO(raw), allow_pickle=False) as a:
        t, r, rest, motion = (a[k] for k in ('t','r','rest','motion'))
    if t.shape != (len(motion),) or not np.isfinite(t).all() or not np.allclose(
            np.diff(t), 1/hz, rtol=0, atol=1e-6):
        raise ValueError("motion clock is missing, irregular or at a different rate")
    if r.shape != (8,3) or not np.isfinite(r).all():
        raise ValueError("invalid nominal geometry")
    out = Diagnostic(r, hz)(rest, motion)
    out.pop('best')  # a withheld label must not become a usable assignment
    if out['label'] >= 0:
        out['assigned_lower_slots'] = P[out['label']].tolist()
    return dict(sha256=actual, hz=hz, **out)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path)
    parser.add_argument('--sha256',required=True)
    parser.add_argument('--hz',required=True,type=float)
    args = parser.parse_args()
    print(json.dumps(screen(args.path,args.sha256,args.hz),indent=2,allow_nan=False))
