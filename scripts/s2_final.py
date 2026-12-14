"""Frozen final evaluation: no validation or test-based tuning."""
import json, os, time, pickle, resource
from pathlib import Path
import numpy as np
import s2_vzcrash as s2
import s1_vzcrash_pilot as s1

def main():
    s2.selftest()
    frozen=json.loads(Path("docs/research/s2_final_freeze.json").read_text())
    token=os.environ["HF_TOKEN"]
    start=time.perf_counter()
    train=s2.load_split("train",token)
    # Fit every frozen comparator before reading test.
    models=[]
    for c in frozen["models"]:
        if c["model"]=="physical_peak_xy":
            models.append(None)
            continue
        view=c["view"]
        cols=s2.VIEWS[view]
        variants=("clean","clip2","clip4") if view=="acc" else s2.CONDITIONS
        tc=variants if c["augmentation"] else ("clean",)
        X=np.concatenate([train["x"][k][:,cols] for k in tc])
        Y=np.tile(train["y"],len(tc))
        models.append(s1.make_model(c["model"]).fit(X,Y))
        del X,Y
    ids=train["ids"]
    meta=train["meta"]
    del train
    # Check validation IDs too, without recalibrating thresholds.
    val=s2.load_split("validation",token)
    assert not ids & val["ids"]
    ids.update(val["ids"])
    del val
    s2.COUNTS["test"]=2
    test=s2.load_split("test",token)
    assert not ids & test["ids"]
    results=[]
    for c,m in zip(frozen["models"],models):
        metrics={}
        for k in s2.CONDITIONS:
            scores=test["peak"][k] if m is None else m.predict_proba(test["x"][k][:,s2.VIEWS[c["view"]]])[:,1]
            metrics[k]=s2.summarize(test["y"],test["labels"],scores,c["threshold"])
        results.append(dict(c,conditions=metrics,serialized_bytes_internal_estimate=None if m is None else len(pickle.dumps(m,protocol=5))))
    report=dict(study="single frozen official test",revision=s1.REVISION,train=meta,test=test["meta"],event_id_overlap=0,results=results,elapsed_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    out=json.dumps(report,indent=2,allow_nan=False)
    Path("final-aggregate.json").write_text(out+"\n")
    print("FINAL_AGGREGATE_BEGIN")
    print(out)
    print("FINAL_AGGREGATE_END")
if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        print("FINAL_FAILED",type(exc).__name__)
        raise SystemExit(1)
