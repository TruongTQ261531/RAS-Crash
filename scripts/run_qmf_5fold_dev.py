"""Option A. Run once from the locked repository root with explicit dev authorization."""
import os
import sys
from pathlib import Path

for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[key] = "1"
os.environ["CUDA_VISIBLE_DEVICES"] = ""
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

import csv
import hashlib
import json
import math
import subprocess
from importlib.metadata import version
from time import perf_counter

import numpy as np
import torch
from sklearn.metrics import average_precision_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from qaf_sv import data, eval as ev, imu_models as im, preflight_v3_1 as pf
from qaf_sv import v22, v3_1 as v, vision_models as vm
from scripts import run_t1_aug_controls as t1

OUT = Path("reports/qaf_sv_qmf_5fold_dev")
PRE = Path("reports/qaf_sv_qmf_preflight/preflight_audit.json")
T1 = Path("reports/qaf_sv_t1_aug_diag")
MODEL = Path("src/qaf_sv/qmf_adapted.py")
PIN = "37ab5815060025221e179dd050d13914f35775ac4ceceae0ba34b7f10c4e83c5"
MODE = "post_event_verification"
DEG = "imu_degraded"
PARTS = ("train", "cal", "tune")
METRICS = ("recall", "ap", "fpr")
REFS = {"M1_aug": t1.MA, "B1_aug": t1.BA, "M6": v.M6}
SEEDS = (42, 43, 44)


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def snapshot(paths):
    return {p: digest(p) if Path(p).is_file() else None for p in paths}


def references():
    with (T1 / "t1_means_tune.csv").open() as handle:
        rows = list(csv.DictReader(handle))
    result = {}
    for s in ev.SCENARIOS:
        for protocol in v.PROTOCOLS:
            values = {}
            for label, model in REFS.items():
                row, = [r for r in rows if r["partition"] == "tune" and r["mode"] == MODE
                        and r["scenario"] == s and r["protocol"] == protocol
                        and float(r["alpha"]) == .02 and r["model"] == model]
                values.update({label+"_"+m: float(row[m]) for m in METRICS})
            check(all(map(math.isfinite, values.values())), "Missing historical value")
            result[s, protocol] = values
    return result


def prepare(a):
    start = perf_counter()
    a["source_zip_sha256"] = digest(pf.ZIP)
    check(a["source_zip_sha256"] == pf.ZIP_SHA, "ZIP hash")
    a["split_sha256"] = digest(pf.SPLIT)
    check(a["split_sha256"] == pf.SPLIT_SHA, "Split hash")
    t1.manifest(T1 / "evidence.sha256",
                "c7b83cbf53eacd9a0f2ccf995e442dbb78778c3eea02646fc13a88f7fb7caf20")
    ref = json.loads((T1 / "t1_audit.json").read_text())
    check(ref["archive_sha256"] == pf.ZIP_SHA and ref["split_sha256"] == pf.SPLIT_SHA,
          "T1 inputs")
    for lib, ver in ref["versions"].items():
        check(version(lib) == ver, lib)
    a["versions"] = dict(ref["versions"], torch=torch.__version__)
    refs = references()
    y, x, vision = pf.load()
    a["source_zip_loaded_at_prep"] = True
    a["shared_prep_seconds"] = perf_counter() - start
    folds = []
    with np.load(pf.SPLIT, allow_pickle=False) as source:
        for f in range(5):
            start = perf_counter()
            def read(key):
                if key not in {"groups", *(f"{f}_{p}" for p in PARTS)}:
                    raise PermissionError(key)
                a["split_keys_read"].append(key)
                return source[key]

            groups = read("groups")
            draw = ref["draws"][f]
            parts = {}
            for name in PARTS:
                ids = read(f"{f}_{name}")
                check(ids.ndim == 1 and len(ids) == len(np.unique(ids)) == draw["n_"+name]
                      and ids.min() >= 0 and ids.max() < len(y), "Invalid indices")
                if name == "tune":
                    check(hashlib.sha256(ids.tobytes()).hexdigest() == draw["tune_order_sha256"],
                          "T1 order mismatch")
                subset = {k: vision[k][ids] for s in data.VARIANTS for k in (s, s+"_quality")}
                parts[name] = (ids, groups[ids], y[ids], x[ids], subset)
            data.check_splits(*(np.unique(p[1]) for p in parts.values()))
            g, counts = np.unique(parts["tune"][1], return_counts=True)
            check((counts.max() == 574) == (f > 0), "Cluster layout")
            if f == 1:
                mega = g[counts.argmax()]
            if f > 1:
                check(g[counts.argmax()] == mega, "Different large cluster")
            folds.append((parts, perf_counter()-start))
    check(a["split_keys_read"] == [k for f in range(5)
          for k in ("groups", *(f"{f}_{p}" for p in PARTS))], "Unexpected access")
    return folds, refs


