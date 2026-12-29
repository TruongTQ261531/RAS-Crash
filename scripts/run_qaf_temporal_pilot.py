"""One development-only, Mode B temporal pilot. Run from the repo root with python -m scripts.run_qaf_temporal_pilot."""
import csv
from dataclasses import dataclass
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import pickle
import subprocess

import numpy as np
from sklearn.base import clone
from sklearn.decomposition import PCA
from sklearn.metrics import average_precision_score
from threadpoolctl import threadpool_limits

from qaf_sv import data, eval as ev, preflight_v3_1 as pf, v22, v3_1 as v

if __package__:
    from . import run_t1_aug_controls as t1
else:
    import run_t1_aug_controls as t1

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
PILOT = REPORTS / "qaf_sv_temporal_pilot"
INTERRUPTED = PILOT / "dev_mode_b_01"
OUT = INTERRUPTED
T1 = REPORTS / "qaf_sv_t1_aug_diag"
BASE = "83c21eaa6dbb3cb6949ae8b08f0039d97e02b720"
T1_PIN = "c7b83cbf53eacd9a0f2ccf995e442dbb78778c3eea02646fc13a88f7fb7caf20"
MODE = "post_event_verification"
MEAN, END, SEQ = ARMS = ("Mean64", "End64", "SeqPCA64")
PAIRS = ((SEQ, MEAN), (SEQ, END), (END, MEAN))
DEG = "imu_degraded"
SCENARIOS = (DEG, "clean", "blur", "occlusion", "cam_dropout")
PARTS = ("train", "tune", "cal")
SEEDS = (42, 43, 44)
ALPHA, ATOL, REPS, BOOT_SEED = .02, 1e-12, 1000, 4000
METRICS = ("recall", "fpr", "ap")
RULES = dict(min_gain=.01, min_gain_low_exclusive=0, min_vs_end_exclusive=0,
             max_fpr=.025, max_delta_fpr=.0025, min_clean_blur=-.005,
             min_reversal_low_exclusive=0, max_invariance_error=ATOL)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def snapshot():
    files = [ROOT / "src/qaf_sv/v3_1.py"]
    files.extend(p for p in sorted(REPORTS.rglob("*")) if p.is_file() and OUT not in p.parents)
    return {str(p.relative_to(ROOT)): pf.digest(p) for p in files}


def verify_file(path, pin):
    actual = pf.digest(path)
    require(actual == pin, f"{path}: expected SHA-256 {pin}, found {actual}")
    return actual


def preflight(audit):
    require(Path.cwd() == ROOT and audit["commit"] == BASE, "Wrong repository or commit")
    subprocess.run(["git", "diff", "--exit-code", "--quiet", BASE, "--", "src/qaf_sv",
                    "scripts/run_t1_aug_controls.py", "reports"], check=True)
    audit["source_pack_sha256"] = verify_file(pf.ZIP, pf.ZIP_SHA)
    audit["split_sha256"] = verify_file(pf.SPLIT, pf.SPLIT_SHA)
    t1.manifest(T1 / "evidence.sha256", T1_PIN)
    ref = json.loads((T1 / "t1_audit.json").read_text())
    verify_file(ROOT / "scripts/run_t1_aug_controls.py", ref["script_sha256"])
    require(ref["split_sha256"] == pf.SPLIT_SHA and ref["archive_sha256"] == pf.ZIP_SHA,
            "T1 input pins disagree")
    for lib, expected in ref["versions"].items():
        require(version(lib) == expected, f"{lib} expected {expected}, found {version(lib)}")
    audit["versions"] = ref["versions"]
    manifest = pf.CACHE / "phase1_manifest.sha256"
    pin = t1.PINS[ROOT / manifest]
    audit["phase1_manifest_sha256"] = verify_file(manifest, pin)
    hashes = {name: h for h, name in (line.split("  ", 1) for line in manifest.read_text().splitlines())}
    # Authenticate ALL required bytes before deserializing even the first checkpoint.
    blobs = {}
    audit["verified_mode_b"] = {}
    for fold in range(5):
        for name in ("models.pkl", "config.json", "thresholds.json"):
            key = f"{MODE}/{fold}/{name}"
            raw = (pf.CACHE / key).read_bytes()
            found = sha256(raw).hexdigest()
            require(found == hashes[key], f"Phase 1 hash mismatch {key}: {found}")
            audit["verified_mode_b"][key] = found
            blobs[fold, name] = raw
    locks = []
    for f in range(5):
        pilot = pickle.loads(blobs[f, "models.pkl"])
        cfg = json.loads(blobs[f, "config.json"])
        require(json.loads(json.dumps(pilot.config)) == cfg and cfg["seed"] == 42+f,
                f"Wrong model/config fold {f}")
        tree = pilot.heads[v.M6][0]
        require([tree.max_leaf_nodes, tree.min_samples_leaf, tree.l2_regularization]
                == cfg["heads"][v.M6]["winner"] and tree.random_state == 42+f
                and not tree.early_stopping and tree.n_features_in_ == 130, f"Wrong winner fold {f}")
        locks.append((pilot, json.loads(blobs[f, "thresholds.json"])))
    return ref, locks


