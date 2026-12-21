"""T1 only. Development-split augmentation controls, diagnostics and aggregate reports."""
from __future__ import annotations

import csv
from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import version
from itertools import product
import json
import os
from pathlib import Path
import pickle
import subprocess

THREAD_VARS = ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")
if __name__ == "__main__":
    for key in THREAD_VARS:
        os.environ[key] = "1"

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score
from threadpoolctl import threadpool_limits

from qaf_sv import data, eval as ev, imu_models as im, preflight_v3_1 as pf, v22, v3_1 as v
from qaf_sv.preflight_v3_1 import check, digest

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data_features/v3_1"
OUT = ROOT / "reports/qaf_sv_t1_aug_diag"
PRIVATE = ROOT / "data_features/t1_aug_diag"
PROTECTED = ("qaf_sv_lite", "qaf_sv_v2", "qaf_sv_v3", "qaf_sv_v3_1", "paa_paper_bundle")
PUB = ROOT / "reports/qaf_sv_v3_1"
PAA = ROOT / "reports/paa_paper_bundle"
PINS = {
    BASE / "phase1_manifest.sha256": "0e4bb429158cd3be14a1e2b7df1a255c0b17c42c5412fa55ec3618c2f4141a3d",
    PUB / "evidence.sha256": "8b30829a60545807ebf0460366d7d92e41463fb7e7d006c40900ce46326628a5",
    PAA / "evidence.sha256": "83187367727f55622ebd472ad79e962b84ea1a642bc38f5309d474249db5bd76",
}
B = "post_event_verification"
CLEAN, SHIFT = "cal_clean", "cal_shifted"
DEG = "imu_degraded"
MA, BA, HALF = v.M1+"_aug", v.B1+"_aug", v.M1+"_aug_5050"
MAIN = (v.M1, MA, v.B1, BA, v.M4, v.NO_AUG, v.NO_OOD, v.NO_QI, v.M6)
LOCKED = tuple(m for m in MAIN if m not in (MA, BA))
CANDIDATES = (v.M6, v.NO_OOD, v.NO_QI)
REFERENCES = (MA, BA, v.M1, HALF)
SHUFFLED = (BA, *CANDIDATES)
SEEDS = (42, 43, 44)
LEVELS = tuple(product(v.PROTOCOLS, ev.ALPHAS))
NAMES = ("recall", "fpr", "ap")
RULES = dict(primary=v.M6, references=[MA, BA], sensitivity=list(CANDIDATES[1:]),
             mode=B, scenario=DEG, alpha=.02, protocol=SHIFT,
             recall_lower_strictly_above=0., max_delta_fpr=.0025, max_fpr=.025,
             branch_B="At least one primary pair satisfies both conditions. Report each pair.",
             tradeoff="clean and blur, cal_clean, vs M1 and M1_aug separately. Recall and AP lower "
                      "limits >= -0.005 and delta FPR <= 0.0025.",
             shuffle="Descriptive matched minus within-class, seed mean recall lower limit > 0.")
ALLOWED = {"groups"} | {f"{i}_{k}" for i in range(5) for k in ("train", "tune", "cal")}


def snapshot():
    return {str(p.relative_to(ROOT)): digest(p)
            for name in PROTECTED for p in sorted((ROOT/"reports"/name).rglob("*")) if p.is_file()}


def manifest(path, pin):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == pin, f"Manifest mismatch {path}")
    result = {}
    for line in raw.decode().splitlines():
        h, name = line.split("  ", 1)
        file = path.parent / name
        check(not Path(name).is_absolute() and ".." not in Path(name).parts and name not in result,
              "Invalid manifest entry")
        check(digest(file) == h, f"Hash mismatch {file}")
        result[name] = h
    return result


