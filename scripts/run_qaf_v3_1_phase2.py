"""One authorized Phase 2 pass. A pre-existing marker permits reporting only."""
import argparse
import csv
from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
from itertools import product
import json
import os
import pickle

import numpy as np
from threadpoolctl import threadpool_limits

import check_qaf_v3_1 as verify
from check_qaf_v3_1 import (AUDIT, BASE, CACHE, EVIDENCE, MANIFEST, MARKER, OUT, P2, PRED,
                            B, B1, M1, M4, M6, NO_QI, NO_AUG, METRICS, check, digest)
from qaf_sv import eval as ev, preflight_v3_1 as pf, v3_1 as v, v22

ORDER = OUT/"run_order.txt"
PACK = CACHE.parent/"synshrp2_features_pack.zip"
SEAL = CACHE/"predictions.sha256"
COLUMNS = tuple(product(v.PROTOCOLS, ev.ALPHAS))
GRID = tuple(product(v.data.MODES, range(5), ev.SCENARIOS))
NULL = (M6, NO_QI, B1)


def integrity():
    try:
        check(PACK.stat().st_size == 115437356 and digest(PACK) == verify.ARCHIVE, "Pack")
        check(digest(EVIDENCE) == verify.ORIGINAL, "Phase 1 evidence digest")
        verify.verify_hashes(EVIDENCE)
        a = json.loads(AUDIT.read_text())
        verify.verify(a, opened=MARKER.exists())
        check(a["status"] == verify.HOLD and a["gate_a"] == "PASS", "Gate A")
        return a, verify.protected()
    except (Exception, SystemExit) as exc:
        raise SystemExit("BLOCKED_PHASE1_HASH_MISMATCH") from exc


def load_locks(design):
    check(all(version(k) == value for k, value in design["versions"].items()), "Environment changed")
    check(list(v.MODELS) == design["models"] and v.data.MODES == design["modes"]
          and v.PROTOCOLS == design["protocols"] and list(ev.ALPHAS) == design["alphas"]
          and list(ev.SCENARIOS) == design["gate_b"]["scenarios"], "Evaluation grid changed")
    locked = {}
    for mode, fold in product(design["modes"], design["folds"]):
        path = CACHE/mode/str(fold)
        config = json.loads((path/"config.json").read_text())
        with (path/"models.pkl").open("rb") as f:
            pilot = pickle.load(f)
        r = config["router"]
        check(json.loads(json.dumps(pilot.config)) == config and
              pilot.router == v.Router(r["tau_trigger"], (r["exposure_cut"], r["contrast_cut"]),
                                       r["tau_ood_shared"]), "Checkpoint/router disagreement")
        limits = json.loads((path/"thresholds.json").read_text())
        thresholds = {k: [float(limits[p][k][str(a)]) for p, a in COLUMNS] for k in v.MODELS}
        locked[mode, fold] = pilot, thresholds
    return locked


def controls(g, scenario):
    cfg = g["shuffle"]
    if scenario in cfg["scenarios"]:
        yield from product(cfg["derangement"], cfg["seeds"])


def collect(arrays, output, models, thresholds, prefix=""):
    check(np.array_equal(output[M6][1], output[NO_QI][1]), "Shared router changed")
    for k in models:
        prob, state = output[k]
        key = prefix+k
        arrays[key] = prob
        arrays[key+"_alarms"] = np.stack([ev.alarms(prob, state, ti, t) for ti, t in
                                          zip(thresholds[M1], thresholds[k], strict=True)])
        if state is not None and not prefix:
            arrays[key+"_state"] = state


def filename(mode, fold, scenario):
    return PRED/f"{mode}-{fold}-{scenario}.npz"