class FoldKeys:
    def __init__(self, archive, fold, accessed):
        self._archive = archive
        self._allowed = {"groups", *(f"{fold}_{p}" for p in PARTS)}
        self._accessed = accessed

    def __getitem__(self, key):
        if key not in self._allowed:
            raise PermissionError(f"Forbidden split key {key}")
        self._accessed.append(key)
        return self._archive[key]


@dataclass(frozen=True)
class Part:
    name: str
    ids: np.ndarray
    groups: np.ndarray
    y: np.ndarray
    x: np.ndarray
    vision: dict
    batch_rows: dict

    def batch(self, scenario, seed):
        require(self.name in ("tune", "cal"), "Forbidden inference partition")
        self.batch_rows[self.name] = self.batch_rows.get(self.name, 0) + len(self.y)
        return v22.batch(self.x, self.vision, np.arange(len(self.y)), MODE, scenario, seed)


@dataclass(frozen=True)
class Development:
    fold: int
    train: Part
    tune: Part
    cal: Part

    def __post_init__(self):
        parts = (self.train, self.tune, self.cal)
        require(tuple(p.name for p in parts) == PARTS, "Unexpected partition")
        data.check_splits(*(np.unique(p.groups) for p in parts))


def access_check(audit):
    audit["test_accessed"] = any(k.endswith("_test") for k in audit["accessed_split_keys"])
    audit["test_inference_count"] = sum(n for part, n in audit["inference_batch_rows"].items()
                                        if part == "test" or part.endswith("_test"))
    require(not audit["test_accessed"] and audit["test_inference_count"] == 0,
            "Held-out access violation")


def prepare(audit, ref):
    """The sole read-only cohort boundary. Only advanced-index copies leave here."""
    y, x, vision = pf.load()
    audit["source_pack_loaded_readonly"] = True
    result = []
    with np.load(pf.SPLIT, allow_pickle=False) as archive:
        for f in range(5):
            source = FoldKeys(archive, f, audit["accessed_split_keys"])
            groups = source["groups"]
            parts = []
            for name in PARTS:
                ids = source[f"{f}_{name}"]
                require(ids.ndim == 1 and len(np.unique(ids)) == len(ids)
                        and ids.min() >= 0 and ids.max() < len(y)
                        and len(ids) == ref["draws"][f]["n_"+name], f"Bad {f}_{name}")
                subset = {k: a[ids] for k, a in vision.items()
                          if k in (*data.VARIANTS, *(s+"_quality" for s in data.VARIANTS))}
                parts.append(Part(name, ids, groups[ids], y[ids], x[ids], subset, audit["inference_batch_rows"]))
            fold = Development(f, *parts)
            require(sha256(fold.tune.ids.tobytes()).hexdigest() == ref["draws"][f]["tune_order_sha256"],
                    f"Tune order mismatch fold {f}")
            result.append(fold)
    audit["dev_input_status"] = "OK"
    return result


@dataclass(frozen=True)
class Features:
    core: np.ndarray
    z: np.ndarray
    pi: np.ndarray
    state: np.ndarray
    batch: v22.Batch


def features(pilot, batch):
    x, z, qv, _, core = pilot.features(batch)
    pi = v22.prob(pilot.hist.decision_function(x), pilot.ti)
    state = pilot.router.states(pi, qv, batch.quality, batch.dropout)[v.M6]
    require(core.shape == (len(pi), 130), "Mean64 width")
    return Features(core, z, pi, state, batch)


def fit_projection(pilot, train):
    require(train.name == "train", "PCA requires clean train only")
    z, _ = pilot.camera.transform(train.vision["clean"])
    return PCA(n_components=64, svd_solver="full").fit(z)


def visual_inputs(camera, pca, feat, reverse=False):
    """Only the sequence descriptor consumes a reversed order. Keep the original qV and state."""
    frames = feat.batch.frames
    order = np.arange(4)[::-1] if reverse else np.arange(4)
    ordered = frames[:, order]
    end_index = int(np.flatnonzero(order == 3)[0])
    end = camera.project(ordered)[:, end_index]
    z = camera.transform(ordered, feat.batch.dropout)[0] if reverse else feat.z
    seq = pca.transform(z)
    if feat.batch.dropout:
        end.fill(0)
        seq.fill(0)
    inputs = {MEAN: feat.core}
    for name, descriptor in ((END, end), (SEQ, seq)):
        matrix = feat.core.copy()
        matrix[:, 64:128] = descriptor
        inputs[name] = matrix
    return inputs


def routed(head, matrix, feat):
    tree, temp = head
    mask = feat.state == 2
    p = feat.pi.copy()
    if mask.any():
        p[mask] = v22.prob(tree.decision_function(matrix[mask]), temp)
    require(np.isfinite(p).all(), "Non-finite prediction")
    return p


def predictions(heads, inputs, feat, limits):
    ti = limits[v.M1]
    base = feat.pi > ti
    mask = feat.state != 2
    result = {}
    for name in ARMS:
        p = routed(heads[name], inputs[name], feat)
        alarm = ev.alarms(p, feat.state, ti, limits[name])
        require(np.array_equal(p[mask], feat.pi[mask]) and np.array_equal(alarm[mask], base[mask]),
                f"IMU mismatch {name}")
        if feat.batch.dropout:
            require(mask.all() and np.array_equal(alarm, base), f"Outage flip {name}")
        result[name] = (p, alarm)
    return result