def authenticate():
    """Verify every member, including unused bundles, before loading any pickle."""
    check(pf.ZIP.stat().st_size == 115437356 and digest(pf.ZIP) == pf.ZIP_SHA, "Archive mismatch")
    check(digest(pf.SPLIT) == pf.SPLIT_SHA, "Split mismatch")
    private, public, paper = [manifest(path, pin) for path, pin in PINS.items()]
    check((len(private), len(public), len(paper)) == (32, 11, 15), "Incomplete manifests")
    before = snapshot()
    old = json.loads((PUB/"audit.json").read_text())["before"]
    check(len(old) == 37 and all(before[k] == h for k, h in old.items()), "Legacy reports changed")
    check(len(before) == 49+16, "Protected file count")
    design = json.loads((BASE/"design.json").read_text())
    check(all(version(k) == val for k, val in design["versions"].items()), "Library mismatch")
    source = json.loads((PUB/"phase2_audit.json").read_text())["source_sha256"]
    for name, h in source.items():
        if name.startswith("src/"):
            check(digest(ROOT/name) == h, f"Changed locked code {name}")
    return private, before, design["versions"]


def load_locks():
    private, before, versions = authenticate()
    locks = {}
    for mode, f in product(data.MODES, range(5)):
        def read_member(name):
            rel = f"{mode}/{f}/{name}"
            raw = (BASE/rel).read_bytes()
            check(sha256(raw).hexdigest() == private[rel], f"Changed input {rel}")
            return raw

        config = json.loads(read_member("config.json"))
        thresholds = json.loads(read_member("thresholds.json"))
        pilot = pickle.loads(read_member("models.pkl"))
        check(json.loads(json.dumps(pilot.config)) == config, "Inconsistent checkpoint")
        locks[mode, f] = (pilot, thresholds, config["augmentation"])
    return locks, before, versions


class Development:
    """Expose only the three named partitions and group IDs. Never materialize the NPZ as a dict."""
    def __init__(self, archive):
        self._archive = archive
        self.access = []

    def __getitem__(self, key):
        if key not in ALLOWED:
            raise PermissionError(f"Prohibited split key {key}")
        self.access.append(key)
        return self._archive[key]

    def fold(self, f, groups):
        parts = [self[f"{f}_{p}"] for p in ("train","tune","cal")]
        for ids in parts:
            check(ids.ndim == 1 and len(np.unique(ids)) == len(ids)
                  and ids.min() >= 0 and ids.max() < len(groups), "Malformed indices")
        data.check_splits(*[np.unique(groups[ids]) for ids in parts])
        return parts


def aug_plan(x, vision, train, mode, fold, expected):
    plan, batches = v.augment(x, vision, train, mode, fold)
    check(list(plan) == ["clean", DEG, "blur", "occlusion"], "Order changed")
    check(all(np.array_equal(plan[k], train) for k in ("clean", DEG))
          and np.array_equal(np.sort(np.r_[plan["blur"],plan["occlusion"]]),np.sort(train)),
          "Non-training augmentation")
    signature = {k:dict(count=len(ids), order_sha256=sha256(ids.tobytes()).hexdigest())
                 for k,ids in plan.items()}
    check(signature == expected, "Plan differs from locked M6 training order")
    return np.concatenate(list(plan.values())), v22.mixed(batches)


def early(pilot, batch):
    stats = pilot.tabular.transform(im.statistics(pilot.scale(batch.x)))
    z, _ = pilot.camera.transform(batch.frames, batch.dropout)
    return np.column_stack([stats, z])


@dataclass
class Imu:
    tree: object
    temp: float

    def predict(self, pilot, x):
        return v22.prob(self.tree.decision_function(pilot.scale(x)), self.temp)


def fit_imu(pilot, x, y, tune_x, tune_y, seed):
    model = im.histgb(seed).fit(pilot.scale(x), y)
    logits = model.decision_function(pilot.scale(tune_x))
    return Imu(model, float(v22.temperature(logits, tune_y)))


def train_controls(pilot, x, y, vision, train, tune, mode, fold, plan):
    ids, batch = aug_plan(x, vision, train, mode, fold, plan)
    n = len(train)
    check(len(ids) == len(batch.x) == 3*n, "Wrong training size")
    labels = y[ids]
    seed = 42+fold
    m1 = fit_imu(pilot, batch.x, labels, x[tune], y[tune], seed)
    b1 = HistGradientBoostingClassifier(random_state=seed).fit(early(pilot,batch), labels)
    # The optional 2N arm is a separate sensitivity, using the original first two blocks.
    half = fit_imu(pilot, batch.x[:2*n], labels[:2*n], x[tune], y[tune], seed)
    return m1, b1, half


