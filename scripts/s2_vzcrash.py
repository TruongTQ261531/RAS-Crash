"""S2 full official train/validation VZCrash comparison, no test access.
Reuse S1 definitions, compact float32 feature storage and one shard at a time.
Only aggregate metrics leave the runner. No raw records, IDs or checkpoints.
"""
import argparse
import gc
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
import s1_vzcrash_pilot as s1

COUNTS = {"train": 11, "validation": 3}
CONDITIONS = ("clean", "clip2", "clip4", "no_gyro", "no_speed")
D = 73
A, G = 36, 60
VIEWS = {"acc": np.arange(A), "fusion": np.arange(D),
         "acc_gyro": np.arange(G),
         "acc_speed": np.r_[np.arange(A), np.arange(G,D)]}

def event_features(a,g,s):
    af, ff, peak = s1.features(a,g,s,"clean")
    f = np.asarray(ff, dtype=np.float32)
    if f.shape != (D,):
        raise ValueError("Feature dimension mismatch")
    output = {"clean": (f,peak)}
    for rail in (2,4):
        if np.any(np.abs(a) > rail):
            ca = np.clip(a,-rail,rail)
            # Only acceleration portion changes.
            ac = s1.summary(s1.norm(ca[:,:2])) + s1.summary(s1.norm(ca))
            ac += s1.summary(s1.norm(np.diff(ca,axis=0)*100))
            for axis in range(3):
                ac += s1.summary(ca[:,axis])
            cf = f.copy()
            cf[:A] = ac
            xy = s1.norm(ca[:,:2])
            xy = xy[np.isfinite(xy)]
            output["clip"+str(rail)] = (cf, float(xy.max()) if xy.size else -1.)
        else:
            output["clip"+str(rail)] = (f,peak)
    ng, ns = f.copy(),f.copy()
    ng[A:G] = np.nan
    ng[A+5:G:6] = 1.
    ns[G:] = np.nan
    ns[G+5] = ns[G+11] = 1.
    output["no_gyro"] = (ng,peak)
    output["no_speed"] = (ns,peak)
    return output

def load_split(split,token):
    # Explicit split allowlist; no test filename appears in S2.
    count = COUNTS[split]
    mats = {c: [] for c in CONDITIONS}
    peaks = {c: [] for c in CONDITIONS}
    ys, idset = [], set()
    classes, missing, exposures = Counter(), Counter(), Counter()
    shards, length_counts = [], Counter()
    download_s = feature_s = 0.
    for index in range(count):
        name = f"data/{split}-{index:05d}-of-{count:05d}.parquet"
        t0 = time.perf_counter()
        path = hf_hub_download(s1.REPO, filename=name, repo_type="dataset",
                               revision=s1.REVISION, token=token)
        download_s += time.perf_counter()-t0
        pf = pq.ParquetFile(path)
        n = pf.metadata.num_rows
        xs = {c: np.empty((n,D),dtype=np.float32) for c in CONDITIONS}
        ps = {c: np.empty(n,dtype=np.float64) for c in CONDITIONS}
        lab = np.empty(n,dtype=np.int8)
        k = 0
        t0 = time.perf_counter()
        for batch in pf.iter_batches(batch_size=128,columns=list(s1.COLUMNS)):
            for row in batch.to_pylist():
                eid, label = row["event_id"],row["label"]
                if label not in (0,1,2) or eid is None or eid in idset:
                    raise ValueError("Invalid labels or duplicate event IDs")
                idset.add(eid)
                lab[k] = label
                classes[str(label)] += 1
                a = s1.signal(row["gsensor"],3)
                g = s1.signal(row["gyro"],3)
                s = s1.signal(row["gps_speed"])
                s[s<0] = np.nan
                for field,arr in (("acc",a),("gyro",g),("speed",s)):
                    missing[field] += int(not np.isfinite(arr).any())
                    length_counts[field+":"+str(len(arr))] += 1
                for rail in (2,4,8):
                    exposures[str(rail)+":label"+str(label)] += int(np.any(np.abs(a)>rail))
                for condition,(x,p) in event_features(a,g,s).items():
                    xs[condition][k],ps[condition][k] = x,p
                k += 1
        feature_s += time.perf_counter()-t0
        if k != n:
            raise ValueError("Row count mismatch")
        shards.append({"file":name,"rows":n,"class_counts":dict(Counter(str(x) for x in lab))})
        for c in CONDITIONS:
            mats[c].append(xs[c]);peaks[c].append(ps[c])
        ys.append(lab)
        print("SHARD_OK",split,index+1,count,"rows",n,flush=True)
        del pf,xs,ps,lab
        gc.collect()
    labels = np.concatenate(ys)
    if set(labels) != {0,1,2}:
        raise ValueError("Missing source label class")
    return {"labels":labels,"y":(labels==0).astype(np.int8),"ids":idset,
            "x":{c:np.concatenate(mats[c]) for c in CONDITIONS},
            "peak":{c:np.concatenate(peaks[c]) for c in CONDITIONS},
            "meta":{"rows":len(labels),"class_counts":dict(classes),"shards":shards,
                    "fully_missing":dict(missing),"sensor_lengths":dict(length_counts),
                    "events_above_rail_by_label":dict(exposures),
                    "download_s":download_s,"feature_s":feature_s}}