class Features:
    scale = v.LockedModels.scale

    def __init__(self, clean):
        self.channels = StandardScaler().fit(clean.x.reshape(-1, 8))
        self.tabular = StandardScaler().fit(im.statistics(self.scale(clean.x)))
        self.camera = vm.TemporalVision(clean.frames)

    def __call__(self, b):
        stats = self.tabular.transform(im.statistics(self.scale(b.x)))
        vis = self.camera.project(b.frames).mean(axis=1)
        if b.dropout:
            vis.fill(0)
        check(stats.shape == vis.shape == (len(b.x), 64), "Input width")
        return tuple(torch.tensor(z, dtype=torch.float32) for z in (stats, vis))


def fit(inputs, y, seed):
    from qaf_sv.qmf_adapted import QMFAdapted
    torch.manual_seed(seed)
    model = QMFAdapted(len(y))
    opt = torch.optim.Adam(model.parameters(), lr=.001)
    for _ in range(10):
        for ids in torch.randperm(len(y)).split(256):
            opt.zero_grad()
            loss, _ = model.objective(inputs[0][ids], inputs[1][ids], y[ids],
                                      split="train", ids=ids)
            check(torch.isfinite(loss), "Invalid objective")
            loss.backward()
            opt.step()
    check((model.history.counts == 10).all(), "Training coverage")
    return model.eval()


def calibration(y, p):
    neg = np.sort(p[y == 0])
    n = len(neg)
    check(n > 0, "No calibration negatives")
    k = math.ceil((n+1)*.98)
    m = max(0, n-k)
    tau = float(neg[k-1]) if k <= n else math.inf
    fp = int((neg > tau).sum())
    check(fp <= m and tau == ev.calibrate(y, p)[.02], "Calibration gate")
    return dict(n=n, k=k, m=m, tau=tau, fp=fp, passed=True)


def metrics(y, p, tau):
    return dict(recall=float((p[y == 1] > tau).mean()), ap=float(average_precision_score(y, p)),
                fpr=float((p[y == 0] > tau).mean()))


def run_fold(f, parts, prep_seconds):
    start = perf_counter()
    ids, _, labels, x, vision = parts["train"]
    seeds = dict(model=42+f, corruption=5000+f, partition=6000+f, tune=1000+f, cal=2000+f)
    plan, batches = v.augment(x, vision, np.arange(len(ids)), MODE, f)
    blur, occ = np.array_split(np.random.default_rng(6000+f).permutation(ids), 2)
    expected = dict(clean=ids, imu_degraded=ids, blur=blur, occlusion=occ)
    check(list(plan) == list(expected) and all(np.array_equal(ids[i], expected[k])
          for k, i in plan.items()), "T1 plan")
    transform = Features(batches[0])
    inputs = tuple(torch.cat(z) for z in zip(*(transform(b) for b in batches)))
    y = torch.tensor(labels[np.concatenate(list(plan.values()))], dtype=torch.long)
    info = dict(fold=f, seeds=seeds, n_aug=len(y), order_sha256={
        k: hashlib.sha256(arr.tobytes()).hexdigest() for k, arr in expected.items()})
    info["preparation_seconds"] = prep_seconds + perf_counter()-start
    start = perf_counter()
    model = fit(inputs, y, seeds["model"])
    info["training_seconds"] = perf_counter()-start

    def batch(name, scenario):
        _, _, truth, raw, vis = parts[name]
        return v22.batch(raw, vis, np.arange(len(truth)), MODE, scenario, seeds[name])

    @torch.no_grad()
    def score(b):
        logits = model(*transform(b))[2]
        p = logits.softmax(-1)[:, 1].numpy()
        check(np.isfinite(p).all(), "Nonfinite score")
        return p

    start = perf_counter()
    cal = []
    for protocol, scenario in v.PROTOCOLS.items():
        p = score(batch("cal", scenario))
        cal.append(dict(fold=f, protocol=protocol, alpha=.02, **calibration(parts["cal"][2], p)))
    info["calibration_seconds"] = perf_counter()-start
    start = perf_counter()
    truth = parts["tune"][2]
    rows, shuffled = [], []
    for s in ev.SCENARIOS:
        b = batch("tune", s)
        p = score(b)
        for c in cal:
            rows.append(dict(fold=f, scenario=s, protocol=c["protocol"], alpha=.02,
                             tau=c["tau"], **metrics(truth, p, c["tau"])))
        if s == DEG:
            for seed in SEEDS:
                perm = ev.shuffle(truth, True, seed)
                check(np.array_equal(truth[perm], truth) and len(np.unique(perm)) == len(truth)
                      and np.all(perm != np.arange(len(truth))), "Not a derangement")
                flipped = score(b.shuffle(perm))
                for c in cal:
                    shuffled.append(dict(fold=f, seed=seed, protocol=c["protocol"], tau=c["tau"],
                                         fixed_points=0, **metrics(truth, flipped, c["tau"])))
    info["evaluation_seconds"] = perf_counter()-start
    return info, cal, rows, shuffled