def predict(pilot, controls, batch, shuffle=False):
    m1,b1,half = controls
    scores = pilot.score(batch)
    out = {k:scores[k] for k in (CANDIDATES if shuffle else LOCKED)}
    out[BA] = (b1.predict_proba(early(pilot, batch))[:,1], None)
    if not shuffle:
        out[MA] = (m1.predict(pilot,batch.x), None)
        out[HALF] = (half.predict(pilot,batch.x), None)
    check(all(np.isfinite(p).all() for p,_ in out.values()), "Non-finite predictions")
    return out


def calibrate(y, outputs, locked):
    """Reproduce the locked thresholds, calibrate controls and enforce every FP budget."""
    n0 = int(np.sum(y==0))
    limits = {k:ev.calibrate(y,p) for k,(p,s) in outputs.items() if s is None}
    ti = limits[v.M1]
    checks = []
    for k,(p,s) in outputs.items():
        if s is not None:
            limits[k] = {a:ev.routed_threshold(y,p,s,ti[a],a) for a in ev.ALPHAS}
        for a,t in limits[k].items():
            # Calibrate in the current score representation. Numerical tolerance is
            # only for provenance, never added to the strict alarm comparison.
            error = changes = None
            alarms = ev.alarms(p,s,ti[a],t)
            if k in LOCKED:
                old = float(locked[k][str(a)])
                check(np.isclose(t,old,atol=1e-12,rtol=0), f"Locked threshold mismatch {k} {a}")
                error = 0. if old==t else float(abs(t-old))
                frozen = ev.alarms(p,s,float(locked[v.M1][str(a)]),old)
                changes = int(np.count_nonzero(frozen != alarms))
            fp = int(np.sum(alarms & (y==0)))
            cap = ev.budget(n0,a)
            check(fp<=cap, f"Over FP budget {k} {a}")
            checks.append(dict(model=k,alpha=a,n0=n0,budget=cap,fp=fp,over_budget=fp>cap,
                               source="locked_replayed" if k in LOCKED else "new_control",
                               sensitivity_5050=k==HALF,threshold_abs_error=error,
                               boundary_changes_vs_stored_tau=changes))
    return limits,checks


def cluster_weights(groups, fold, y, repeats=1000):
    """One matrix across both modes, all scenarios, models, levels and permutations."""
    clusters, inv = np.unique(groups, return_inverse=True)
    n = len(clusters)
    check(set(y)=={0,1} and len(y)==len(groups), "Both classes required in tune")
    rng = np.random.default_rng(4000+fold)
    # Reject only one-class replicates, before scoring any model. Continue the
    # original RNG stream until the common matrix has 1000 defined replicates.
    accepted, missing, rejected = [], repeats, [0,0]
    while missing:
        w = rng.multinomial(n,np.full(n,1/n),size=missing)[:,inv]
        valid = np.ones(missing,dtype=bool)
        for label in (0,1):
            absent = w[:,y==label].sum(axis=1)==0
            rejected[label] += int(absent.sum())
            valid &= ~absent
        accepted.append(w[valid])
        missing -= int(valid.sum())
    weights = np.vstack([np.ones(len(groups),np.int32),*accepted]).astype(np.int32)
    weights.setflags(write=False)
    return weights,rejected


def metrics(y, outputs, thresholds, weights):
    result = {}
    for k,(p,s) in outputs.items():
        alarms = np.stack([ev.alarms(p,s,thresholds[proto][v.M1][a],thresholds[proto][k][a])
                           for proto,a in LEVELS])
        samples = []
        for label in (1,0):
            mask = y == label
            counts = weights[:,mask].astype(float)
            samples.append((counts @ alarms[:,mask].T)/counts.sum(axis=1,keepdims=True))
        ap = ev.bootstrap_metrics(y,p,{},weights)["AP"]
        check(np.isclose(ap[0],average_precision_score(y,p),atol=1e-12,rtol=0), "AP error")
        result[k] = np.stack([*samples,np.broadcast_to(ap[:,None],samples[0].shape)],axis=-1)
        check(np.isfinite(result[k]).all(), "Invalid bootstrap sample")
    return result