def configs():
    return [(kind,view,aug) for kind in ("logistic","hist_tree")
            for view in ("acc","fusion") for aug in (False,True)] + [
                ("hist_tree","acc_gyro",False),("hist_tree","acc_speed",False)]

def summarize(y,labels,scores,t):
    m = s1.metrics(y,labels,scores,t)
    d = scores>=t
    m.update({"tp":int(np.sum(d & (y==1))),"fp":int(np.sum(d & (y==0))),
              "fn":int(np.sum(~d & (y==1))),"tn":int(np.sum(~d & (y==0)))})
    return m

def evaluate(train,val):
    y,labels = val["y"],val["labels"]
    t = s1.threshold(y,val["peak"]["clean"])
    results = [{"model":"physical_peak_xy","threshold":t,
                "conditions":{c:summarize(y,labels,val["peak"][c],t) for c in CONDITIONS}}]
    for kind,view,aug in configs():
        cols = VIEWS[view]
        variants = ("clean","clip2","clip4") if view=="acc" else CONDITIONS
        tc = variants if aug else ("clean",)
        X = np.concatenate([train["x"][c][:,cols] for c in tc])
        Y = np.tile(train["y"],len(tc))
        t0 = time.perf_counter()
        model = s1.make_model(kind).fit(X,Y)
        fit_s = time.perf_counter()-t0
        del X,Y
        scores, times = {},{}
        for c in CONDITIONS:
            xx = val["x"][c][:,cols]
            t0 = time.perf_counter()
            scores[c] = model.predict_proba(xx)[:,1]
            times[c] = 1000*(time.perf_counter()-t0)/len(y)
        t = s1.threshold(y,scores["clean"])
        ms = {c:summarize(y,labels,scores[c],t) for c in CONDITIONS}
        results.append({"model":kind,"view":view,"augmentation":aug,"fit_s":fit_s,
                        "training_rows_with_variants":len(train["y"])*len(tc),
                        "serialized_bytes_internal_estimate":len(pickle.dumps(model,protocol=5)),
                        "batch_predict_ms_per_event":times,"threshold":t,
                        "mean_stress_ap":float(np.mean([ms[c]["ap"] for c in CONDITIONS[1:]])),
                        "worst_stress_ap":min(ms[c]["ap"] for c in CONDITIONS[1:]),
                        "conditions":ms})
        print("MODEL_OK",kind,view,aug,flush=True)
        del model,scores
        gc.collect()
    return results

def selftest():
    s1.selftest()
    a = np.array([[0.,1.,0.],[5.,0.,1.],[0.,-3.,1.]])
    g = np.arange(9.).reshape(3,3)
    s = np.array([20.,10.,0.])
    out = event_features(a,g,s)
    for c,(x,p) in out.items():
        aa = np.clip(a,-2,2) if c=="clip2" else a
        cond = "clean" if c=="clip2" else c
        _,f,peak = s1.features(aa,g,s,cond)
        np.testing.assert_allclose(x,f,rtol=1e-6,atol=1e-6,equal_nan=True)
        np.testing.assert_allclose(p,peak)
    assert len(configs())==10
    assert len(VIEWS["acc_speed"])==49
    print("S2_FEATURE_EQUIVALENCE_OK")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--selftest",action="store_true")
    args=parser.parse_args()
    selftest()
    if args.selftest:
        return 0
    token = os.environ.get("HF_TOKEN")
    if not token:
        print("HF_TOKEN unavailable")
        return 2
    start=time.perf_counter()
    try:
        train,val = load_split("train",token),load_split("validation",token)
        if train["ids"] & val["ids"]:
            raise ValueError("Train/validation event IDs overlap")
        results=evaluate(train,val)
        report={"study":"S2 full official train/validation, selection not final test",
                "dataset":s1.REPO,"revision":s1.REVISION,"license":"CC BY-NC 4.0",
                "versions":{"numpy":np.__version__,"pyarrow":pyarrow.__version__,
                            "sklearn":sklearn.__version__,"python":sys.version.split()[0]},
                "train":train["meta"],"validation":val["meta"],"event_id_overlap":0,
                "test_access":False,"fpr_target":s1.FPR_TARGET,
                "threshold_note":"clean validation calibrated; fixed across paired stresses; no independent evaluation",
                "conditions":list(CONDITIONS),"results":results,
                "elapsed_s":time.perf_counter()-start,
                "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
        out=Path("s2-aggregate.json")
        out.write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
        print("S2_AGGREGATE_BEGIN")
        print(out.read_text())
        print("S2_AGGREGATE_END")
        return 0
    except Exception as exc:
        print("S2_FAILED",type(exc).__name__,"HTTP",getattr(getattr(exc,"response",None),"status_code",None))
        if isinstance(exc,ValueError) and str(exc) in {"Feature dimension mismatch","Invalid labels or duplicate event IDs","Row count mismatch","Missing source label class","Train/validation event IDs overlap","Unexpected sensor shape"}:
            print(str(exc))
        return 1
if __name__=="__main__":
    sys.exit(main())