def mean(rows):
    return {m: float(np.mean([r[m] for r in rows])) for m in METRICS}


def save(name, rows):
    with (OUT / (name+".csv")).open("w", newline="") as handle:
        writer = csv.DictWriter(handle, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def summarize(a, refs, cal, rows, shuffled):
    summary, sensitivity = [], []
    for (s, protocol), historic in refs.items():
        subset = [r for r in rows if r["scenario"] == s and r["protocol"] == protocol]
        check([r["fold"] for r in subset] == list(range(5)), "Incomplete folds")
        context = dict(scenario=s, protocol=protocol, alpha=.02)
        summary.append(dict(**context, **mean(subset), **historic))
        for label, group in (("0", subset[:1]), ("1-4", subset[1:])):
            sensitivity.append(dict(**context, folds=label, **mean(group)))
    extra = []
    for protocol in v.PROTOCOLS:
        for fold in (*range(5), "mean"):
            for seed in (*SEEDS, "mean"):
                if fold != "mean" and seed != "mean":
                    continue
                sub = [r for r in shuffled if r["protocol"] == protocol
                       and fold in ("mean", r["fold"]) and seed in ("mean", r["seed"])]
                extra.append(dict(fold=fold, seed=seed, protocol=protocol, fixed_points=0,
                                  tau="" if fold == "mean" else sub[0]["tau"], **mean(sub)))
    save("fold_metrics_tune", rows)
    save("summary_means_tune", summary)
    save("calibration_check", cal)
    save("video_shuffle_tune", shuffled+extra)
    save("megacluster_sensitivity", sensitivity)
    primary, = [r for r in summary if r["scenario"] == DEG and r["protocol"] == "cal_shifted"]
    a["primary"] = primary
    gates = dict(recall=primary["recall"] >= primary["M1_aug_recall"],
                 realized_fpr=primary["fpr"] <= .025,
                 excess_fpr=primary["fpr"]-primary["M1_aug_fpr"] <= .0025)
    a["gates"] = gates
    a["DEV_VERDICT"] = "WORTH_FURTHER_STUDY" if all(gates.values()) else "STOP_DO_NOT_INVEST"
    lines = ["# QMF-adapted | Mode B exploratory tune", "", a["DEV_VERDICT"], "",
             "Option A uses one configuration without selection or early stopping. "
             "This decision concerns further investment only. It establishes no winner. "
             "Existing tune bias persists. Historical T1 means used different selection "
             "protocols and support no paired intervals.", "",
             "Five-fold arithmetic means at nominal 2% FPR. The FP budget applies only "
             "on cal. All ten calibration checks passed.", "",
             "|Scenario|Calibration|Recall|AP|Realized FPR|", "|---|---|---:|---:|---:|"]
    def line(r, label):
        return f"|{label}|{r['protocol']}|" + "|".join(f"{r[m]:.4%}" for m in METRICS)+"|"
    lines.extend(line(r, r["scenario"]) for r in summary)
    lines += ["", "Primary slice under degraded IMU and shifted calibration", "",
              "|Comparison|Calibration|Recall|AP|Realized FPR|", "|---|---|---:|---:|---:|"]
    lines.append(line(primary, "QMF-adapted"))
    for label in REFS:
        lines.append(line(dict(protocol="cal_shifted",
                               **{m: primary[label+"_"+m] for m in METRICS}), label+" (T1)"))
    lines.extend(line(r, "Fold "+r["folds"]) for r in sensitivity
                 if r["scenario"] == DEG and r["protocol"] == "cal_shifted")
    lines.extend(line(r, "Within-class shuffle, seed mean") for r in extra
                 if r["protocol"] == "cal_shifted" and r["seed"] == r["fold"] == "mean")
    lines += ["", f"Recall ≥ historical M1_aug {gates['recall']}. "
              f"FPR ≤ 2.50% {gates['realized_fpr']}. Excess FPR "
              f"{100*(primary['fpr']-primary['M1_aug_fpr']):+.4f} pp ≤ +0.25 pp "
              f"criterion passed = {gates['excess_fpr']}.", "",
              "Folds 1–4 share the 574-event cluster. The five folds are dependent. "
              "Shuffling used within-class derangements at seeds 42/43/44 and unchanged "
              "fold thresholds. See the CSVs for individual folds and full precision.", "",
              "M1_IMU_HistGB remains default. Test, TMC, router edits, paper and push remain on HOLD."]
    (OUT / "EXPLORATORY_SUMMARY.md").write_text("\n".join(lines)+"\n")


def main():
    check(Path.cwd() == ROOT, "Run at repository root")
    OUT.mkdir(exist_ok=False)
    pre = json.loads(PRE.read_text())
    before = snapshot(pre["protected_before"])
    a = dict(protected_before=before, qmf_sha256=digest(MODEL), script_sha256=digest(__file__),
             commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
             source_zip_loaded_at_prep=False, split_keys_read=[], test_accessed=False,
             test_inference_count=0, DEV_VERDICT="BLOCKED_DEV_INPUT", folds=[],
             model="QMF-adapted", mode=MODE, shuffle_seeds=SEEDS, threads=1,
             epochs=10, batch_size=256, lr=.001, optimizer="Adam", detach_fusion_weights=False,
             cam_dropout_policy="raw_zero_input", score="softmax(fused)[:,1]", alpha=.02,
             selection="Option A, no search", cal_budget_scope="cal only")
    try:
        check(a["commit"] == "83c21eaa6dbb3cb6949ae8b08f0039d97e02b720", "Base mismatch")
        subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "src/qaf_sv",
                        "scripts/run_t1_aug_controls.py"], check=True)
        check(pre["PREFLIGHT_VERDICT"] == "PASS_READY_FOR_REVIEW" and len(before) == 101
              and before == pre["protected_before"] == pre["protected_after"], "Protected files")
        check(a["qmf_sha256"] == PIN == pre["sources"][str(MODEL)], "Model hash")
        torch.set_num_threads(1)
        torch.set_num_interop_threads(1)
        with threadpool_limits(1):
            folds, refs = prepare(a)
            a["DEV_VERDICT"] = "FAIL_STOP"
            cal, rows, shuffle = [], [], []
            for f, (parts, seconds) in enumerate(folds):
                info, c, r, s = run_fold(f, parts, seconds)
                a["folds"].append(info)
                cal.extend(c)
                rows.extend(r)
                shuffle.extend(s)
                print("Completed fold", f, flush=True)
            summarize(a, refs, cal, rows, shuffle)
    except Exception as exc:
        a["blocker"] = repr(exc)
        raise
    finally:
        a["protected_after"] = snapshot(before)
        a["qmf_sha256_after"] = digest(MODEL)
        a["unchanged"] = before == a["protected_after"] and a["qmf_sha256_after"] == a["qmf_sha256"]
        a["test_accessed"] = any(k.endswith("_test") for k in a["split_keys_read"])
        if not a["unchanged"] or a["test_accessed"]:
            a["DEV_VERDICT"] = "FAIL_STOP"
        a["outputs"] = {p.name: digest(p) for p in OUT.iterdir() if p.name != "audit.json"}
        (OUT / "audit.json").write_text(json.dumps(a, indent=2)+"\n")
        check(a["unchanged"] and not a["test_accessed"], "Integrity failure")
    print(a["DEV_VERDICT"])


if __name__ == "__main__":
    main()