def evaluate_fold(inputs, locks, parts, weights, fold, cal_rows, totals):
    y,x,vision = inputs
    tr,tu,ca = parts
    for mode in data.MODES:
        pilot, locked, plan = locks[mode,fold]
        controls = train_controls(pilot,x,y,vision,tr,tu,mode,fold,plan)
        thresholds = {}
        for protocol,scenario in v.PROTOCOLS.items():
            b = v22.batch(x,vision,ca,mode,scenario,2000+fold)
            thresholds[protocol],details = calibrate(y[ca],predict(pilot,controls,b),locked[protocol])
            cal_rows.extend(dict(mode=mode,fold=fold,protocol=protocol,**row) for row in details)
        # Store only new temperatures and thresholds privately. No per-event scores persist.
        path = PRIVATE/f"{mode}-{fold}.json"
        lock = dict(temperatures={MA:controls[0].temp,HALF:controls[2].temp},
                    thresholds={p:{k:limits[k] for k in (MA,BA,HALF)} for p,limits in thresholds.items()})
        if path.exists():
            check(json.loads(path.read_text())==json.loads(json.dumps(lock)), "Interrupted lock differs")
        else:
            save_json(path,lock)
        truth = y[tu]
        for scenario in ev.SCENARIOS:
            batch = v22.batch(x,vision,tu,mode,scenario,1000+fold)
            options = [("matched",0)]
            if scenario in ("clean",DEG):
                options.extend(product(("global","within_class"),SEEDS))
            for how,seed in options:
                b = batch
                if how!="matched":
                    perm = ev.shuffle(truth,how=="within_class",seed)
                    check(np.all(perm!=np.arange(len(tu))) and np.array_equal(np.sort(perm),np.arange(len(tu)))
                          and (how=="global" or np.array_equal(truth[perm],truth)), "Shuffle violation")
                    b = batch.shuffle(perm)
                scores = predict(pilot,controls,b,how!="matched")
                for k,values in metrics(truth,scores,thresholds,weights).items():
                    key = mode,scenario,k,how,seed
                    if fold==0:
                        totals[key]=values
                    else:
                        totals[key]+=values
        print(f"{mode} fold {fold} complete, all locked thresholds reproduced",flush=True)


def intervals(samples, prefix=""):
    lo,hi = np.percentile(samples[1:], [2.5,97.5],axis=0)
    return {prefix+m+suffix:float(row[i]) for i,m in enumerate(NAMES)
            for row,suffix in ((samples[0],""),(lo,"_low"),(hi,"_high"))}


def difference(a,b,left,right):
    return {**{left+"_"+m:float(a[0,i]) for i,m in enumerate(NAMES)},
            **{right+"_"+m:float(b[0,i]) for i,m in enumerate(NAMES)},
            **intervals(a-b,"delta_")}


def summarize(totals):
    means,half,pairs,shuffle = [],[],[],[]
    for mode,s in product(data.MODES,ev.SCENARIOS):
        for j,(p,alpha) in enumerate(LEVELS):
            primary_protocol = p == (SHIFT if s==DEG else CLEAN)
            ctx = dict(partition="tune",mode=mode,scenario=s,protocol=p,alpha=alpha,
                       scenario_protocol=primary_protocol)
            points = {k:totals[mode,s,k,"matched",0][:,j] for k in (*MAIN,HALF)}
            for k,arr in points.items():
                (half if k==HALF else means).append(dict(**ctx,model=k,**intervals(arr)))
            for k,ref in product(CANDIDATES,REFERENCES):
                row = difference(points[k],points[ref],"candidate","reference")
                pairs.append(dict(**ctx,candidate=k,reference=ref,
                                  sensitivity_candidate=k!=v.M6,sensitivity_reference=ref==HALF,**row))
            if s in ("clean",DEG):
                for k,how in product(SHUFFLED,("global","within_class")):
                    sh = {seed:totals[mode,s,k,how,seed][:,j] for seed in SEEDS}
                    sh["mean"]=np.mean(list(sh.values()),axis=0)
                    for seed,permuted in sh.items():
                        shuffle.append(dict(**ctx,model=k,how=how,seed=seed,
                                            **difference(points[k],permuted,"matched","shuffled")))
    return dict(t1_means_tune=means,t1_sensitivity_5050_tune=half,t1_paired_ci_tune=pairs,
                t1_video_shuffle_tune=shuffle)