def shuffled(pilot, pca, heads, batch, y, seed, limits):
    perm = ev.shuffle(y, True, seed)
    require(np.array_equal(y[perm], y) and np.all(perm != np.arange(len(y)))
            and len(np.unique(perm)) == len(y), "Invalid within-class derangement")
    # One permutation and one fresh qV/router call for all three arms.
    feat = features(pilot, batch.shuffle(perm))
    return predictions(heads, visual_inputs(pilot.camera, pca, feat), feat, limits), feat


def rows(filename):
    with (T1 / filename).open() as stream:
        return [r for r in csv.DictReader(stream) if r["mode"] == MODE]


def replay_fold(dev, lock, draw, counts, audit):
    """Historical fold-local resampling is used solely for exact T1 reconciliation."""
    f, tu, ca = dev.fold, dev.tune, dev.cal
    pilot, archived = lock
    head = pilot.heads[v.M6]

    def original(batch):
        feat = features(pilot, batch)
        return {v.M1: (feat.pi, None), v.M6: (routed(head, feat.core, feat), feat.state)}

    limits = {}
    for protocol, scenario in v.PROTOCOLS.items():
        scores = original(ca.batch(scenario, 2000+f))
        limit, checks = t1.calibrate(ca.y, scores, archived[protocol])
        for r in checks:
            key = (f, protocol, r["model"], r["alpha"])
            require(r["fp"] == counts[key] and r["boundary_changes_vs_stored_tau"] == 0,
                    f"T1 calibration discrepancy {key}")
            audit["calibration_checks"] += 1
        limits[protocol] = limit

    weights, _ = t1.cluster_weights(tu.groups, f, tu.y)
    require(sha256(weights[1:].tobytes()).hexdigest() == draw["shared_draw_sha256"],
            f"Historical resampling mismatch fold {f}")
    samples = {}
    for scenario in SCENARIOS:
        b = tu.batch(scenario, 1000+f)
        for seed in ((0, *SEEDS) if scenario in (DEG, "clean") else (0,)):
            current = b.shuffle(ev.shuffle(tu.y, True, seed)) if seed else b
            scores = original(current)
            samples[scenario, seed] = t1.metrics(tu.y, scores, limits, weights)[v.M6]
    return limits, samples


def protocol(scenario):
    return "cal_shifted" if scenario == DEG else "cal_clean"


def verify_mean(devs, locks, ref, audit):
    match = audit["mean64_match"]
    counts = {(int(r["fold"]), r["protocol"], r["model"], float(r["alpha"])): int(r["fp"])
              for r in rows("t1_calibration_check.csv")}
    limits, samples = [], []
    for dev, lock, draw in zip(devs, locks, ref["draws"]):
        lim, values = replay_fold(dev, lock, draw, counts, match)
        limits.append(lim)
        samples.append(values)
    pooled = {k: np.mean([s[k] for s in samples], axis=0) for k in samples[0]}

    def compare(row, values, key):
        for field, value in values.items():
            error = abs(float(row[field]) - value)
            require(error <= ATOL, f"Mean64 T1 mismatch {key} {field}: {value} vs {row[field]}")
            match["max_abs_error"] = max(match["max_abs_error"], error)
            match["cells"] += 1

    means = {(r["scenario"], r["protocol"], float(r["alpha"]), r["model"]): r
             for r in rows("t1_means_tune.csv") if r["partition"] == "tune"}
    shuffles = {(r["scenario"], r["protocol"], float(r["alpha"]), r["seed"]): r
                for r in rows("t1_video_shuffle_tune.csv") if r["model"] == v.M6
                and r["how"] == "within_class" and r["partition"] == "tune"}
    for s in SCENARIOS:
        for j, (pr, alpha) in enumerate(t1.LEVELS):
            key = s, pr, alpha, v.M6
            point = pooled[s, 0][:, j]
            compare(means[key], t1.intervals(point), key)
            match["matched_rows"] += 1
            if s in (DEG, "clean"):
                variants = {str(seed): pooled[s, seed][:, j] for seed in SEEDS}
                variants["mean"] = np.mean(list(variants.values()), axis=0)
                for seed, sh in variants.items():
                    key = s, pr, alpha, seed
                    compare(shuffles[key], t1.difference(point, sh, "matched", "shuffled"), key)
                    match["shuffle_rows"] += 1
    match["passed"] = True
    print("Locked Mean64 replay verified", match, flush=True)
    return limits, means


