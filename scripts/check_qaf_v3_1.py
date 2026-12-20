"""Check both phases offline without unpickling models or running inference."""
import argparse
import csv
from hashlib import file_digest, sha256
from itertools import product
import json
from math import ceil
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
OUT = BASE/"reports/qaf_sv_v3_1"
CACHE = BASE/"data_features/v3_1"
AUDIT = OUT/"audit.json"
EVIDENCE = OUT/"evidence.sha256"
MANIFEST = CACHE/"phase1_manifest.sha256"
SPLIT = "965bd8248d7c823ac0df1097acc91039352d3a09c5d8e2f0f149550f16648967"
ARCHIVE = "10a2904000f4348a665a6ede1aa05caf1bedfb9594b311f86846104261ecb929"
HOLD = "HOLD — Awaiting GO_TEST"
SHARED = ("M6_QREF_jitter", "M6_no_qI", "M6_no_aug")


def check(condition, reason):
    if not condition:
        raise SystemExit("BLOCKED: " + reason)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def files(root, exclude=None):
    return {str(p.relative_to(root)): digest(p) for p in sorted(root.rglob("*"))
            if p.is_file() and p != exclude}


def snapshot():
    return {str(p.relative_to(BASE)): digest(p)
            for name in ("lite", "v2", "v3")
            for p in sorted((BASE/"reports"/("qaf_sv_"+name)).rglob("*")) if p.is_file()}


MARKER = CACHE/"test.opened"
PRED = CACHE/"phase2_predictions"
P2 = OUT/"phase2_audit.json"
ORIGINAL = "f3f1d6f2c6349f9d7d7ddf9dbfc5a77638a9ea86a2c46ee2ed05fcd45dd30951"
PRIVATE = "0e4bb429158cd3be14a1e2b7df1a255c0b17c42c5412fa55ec3618c2f4141a3d"
B = "post_event_verification"
M6, NO_QI, NO_AUG = SHARED
M1, M4, B1 = "M1_IMU_HistGB", "M4_NaiveAvg", "B1_EarlyConcat"
METRICS = ("recall", "fpr", "ap")


def protected():
    paths = snapshot()
    for name in ("PHASE1_SUMMARY.md", "calibration.csv", "tune_diagnostics.csv"):
        paths[str((OUT/name).relative_to(BASE))] = digest(OUT/name)
    check(len(paths) == 40, "Protected file coverage")
    return paths


def verify_hashes(path, locked=False):
    records = path.read_text().splitlines()
    recorded = {name: sha for sha, name in (line.split("  ", 1) for line in records)}
    actual = files(path.parent, path) if not locked else {
        name: digest(path.parent/name) for name in recorded}
    check(len(records) == len(recorded) and recorded == actual,
          "Incomplete or invalid " + str(path))


def read_csv(name):
    with (OUT/name).open() as f:
        return list(csv.DictReader(f))


