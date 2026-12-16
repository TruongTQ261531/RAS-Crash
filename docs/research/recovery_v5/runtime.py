"""V5 serial CPU research replay. V4 fallback semantics, V5 channels and clocks."""
import time
START = time.perf_counter()
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
import math
import os
from pathlib import Path
import sys

for key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'
import cv2
import numpy as np
from PIL import Image
cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)

MODEL = Path(__file__).with_name('model.b64')
DIGEST = '4bfe3e76c4b930ce3dd2468e015f333d4658188572b90bcb949abb0a86c77be6'
UNITS = ['m/s2', 'm/s2', 'm/s2', 'rad/s']
MAX_JPEG = 40_000


def verify_weights(raw):
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError('V5 artifact SHA-256 mismatch')


def probability(p):
    if isinstance(p, (bool, np.bool_)) or not 0 <= float(p) <= 1:
        raise ValueError('invalid probability')
    return float(p)


def clock(t, step):
    return (isinstance(t, list) and len(t) == 2000 // step + 1 and
            all(type(ms) is int and ms == j * step for j, ms in enumerate(t)))


def sensor_input(r):
    if r['units'] != UNITS or not clock(r['ms'], 10):
        raise ValueError('units or timestamps')
    x = r['sensor']
    if not isinstance(x, list) or len(x) != 201 or any(
            not isinstance(row, list) or len(row) != 4 or
            any(type(z) not in (int, float) or abs(z) >= 1e5 or not math.isfinite(z)
                for z in row) for row in x):
        raise ValueError('sensor')
    return np.asarray(x, float), np.asarray(r['ms'], float)


def decode(raw):
    if (type(raw) is not bytes or not 4 < len(raw) <= MAX_JPEG or
            not raw.startswith(b'\xff\xd8') or not raw.endswith(b'\xff\xd9')):
        raise ValueError('JPEG payload')
    with Image.open(BytesIO(raw)) as jpg:
        if jpg.format != 'JPEG' or jpg.size != (128, 72):
            raise ValueError('JPEG geometry')
    im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_GRAYSCALE)
    if im is None or im.shape != (72, 128):
        raise ValueError('JPEG decode')
    return im


class Replay:
    """One caller per instance. Retain the model and worker, never event features."""
    def __init__(self):
        verify_weights(MODEL.read_bytes())
        from infer import Engine
        self.model = Engine()
        self.st = probability(self.model.st)
        self.ft = probability(self.model.ft)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.job = None
        self.budget = .200

    def close(self):
        self.pool.shutdown(wait=True, cancel_futures=True)

    def visual(self, frames, state):
        t = time.perf_counter()
        images = [decode(x) for x in frames]
        decoded = time.perf_counter()
        features = self.model.vision(images)
        encoded = time.perf_counter()
        p = self.model.fusion(state, features)
        if p is not None:
            p = probability(p)
        return p, dict(jpeg_ms=1000*(decoded-t), vision_ms=1000*(encoded-decoded),
                       guarded_fusion_ms=1000*(time.perf_counter()-encoded))

    def run(self, r, profile=None):
        started = time.perf_counter()
        deadline = started + self.budget
        result = dict(event_id=None, model='r5-development', sha256=DIGEST,
                      sensor_score=None, fused_score=None, provisional_alert=False,
                      status='unresolved', vision_invoked=False)

        def emit(reason):
            t = time.perf_counter()
            result['reason'] = reason
            line = json.dumps(result, allow_nan=False, separators=(',', ':'))
            if profile is not None:
                profile['serialization_ms'] = (time.perf_counter() - t) * 1000
            return line

        if not isinstance(r, dict):
            return emit('invalid_input')
        name = r.get('event_id')
        if not isinstance(name, str) or not 1 <= len(name) <= 100 or not name.isprintable():
            return emit('invalid_id')
        result['event_id'] = name
        try:
            x, t = sensor_input(r)
        except (KeyError, ValueError, TypeError, OverflowError):
            return emit('invalid_sensor')
        valid = time.perf_counter()
        try:
            ps, state = self.model.sensor(x, t)
            ps = probability(ps)
        except Exception:
            return emit('sensor_error')
        scored = time.perf_counter()
        if profile is not None:
            profile.update(validate_ms=1000*(valid-started), sensor_ms=1000*(scored-valid))
        alert = ps >= self.st
        result.update(sensor_score=ps, provisional_alert=alert,
                      status='provisional' if alert else 'unresolved')
        frames = r.get('frames')
        if not isinstance(frames, list) or len(frames) != 21:
            return emit('missing_vision')
        if not clock(r.get('frame_ms'), 100):
            return emit('unaligned')
        if self.job is not None and not self.job.done():
            return emit('busy')
        if time.perf_counter() >= deadline:
            return emit('timeout')
        if profile is not None:
            profile['alignment_ms'] = 1000*(time.perf_counter()-scored)
        try:
            result['vision_invoked'] = True
            self.job = self.pool.submit(self.visual, frames, state)
            p, stages = self.job.result(timeout=max(0., deadline-time.perf_counter()))
        except TimeoutError:
            return emit('timeout')
        except Exception:
            return emit('vision_error')
        if profile is not None:
            profile.update(stages)
        if time.perf_counter() >= deadline:
            return emit('timeout')
        if p is None:
            return emit('quality_rejection')
        result.update(fused_score=p, status='confirmed' if p >= self.ft else
                      ('unresolved' if alert else 'negative'))
        return emit('fusion')


def sample(data, i):
    return dict(event_id=f'dev-{i}', units=UNITS, ms=list(range(0, 2001, 10)),
                frame_ms=list(range(0, 2001, 100)), sensor=data['x'][i].tolist(),
                frames=[bytes(b) for b in data['jpg'][i]])


def to_line(r):
    packed = dict(r)
    packed['jpeg_b64'] = [base64.b64encode(b).decode('ascii') for b in packed.pop('frames')]
    return json.dumps(packed, separators=(',', ':'), allow_nan=False)


def parse(line):
    try:
        r = json.loads(line)
    except (ValueError, RecursionError):
        return None
    if isinstance(r, dict):
        r.pop('frames', None)
        images = r.pop('jpeg_b64', None)
        if isinstance(images, list) and len(images) == 21:
            try:
                if not all(isinstance(a, str) and len(a) <= 54_000 for a in images):
                    raise ValueError('bad encoding')
                r['frames'] = [base64.b64decode(a, validate=True) for a in images]
            except (ValueError, TypeError):
                r['frames'] = [b''] * 21
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--example', action='store_true')
    parser.add_argument('--index', type=int, default=0)
    parser.add_argument('--dev', default='dev.npz')
    args = parser.parse_args()
    if args.example:
        with np.load(args.dev, allow_pickle=False) as data:
            print(to_line(sample(data, args.index)))
        return
    engine = Replay()
    try:
        for line in sys.stdin:
            print(engine.run(parse(line)), flush=True)
    finally:
        engine.close()


if __name__ == '__main__':
    main()
