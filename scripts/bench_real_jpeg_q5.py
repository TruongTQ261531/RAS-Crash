"""Q5 camera-only timing. Use a trusted, user-supplied directory of real, non-study JPEGs."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import pickle
import platform
from time import perf_counter_ns

if __name__ == "__main__":
    for var in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS"):
        os.environ[var] = "1"

import cv2
import numpy as np
from qaf_sv import fusion

BASE = Path(__file__).resolve().parents[1]
LOCK = BASE/"data_features/v3_1"
MANIFEST = "0e4bb429158cd3be14a1e2b7df1a255c0b17c42c5412fa55ec3618c2f4141a3d"
WEIGHTS = "047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f"
WARMUP, RUNS = 20, 200
SKIP, LOST, DARK, OOD, FUSED = ("not_triggered","triggered_dropout","triggered_hard_fallback",
                               "triggered_ood_fallback","triggered_fused")
STAGES = ("io_cache","decode","quality","hard_check","preprocess","mobilenet","pca_qv","total")
WAIT = "AWAITING_REAL_JPEGS"


def camera_files(folder):
    if not folder or not folder.is_dir():
        return []
    files = []
    for p in sorted(folder.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in (".jpg",".jpeg"):
            continue
        if any(p.resolve().is_relative_to(BASE/name) for name in ("data_features","data_raw")):
            raise ValueError("Q5 requires independent non-study camera files")
        files.append(p)
    return files


def decode(buf):
    if buf[:3] != b"\xff\xd8\xff":
        raise ValueError("Expected a real JPEG stream")
    frame = cv2.imdecode(np.frombuffer(buf,np.uint8),cv2.IMREAD_COLOR)
    if frame is None:
        raise ValueError("Unreadable JPEG")
    return frame


def quality(frames):
    values = []
    for frame in frames:
        gray = cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
        values.append([np.log1p(cv2.Laplacian(gray,cv2.CV_64F).var()),
                       1-abs(gray.mean()-127.5)/127.5,gray.std()])
    return np.asarray([values],np.float32)


def measure(paths, engine, triggered=True, dropout=False):
    """Time one event, including path reads and CPU completion, with no idle padding."""
    times = dict.fromkeys(STAGES,0)
    start = last = perf_counter_ns()

    def mark(stage):
        nonlocal last
        now = perf_counter_ns()
        times[stage] = now-last
        last = now

    def finish(branch):
        times["total"] = perf_counter_ns()-start
        return branch,times

    if not triggered:
        return finish(SKIP)
    if dropout:
        # An explicit absent-camera signal is sufficient. There are no images to inspect.
        return finish(LOST)
    raw = [p.read_bytes() for p in paths]
    mark("io_cache")
    frames = [decode(buf) for buf in raw]
    mark("decode")
    q = quality(frames)
    mark("quality")
    fallback = fusion.is_fallback(q,engine.router.cut,dropout=False)[0]
    mark("hard_check")
    if fallback:
        return finish(DARK)
    batch = engine.preprocess(frames)
    mark("preprocess")
    embeddings = engine.forward(batch)
    mark("mobilenet")
    qv = engine.visual_quality(embeddings)
    if not np.isfinite(qv):
        raise ValueError("Invalid qV")
    reject = qv < engine.router.ood
    mark("pca_qv")
    return finish(OOD if reject else FUSED)


class Camera:
    def __init__(self,k,net,transform):
        mode = {2:"prior_start_ablation",4:"post_event_verification"}[k]
        manifest = (LOCK/"phase1_manifest.sha256").read_bytes()
        if sha256(manifest).hexdigest()!=MANIFEST:
            raise ValueError("Unverified Phase 1 camera lock")
        hashes = {n:h for h,n in (line.split("  ") for line in manifest.decode().splitlines())}
        name = mode+"/0/models.pkl"
        payload = (LOCK/name).read_bytes()
        if sha256(payload).hexdigest()!=hashes[name]:
            raise ValueError("Unexpected local checkpoint")
        bundle = pickle.loads(payload)  # Only the pinned local Phase 1 checkpoint is accepted.
        self.camera,self.router = bundle.camera,bundle.router
        self.net,self.transform = net,transform
        self.source = dict(mode=mode,fold=0,checkpoint_sha256=hashes[name],
                           tau_ood_shared=self.router.ood,cut=self.router.cut)

    def preprocess(self,frames):
        import torch
        from PIL import Image
        return torch.stack([self.transform(Image.fromarray(cv2.cvtColor(f,cv2.COLOR_BGR2RGB))) for f in frames])

    def forward(self,batch):
        return self.net(batch).cpu().numpy().astype(np.float16)[None,:,:]

    def visual_quality(self,features):
        # TemporalVision.transform performs the locked PCA, distance and q_V computation.
        return self.camera.transform(features)[1][0]


def benchmark(files,k,engine,warmup=WARMUP,runs=RUNS):
    groups = {key:[] for key in (SKIP,LOST,DARK,OOD,FUSED)}
    events = [files[i:i+k] for i in range(0,len(files)-k+1,k)]
    if events:
        groups[SKIP] = [()]
        groups[LOST] = [()]
    for event in events:
        branch,_ = measure(event,engine)
        groups[branch].append(event)
    records = []
    for branch,choices in groups.items():
        row = dict(K=k,branch=branch,source_events=len(choices) if branch not in (SKIP,LOST) else 0,
                   warmup=0,runs=0,statistics_ms="N/A")
        records.append(row)
        if not choices:
            row["reason"]="No complete event naturally took this path"
            continue
        samples = []
        for i in range(-warmup,runs):
            observed,ns = measure(choices[i%len(choices)],engine,branch!=SKIP,branch==LOST)
            if observed!=branch:
                raise ValueError("Input or routing changed during timing")
            if i>=0:
                samples.append(ns)
        stats = {stage:dict(zip(("p50","p95","p99"),map(float,np.percentile(
            [s[stage]/1e6 for s in samples],[50,95,99])))) for stage in STAGES}
        row.update(warmup=warmup,runs=len(samples),statistics_ms=stats)
    return dict(events=len(events),unused_frames=len(files)%k,classification_events=len(events),
                lock=engine.source,groups=records)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jpeg-dir",type=Path,help="Authorized real camera JPEGs only, sorted into adjacent events")
    args=parser.parse_args(argv)
    files=camera_files(args.jpeg_dir)
    if len(files)<2:
        print(json.dumps(dict(status=WAIT,reason="Need two or more camera JPEGs, four for K=4",runs=0)))
        return
    import torch
    import torchvision
    from torchvision.models import mobilenet_v3_small, MobileNet_V3_Small_Weights
    import PIL
    import sklearn
    from threadpoolctl import threadpool_limits,threadpool_info
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    cv2.setNumThreads(1)
    cv2.ocl.setUseOpenCL(False)
    with threadpool_limits(limits=1),torch.inference_mode():
        sizes=[]
        for p in files:
            b=p.read_bytes()
            try:
                h,w=decode(b).shape[:2]
            except (ValueError,cv2.error):
                print(json.dumps(dict(status=WAIT,reason="Invalid JPEG in input directory",runs=0)))
                return
            sizes.append(dict(width=w,height=h,bytes=len(b)))
        weights=MobileNet_V3_Small_Weights.DEFAULT
        local=Path(torch.hub.get_dir())/"checkpoints"/Path(weights.url).name
        if not local.exists() or sha256(local.read_bytes()).hexdigest()!=WEIGHTS:
            raise SystemExit("BLOCKED_WEIGHTS: require verified local MobileNetV3-Small IMAGENET1K_V1")
        net=mobilenet_v3_small(weights=weights)
        net.classifier=torch.nn.Identity()
        net.eval()
        pools=threadpool_info()
        threads=[torch.get_num_threads(),torch.get_num_interop_threads(),cv2.getNumThreads(),
                 *[p["num_threads"] for p in pools]]
        if set(threads)!={1}:
            raise SystemExit("BLOCKED_THREAD_COUNT")
        cpuinfo=Path("/proc/cpuinfo")
        cpu=next((line.split(":",1)[1].strip() for line in cpuinfo.read_text().splitlines()
                  if line.startswith("model name")),platform.processor()) if cpuinfo.exists() else platform.processor()
        result=dict(status="CAMERA_BRANCH_ONLY",cpu=cpu,threads=1,frames=sizes,
                    source="User-provided JPEGs. Capture provenance requires owner confirmation.",
                    scope="Camera branch only. Fused path stops at the handoff. No IMU, fusion head or system latency.",
                    method="Sorted disjoint consecutive frames per K. Warm OS cache, file read on every image path. "
                           "One untimed classification per event. Absent camera and no trigger are control paths. "
                           "Skipped stages cost zero. Total percentiles use whole-event times.",
                    requested_warmup=WARMUP,requested_runs=RUNS,weights=weights.url,weights_sha256=WEIGHTS,
                    versions=dict(python=platform.python_version(),torch=torch.__version__,torchvision=torchvision.__version__,
                                  opencv=cv2.__version__,numpy=np.__version__,sklearn=sklearn.__version__,pillow=PIL.__version__),
                    timings=[benchmark(files,k,Camera(k,net,weights.transforms())) for k in (2,4)])
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=="__main__":
    main()