def verify(a, opened=False):
    check(MARKER.exists() == opened and a["test_opened"] is False, "Unexpected marker state")
    check(digest(MANIFEST) == PRIVATE, "Phase 1 digest")
    check(a["status"] == HOLD and a["gate_a"] == "PASS" or a["status"] == "LOCKED_PENDING_VERIFICATION",
          "Unexpected Phase 1 status")
    check(a["before"] == a["after"] == snapshot() and a["unchanged"], "Protected records")
    check(a["archive"]["sha256"] == ARCHIVE and a["archive"]["bytes"] == 115437356 and
          a["archive"]["verified_members"] == 4 and a["cluster_overlap"] == 0, "Preflight")
    check(a["split_sha256"] == digest(CACHE/"split.npz") == SPLIT, "Split digest")
    check(a["private_manifest_sha256"] == digest(MANIFEST), "Checkpoint manifest changed")
    verify_hashes(MANIFEST, locked=opened)
    check(a["tests"]["run"] >= 27 and all(a["tests"][k] == 0 for k in ("failures", "errors", "skipped")),
          "Gate A tests")
    check([r["fold"] for r in a["replay"]] == list(range(5)), "Replay coverage")
    for r in a["replay"]:
        check(max(r["gap_error"], r["sep_error"]) <= 1e-12 and r["order_verified"]
              and r["gap"] <= .05 and r["sep"] >= .15, "Jitter replay")
    design = json.loads((CACHE/"design.json").read_text())
    check(a["gate_b_preregistered"] == design["gate_b"], "Gate B lock")
    modes, folds, models = design["modes"], design["folds"], design["models"]
    check(len(modes) == 2 and len(models) == 10 and folds == list(range(5)), "Model grid")
    pair = list(product(modes, folds))
    routes = {(r["mode"], r["fold"]): r for r in a["routers"]}
    check(set(routes) == set(pair) and len(a["routers"]) == len(pair), "Router coverage")
    desired = {"split.npz", "design.json"}
    limits = {}
    for mode, f in pair:
        folder = CACHE/mode/str(f)
        desired.update(f"{mode}/{f}/{name}" for name in ("config.json", "models.pkl", "thresholds.json"))
        check((folder/"models.pkl").stat().st_size > 0, "Missing checkpoint")
        cfg = json.loads((folder/"config.json").read_text())
        limits[mode, f] = json.loads((folder/"thresholds.json").read_text())
        router = cfg["router"]
        check(routes[mode, f] == dict(mode=mode, fold=f, **router), "Router persistence")
        n = router["triggered_denominator"]
        check(0 < n <= router["full_tune_denominator"] and router["fallback_count"] <= .02*n,
              "Triggered clean fallback rate")
        check(cfg["heads"][SHARED[0]]["width"] == cfg["heads"][SHARED[1]]["width"]+1,
              "Ablation width")
        for k in SHARED:
            h = cfg["heads"][k]
            check(h["winner"] == design["tree_grid"][h["grid_ap"].index(max(h["grid_ap"]))],
                  "Tree selection")
    check({line.split("  ")[1] for line in MANIFEST.read_text().splitlines()} == desired,
          "Incomplete Phase 1 manifest")
    if not opened:
        check(set(files(CACHE, MANIFEST)) == desired, "Unexpected cache layout")
    tune = read_csv("tune_diagnostics.csv")
    check(len(tune) == len(pair)*len(models) and
          {(r["mode"], int(r["fold"]), r["model"]) for r in tune} == set(product(modes, folds, models))
          and all(r["partition"] == "mixed_tune_only_non_test" and 0 <= float(r["ap"]) <= 1 for r in tune),
          "Tune matrix")
    rows = read_csv("calibration.csv")
    keys = set(product(modes, folds, design["protocols"], models, design["alphas"]))
    stats = a["calibration"]
    check(len(keys) == len(rows) == stats["actual"] == stats["expected"], "Calibration coverage")
    check(stats["over_budget"] == stats["unequal_decision_checks"] == 0 and stats["min_forced_fallback"] > 0,
          "Calibration audit")
    paired = {}
    for r in rows:
        m, f, p, k, alpha = r["mode"], int(r["fold"]), r["protocol"], r["model"], float(r["alpha"])
        keys.remove((m, f, p, k, alpha))
        n = int(r["n0"])
        check(n == a["class_counts_near_crash_then_crash"][f]["cal"][0], "Negative count")
        cap = max(0, n-ceil((n+1)*(1-alpha)))
        check(0 <= int(r["fixed_fp"]) <= int(r["fp"]) <= cap == int(r["budget"]), "FP count")
        check(cap-int(r["fixed_fp"]) == int(r["m_rem"]), "Remaining FP budget")
        check(r["unequal"] == r["outage_unequal"] == "0", "Decision mismatch")
        if k.startswith("M6_"):
            check(int(r["outage_fallback_count"]) > 0, "Empty outage replay")
        bound = limits[m, f][p]
        check(float(r["tau"]) == float(bound[k][str(alpha)]) and
              float(r["tau_i"]) == float(bound["M1_IMU_HistGB"][str(alpha)]), "Persisted thresholds")
        if k in SHARED:
            group = paired.setdefault((m, f, p, alpha), set())
            group.add(tuple(r[name] for name in ("fixed_fp", "m_rem", "imu_rows", "fallback_count",
                                                "outage_fallback_count")))
    check(not keys and all(len(s) == 1 for s in paired.values()), "Shared routing counts")