def infer(design, locked, inputs, split):
    y, raw, vision = inputs
    g = design["gate_b"]
    check(not PRED.exists() and not SEAL.exists(), "Unmarked prior predictions")
    with MARKER.open("x") as f:
        f.write("GO_TEST QAF-SV v3.1 single pass "+datetime.now(timezone.utc).isoformat()+"\n")
        f.flush()
        os.fsync(f.fileno())
    PRED.mkdir(mode=0o700)
    for mode, fold, scenario in GRID:
        idx = split[f"{fold}_test"]
        truth = y[idx]
        batch = v22.batch(raw, vision, idx, mode, scenario, design["seed_plus_fold"]["future_shift"]+fold)
        pilot, limits = locked[mode, fold]
        arrays = dict(y=truth, groups=split["groups"][idx])
        collect(arrays, pilot.score(batch), v.MODELS, limits)
        for how, seed in controls(g, scenario):
            perm = ev.shuffle(truth, how == "within_class", seed)
            check(np.all(perm != np.arange(len(idx))) and np.array_equal(np.sort(perm), np.arange(len(idx)))
                  and (how == "global" or np.array_equal(truth[perm], truth)), "Invalid derangement")
            collect(arrays, pilot.score(batch.shuffle(perm)), NULL, limits, f"{how}_{seed}_")
        with filename(mode, fold, scenario).open("xb") as f:
            np.savez(f, **arrays)
    with SEAL.open("x") as stream:
        for path, sha in verify.files(PRED).items():
            stream.write(f"{sha}  {path}\n")


def prediction_hashes():
    check(SEAL.is_file() and MARKER.is_file(), "No sealed predictions. Inference is disabled.")
    actual = verify.files(PRED)
    check(set(actual) == {filename(*key).name for key in GRID}
          and SEAL.read_text() == "".join(f"{sha}  {p}\n" for p, sha in actual.items()),
          "Incomplete prediction cache. Inference is disabled.")
    return actual


def weights(groups, fold, repeats):
    # Same cluster order, seed and multinomial sampling as results.cluster_weights.
    unique, inv = np.unique(groups, return_inverse=True)
    n = len(unique)
    draws = np.random.default_rng(4000+fold).multinomial(n, np.full(n, 1/n), size=repeats)
    return np.vstack([np.ones(len(groups), dtype=np.int32), draws[:, inv].astype(np.int32)])


def metrics(y, prob, alarms, w):
    # Row zero is the original fold. AP groups tied scores before computing precision.
    ap = ev.bootstrap_metrics(y, prob, {}, w)["AP"]
    rates = []
    for label in (1, 0):
        mask = y == label
        count = w[:, mask].astype(float)
        rates.append((count @ alarms[:, mask].T) / count.sum(axis=1, keepdims=True))
    result = np.stack([*rates, np.broadcast_to(ap[:, None], rates[0].shape)], axis=-1)
    check(np.isfinite(result).all(), "Undefined metric")
    return result


def routing(z, mode, fold, scenario):
    state = z[M6+"_state"]
    shared = int(np.count_nonzero(state != z[NO_QI+"_state"]))
    check(shared == 0, "Inconsistent router")
    i = COLUMNS.index(("cal_clean", .02))
    for k in v.ROUTED:
        s = z[k+"_state"]
        diff = z[k+"_alarms"] != z[M1+"_alarms"]
        yield dict(mode=mode, fold=fold, scenario=scenario, model=k, n=len(s),
                   branch0=int(sum(s == 0)), branch1=int(sum(s == 1)), branch2=int(sum(s == 2)),
                   shared_mismatch=shared, imu_branch_mismatches=int(diff[:, s != 2].sum()),
                   cal_clean_02_vs_m1_mismatch=int(diff[i].sum()))


def aggregate(design):
    g = design["gate_b"]
    totals, routes, draws = {}, [], {}
    for fold in design["folds"]:
        w = None
        for mode, scenario in product(design["modes"], g["scenarios"]):
            with np.load(filename(mode, fold, scenario), allow_pickle=False) as f:
                z = dict(f)
            if w is None:
                y, groups = z["y"], z["groups"]
                w = weights(groups, fold, g["bootstrap"]["repeats"])
                draws[fold] = dict(clusters=len(np.unique(groups)), events=len(y),
                                   weight_sha256=sha256(w[1:].tobytes()).hexdigest())
            check(np.array_equal(groups, z["groups"]) and np.array_equal(y, z["y"]), "Fold order changed")
            routes.extend(routing(z, mode, fold, scenario))
            for how, seed in [("", 0), *controls(g, scenario)]:
                for k in (NULL if how else v.MODELS):
                    key = (mode, scenario, k, how, seed)
                    col = f"{how}_{seed}_{k}" if how else k
                    value = metrics(y, z[col], z[col+"_alarms"], w)
                    if fold == 0:
                        totals[key] = value
                    else:
                        totals[key] += value
    for a in totals.values():
        a /= len(design["folds"])
    return totals, routes, draws