def classify(tables):
    def focus(r):
        return r["mode"]==B and r["alpha"]==.02 and r["scenario_protocol"]

    pairs = [r for r in tables["t1_paired_ci_tune"] if focus(r)]
    contrasts,tradeoffs,video = [],[],[]
    for r in pairs:
        if r["scenario"]==DEG and r["reference"] in (MA,BA):
            c1 = r["delta_recall_low"]>0
            c2 = r["delta_fpr"]<=.0025 and r["candidate_fpr"]<=.025
            contrasts.append(dict(**r,condition1=c1,condition2=c2,both=c1 and c2))
        if r["scenario"] in ("clean","blur") and r["reference"] in (v.M1,MA):
            c3 = r["delta_recall_low"]>=-.005 and r["delta_ap_low"]>=-.005 and r["delta_fpr"]<=.0025
            tradeoffs.append(dict(**r,condition3=c3))
    for r in tables["t1_video_shuffle_tune"]:
        if focus(r) and r["seed"]=="mean":
            video.append(dict(**r,condition4=(r["delta_recall_low"]>0 if
                              r["scenario"]==DEG and r["how"]=="within_class" else None)))
    check((len(contrasts),len(tradeoffs),len(video))==(6,12,16),"Incomplete decision contrasts")
    wins = [r["reference"] for r in contrasts if r["candidate"]==v.M6 and r["both"]]
    return dict(branch="B" if wins else "A",observed_advantage_over=wins,
                degraded=contrasts,tradeoffs=tradeoffs,shuffle=video)


def validate(tables):
    specs = {
        "t1_means_tune": (("model",),(MAIN,)),
        "t1_sensitivity_5050_tune": (("model",),((HALF,),)),
        "t1_paired_ci_tune": (("candidate","reference"),(CANDIDATES,REFERENCES)),
        "t1_video_shuffle_tune": (("model","how","seed"),(SHUFFLED,("global","within_class"),(*SEEDS,"mean"))),
    }
    points = {}
    for table,(fields,options) in specs.items():
        ss = ("clean",DEG) if table=="t1_video_shuffle_tune" else ev.SCENARIOS
        expected = set(product(data.MODES,ss,v.PROTOCOLS,ev.ALPHAS,*options))
        for r in tables[table]:
            check(r["partition"]=="tune", "Partition error")
            ctx = tuple(r[key] for key in ("mode","scenario","protocol","alpha"))
            expected.remove((*ctx,*(r[k] for k in fields)))
            if len(fields)==1:
                points[(*ctx,r["model"])]=r
                check(all(0<=r[m]<=1 for m in NAMES),"Invalid point")
            else:
                for m in NAMES:
                    if len(fields)==2:
                        a,b = (points[(*ctx,r[k])][m] for k in fields)
                        check(a==r["candidate_"+m] and b==r["reference_"+m], "Pairing error")
                    else:
                        a,b = points[(*ctx,r["model"])][m],r["shuffled_"+m]
                        check(a==r["matched_"+m], "Matched group mismatch")
                    check(abs((a-b)-r["delta_"+m])<=1e-12 and
                          -1<=r["delta_"+m+"_low"]<=r["delta_"+m+"_high"]<=1, "CI error")
        check(not expected, "Missing "+table)
    expected = set(product(data.MODES,range(5),v.PROTOCOLS,ev.ALPHAS,(*MAIN,HALF)))
    for r in tables["t1_calibration_check"]:
        expected.remove(tuple(r[k] for k in ("mode","fold","protocol","alpha","model")))
        check(not r["over_budget"] and 0<=r["fp"]<=r["budget"]==ev.budget(r["n0"],r["alpha"]),
              "Calibration budget violation")
    check(not expected,"Missing calibration checks")


