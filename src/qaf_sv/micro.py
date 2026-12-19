"""Single-thread server microbenchmark. No real image decoding from disk."""
import os
from pathlib import Path
from time import perf_counter_ns

import cv2
import numpy as np
import pandas as pd
import torch
from torchvision.models import mobilenet_v3_small

from . import fusion as fu
from .v22 import M5, prob

BRANCH = ("not_triggered", "triggered_fallback", "triggered_fused")


def jpeg_quality(buf):
    bgr = cv2.imdecode(buf, cv2.IMREAD_COLOR)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    return bgr, [np.log1p(cv2.Laplacian(gray, cv2.CV_64F).var()),
                 1 - abs(gray.mean() - 127.5)/127.5, gray.std()]


@torch.inference_mode()
def benchmark_server_cpu_micro(pilots, cal_x, n_runs=200):
    if any(os.environ[k] != "1" for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS")):
        raise RuntimeError("BLOCKED: set OMP_NUM_THREADS=MKL_NUM_THREADS=1")
    torch.set_num_threads(1)
    torch.manual_seed(42)
    cv2.setNumThreads(1)
    net = mobilenet_v3_small(weights=None)
    net.classifier = torch.nn.Identity()
    net.eval()
    mean = torch.tensor([.485, .456, .406])[:, None, None]
    std = torch.tensor([.229, .224, .225])[:, None, None]
    rgb = np.random.default_rng(42).integers(0, 256, (480, 640, 3), dtype=np.uint8)
    bufs = []
    for frame in (np.zeros_like(rgb), rgb):
        ok, encoded = cv2.imencode(".jpg", frame)
        if not ok:
            raise RuntimeError("BLOCKED: JPEG encode")
        bufs.append(encoded)
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    rows = []
    for mode, (pilot, thresholds) in pilots.items():
        k = 2 if mode == "prior_start_ablation" else 4
        # Select branches at the measured batch size. Floating-point reductions
        # can cross a tree split when the leading batch dimension changes.
        active = np.array([pilot.imu(cal_x[[i]])[0] >= pilot.trigger for i in range(len(cal_x))])
        different = np.count_nonzero(active != (pilot.imu(cal_x) >= pilot.trigger))
        print("Timing vs batch trigger differences", mode, different, flush=True)
        for branch, label in enumerate(BRANCH):
            ids = np.flatnonzero(active == (branch != 0))
            if not len(ids):
                raise RuntimeError("BLOCKED: absent timing branch")
            for i in range(-5, n_runs):
                x = cal_x[[ids[i % len(ids)]]]
                start = perf_counter_ns()
                pi = pilot.imu(x)
                tau = thresholds["M1_IMU_HistGB"][.02]
                actual = 0
                if pi[0] >= pilot.trigger:
                    decoded, quality = zip(*(jpeg_quality(bufs[branch-1]) for _ in range(k)))
                    actual = 1
                    if not fu.is_fallback(np.array([quality]), pilot.cut)[0]:
                        actual = 2
                        resized = [cv2.cvtColor(cv2.resize(b, (224, 224)), cv2.COLOR_BGR2RGB)
                                   for b in decoded]
                        inp = torch.from_numpy(np.stack(resized)).permute(0, 3, 1, 2).float()/255
                        feats = net((inp - mean)/std).numpy()[None]
                        z, qv = pilot.camera.transform(feats)
                        pv = prob(pilot.lr.decision_function(z), pilot.tv)
                        qi = fu.imu_quality(x, pilot.quant)
                        pi, _ = fu.route(pi, pv, qi, qv, np.array([False]), pilot.trigger, pilot.gates[M5])
                        tau = thresholds[M5][.02]
                alarm = pi[0] > tau
                elapsed = (perf_counter_ns() - start)/1e6
                if actual != branch:
                    raise RuntimeError("BLOCKED: synthetic branch mismatch")
                if i >= 0:
                    rows.append(dict(cpu=cpu, mode=mode, K=k, branch=label, run=i, ms=elapsed))
    return pd.DataFrame(rows)
