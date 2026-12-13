"""DaRUS DEV-only paired causal audit. No network or payload export."""
from collections import Counter
import csv
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import firwin, lfilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ras_crash.calibration import fit_quantile_calibration

DOC = ROOT / "docs/research"
N = 151
FS = 2000


def load(folder):
    """Verify exact DEV bytes before parsing only time, signal and existing label."""
    with (DOC / "DARUS_3301_dev.csv").open() as f:
        hashes = {r["id"]: r["tsv_sha256"] for r in csv.DictReader(f)}
    with (DOC / "DARUS_3301_v1.csv").open() as f:
        files = {r["id"]: r["name"] for r in csv.DictReader(f) if r["scope"] == "DEV"}
    if files.keys() != hashes.keys() or len(files) != 15:
        raise ValueError("Unexpected DEV scope")
    groups = {k: [] for k in ("contact", "normal", "random", "obstacle")}
    for key, name in files.items():
        with (folder / (key + ".tsv")).open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != hashes[key]:
                raise ValueError("Digest mismatch " + key)
            f.seek(0)
            d = pd.read_csv(f, sep="\t", float_precision="round_trip",
                            usecols=["Time", "MotoBody_linaccX", "CrashLabelML"])
        cuts = np.flatnonzero(abs(np.diff(d.Time) - 1/FS) > 1e-6) + 1
        for x, y in zip(np.split(d.MotoBody_linaccX.to_numpy(), cuts),
                        np.split(d.CrashLabelML.to_numpy(), cuts)):
            if y.any():
                assert key == "172600" and np.array_equal(y, np.arange(N) >= 50)
                groups["contact"].append(x)
            else:
                group = "normal" if key == "172600" else (
                    "random" if name.startswith("Randomstate") else "obstacle")
                groups[group].extend(x[:len(x)//N*N].reshape(-1, N))
    assert list(map(len, groups.values())) == [180, 2756, 250, 100]
    return np.vstack(list(groups.values())), {k: len(v) for k, v in groups.items()}


def views(x):
    yield 2000, 0, 0, "native", x, 0
    for hz in (100, 200, 400):
        q = FS // hz
        for k in (2, 4, 8):
            start = k*q
            taps = firwin(start+1, .75/q, window="hamming")

            def filtered(a):
                return lfilter(taps, 1, a, axis=1)[:, start:]

            clean = filtered(x)
            yield hz, k, 0, "open", clean, start
            for g in (2, 4, 8, 16):
                r = g*9.80665
                yield hz, k, g, "before", filtered(np.clip(x, -r, r)), start
                yield hz, k, g, "after", np.clip(clean, -r, r), start


def scores(z, start, q, rule):
    # Detector sees a single phase. No contact time or label enters scoring.
    for phase in range(q):
        a = z[:, phase::q]
        t = start + phase + q*np.arange(a.shape[1])
        if rule == "jerk":
            a = np.diff(a, axis=1)*(FS/q)
            t = t[1:]
        elif rule == "paired_peak":
            a, t = a[:, 1:], t[1:]
        yield t, abs(a)


def first_alarm(t, values, threshold):
    crossing = values >= threshold
    return np.where(crossing.any(axis=1), t[crossing.argmax(axis=1)], np.inf)


def threshold(maxima):
    return fit_quantile_calibration(maxima, quantile=.95, minimum_count=100).pooled_threshold


def evaluate(x, sizes):
    bounds = np.cumsum([0, *sizes.values()])
    slices = {name: slice(a, b) for name, a, b in zip(sizes, bounds, bounds[1:])}
    c = slices["contact"]
    normal = slices["normal"]
    reference = {}
    fixed = {}
    for hz, k, g, order, z, start in views(x):
        q = FS//hz
        for rule in ("peak", "jerk", "paired_peak"):
            phases = list(scores(z, start, q, rule))
            maxima = [a[normal].max(axis=1) for t, a in phases if t.size]
            local = threshold(np.concatenate(maxima)) if maxima else None
            if order == "native":
                fixed[rule] = local
            for mode, limit in [("fixed", fixed[rule]), ("local", local)]:
                alarms = [first_alarm(t, a, limit) if t.size else np.full(len(x), np.inf)
                          for t, a in phases]
                alarms = np.stack(alarms)
                for deadline in (12, 50):
                    # Offline scoring only. First crossing latches, including early alarms.
                    end = 50 + 2*deadline
                    times = [t[(t >= 50) & (t <= end)] for t, _ in phases]
                    valid = np.array([t.size > 0 for t in times])
                    hit = (alarms[:, c] >= 50) & (alarms[:, c] <= end)
                    early = alarms[:, c] < 50
                    if order == "native":
                        reference[rule, deadline] = hit
                    ref = reference[rule, deadline]
                    row = dict(hz=hz, k=k, rail_g=g, order=order, rule=rule, mode=mode,
                               deadline_ms=deadline, threshold=limit, phases=q,
                               available=int(valid.sum()), min_n=min(map(len, times)),
                               max_n=max(map(len, times)))
                    if valid.any():
                        first = [(t[0]-50)/2 for t in times if t.size]
                        ratios = [a[c][:, (t >= 50) & (t <= end)].max(axis=1)
                                  for t, a in phases if np.any((t >= 50) & (t <= end))]
                        if order == "native":
                            reference[rule, deadline, "peak"] = ratios[0]
                        base = reference[rule, deadline, "peak"]
                        assert np.all(base > 0)
                        ratio = np.array(ratios)/base
                        delay = (alarms[:, c][hit]-50)/2
                        row.update(first_min=min(first), first_max=max(first),
                                   retention=np.median(ratio.mean(axis=0)),
                                   worst_retention=np.median(ratio.min(axis=0)),
                                   hit_avg=hit.sum()/q, hit_all=hit.all(axis=0).sum(),
                                   hit_any=hit.any(axis=0).sum(),
                                   phase_min=hit.sum(axis=1).min(),
                                   phase_max=hit.sum(axis=1).max(),
                                   early=early.sum()/q, lost=(ref & ~hit & valid[:, None]).sum()/q,
                                   gained=(~ref & hit).sum()/q,
                                   alarm_min=delay.min() if delay.size else None,
                                   alarm_median=np.median(delay) if delay.size else None,
                                   alarm_p90=np.percentile(delay, 90) if delay.size else None)
                    # Whole-prefix negative alarms remain observable even before index 50.
                    if any(len(t) and t[0] <= end for t, a in phases):
                        for name in ("normal", "random", "obstacle"):
                            row[name] = (alarms[:, slices[name]] <= end).sum()/q
                    yield row, hit


def matched(x, sizes):
    """Post-hoc falsification check. Compare orders at identical thresholds and counts."""
    n = sizes["contact"]
    normal = slice(n, n+sizes["normal"])
    for hz, k, g, order, z, start in views(x):
        if order == "native" or not z.size:
            continue
        q = FS//hz
        # Only phases with the same pre/post split and sample counts as each other.
        phases = list(scores(z, start, q, "jerk"))
        if order == "open":
            # Offline geometry defines the comparison subset, never the detector.
            counts = [(int((t < 50).sum()), int((t >= 50).sum())) for t, _ in phases]
            common = max(counts, key=counts.count)
            subset = [i for i, pair in enumerate(counts) if pair == common]
            pooled = np.concatenate([a[normal].max(axis=1) for _, a in phases])
            continue
        if order == "before":
            pre = phases
            continue
        # Threshold-free sensitivity: interior score maxima on the same phase grid.
        # Exclude both boundary scores. Flag any exact shared pre-contact X value.
        values = [set(prefix) for prefix in x[:n, :50]]
        frequency = Counter(v for prefix in values for v in prefix)
        unique = np.array([all(frequency[v] == 1 for v in prefix) for prefix in values])
        peaks = [np.stack([model[i][1][:n, 1:-1].max(axis=1) for i in subset])
                 for model in (pre, phases)]
        cross = ((peaks[0] > 1.1*peaks[1]).any(axis=0) &
                 (peaks[1] > 1.1*peaks[0]).any(axis=0))
        for level in (.90, .95, .99):
            limit = fit_quantile_calibration(pooled, quantile=level, minimum_count=100).pooled_threshold
            left, right = [np.stack([first_alarm(*model[i], limit) for i in subset])
                           for model in (pre, phases)]
            keep = ((left[:, :n] >= 50) & (right[:, :n] >= 50)).all(axis=0)
            a, b = [np.isfinite(t[:, :n][:, keep]) for t in (left, right)]
            ab, ba = (a & ~b).any(axis=0), (b & ~a).any(axis=0)
            yield dict(hz=hz, k=k, rail_g=g, quantile=level, threshold=limit,
                       phase_count=len(subset), pre_n=common[0], post_n=common[1],
                       kept=keep.sum(), before_avg=a.sum()/len(a), after_avg=b.sum()/len(b),
                       before_only_any=ab.sum(), after_only_any=ba.sum(),
                       reversal=(ab & ba).sum(),
                       unshared_prefix=unique.sum(), unique_reversal=(ab & ba & unique[keep]).sum(),
                       interior_cross=cross.sum(), unique_cross=(cross & unique).sum(),
                       normal_before=np.isfinite(left[:, normal]).sum()/len(a),
                       normal_after=np.isfinite(right[:, normal]).sum()/len(b))


def run(folder, out):
    x, sizes = load(folder)
    rows, pairs = [], []
    before = {}
    for row, hit in evaluate(x, sizes):
        rows.append(row)
        key = tuple(row[k] for k in ("rule", "mode", "deadline_ms"))
        if row["order"] == "before":
            before[key] = hit
        if row["order"] == "after" and row["available"]:
            other = before[key]
            a, b = other & ~hit, hit & ~other
            pairs.append(dict(**{k: row[k] for k in
                                 ("hz", "k", "rail_g", "rule", "mode", "deadline_ms")},
                              before_only=a.sum()/len(a), after_only=b.sum()/len(b),
                              switch_sources=(a | b).any(axis=0).sum(),
                              reversal=(a.any(axis=0) & b.any(axis=0)).sum()))
    for name, data in [("outcomes", rows), ("order", pairs),
                       ("matched", list(matched(x, sizes)))]:
        pd.DataFrame(data).to_csv(out / ("r2a_" + name + ".csv"), index=False,
                                  float_format="%.8g")


if __name__ == "__main__":
    run(Path(sys.argv[1]), Path(sys.argv[2]))