def contrast(a, b, left, right):
    delta = a-b
    low, high = np.percentile(delta[1:], [2.5, 97.5], axis=0)
    row = {}
    for i, m in enumerate(METRICS):
        row[left+"_"+m], row[right+"_"+m] = float(a[0,i]), float(b[0,i])
        row["delta_"+m] = float(delta[0,i])
        row["delta_"+m+"_low"], row["delta_"+m+"_high"] = float(low[i]), float(high[i])
    return row


def tabulate(design, totals, routes):
    g = design["gate_b"]
    means, pairs, shuffle = [], [], []
    for mode, s in product(design["modes"], g["scenarios"]):
        for j, (p, alpha) in enumerate(COLUMNS):
            ctx = dict(mode=mode, scenario=s, protocol=p, alpha=alpha)
            cand = totals[mode, s, M6, "", 0][:, j]
            for k in v.MODELS:
                real = totals[mode, s, k, "", 0][:, j]
                means.append(dict(**ctx, model=k, **dict(zip(METRICS, map(float, real[0])))))
                if k != M6:
                    pairs.append(dict(**ctx, candidate=M6, comparator=k,
                                      **contrast(cand, real, "candidate", "comparator")))
                if k in NULL and s in g["shuffle"]["scenarios"]:
                    for how in g["shuffle"]["derangement"]:
                        samples = {seed: totals[mode, s, k, how, seed][:, j] for seed in g["shuffle"]["seeds"]}
                        samples["mean"] = np.mean(list(samples.values()), axis=0)
                        for seed, other in samples.items():
                            shuffle.append(dict(**ctx, model=k, how=how, seed=seed,
                                                **contrast(real, other, "matched", "shuffled")))
    return dict(means=means, paired_ci=pairs, routing_test=routes, video_shuffle=shuffle)