def temperature_membership(pilot, mixed, n):
    """Reconstruct Phase 1 threshold equality only for the mixed temperature row IDs.

    Phase 1 used a lower order statistic, so its defining clean observation was
    exactly equal to the cut. Its duplicate in the IMU-noise block has identical
    frames. Never apply a tolerance to other rows or to inference routing.
    """
    qv = mixed.core[:, -2]
    router = pilot.router
    active = mixed.pi[:n] >= router.trigger
    require(int(active.sum()) == pilot.routing["triggered_denominator"], "Trigger count changed")
    boundary = np.quantile(qv[:n][active], .02, method="lower")
    drift = float(boundary - router.ood)
    require(abs(drift) <= ATOL, f"Cannot recover original OOD boundary: {drift}")
    mask = mixed.state == 2
    raw_count = int(mask.sum())
    if drift != 0:
        anchors = np.flatnonzero(active & (qv[:n] == boundary))
        require(len(anchors) == 1, "Ambiguous OOD anchor")
        anchor = int(anchors[0])
        twins = [anchor, anchor + n * v.MIX.index("imu_degraded")]
        frames = mixed.batch.frames
        require(np.array_equal(frames[twins[0]], frames[twins[1]]) and
                np.all(qv[twins] == boundary), "Mismatch in duplicated clean frames")
        near = np.flatnonzero(np.abs(qv-router.ood) <= ATOL)
        require(np.array_equal(near, twins), "Ambiguous mixed OOD ties")
        # Only recover exact equality for the two known copies. Model inputs,
        # cutoffs, and all cal/evaluation states stay bit-for-bit untouched.
        membership_q = qv.copy()
        membership_q[twins] = router.ood
        mask = router.states(mixed.pi, membership_q, mixed.batch.quality)[v.M6] == 2
    require(int(active.sum() - mask[:n].sum()) == pilot.routing["fallback_count"],
            "Clean fallback count mismatch")
    require(int(mask.sum()) == pilot.config["mixed_tune_fused"],
            f"Temperature rows {mask.sum()} vs {pilot.config['mixed_tune_fused']}")
    return mask, dict(raw_count=raw_count, verified_count=int(mask.sum()),
                      boundary_drift=drift, membership_changes=int(np.sum(mask != (mixed.state == 2))))


def verify_temperature(dev, pilot):
    mixed = features(pilot, v22.mixed([dev.tune.batch(s, 1000+dev.fold) for s in v.MIX]))
    mask, record = temperature_membership(pilot, mixed, len(dev.tune.y))
    yt = np.tile(dev.tune.y, len(v.MIX))[mask]
    tree = pilot.heads[v.M6][0]
    ap = float(average_precision_score(yt, tree.decision_function(mixed.core[mask])))
    expected = max(pilot.config["heads"][v.M6]["grid_ap"])
    require(abs(ap - expected) <= ATOL, f"Fold {dev.fold}: Mean64 mixed row AP {ap} vs {expected}")
    record.update(fold=dev.fold, locked_grid_ap=expected, replayed_ap=ap,
                  row_mask_sha256=sha256(mask.tobytes()).hexdigest())
    return mixed, mask, yt, record


def fit_heads(dev, pilot, audit, verified):
    f, train = dev.fold, dev.train
    pca = fit_projection(pilot, train)
    plan, batches = v.augment(train.x, train.vision, np.arange(len(train.y)), MODE, f)
    signature = {k: dict(count=len(i), order_sha256=sha256(train.ids[i].tobytes()).hexdigest())
                 for k, i in plan.items()}
    require(signature == pilot.config["augmentation"], f"3N order mismatch fold {f}")
    labels = train.y[np.concatenate(list(plan.values()))]
    require(len(labels) == 3 * len(train.y), "Expected 3N rows")
    design = [visual_inputs(pilot.camera, pca, features(pilot, batch)) for batch in batches]
    mixed, mask, yt, _ = verified
    tuning = visual_inputs(pilot.camera, pca, mixed)
    heads = {MEAN: pilot.heads[v.M6]}
    record = dict(fold=f, seed=42+f, winner=pilot.config["heads"][v.M6]["winner"],
                  clean_pca_n=pca.n_samples_, n_train=len(labels), augmentation_order_match=True,
                  mixed_tune_state2=int(mask.sum()), temperatures={}, calibration={})
    audit["folds"].append(record)
    for arm in (END, SEQ):
        matrix = np.vstack([block[arm] for block in design])
        require(matrix.shape == (len(labels), 130), "Incorrect training width")
        tree = clone(heads[MEAN][0]).fit(matrix, labels)
        audit["new_heads_fitted"] += 1
        temp = float(v22.temperature(tree.decision_function(tuning[arm][mask]), yt))
        record["temperatures"][arm] = temp
        heads[arm] = (tree, temp)
    return pca, heads, record


def calibrate(dev, pilot, heads, pca, locked, record):
    cal = dev.cal
    neg = cal.y == 0
    budget = ev.budget(int(neg.sum()), ALPHA)
    thresholds = {}
    for pr, scenario in v.PROTOCOLS.items():
        feat = features(pilot, cal.batch(scenario, 2000+dev.fold))
        inputs = visual_inputs(pilot.camera, pca, feat)
        ti = locked[pr][v.M1][ALPHA]
        fixed = int(np.sum(neg & (feat.state != 2) & (feat.pi > ti)))
        limits = {v.M1: ti, MEAN: locked[pr][v.M6][ALPHA]}
        for arm in (END, SEQ):
            p = routed(heads[arm], inputs[arm], feat)
            limits[arm] = ev.routed_threshold(cal.y, p, feat.state, ti, ALPHA)
        results = predictions(heads, inputs, feat, limits)
        fp = {k: int(np.sum(neg & alarm)) for k, (_, alarm) in results.items()}
        require(max(fp.values()) <= budget, f"Over budget fold {dev.fold} {pr}")
        record["calibration"][pr] = dict(budget=budget, fixed=fixed, remaining=budget-fixed,
            fp=fp, thresholds={k: float(t) if np.isfinite(t) else str(t) for k, t in limits.items()})
        thresholds[pr] = limits
    return thresholds