def report(result,tables):
    def ci(r,metric):
        return " ".join([f"{r['delta_'+metric]*100:+.3f}",
                         f"[{r['delta_'+metric+'_low']*100:+.3f}, {r['delta_'+metric+'_high']*100:+.3f}]"])

    def mark(b):
        return "yes" if b else "no"

    def label(k):
        return {v.M6:"M6", v.NO_OOD:"No OOD", v.NO_QI:"No qI", MA:"M1 aug",
                BA:"B1 aug", v.M1:"M1",HALF:"M1 50/50"}.get(k,k)

    wins = ", ".join(map(label,result["observed_advantage_over"]))
    verdict = ("M6 satisfies both recall and FPR conditions against "+wins+".") if wins else (
        "M6 shows no clear advantage within the prescribed FPR limits against either matched control.")
    lines = ["# T1 | Augmentation-matched controls on SynSHRP2",
             "",f"**Branch {result['branch']}.** {verdict} This is an exploratory tune diagnostic.",
             "","The primary candidate is M6_QREF_jitter. No OOD and No qI are separate sensitivities. "
             "The tables use Mode B at nominal 2%. Points are equal-weight five-fold means. "
             "Changes and 95% paired scene-cluster intervals use percentage points.",
             "","## Degraded IMU with shifted calibration","",
             "| Candidate | Reference | Recall (%) | Ref. recall (%) | Δ recall [CI] | FPR (%) | Ref. FPR (%) | Δ FPR [CI] | C1 | C2 | Both |",
             "|---|---|---:|---:|---:|---:|---:|---:|---|---|---|"]
    for r in result["degraded"]:
        lines.append(f"| {label(r['candidate'])} | {label(r['reference'])} | {100*r['candidate_recall']:.3f} "
                     f"| {100*r['reference_recall']:.3f} | {ci(r,'recall')} | {100*r['candidate_fpr']:.3f} "
                     f"| {100*r['reference_fpr']:.3f} | {ci(r,'fpr')} | {mark(r['condition1'])} "
                     f"| {mark(r['condition2'])} | {mark(r['both'])} |")
    lines.extend(["","C1 requires a positive recall lower limit. C2 requires a realized FPR increase "
                  "of at most 0.25 points and candidate FPR at most 2.50%. Only the primary pairs determine the branch.",
                  "","## Clean calibration and visual blur","",
                  "| Input | Candidate | Reference | Δ recall [CI] | Δ AP [CI] | Δ FPR | C3 |",
                  "|---|---|---|---:|---:|---:|---|"])
    for r in result["tradeoffs"]:
        lines.append(f"| {r['scenario']} | {label(r['candidate'])} | {label(r['reference'])} | "
                     f"{ci(r,'recall')} | {ci(r,'ap')} | {100*r['delta_fpr']:+.3f} | {mark(r['condition3'])} |")
    lines.extend(["","C3 requires recall and AP lower limits ≥ −0.50 points and Δ FPR ≤ +0.25 points.",
                  "","## Video pairing","",
                  "Matched minus shuffled recall, averaging seeds 42, 43 and 44 within each draw. "
                  "Clean uses clean calibration and IMU noise uses shifted calibration. C4 asks whether "
                  "the within-class recall lower limit under IMU noise is positive.",
                  "","| Input | Model | Global Δ recall [CI] | Within-class Δ recall [CI] | C4 |",
                  "|---|---|---:|---:|---|"])
    for s,k in product(("clean",DEG),SHUFFLED):
        glob,within = [next(r for r in result["shuffle"] if (r["scenario"],r["model"],r["how"])==(s,k,h))
                       for h in ("global","within_class")]
        lines.append(f"| {s} | {label(k)} | {ci(glob,'recall')} | {ci(within,'recall')} | "
                     f"{mark(within['condition4']) if s==DEG else 'N/A'} |")
    other = next(r for r in tables["t1_paired_ci_tune"] if (r["mode"],r["scenario"],r["protocol"],
                 r["alpha"],r["candidate"],r["reference"])==(B,DEG,SHIFT,.02,v.M6,HALF))
    lines.extend(["","## Scope and limits","",
                  "The M1 and B1 controls use the exact 3N training order of M6. Blur and occlusion "
                  "leave the IMU clean. A separate 2N control balances clean and degraded IMU. "
                  f"M6 minus M1 50/50 gives Δ recall {ci(other,'recall')} and Δ FPR {ci(other,'fpr')} "
                  "on degraded IMU with shifted calibration.",
                  "",
                  "M6 variants reused tune for four-candidate model selection, temperature and router fitting. "
                  "The controls used defaults without grid search. Augmented M1 temperature used clean tune "
                  "as specified for T1. The original locked M1 retained its mixed-tune temperature. "
                  "The magnitude of selection bias is unknown. The 1,000 paired cluster draws condition on "
                  "the fitted pipelines and fixed calibration thresholds. These results support neither causal "
                  "attribution nor independent confirmation. Stronger conclusions require an unused cluster-held "
                  "evaluation set and controls retrained under a common protocol.",
                  "",
                  "All models were rescored on common tune rows. No held-out indices or cached predictions "
                  "were used. The CSVs include both protocols separately. Use scenario_protocol=True for the "
                  "designated pairing. Rates in CSVs are fractions. M1 remains default and submission is on hold.",
                  "",
                  "Data from Shi et al., [SynSHRP2 v3](https://doi.org/10.15787/VTT1/FOZRSM), VTTI, CC BY 4.0."])
    return "\n".join(lines)+"\n"


