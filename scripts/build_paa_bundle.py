"""Build paper evidence offline using pinned aggregate reports only."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/"reports/paa_paper_bundle"
PINS = {
    "lite": "2eebb264c0909df4cf1a7a6459cd63f2b4a3dd537086cf2eb3785718a6fc1496",
    "v2": "6ee4d1731693ae631288a03942f51c83b51f7ea98778bae826a401a1989eb1dc",
    "v3/diagnostics": "fc15f3ec7de0b1abf29731bf03ed543acbb4ec4224928e061214f222a970b568",
    "v3_1": "8b30829a60545807ebf0460366d7d92e41463fb7e7d006c40900ce46326628a5",
}
A, B = "prior_start_ablation", "post_event_verification"
MODES = {B:"B", A:"A"}
M1, M3, M4 = "M1_IMU_HistGB", "M3_Vision_v2", "M4_NaiveAvg"
B1, B2, B4 = "B1_EarlyConcat", "B2_StackedLogit", "B4_EntropyWeighted"
M6, NO, OOD, AUG = "M6_QREF_jitter", "M6_no_qI", "M6_no_ood_fallback", "M6_no_aug"
NAMES = {M1:"M1", M4:"M4", B1:"B1", B2:"B2", B4:"B4", AUG:"No aug.",
         OOD:"No OOD", NO:"No qI", M6:"M6", M3:"M3"}
VIS = ("clean", "blur", "dark", "occlusion", "cam_dropout")
DEG = "imu_degraded"
CLEAN, SHIFT = "cal_clean", "cal_shifted"
MET = ("recall","fpr","ap")
NA = "N/A"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


def directory(key):
    return ROOT/"reports"/("qaf_sv_"+key)


def snapshot():
    return {str(p.relative_to(ROOT)): digest(p) for k in ("lite","v2","v3","v3_1")
            for p in sorted(directory(k).rglob("*")) if p.is_file()}


def trusted():
    """Authenticate all four original manifests before parsing any numeric content."""
    before = snapshot()
    members = set()
    for key, checksum in PINS.items():
        manifest = directory(key)/"evidence.sha256"
        require(digest(manifest) == checksum, "Original manifest changed: "+key)
        for line in manifest.read_text().splitlines():
            h, path = line.split("  ", 1)
            p = directory(key)/path
            require(p not in members and digest(p) == h, "Source hash mismatch: "+path)
            members.add(p)
    # The root v3 audit and lite README are covered by the signed-off Phase 2 inventory.
    audit = json.loads((directory("v3_1")/"phase2_audit.json").read_text())
    require(audit["before"] == audit["after"] and len(audit["before"]) == 40, "Legacy inventory")
    for path, h in audit["before"].items():
        require(before[path] == h, "Prior file changed: "+path)
    covered = set(audit["before"]) | {str(f.relative_to(ROOT)) for f in members}
    covered.update(str((directory(k)/"evidence.sha256").relative_to(ROOT)) for k in PINS)
    require(set(before) == covered, "Unexpected original report inventory")
    return before


def close(a,b):
    return math.isclose(float(a),float(b), abs_tol=1e-12,rel_tol=0)


def equivalent(a,b,path=""):
    if isinstance(a, dict):
        require(isinstance(b,dict) and a.keys()==b.keys(), "Keys "+path)
        for k in a:
            equivalent(a[k],b[k],path+"/"+k)
    elif isinstance(a,list):
        require(isinstance(b,list) and len(a)==len(b), "Length "+path)
        for i,(x,y) in enumerate(zip(a,b)):
            equivalent(x,y,path+"/"+str(i))
    elif type(a) in (int,float):
        require(type(b) in (int,float) and close(a,b), "Numeric mismatch "+path)
    else:
        require(type(a)==type(b) and a==b, "Mismatch "+path)


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def number(r,key):
    s = r.get(key)
    if s in ("",None,NA):
        return NA
    x = float(s)
    require(math.isfinite(x), "Invalid "+key)
    return x


def idx(rows,keys):
    result = {}
    for r in rows:
        key = tuple(float(r[k]) if k=="alpha" else r[k] for k in keys)
        require(key not in result, "Duplicate "+str(key))
        result[key] = r
    return result


def check_contrast(r, a, b, left, right):
    for m in MET:
        x, y = a[m], b[m]
        if NA not in (x,y):
            for key,value in [(left+"_"+m,x),(right+"_"+m,y),("delta_"+m,x-y)]:
                if number(r,key) != NA:
                    require(close(r[key],value), "Contrast mismatch "+key)
        lo,hi = [number(r,"delta_"+m+k) for k in ("_low","_high")]
        require(NA in (lo,hi) or lo <= hi, "Reversed interval")


def decision(value,op,threshold):
    if value==NA:
        return NA
    return "PASS" if {"<":value<threshold, ">":value>threshold, "<=":value<=threshold,
                      ">=":value>=threshold, "=":value==threshold}[op] else "FAIL"


def combine(values):
    return NA if not values or NA in values else ("PASS" if all(v=="PASS" for v in values) else "FAIL")


def extract():
    before = trusted()
    base = directory("v3_1")
    audit = json.loads((base/"phase2_audit.json").read_text())
    gate = audit["gate_b_preregistered"]
    require(gate["mode"]==B and gate["alpha"]==.02 and gate["degraded"]["protocol"]==SHIFT
            and gate["co_primary_2"]["protocol"]==gate["non_inferiority"]["protocol"]==CLEAN,
            "Gate protocol")
    dims = ("mode","scenario","protocol","alpha")
    source = idx(read(base/"means.csv"),(*dims,"model"))
    means = {key:{m:number(r,m) for m in MET} for key,r in source.items()}
    paired = idx(read(base/"paired_ci.csv"),(*dims,"comparator"))
    routes = read(base/"routing_test.csv")
    rows, decisions = [], {}
    for mode,s,p,alpha,k in product(MODES,(*VIS,DEG),(CLEAN,SHIFT),(.02,.01,.05),NAMES):
        key = mode,s,p,alpha,k
        cand = means.get((*key[:4],M6),dict.fromkeys(MET,NA))
        other = means.get(key,dict.fromkeys(MET,NA))
        r = paired.get(key,{})
        if r:
            require(r["candidate"]==M6, "Unexpected candidate")
            check_contrast(r,cand,other,"candidate","comparator")
        line = dict(mode=mode,scenario=s,protocol=p,alpha=alpha,model=k,**other)
        line.update({"candidate_"+m:cand[m] for m in MET})
        for m in MET:
            for suffix in ("","_low","_high"):
                col = "delta_"+m+suffix
                line[col] = number(r,col)
        reason = []
        if NA in other.values() or NA in cand.values():
            reason.append("Missing means")
        if k==M6:
            reason.append("Self contrast not reported")
        elif any(x==NA for name,x in line.items() if name.startswith("delta_")):
            reason.append("Contrast or interval absent")
        line["mismatch_count"] = NA
        if s=="cam_dropout" and alpha==.02 and p==CLEAN:
            matches = [t for t in routes if t["mode"]==mode and t["scenario"]==s and t["model"]==k]
            counts = [number(t,"cal_clean_02_vs_m1_mismatch") for t in matches]
            if len(matches)==5 and {int(t["fold"]) for t in matches}==set(range(5)) and NA not in counts:
                line["mismatch_count"] = int(sum(counts))
            else:
                reason.append("No five-fold mismatch count")
        line.update(endpoint=NA,recall_check=NA,ap_check=NA,fpr_check=NA,cap_check=NA,
                    mismatch_check=NA,verdict=NA)
        checks = {}
        if mode==B and alpha==.02:
            if s==DEG and p==SHIFT and k in (NO,M1,M4):
                line["endpoint"] = {NO:"primary",M1:"vs_M1",M4:"vs_M4"}[k]
                checks = dict(recall=("delta_recall_low",">",0), fpr=("delta_fpr","<=",.0025),
                              cap=("candidate_fpr","<=",.025))
            elif p==CLEAN and s in ("clean","blur") and k==M1:
                line["endpoint"]=s
                checks = dict(recall=("delta_recall_low",">=",-.005),ap=("delta_ap_low",">=",-.005),
                              fpr=("delta_fpr","<=",.0025))
            elif p==CLEAN and s=="occlusion" and k==B1:
                line["endpoint"]=s
                checks = dict(recall=("delta_recall",">=",-.02),ap=("delta_ap",">=",0),
                              fpr=("delta_fpr","<",0))
            elif p==CLEAN and s=="cam_dropout" and k in (M6,NO):
                line["endpoint"]="dropout_"+k
                checks = dict(mismatch=("mismatch_count","=",0))
        if checks:
            for label,(field,op,t) in checks.items():
                line[label+"_check"]=decision(line[field],op,t)
            values = [line[label+"_check"] for label in checks]
            if "mismatch" not in checks and (NA in [*other.values(),*cand.values()] or
                    any(x==NA for name,x in line.items() if name.startswith("delta_"))):
                values.append(NA)
            if line["endpoint"] not in audit["gate_b"]:
                values.append(NA)
                reason.append("Missing audit verdict")
            line["verdict"]=decisions[line["endpoint"]]=combine(values)
        else:
            reason.append("Descriptive only")
        line["note"]=" / ".join(reason) or "All applicable checks reported"
        rows.append(line)
    for key,parts in {"co_primary_1":("vs_M1","vs_M4"),
                      "co_primary_2":("dropout_"+M6,"dropout_"+NO,"occlusion"),
                      "non_inferiority":("clean","blur")}.items():
        decisions[key]=combine([decisions[x] for x in parts]) if key in audit["gate_b"] else NA
    for name,status in decisions.items():
        if status!=NA:
            require((status=="PASS") is audit["gate_b"][name],"Audit conflict "+name)
    shuffle = []
    for r in read(base/"video_shuffle.csv"):
        key = (r["mode"],r["scenario"],r["protocol"],float(r["alpha"]),r["model"])
        check_contrast(r,means.get(key,dict.fromkeys(MET,NA)),{m:number(r,"shuffled_"+m) for m in MET},
                       "matched","shuffled")
        shuffle.append({k:(number(r,k) if k=="alpha" or k.startswith(("matched_","shuffled_","delta_"))
                           else v) for k,v in r.items()})
    diag = directory("v3/diagnostics")
    doc = json.loads((diag/"qi_component_diagnostics.json").read_text())
    subsets = read(diag/"qi_component_summary.csv")
    require(doc["limits"]=={"max_gap":.05,"min_sep":.15},"Diagnostic criteria")
    qi = []
    for name,stats in doc["summary"].items():
        fold = [r for r in subsets if r["subset"]==name]
        require(len(fold)==5,"Incomplete diagnostic")
        equivalent([sum(r["pass_fold"]=="True" for r in fold),max(float(r["gap"]) for r in fold),
                    min(float(r["sep"]) for r in fold)],
                   [stats["folds_passed"],stats["worst_fold_gap"],stats["worst_fold_sep"]])
        qi.append(dict(subset=name,**stats))
    latency = [{k:number(r,k) if k in ("p50","p95","p99","n") else r[k] for k in
                ("mode","branch","p50","p95","p99","n")} for r in read(directory("v2")/"benchmark.csv")
               if r["scenario"]=="all"]
    return dict(protected=before,manifests=PINS,gate=decisions,criteria=gate,rows=rows,shuffle=shuffle,
                qi=qi,limits=doc["limits"],latency=latency)


def verify_intermediate(data):
    restored = json.loads((OUT/"verified.json").read_text())
    equivalent(data,restored)
    rows = read(OUT/"gate_b_verification.csv")
    require(len(rows)==len(data["rows"]), "Gate length")
    for expected,got in zip(data["rows"],rows):
        require(expected.keys()==got.keys(),"Gate columns")
        for k,v in expected.items():
            require(close(v,got[k]) if isinstance(v,(float,int)) else v==got[k], "CSV "+k)
    return restored


def step1(data):
    OUT.mkdir(exist_ok=True)
    with (OUT/"gate_b_verification.csv").open("w",newline="") as f:
        writer = csv.DictWriter(f,list(data["rows"][0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(data["rows"])
    (OUT/"verified.json").write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
    return verify_intermediate(data)


def inventory():
    return {str(f.relative_to(OUT)):digest(f) for f in sorted(OUT.rglob("*"))
            if f.is_file() and f!=OUT/"evidence.sha256"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--step",choices=["1","2","all"],default="all")
    args = parser.parse_args()
    data = step1(extract())
    from paa_render import diagnosis, tables
    (OUT/"V3_1_COMPLETE_DIAGNOSIS.md").write_text(diagnosis(data))
    print("Verified",len(data["rows"]),"cells", data["gate"])
    if args.step!="1":
        from paa_render import figures
        for path,content in tables(data).items():
            file = OUT/"tables"/path
            file.parent.mkdir(exist_ok=True)
            file.write_text(content)
        figures(data,OUT/"figures")
    if args.step=="all":
        from verify_paa_bundle import hygiene, availability
        hygiene()
        (OUT/"PAA_DATA_AVAILABILITY_AND_REPRODUCIBILITY.md").write_text(availability())
        require(snapshot()==data["protected"],"Prior files changed")
        (OUT/"evidence.sha256").write_text("".join(f"{h}  {k}\n" for k,h in inventory().items()))
    require(snapshot()==data["protected"], "Prior files changed")


if __name__=="__main__":
    main()