@dataclass
class Outcome:
    y: np.ndarray
    groups: np.ndarray
    scores: dict
    invariance: dict


def run_fold(dev, pilot, locked, audit, verified):
    pca, heads, record = fit_heads(dev, pilot, audit, verified)
    thresholds = calibrate(dev, pilot, heads, pca, locked, record)
    scores, errors = {}, {}
    record["control_b"] = {}
    for s in SCENARIOS:
        limits = thresholds[protocol(s)]
        batch = dev.tune.batch(s, 1000+dev.fold)
        feat = features(pilot, batch)
        if s == "cam_dropout":
            require(np.all(feat.state != 2), "Dropout entered fusion")
        for name in ("matched", "reverse"):
            matrices = visual_inputs(pilot.camera, pca, feat, reverse=name == "reverse")
            scores[s, name] = predictions(heads, matrices, feat, limits)
        for k in (MEAN, END):
            matched, alarm = scores[s, "matched"][k]
            reverse, reverse_alarm = scores[s, "reverse"][k]
            error = float(np.max(np.abs(matched-reverse)))
            errors[s, k] = error
            require(error <= ATOL and np.array_equal(alarm, reverse_alarm),
                    f"Reversal mismatch fold {dev.fold} {s} {k}: {error}")
        control = {}
        for seed in SEEDS:
            scores[s, seed], changed = shuffled(pilot, pca, heads, batch, dev.tune.y, seed, limits)
            control[seed] = dict(changed_states=int(np.sum(feat.state != changed.state)),
                                 changed_qv=int(np.sum(feat.core[:, -2] != changed.core[:, -2])))
        record["control_b"][s] = control
    record["outage_flips"] = 0  # Every call to predictions above checked alarms against M1.
    print(f"Fold {dev.fold}: two new heads fitted and calibrated", flush=True)
    return Outcome(dev.tune.y, dev.tune.groups, scores, errors)


def global_weights(parts, seed=BOOT_SEED, repeats=REPS):
    """Sample the union of scene IDs once per draw, then map multiplicities into folds."""
    ids = np.unique(np.concatenate([g for g, y in parts]))
    indices = [np.searchsorted(ids, g) for g, y in parts]
    require(all(set(y) == {0, 1} for g, y in parts), "Missing class before resampling")
    rng = np.random.default_rng(seed)
    accepted, needed, rejected = [], repeats, 0
    while needed:
        w = rng.multinomial(len(ids), np.full(len(ids), 1/len(ids)), size=needed)
        valid = np.ones(needed, dtype=bool)
        for idx, (_, y) in zip(indices, parts):
            for label in (0, 1):
                valid &= w[:, np.unique(idx[y == label])].sum(axis=1) > 0
        rejected += int((~valid).sum())
        accepted.append(w[valid])
        needed -= int(valid.sum())
    weights = np.vstack([np.ones(len(ids)), *accepted]).astype(np.int32)
    info = dict(seed=seed, unique_groups=len(ids), rejected_missing_class=rejected,
                weight_sha256=sha256(weights[1:].tobytes()).hexdigest())
    return [weights[:, idx] for idx in indices], info


def samples(y, p, alarm, weights):
    rates = []
    for label in (1, 0):
        mask = y == label
        rates.append(weights[:, mask & alarm].sum(1) / weights[:, mask].sum(1))
    ap = ev.bootstrap_metrics(y, p, {}, weights)["AP"]
    values = np.column_stack([*rates, ap])
    require(np.isfinite(values).all(), "Nonfinite bootstrap value")
    return values


def points(values):
    return dict(zip(METRICS, map(float, values[0])))


def delta(a, b):
    """CSV rates and deltas are fractions. Apply 100 only when displaying pp."""
    return t1.intervals(a-b, "delta_")


def context(s, fold):
    return dict(partition="tune", mode=MODE, scenario=s, protocol=protocol(s), alpha=ALPHA, fold=fold)


def paired_rows(ctx, arr):
    return [dict(**ctx, candidate=k, reference=r, **delta(arr[k], arr[r])) for k, r in PAIRS]


def compare_controls(ctx, arrays, errors):
    rows = []
    for k in ARMS:
        original = arrays["matched"][k]
        rows.append(dict(**ctx, control="A_order", model=k, seed="NA",
                         max_abs_diff=errors.get(k, "NA"), **delta(original, arrays["reverse"][k])))
        swaps = {seed: arrays[seed][k] for seed in SEEDS}
        swaps["mean"] = np.mean(list(swaps.values()), axis=0)
        rows.extend(dict(**ctx, control="B_within_class", model=k, seed=seed,
                         max_abs_diff="NA", **delta(original, sh)) for seed, sh in swaps.items())
    return rows