def save_json(path,value):
    with path.open("x") as stream:
        json.dump(value,stream,indent=2,allow_nan=False)
        stream.write("\n")


def verify_cal_counts(rows):
    with (PUB/"calibration.csv").open() as f:
        archived = {(r["mode"],int(r["fold"]),r["protocol"],r["model"],float(r["alpha"])):
                    (int(r["n0"]),int(r["budget"]),int(r["fp"])) for r in csv.DictReader(f)
                    if r["model"] in LOCKED}
    replay = [r for r in rows if r["model"] in LOCKED]
    for r in replay:
        key = tuple(r[k] for k in ("mode","fold","protocol","model","alpha"))
        check(archived.pop(key)==(r["n0"],r["budget"],r["fp"]), "Changed Phase 1 FP count")
    check(not archived, "Missing replay")
    return dict(verified_fp_counts=len(replay),atol=1e-12,rtol=0,
                exact=sum(r["threshold_abs_error"]==0 for r in replay),
                max_abs_error=max(r["threshold_abs_error"] for r in replay),
                discrepancies_by_model={k:sum(r["threshold_abs_error"]>0 for r in replay if r["model"]==k)
                                        for k in LOCKED},
                boundary_changes_if_stored_threshold_used=sum(r["boundary_changes_vs_stored_tau"] for r in replay),
                action="Recomputed by calibrate or routed_threshold on cal. Strict > without tolerance.")