def report(t, gates, phase1):
    def status(key):
        return "PASS" if gates[key] else "FAIL"

    def ci(r, metric):
        return (f"{100*r['delta_'+metric]:+.3f} "
                f"[{100*r['delta_'+metric+'_low']:+.3f}, {100*r['delta_'+metric+'_high']:+.3f}]")

    def point(r, group):
        return " / ".join(f"{100*r[group+'_'+m]:.3f}" for m in METRICS)

    def primary(r):
        return (r["mode"] == B and r["alpha"] == .02 and
                r["protocol"] == ("cal_shifted" if r["scenario"] == "imu_degraded" else "cal_clean"))

    pairs = {(r["scenario"], r["comparator"]):r for r in t["paired_ci"] if primary(r)}
    replay = phase1["replay"]
    lines = [
        "# QAF-SV v3.1 · Locked test evaluation",
        "",
        "This internal exploratory analysis uses the same 6,528 SynSHRP2 events as earlier designs. "
        "The tune diagnostic motivated jitter selection. Independent validation remains outstanding. "
        "**M1 remains the default. PDF v1 remains on HOLD.** The original v3 confounding block stands.",
        "",
        "## Decisions",
        "",
        "| Gate | Prespecified comparison or check | Verdict |",
        "|---|---|---|",
        f"| A | Jitter replay 5/5, {phase1['tests']['run']} tests, 600 real calibration checks, "
        "zero FP budget or IMU decision violations, 240 outage checks | PASS |",
        f"| B primary | Marginal value of jitter vs M6_no_qI | {status('primary')} |",
        f"| B co-primary 1 | Degraded IMU vs both M1 and M4 | {status('co_primary_1')} |",
        f"| B co-primary 2 | Camera dropout equality and occlusion vs B1 | {status('co_primary_2')} |",
        f"| B non-inferiority | Both clean and blur vs M1 | {status('non_inferiority')} |",
        "",
        f"Gate A had maximum clean class gap {max(r['gap'] for r in replay):.6f} and "
        f"minimum separation {min(r['sep'] for r in replay):.6f}. "
        "All 60 matched routing comparisons were identical for M6 and M6_no_qI.",
        "",
        "All decision tables use Mode B at nominal 2%. Realized FPR is shown. "
        "Points show recall / FPR / average precision (AP) in percent. Differences are percentage "
        "points with paired 95% intervals. Decisions use unrounded values. M6 means M6_QREF_jitter.",
        "",
        "## Degraded IMU · cal_shifted",
        "",
        "Each superiority claim requires a positive recall lower bound, FPR increase at most "
        "0.25 points and M6 FPR at most 2.50%. B1 provides context. The two additional "
        "ablations have no pass criterion.",
    ]

    def comparisons(rows):
        lines.extend(["", "| Scenario | Comparator | M6 (%) | Comparator (%) | Δ recall | Δ FPR | Δ AP | Verdict |",
                      "|---|---|---|---|---|---|---|---|"])
        for s, k, label in rows:
            r = pairs[s,k]
            lines.append(f"| {s} | {k} | {point(r,'candidate')} | {point(r,'comparator')} | "
                         f"{ci(r,'recall')} | {ci(r,'fpr')} | {ci(r,'ap')} | {label} |")

    comparisons([("imu_degraded", k, label) for k, label in (
        (NO_QI, status("primary")), (M1, status("vs_M1")), (M4, status("vs_M4")),
        (B1, "Context"), (v.NO_OOD, "Ablation"), (NO_AUG, "Ablation"))])
    lines.extend(["", "## Camera loss and visual corruption · cal_clean", "",
                  "| Dropout model | Decisions different from M1 | Events | Verdict |", "|---|---:|---:|---|"])
    for k in (M6, NO_QI):
        rr = [r for r in t["routing_test"] if r["mode"] == B and r["model"] == k
              and r["scenario"] == "cam_dropout"]
        errors = sum(r["cal_clean_02_vs_m1_mismatch"] for r in rr)
        lines.append(f"| {k} | {errors} | {sum(r['n'] for r in rr)} | {status('dropout_'+k)} |")
    lines.extend(["", "Dropout requires exact event-level agreement for both models. Occlusion requires "
                  "strictly lower FPR, recall loss at most 2 points and AP at least equal to B1. "
                  "For clean and blur the recall and AP lower bounds must each reach −0.5 points "
                  "and the FPR increase must be at most 0.25 points."])
    comparisons([(s, k, status(s)) for s,k in (("occlusion", B1), ("clean", M1), ("blur", M1))])
    lines.extend(["", "## Video shuffle · descriptive only", "",
                  "Matched minus shuffled, averaging seeds 42, 43 and 44 within each bootstrap replicate. "
                  "Clean uses cal_clean and degraded IMU uses cal_shifted. Global shuffling breaks label "
                  "alignment too. Within-class shuffling preserves labels. Neither control determines a gate.",
                  "", "| Scenario | Shuffle | Model | Matched (%) | Shuffled (%) | Δ recall | Δ FPR | Δ AP |",
                  "|---|---|---|---|---|---|---|---|"])
    for r in t["video_shuffle"]:
        if primary(r) and r["seed"] == "mean":
            lines.append(f"| {r['scenario']} | {r['how']} | {r['model']} | {point(r,'matched')} | "
                         f"{point(r,'shuffled')} | {ci(r,'recall')} | {ci(r,'fpr')} | {ci(r,'ap')} |")
    lines.extend(["", "## Scope and reproducibility", "",
                  "One authorized pass used the ten locked model configurations, original routing, "
                  "temperatures and calibration thresholds. No fitting or recalibration occurred. "
                  "All six scenarios, both protocols and nominal 1%, 2% and 5% are separate in "
                  "[means.csv](means.csv) and [paired_ci.csv](paired_ci.csv). AP uses continuous "
                  "event scores. Recall and FPR use strict branch-specific alarms. "
                  "[routing_test.csv](routing_test.csv) gives fold counts. "
                  "[video_shuffle.csv](video_shuffle.csv) includes each seed and its three-seed summary.",
                  "",
                  "Each fold has equal weight. The 1,000 paired bootstrap draws resample scene clusters "
                  "with replacement within folds using seed 4000 + fold. Each draw is shared across "
                  "models, modes and controls. Intervals use the 2.5th and 97.5th percentiles "
                  "of the five-fold mean difference with thresholds fixed.",
                  "",
                  "Mode B uses Prior, Start, Impact and End. Mode A keeps Prior and Start. Both use "
                  "the full IMU window. The retrospective jitter proxy covers −2,000 to −500 ms. "
                  "Simulated noise provides no evidence about stuck sensors or live early warning. "
                  "Similarity clusters cannot guarantee driver independence.",
                  "",
                  "The [Phase 1 record](PHASE1_SUMMARY.md) describes the earlier hold. "
                  "[Phase 2 audit](phase2_audit.json) records GO_TEST and integrity checks. "
                  "Verify locally with `python -B scripts/check_qaf_v3_1.py`. Private predictions "
                  "remain in the ignored cache. Public tables contain aggregates only.",
                  "",
                  "Data from Shi et al., [SynSHRP2 v3](https://doi.org/10.15787/VTT1/FOZRSM), "
                  "VTTI, CC BY 4.0."])
    return "\n".join(lines)+"\n"