def aggregate(outcomes, means, audit):
    weights, info = global_weights([(x.groups, x.y) for x in outcomes])
    audit["bootstrap"]["full"] = info
    metrics, pairs, controls, sensitivity = [], [], [], []
    for s in SCENARIOS:
        folds = []
        for x, w in zip(outcomes, weights):
            folds.append({cond: {arm: samples(x.y, *x.scores[s, cond][arm], w) for arm in ARMS}
                          for cond in ("matched", "reverse", *SEEDS)})
        pooled = {cond: {arm: np.mean([a[cond][arm] for a in folds], axis=0) for arm in ARMS}
                  for cond in folds[0]}
        for f, a in enumerate([*folds, pooled]):
            ctx = context(s, f if f < 5 else "pooled")
            errors = {arm: (outcomes[f].invariance[s, arm] if f < 5 else
                            max(x.invariance[s, arm] for x in outcomes)) for arm in (MEAN, END)}
            arr = a["matched"]
            metrics.extend(dict(**ctx, model=k, source="pilot", **points(arr[k])) for k in ARMS)
            comparisons = paired_rows(ctx, arr)
            pairs.extend(comparisons)
            controls.extend(compare_controls(ctx, a, errors))
            if s == DEG:
                sensitivity.extend(dict(scope="full_tune", status="OK", **r) for r in comparisons)
                if f == 0:
                    sensitivity.extend(dict(scope="fold_0_only", status="OK", **r) for r in comparisons)
        for k in (v.M6, t1.MA, t1.BA):
            ref = means[s, protocol(s), ALPHA, k]
            require(ref["scenario_protocol"] == "True", "Unexpected reference protocol")
            values = {m: float(ref[m]) for m in METRICS}
            if k == v.M6:
                for m, p in points(pooled["matched"][MEAN]).items():
                    require(abs(p-values[m]) <= ATOL, f"Mean64 changed after fitting {s} {m}")
            else:
                metrics.append(dict(**context(s, "pooled"), model=k, source="T1_point_only", **values))
    sensitivity.extend(exclude_mega(outcomes, audit))
    return dict(fold_metrics=metrics, paired_deltas=pairs, shuffle_controls=controls,
                megacluster_sensitivity=sensitivity)


def exclude_mega(outcomes, audit):
    # Infer the shared group from the tune copies only, never from a held-out partition.
    mega = set()
    for fold, x in enumerate(outcomes):
        ids, n = np.unique(x.groups, return_counts=True)
        require(int(np.sum(n == 574)) == int(fold > 0), f"Unexpected large cluster fold {fold}")
        mega.update(ids[n == 574])
    require(len(mega) == 1, "Different large clusters")
    group = mega.pop()
    valid, missing, rows = {}, {}, []
    audit["without_mega"] = {}
    for f, x in enumerate(outcomes):
        keep = x.groups != group
        n0, n1 = map(int, np.bincount(x.y[keep], minlength=2))
        audit["without_mega"][f] = dict(crash=n1, near_crash=n0)
        if n0 and n1:
            valid[f] = keep
        else:
            missing[f] = "missing " + ("Crash" if not n1 else "Near-Crash")
    if valid:
        parts = [(outcomes[f].groups[m], outcomes[f].y[m]) for f, m in valid.items()]
        weights, info = global_weights(parts)
        audit["bootstrap"]["without_mega"] = info
        results = {}
        for (f, m), w in zip(valid.items(), weights):
            x = outcomes[f]
            results[f] = {k: samples(x.y[m], p[m], alarm[m], w)
                          for k, (p, alarm) in x.scores[DEG, "matched"].items()}
        if not missing:
            results["pooled"] = {k: np.mean([a[k] for a in results.values()], axis=0) for k in ARMS}
        for f, arr in results.items():
            rows.extend(dict(scope="exclude_574", status="OK", **r)
                        for r in paired_rows(context(DEG, f), arr))
    if missing:
        missing["pooled"] = "five-fold estimate undefined"
        for f, reason in missing.items():
            for k, r in PAIRS:
                empty = {"delta_"+m+suffix: "NA" for m in METRICS for suffix in ("", "_low", "_high")}
                rows.append(dict(scope="exclude_574", status=reason, **context(DEG, f),
                                 candidate=k, reference=r, **empty))
    audit["missing_class_reasons"] = missing
    return rows


def decide(tables):
    contrasts = {(r["scenario"], r["reference"]): r for r in tables["paired_deltas"]
                 if r["fold"] == "pooled" and r["candidate"] == SEQ}
    primary = contrasts[DEG, MEAN]
    fpr = next(r["fpr"] for r in tables["fold_metrics"] if r["scenario"] == DEG
               and r["model"] == SEQ and r["fold"] == "pooled")
    order = [r for r in tables["shuffle_controls"] if r["control"] == "A_order"]
    reversal = next(r for r in order if r["model"] == SEQ and r["scenario"] == DEG and r["fold"] == "pooled")
    return dict(recall_gain=primary["delta_recall"] >= RULES["min_gain"],
                paired_lower_positive=primary["delta_recall_low"] > RULES["min_gain_low_exclusive"],
                beats_end=contrasts[DEG, END]["delta_recall"] > RULES["min_vs_end_exclusive"],
                realized_fpr=fpr <= RULES["max_fpr"],
                fpr_change=primary["delta_fpr"] <= RULES["max_delta_fpr"],
                clean_stop_check=contrasts["clean", MEAN]["delta_recall"] >= RULES["min_clean_blur"],
                blur_stop_check=contrasts["blur", MEAN]["delta_recall"] >= RULES["min_clean_blur"],
                order_sensitivity=reversal["delta_recall_low"] > RULES["min_reversal_low_exclusive"],
                mean_end_invariant=all(r["max_abs_diff"] <= ATOL for r in order if r["model"] != SEQ))