def run():
    os.chdir(ROOT)
    check(not OUT.exists(), "Refusing to replace existing T1 files")
    check(subprocess.run(["git","check-ignore","-q","data_features/t1_aug_diag/probe"]).returncode==0,
          "Private directory must be gitignored")
    locks,before,versions = load_locks()
    PRIVATE.mkdir(mode=0o700,exist_ok=True)
    if (PRIVATE/"rules.json").is_file():
        check(json.loads((PRIVATE/"rules.json").read_text())==RULES, "Diagnostic rules changed")
    else:
        save_json(PRIVATE/"rules.json",RULES)
    allowed = {PRIVATE/f"{m}-{f}.json" for m,f in product(data.MODES,range(5))}
    check(set(PRIVATE.iterdir())<=(allowed|{PRIVATE/"rules.json"}),"Unknown private file")
    existing = sorted(path.name for path in allowed if path.exists())
    source = digest(Path(__file__))
    totals,cal_rows,draws = {},[],[]
    try:
        inputs = pf.load()
        with np.load(pf.SPLIT,allow_pickle=False) as archive:
            split = Development(archive)
            groups = split["groups"]
            for fold in range(5):
                parts = split.fold(fold,groups)
                tu = parts[1]
                w,rejected = cluster_weights(groups[tu],fold,inputs[0][tu])
                draws.append(dict(fold=fold,seed=4000+fold,n_train=len(parts[0]),n_cal=len(parts[2]),
                                  n_tune=len(tu),clusters=len(np.unique(groups[tu])),
                                  class_cluster_counts=[len(np.unique(groups[tu][inputs[0][tu]==c]))
                                                        for c in (0,1)],
                                  rejected_no_negatives=rejected[0],rejected_no_positives=rejected[1],
                                  tune_order_sha256=sha256(tu.tobytes()).hexdigest(),
                                  shared_draw_sha256=sha256(w[1:].tobytes()).hexdigest()))
                evaluate_fold(inputs,locks,parts,w,fold,cal_rows,totals)
            check(set(split.access)==ALLOWED and len(split.access)==len(ALLOWED),"Split access audit")
        for arr in totals.values():
            arr /= 5
        tables = summarize(totals)
        tables["t1_calibration_check"]=cal_rows
        validate(tables)
        replay = verify_cal_counts(cal_rows)
        decision = classify(tables)
        summary = report(decision,tables)
        summary += (f"\nOf {replay['verified_fp_counts']} original thresholds, {replay['exact']} reproduced exactly. "
                    f"Maximum absolute discrepancy was {replay['max_abs_error']:.3g}. All original calibration FP "
                    "counts matched using recalculated thresholds. Strict exceedance was unchanged. "
                    "The audit records boundary effects from applying archived floats directly.\n")
        summary += ("\nBootstrap scope matters here. Single-class draws make at least one rate undefined. "
                    "The same seeded stream continued until each fold had 1,000 two-class draws shared "
                    "across all models. Rejections per fold were "+
                    ", ".join(str(r["rejected_no_negatives"]+r["rejected_no_positives"]) for r in draws)+
                    ". Only five or six clusters contain Near-Crash in folds 1–4. FPR uncertainty "
                    "is sensitive to this concentration.\n")
        check(digest(Path(__file__))==source, "Code changed during run")
        check(authenticate()[1]==before,"Input drift")
        OUT.mkdir()
        for name,rows in tables.items():
            with (OUT/(name+".csv")).open("x",newline="") as stream:
                writer = csv.DictWriter(stream,list(rows[0]),lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
        with (OUT/"T1_DIAGNOSTIC_SUMMARY.md").open("x") as stream:
            stream.write(summary)
        after=snapshot()
        check(after==before,"Protected report mutation")
        audit = dict(scope="Exploratory development diagnostic only. No independent validation.",
                     branch=decision["branch"],rules=RULES,results=decision,script_sha256=source,
                     archive_bytes=pf.ZIP.stat().st_size,archive_sha256=pf.ZIP_SHA,split_sha256=pf.SPLIT_SHA,
                     manifest_sha256={str(path.relative_to(ROOT)):pin for path,pin in PINS.items()},
                     verified_members_before_unpickle=[32,11,15],verified_after=True,
                     versions=versions,threads={k:os.environ[k] for k in THREAD_VARS},
                     before=before,after=after,legacy_count=49,paa_count=16,unchanged=before==after,
                     split_keys_read=split.access,test_indices_accessed=False,calibration_only=True,
                     augmentation_order_matches=len(locks),seed_plus_fold=dict(fit=42,train_noise=5000,
                     blur_occlusion=6000,tune_noise=1000,cal_shifted=2000,bootstrap=4000),
                     shuffle_seeds=SEEDS,draws=draws,bootstrap_repeats=1000,
                     bootstrap="Cluster percentile intervals of equal fold means, fixed thresholds. "
                     "Reject one-class replicates and continue same RNG stream. Counts ordered [negative,positive].",
                     prior_interruption="First replay stopped for M4 float roundoff. Second attempt stopped "
                     "on an undefined single-class bootstrap rate in fold 2. No performance-based changes.",
                     intermediate_locks_reproduced=existing,
                     counts={key:len(rows) for key,rows in tables.items()},cal_checks=len(cal_rows),
                     over_budget=sum(r["over_budget"] for r in cal_rows),
                     locked_threshold_replay=replay,
                     implementation_note="Initial attempt stopped before tune scoring at an exact M4 float "
                     "comparison on cal. Verified all digests and original FP counts. T1 uses the specified "
                     "calibration functions on the current scores, retaining all design rules.")
        save_json(OUT/"t1_audit.json",audit)
        hashes = {p.name:digest(p) for p in sorted(OUT.iterdir()) if p.name!="evidence.sha256"}
        with (OUT/"evidence.sha256").open("x") as stream:
            for name,h in hashes.items():
                stream.write(f"{h}  {name}\n")
        check(all(digest(OUT/k)==h for k,h in hashes.items()),"Output drift")
        print(audit["counts"],"Branch",decision["branch"],flush=True)
    finally:
        check(before==snapshot(),"Protected reports changed during T1")


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