def package(phase1, before, design, pred, tables, draws):
    gates = verify.validate_tables(tables, design)
    body = report(tables, gates, phase1)
    audit = dict(authorization="GO_TEST", test_opened=True, inference_passes=1,
                 test_degradation_seed="3000+fold", archive_sha256=verify.ARCHIVE,
                 original_manifest_sha256=digest(MANIFEST), split_sha256=digest(CACHE/"split.npz"),
                 marker_sha256=digest(MARKER), prediction_digests=pred, bootstrap=draws,
                 phase1_evidence=EVIDENCE.read_text(), phase1_order_bytes=ORDER.stat().st_size,
                 before=before, gate_a="PASS", gate_b_preregistered=design["gate_b"], gate_b=gates,
                 shared_router_checks=len(GRID), shared_router_mismatches=0,
                 default_model=M1, pdf_v1="HOLD", exploratory=True,
                 counts={k:len(t) for k,t in tables.items()})
    check(integrity()[1] == before and prediction_hashes() == pred, "Inputs changed")
    audit["source_sha256"] = {str(path.relative_to(BASE)): digest(path) for path in
        [BASE/"scripts"/name for name in ("run_qaf_v3_1_phase2.py", "check_qaf_v3_1.py")] +
        [BASE/"src/qaf_sv"/name for name in ("v3_1.py", "v22.py", "eval.py", "preflight_v3_1.py",
                                              "vision_models.py", "imu_models.py", "data.py", "fusion.py")]}
    for key, rows in tables.items():
        with (OUT/(key+".csv")).open("x", newline="") as stream:
            writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    with (OUT/"README.md").open("x") as stream:
        stream.write(body)
    with ORDER.open("a") as f:
        f.write("\nPhase 2 · GO_TEST authorized. Verified immutable manifests and snapshots.\n"
                "Loaded ten locked fold/mode bundles. Exclusive marker created before inference.\n"
                "One pass saved 60 matched prediction files with embedded shuffle controls.\n"
                "Paired cluster bootstrap and prespecified Gate B decisions computed from cache.\n"
                "Protected records compared. No refit, retuning or recalibration. M1 default. PDF v1 HOLD.\n")
    audit["after"] = verify.protected()
    check(audit["after"] == before, "Protected reports changed")
    with P2.open("x") as stream:
        json.dump(audit, stream, indent=2, allow_nan=False)
        stream.write("\n")
    EVIDENCE.write_text("".join(f"{sha}  {p}\n" for p, sha in verify.files(OUT, EVIDENCE).items()))
    verify.verify_phase2()
    print(body.split("## Scope")[0], flush=True)
    print("Sealed and verified", audit["counts"], "protected", len(before))


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--go-test", action="store_true")
    args = parser.parse_args()
    os.chdir(BASE)
    if P2.exists():
        verify.verify_phase2()
        print("Already sealed. No inference.")
        return
    phase1, before = integrity()
    design = json.loads((CACHE/"design.json").read_text())
    if not MARKER.exists():
        check(args.go_test, "Explicit GO_TEST required")
        locked = load_locks(design)
        inputs = pf.load()
        with np.load(CACHE/"split.npz", allow_pickle=False) as split:
            infer(design, locked, inputs, split)
        del inputs, locked
    pred = prediction_hashes()
    totals, routes, draws = aggregate(design)
    tables = tabulate(design, totals, routes)
    package(phase1, before, design, pred, tables, draws)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