def describe(tables, audit):
    lines = [f"# {audit['PILOT_VERDICT']}", "",
             "Exploratory Mode B tune pilot on SynSHRP2 v3 with degraded IMU, shifted calibration "
             "and nominal 2% FPR. Pooled estimates give equal weight to folds. All rates below "
             "are percentages and changes are percentage points.", "",
             "| Model | Recall | Realized FPR | AP | Source |", "|---|---:|---:|---:|---|"]
    for r in tables["fold_metrics"]:
        if r["fold"] == "pooled" and r["scenario"] == DEG:
            lines.append(f"| {r['model']} | {100*r['recall']:.3f} | {100*r['fpr']:.3f} | "
                         f"{100*r['ap']:.3f} | {r['source']} |")
    lines += ["", "Archived T1 references are point estimates only.", "",
              "| Recall contrast | Change | Exploratory paired 95% interval |",
              "|---|---:|---:|"]

    def show(label, r):
        lines.append(f"| {label} | {100*r['delta_recall']:+.3f} | "
                     f"[{100*r['delta_recall_low']:+.3f}, {100*r['delta_recall_high']:+.3f}] |")

    for r in tables["paired_deltas"]:
        if r["fold"] == "pooled" and r["scenario"] == DEG:
            show(f"{r['candidate']} minus {r['reference']}", r)
    for r in tables["shuffle_controls"]:
        if r["model"] == SEQ and r["fold"] == "pooled" and r["scenario"] == DEG:
            if r["control"] == "A_order":
                show("A. SeqPCA64 correct minus reversed order", r)
            elif r["seed"] == "mean":
                show("B. SeqPCA64 matched minus within-class shuffle", r)
    failed = [k for k, passed in audit["gates"].items() if not passed]
    lines += ["", "Failed stopping checks: " + (", ".join(failed) or "none") + ".",
              "", "A holds quality, routing and thresholds fixed. B moves whole same-label image "
              "bundles and recomputes quality and routing with fixed thresholds. "
              "B measures event pairing and cannot establish frame-order sensitivity.",
              "", "## Sensitivity to scene concentration", "",
              "| Scope | Fold | SeqPCA64 minus Mean64 | SeqPCA64 minus End64 |",
              "|---|---|---:|---:|"]
    focus = {}
    for r in tables["megacluster_sensitivity"]:
        if r["candidate"] == SEQ and r["scope"] != "fold_0_only":
            value = f"{100*r['delta_recall']:+.3f}" if r["status"] == "OK" else "NA " + r["status"]
            focus.setdefault((r["scope"], r["fold"]), {})[r["reference"]] = value
    for (scope, fold), pair in focus.items():
        lines.append(f"| {scope} | {fold} | {pair[MEAN]} | {pair[END]} |")
    lines += ["", "Fold 0 excludes the 574-event scene cluster. Folds 1–4 share it and are dependent. "
              "The 1,000 paired bootstrap draws use one multiplicity per global scene cluster across "
              "folds. Replicates missing a class in any included fold are replaced from the same stream.",
              "", "Mean64 selection used tune. Separate calibration does not remove selection bias. "
              "All intervals are exploratory. Clean and blur are stopping checks only. "
              "No claim of non-inferiority, causal temporal dynamics or independent confirmation follows.",
              "", "M1_IMU_HistGB remains default. Held-out evaluation, v3.2, Q5 and submission remain on hold.",
              "", "Source: Shi et al., SynSHRP2 v3, VTTI Dataverse, doi:10.15787/VTT1/FOZRSM (CC BY 4.0)."]
    return "\n".join(lines)+"\n"


def interrupted_record():
    path = INTERRUPTED / "audit.json"
    verify_file(path, "622d21cdedce9440f43b99e70a27e37442d92353e711809c7e37f8ec2114f958")
    earlier = json.loads(path.read_text())
    require(earlier["commit"] == BASE and earlier["unchanged"]
            and earlier["mean64_match"]["passed"] and earlier["new_heads_fitted"] == 2
            and earlier["blocker"] == "ValueError: Temperature row mismatch"
            and len(earlier["folds"]) == 1 and earlier["folds"][0]["fold"] == 0,
            "Unexpected prior interruption")
    return earlier