def summary(a):
    result = a["calibration"]
    maximum = max(r["triggered_rate_fallback"] for r in a["routers"])
    rows = [f"| {r['fold']} | {r['seed']} | {r['gap']:.8f} | {r['sep']:.8f} |"
            for r in a["replay"]]
    return f"""# QAF-SV v3.1 · M6_QREF_jitter · Phase 1

**Gate A PASS. {HOLD}.** Test inference, test features and test scoring were not run.
The file `data_features/v3_1/test.opened` does not exist. Only split coverage, class counts
and group disjointness used test indices. Gate B has no results. Manual GO_TEST approval
is required before any later test stage. M1 remains default and PDF v1 remains on HOLD.

## Integrity and diagnostic replay

The exact 115,437,356-byte archive used the fingerprint-specific oversize exception. All four
manifest members passed. The read-only v2.2 split was copied and verified. Every partition
contains both classes with zero cluster overlap. All {len(a['before'])} protected files match the
initial recursive snapshots, including the original v3 BLOCKED_QI_CONFOUNDING record.

| Fold | Tune seed | Gap | Separation |
|---:|---:|---:|---:|
{chr(10).join(rows)}

All ten values reproduced the jitter-only diagnostic within absolute tolerance 1e-12.
This new exploratory design reuses the same 6,528 SynSHRP2 events. The tune diagnostic
motivates the design and supplies no independent confirmation. The retrospective 0:16
jitter-only proxy uses −2,000 to −500 ms. Bidirectional interpolation and full-window
noise scaling limit interpretation. Only the simulated IMU degradation protocol was
checked. Stuck-at and flatline hardware faults remain unvalidated. Both frame modes
retain the full IMU window. Neither supports an online early-warning claim.

## Lock and checks

- All {a['tests']['run']} tests passed before fitting. Two earlier attempts stopped at a
  newly written tied-score fixture. The corrections and raw test log are preserved.
- Fresh fits span five folds, two modes, six baselines and four M6 configurations.
  Mixed tune combines clean, blur, occlusion and degraded IMU. M6 uses the mean
  of the frame PCA-64 vectors. Each distinct M6 head selects from four fixed tree
  configurations by AP on shared branch 2 and fits its own temperature there.
  The shared 2% cutoff uses the lower order statistic. The maximum fallback
  fraction among triggered clean tune events was {maximum:.4%}. The full denominator
  and triggered denominator are recorded separately in [audit.json](audit.json).
- Each model uses its own locked thresholds. The M6 candidate and no-qI head share
  augmentation, routing and remaining FP budgets. The no-augmentation head uses the
  same router. The no-OOD control reuses the candidate head and retains exposure/contrast fallback.
- After checkpoint reload, {result['actual']} real calibration checks across both protocols and
  three nominal levels yielded {result['over_budget']} over-budget cases and
  {result['unequal_decision_checks']} IMU decision mismatches. Each of {result['outage_checks']}
  routed outage checks included at least {result['min_forced_fallback']} fallback events.
  Outage replay checks equality only. Calibration budgets do not assert test FPR.
- [Calibration](calibration.csv) and [tune-only diagnostics](tune_diagnostics.csv)
  contain no test estimates. The exact Phase 2 criteria are registered under
  `gate_b_preregistered`. The marginal-value endpoint compares M6 with M6_no_qI.
  B1 remains a contextual benchmark for degraded IMU and the occlusion comparator.

Private model bundles, configs, split, thresholds and `phase1_manifest.sha256` are
in the ignored `data_features/v3_1/` directory. Verify locally from the repository
root with `python -B scripts/check_qaf_v3_1.py`. This check hashes checkpoints without
unpickling them. Public evidence checksums exclude their own manifest.

Data from Shi et al., [SynSHRP2 v3](https://doi.org/10.15787/VTT1/FOZRSM), VTTI,
CC BY 4.0. Derived aggregate diagnostics only.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seal", action="store_true", help="Finalize a pending Phase 1 exactly once")
    args = parser.parse_args()
    audit = json.loads(AUDIT.read_text())
    if MARKER.exists() or P2.exists():
        check(not args.seal, "Phase 1 already sealed")
        verify_phase2()
        print("GO_TEST evidence verified offline")
        return
    verify(audit)
    if args.seal:
        check(audit["status"] == "LOCKED_PENDING_VERIFICATION" and not EVIDENCE.exists(), "Not pending")
        with (OUT/"PHASE1_SUMMARY.md").open("x") as stream:
            stream.write(summary(audit))
        with (OUT/"run_order.txt").open("a") as stream:
            stream.write("Offline verification passed. Gate A PASS. " + HOLD + ". Test not opened.\n")
        audit.update(status=HOLD, gate_a="PASS", gate_b_evaluated=False, default_model="M1_IMU_HistGB",
                     pdf_v1="HOLD", after=snapshot())
        check(audit["before"] == audit["after"], "Final protected snapshot")
        AUDIT.write_text(json.dumps(audit, indent=2, allow_nan=False) + "\n")
        with EVIDENCE.open("x") as stream:
            for name, sha in files(OUT, EVIDENCE).items():
                stream.write(f"{sha}  {name}\n")
    verify_hashes(EVIDENCE)
    check(audit["status"] == HOLD and audit["gate_a"] == "PASS" and not audit["gate_b_evaluated"],
          "Status mismatch")
    check(audit["before"] == snapshot() and not (CACHE/"test.opened").exists(), "Integrity failure")
    print(HOLD, audit["calibration"], "protected files", len(audit["before"]))


def gate_b(pairs, routes):
    """Decide from unrounded aggregate effects, keeping the two protocols disjoint."""
    def row(scenario, comparator):
        protocol = "cal_shifted" if scenario == "imu_degraded" else "cal_clean"
        r = pairs[B, scenario, protocol, .02, comparator]
        return {k: float(r[k]) for k in r if k.startswith(("delta_", "candidate_"))}

    gates = {}
    for name, comparator in (("primary", NO_QI), ("vs_M1", M1), ("vs_M4", M4)):
        d = row("imu_degraded", comparator)
        gates[name] = (d["delta_recall_low"] > 0 and d["delta_fpr"] <= .0025
                       and d["candidate_fpr"] <= .025)
    gates["co_primary_1"] = gates["vs_M1"] and gates["vs_M4"]
    for k in (M6, NO_QI):
        subset = [r for r in routes if r["mode"] == B and r["scenario"] == "cam_dropout"
                  and r["model"] == k]
        check(len(subset) == 5, "Missing dropout comparison")
        gates["dropout_"+k] = all(int(r["cal_clean_02_vs_m1_mismatch"]) == 0 for r in subset)
    d = row("occlusion", B1)
    gates["occlusion"] = d["delta_fpr"] < 0 and d["delta_recall"] >= -.02 and d["delta_ap"] >= 0
    gates["co_primary_2"] = all(gates[k] for k in ("occlusion", "dropout_"+M6, "dropout_"+NO_QI))
    for s in ("clean", "blur"):
        d = row(s, M1)
        gates[s] = (d["delta_recall_low"] >= -.005 and d["delta_ap_low"] >= -.005
                    and d["delta_fpr"] <= .0025)
    gates["non_inferiority"] = gates["clean"] and gates["blur"]
    return gates


def validate_tables(tables, design):
    from math import isclose
    g = design["gate_b"]
    modes, scenarios = design["modes"], g["scenarios"]
    contexts = list(product(modes, scenarios, design["protocols"], design["alphas"]))
    models = design["models"]
    routes = tables["routing_test"]
    expect = set(product(modes, range(5), scenarios, [k for k in models if k.startswith("M6_")]))
    for r in routes:
        expect.remove((r["mode"], int(r["fold"]), r["scenario"], r["model"]))
        check(sum(int(r["branch"+str(i)]) for i in range(3)) == int(r["n"])
              and int(r["shared_mismatch"]) == 0, "Branch coverage")
    check(not expect, "Incomplete routing")
    means, pairs = {}, {}
    for key, field, target in (("means", "model", means), ("paired_ci", "comparator", pairs)):
        keys = {(*c, k) for c in contexts for k in models if key == "means" or k != M6}
        for r in tables[key]:
            c = r["mode"], r["scenario"], r["protocol"], float(r["alpha"])
            ident = (*c, r[field])
            keys.remove(ident)
            target[ident] = r
            for metric in METRICS:
                if key == "means":
                    check(0 <= float(r[metric]) <= 1, "Metric out of range")
                else:
                    a = float(means[(*c, M6)][metric])
                    b = float(means[ident][metric])
                    check(float(r["candidate_"+metric]) == a and float(r["comparator_"+metric]) == b
                          and isclose(float(r["delta_"+metric]), a-b, abs_tol=1e-14)
                          and -1 <= float(r["delta_"+metric+"_low"]) <= float(r["delta_"+metric+"_high"]) <= 1,
                          "Inconsistent pairing")
        check(not keys, "Incomplete "+key)
    sh = g["shuffle"]
    expected = set(product(modes, sh["scenarios"], design["protocols"], design["alphas"],
                           sh["models"], sh["derangement"], [*map(str, sh["seeds"]), "mean"]))
    for r in tables["video_shuffle"]:
        key = r["mode"], r["scenario"], r["protocol"], float(r["alpha"]), r["model"]
        expected.remove((*key, r["how"], str(r["seed"])))
        for metric in METRICS:
            a, b = float(r["matched_"+metric]), float(r["shuffled_"+metric])
            check(a == float(means[key][metric]) and 0 <= b <= 1
                  and isclose(a-b, float(r["delta_"+metric]), abs_tol=1e-14)
                  and -1 <= float(r["delta_"+metric+"_low"]) <= float(r["delta_"+metric+"_high"]) <= 1,
                  "Invalid shuffle")
    check(not expected, "Incomplete shuffle")
    return gate_b(pairs, routes)


def verify_phase2():
    verify_hashes(EVIDENCE)
    audit = json.loads(AUDIT.read_text())
    verify(audit, opened=True)
    a = json.loads(P2.read_text())
    check(a["before"] == a["after"] == protected(), "Protected report mismatch")
    check(a["authorization"] == "GO_TEST" and a["inference_passes"] == 1 and a["test_opened"]
          and a["original_manifest_sha256"] == PRIVATE and a["split_sha256"] == SPLIT
          and a["shared_router_mismatches"] == 0 and a["gate_a"] == "PASS", "Phase 2 provenance")
    check(a["marker_sha256"] == digest(MARKER) and a["archive_sha256"] == ARCHIVE,
          "Missing test authorization")
    check(sha256(a["phase1_evidence"].encode()).hexdigest() == ORIGINAL, "Original evidence")
    for line in a["phase1_evidence"].splitlines():
        sha, file = line.split("  ")
        data = (OUT/file).read_bytes()
        if file == "run_order.txt":
            data = data[:a["phase1_order_bytes"]]
        check(sha256(data).hexdigest() == sha, "Changed Phase 1 file")
    check((CACHE/"predictions.sha256").read_text() == "".join(
        f"{sha}  {path}\n" for path, sha in sorted(a["prediction_digests"].items())), "Prediction manifest")
    check(files(PRED) == a["prediction_digests"] and len(a["prediction_digests"]) == 60,
          "Prediction integrity")
    tables = {k: read_csv(k+".csv") for k in ("means", "paired_ci", "video_shuffle", "routing_test")}
    design = json.loads((CACHE/"design.json").read_text())
    check(a["gate_b"] == validate_tables(tables, design) and a["shared_router_checks"] == 60
          and a["gate_b_preregistered"] == audit["gate_b_preregistered"], "Gate B inconsistency")


if __name__ == "__main__":
    main()