def run(audit):
    prior = interrupted_record() if OUT == PILOT / "dev_mode_b_02" else None
    if prior:
        audit["recovery"] = dict(prior_attempt="dev_mode_b_01", prior_fit_calls=2,
                                 fold0_reproduced=False, reason=prior["blocker"])
    ref, locks = preflight(audit)
    devs = prepare(audit, ref)
    expected = [key for f in range(5) for key in ("groups", *(f"{f}_{k}" for k in PARTS))]
    require(len(ref["draws"]) == 5, "Missing historical fold")
    require(audit["accessed_split_keys"] == expected, "Split access violation")
    audit["stage"] = "Mean64 reconciliation"
    limits, means = verify_mean(devs, locks, ref, audit)
    if prior:
        require(prior["mean64_match"] == audit["mean64_match"], "Prior reconciliation changed")
    audit["stage"] = "verify mixed temperature rows in all folds before fitting"
    verified = [verify_temperature(dev, pilot) for dev, (pilot, _) in zip(devs, locks)]
    audit["temperature_membership"] = [entry[-1] for entry in verified]
    audit["stage"] = "development fit and inference"
    outcomes = []
    for dev, (pilot, _), limit in zip(devs, locks, limits):
        outcomes.append(run_fold(dev, pilot, limit, audit, verified[dev.fold]))
        if prior and dev.fold == 0:
            record = json.loads(json.dumps(audit["folds"][0]))
            require(record == prior["folds"][0], "Recovered fold 0 differs from archived diagnostics")
            audit["recovery"]["fold0_reproduced"] = True
    require(audit["new_heads_fitted"] == 10, "Unexpected fit budget")
    access_check(audit)
    audit["stage"] = "global bootstrap"
    tables = aggregate(outcomes, means, audit)
    audit["gates"] = decide(tables)
    audit["PILOT_VERDICT"] = "WORTH_FURTHER_STUDY" if all(audit["gates"].values()) else "STOP_KEEP_PR1"
    for name, rows_out in tables.items():
        with (OUT / (name+".csv")).open("x", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows_out[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows_out)
    audit["stage"] = "complete"
    summary = describe(tables, audit)
    if prior:
        summary += ("\nRecovery note: the first process stopped before fitting fold 1 because of "
                    "a floating-point boundary in the temperature row mask. The same two fold 0 "
                    "heads were reconstructed once and all stored fold 0 checks matched. "
                    "There were 12 fit calls for 10 distinct heads.\n")
    return summary


def main():
    OUT.mkdir(parents=True, exist_ok=False)
    audit = dict(commit=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                 script_sha256=pf.digest(Path(__file__)), before=snapshot(), stage="preflight",
                 source_pack_loaded_readonly=False, accessed_split_keys=[], dev_input_status="PENDING",
                 inference_batch_rows={}, default_model=v.M1,
                 holds=["test", "v3.2", "Q5", "submission"], new_heads_fitted=0, folds=[],
                 mean64_match=dict(passed=None, matched_rows=0, shuffle_rows=0, calibration_checks=0,
                                   cells=0, max_abs_error=0., atol=ATOL, rtol=0,
                                   historical_ci_only="Archived T1 fold-local draws, separate from pilot CIs"),
                 seeds=dict(train_noise="5000+fold", permutation="6000+fold", tune="1000+fold",
                            cal="2000+fold", histgb="42+fold", shuffle=SEEDS),
                 bootstrap=dict(replicates=REPS, unit="unique global scene cluster",
                                aggregation="equal fold means as in T1, shared multiplicity across folds",
                                replacement="continue seeded stream if any included fold lacks a class"),
                 criteria=RULES, gates=None, PILOT_VERDICT="BLOCKED")
    summary = "Interrupted"
    try:
        with threadpool_limits(limits=1):
            summary = run(audit)
    except Exception as exc:
        if audit["stage"] == "preflight":
            audit["dev_input_status"] = "BLOCKED_DEV_INPUT"
            audit["PILOT_VERDICT"] = "BLOCKED_DEV_INPUT"
        elif audit["stage"] == "Mean64 reconciliation":
            audit["mean64_match"]["passed"] = False
            audit["PILOT_VERDICT"] = "BLOCKED_MEAN64_MISMATCH"
        audit["blocker"] = f"{type(exc).__name__}: {exc}"
        summary = f"# {audit['PILOT_VERDICT']}\n\n{audit['stage']}: {audit['blocker']}\n"
        raise
    finally:
        audit["total_fit_calls"] = audit["new_heads_fitted"] + audit.get("recovery", {}).get("prior_fit_calls", 0)
        audit["after"] = snapshot()
        audit["unchanged"] = audit["before"] == audit["after"]
        access_check(audit)
        if not audit["unchanged"]:
            audit["PILOT_VERDICT"] = "BLOCKED_INTEGRITY"
            summary = "# BLOCKED_INTEGRITY\n"
        (OUT / "PILOT_VERDICT.md").write_text(summary)
        audit["output_sha256"] = {p.name: pf.digest(p) for p in sorted(OUT.iterdir())}
        (OUT / "audit.json").write_text(json.dumps(audit, indent=2, allow_nan=False)+"\n")
        require(audit["unchanged"], "Protected reports changed")
        print(audit["PILOT_VERDICT"], flush=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--authorized-fold0-reconstruction", action="store_true",
                        help="Requires separate approval to repeat the interrupted fold 0 fits once.")
    if parser.parse_args().authorized_fold0_reconstruction:
        OUT = PILOT / "dev_mode_b_02"
    main()
