"""Frozen single-run analysis. Import and preflight never transfer anything."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import platform
import resource
import subprocess
import time
from urllib.request import urlopen

import numpy as np
import pandas as pd
import scipy
from scipy.signal import firwin, lfilter

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'docs/research'
CONFIG = ROOT / 'configs/p03f.json'
DIGEST = 'd0c91e33b3a489305cbfed21bfc9c8abe94e64467fe94ca6ee82fdd6e423bc74'
C = json.loads(CONFIG.read_text())
X = 'MotoBody_linaccX'
Y = 'CrashLabelML'
TAPS = firwin(C['taps'], C['cutoff'], window=C['window'])


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def inventory():
    require(sha(CONFIG) == DIGEST, 'config')
    for k, name in [('protocol', 'P03_F_FIXED_CORPUS_PROTOCOL_20261213.md'),
                    ('manifest', 'DARUS_3301_v1.csv'), ('dev', 'DARUS_3301_dev.csv')]:
        require(sha(DOC / name) == C[k], k)
    with (DOC / 'DARUS_3301_v1.csv').open() as f:
        rows = list(csv.DictReader(f))
    iso = {int(r['id']): r for r in rows if r['name'].lower().startswith('iso')}
    require(sorted(iso) == C['ids'] and 172636 not in iso and len(iso) == 25, 'scope')
    require(all(r['scope'] == 'RESERVED' and r['restricted'] == 'False'
                and r['name'].endswith('_Out.tab') for r in iso.values()), 'reserved')
    return iso


def table(source):
    d = pd.read_csv(source, sep='\t', float_precision='round_trip',
                    usecols=['Time', X, Y], dtype=float)
    require(np.isfinite(d.to_numpy()).all(), 'nonfinite')
    return d


def breaks(t):
    return np.flatnonzero(abs(np.diff(t) - 1/C['source_hz']) > C['tolerance_s']) + 1


def normalized(a):
    v = np.array(a, dtype='<f8', copy=True)
    v[v == 0] = 0
    return v.tobytes()


def dev_index(folder):
    traces = set()
    crops = set()
    prefixes = set()
    with (DOC / 'DARUS_3301_dev.csv').open() as f:
        records = list(csv.DictReader(f))
    for r in records:
        path = folder / (r['id'] + '.tsv')
        require(sha(path) == r['tsv_sha256'], 'DEV hash')
        d = table(path)
        for x in np.split(d[X].to_numpy(), breaks(d.Time)):
            traces.add(normalized(x))
            if len(x) == 151:
                prefixes.update(x[:50])
            for i in range(0, len(x)-150, 151):
                crops.add(normalized(x[i:i+151]))
    require(len(records) == 15 and len(traces) == 300, 'DEV runs')
    return traces, crops, prefixes


def inspect(data, spec, info):
    info.update(size=len(data), sha256=hashlib.sha256(data).hexdigest())
    require(len(data) == int(spec['original_bytes']), 'size')
    require(hashlib.md5(data.replace(b'\t', b',')).hexdigest() == spec['md5'], 'MD5')
    info['integrity'] = 'pass'
    d = table(io.BytesIO(data))
    x, y = d[X].to_numpy(), d[Y].to_numpy()
    info.update(rows=len(d), breaks=len(breaks(d.Time)), repeated_triples=int(d.duplicated().sum()))
    require(not info['breaks'], 'cadence')
    require(len(y) > 1 and np.isin(y, [0, 1]).all() and y[0] == 0 and y[-1] == 1
            and np.count_nonzero(np.diff(y)) == 1, 'no unique latched transition')
    onset = int(y.argmax())
    info.update(pre=onset, from_onset=len(y)-onset)
    require(onset >= C['crop'][0] and len(y)-onset >= C['crop'][1], 'short history/horizon')
    return x, onset-50


def select(candidates, dev, dispositions):
    traces, crops, prefixes = dev
    seen, whole, accepted = {}, {}, {}
    for i in sorted(candidates):
        x, start = candidates[i]
        key, trace = normalized(x[start:start+151]), normalized(x)
        row = dispositions[i]
        row.update(dev_crop=int(key in crops), dev_trace=int(trace in traces),
                   iso_crop=seen.get(key, ''), iso_trace=whole.get(trace, ''))
        if key in crops or trace in traces:
            row['status'] = 'DEV duplicate'
        elif key in seen:
            row['status'] = 'ISO crop duplicate'
        else:
            row['status'] = 'included'
            accepted[i] = (x, start)
            seen[key] = i
        whole.setdefault(trace, i)
    sets = {i: set(x[s:s+50]) for i, (x, s) in accepted.items()}
    freq = Counter(v for values in sets.values() for v in values)
    for i, values in sets.items():
        dispositions[i].update(shared_iso=int(any(freq[v] > 1 for v in values)),
                               shared_dev=int(bool(values & prefixes)))
    return accepted


def scores(x, start=0):
    """start is the crop origin in the supplied prefix, not the alarm origin."""
    clip = lambda a: np.clip(a, -C['rail'], C['rail'])
    for z in (lfilter(TAPS, 1, clip(x)), clip(lfilter(TAPS, 1, x))):
        phases = []
        for p in range(C['stride']):
            t = np.arange(40+p, 151, C['stride'])
            a = z[start+t]
            phases.append((t[1:], abs(np.diff(a))*C['output_hz'], abs(a[1:])))
        yield phases


def primary(a, b):
    left, right = (bool((v > C['margin']*w).any()) for v, w in [(a,b),(b,a)])
    contrast = np.divide(a-b, a+b, out=np.zeros_like(a, dtype=float), where=a+b > 0)
    return dict(before=int(left), after=int(right), both=int(left and right),
                spread=float(np.ptp(contrast)))


def interior(view):
    return np.array([[max(order[p][1][1:-1]) for p in C['interior_phases']]
                     for order in view])


def latch(times, values, threshold, deadline):
    end = 50 + deadline*2
    usable = np.isfinite(values)
    crossing = times[usable & (values >= threshold)]
    if crossing.size and crossing[0] < 50:
        return 'early'
    if not np.any(usable & (times >= 50) & (times <= end)):
        return 'unavailable'
    if not crossing.size:
        return 'miss'
    return 'hit' if crossing[0] <= end else 'late'


def alarms(i, view):
    for rule, limits in C['thresholds'].items():
        phases = C['interior_phases'] if rule == 'shared' else range(10)
        for deadline in C['deadlines']:
            pair = []
            row = dict(id=i, rule=rule, ms=deadline, phases=len(phases))
            for side, order, limit in zip(('before','after'), view, limits):
                outcomes = []
                for p in phases:
                    t, j, a = order[p]
                    outcomes.append(latch(t, a if rule == 'paired_peak' else j, limit, deadline))
                h = np.array(outcomes) == 'hit'
                pair.append(h)
                row.update({side+'_'+k: outcomes.count(k) for k in
                            ['hit','early','unavailable','late','miss']})
                row.update({side+'_any': int(h.any()), side+'_all': int(h.all()),
                            side+'_mean': h.mean()})
            a, b = pair
            excluded = rule == 'shared' and (row['before_early'] or row['after_early'])
            row['reversal'] = None if excluded else int((a & ~b).any() and (b & ~a).any())
            yield row


def fetch(args):
    i, folder = args
    require(i in C['ids'] and i != 172636, 'forbidden')
    path = folder / str(i)
    errors = []
    for attempt in range(3):
        if path.exists():
            break
        try:
            with urlopen('https://darus.uni-stuttgart.de/api/access/datafile/'+str(i),
                         timeout=60) as r:
                require(r.status == 200, 'HTTP')
                data = r.read(1000000)
            tmp = path.with_suffix('.part')
            tmp.write_bytes(data)
            tmp.replace(path)
        except Exception as e:
            errors.append(type(e).__name__)
    return i, ';'.join(errors)


def execute(folder, commit, iso, dev):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()
    require(git('rev-parse','HEAD') == commit and git('rev-parse','HEAD^') == C['base']
            and not git('status','--porcelain'), 'freeze')
    require(not folder.resolve().is_relative_to(ROOT), 'outside repository only')
    folder.mkdir(exist_ok=True)
    lock = folder / 'started.json'
    if lock.exists():
        meta = json.loads(lock.read_text())
        require(meta['commit'] == commit and not (folder/'complete').exists(), 'run closed')
        meta['resumes'] += 1
    else:
        require(not any(folder.iterdir()), 'new state required')
        meta = dict(commit=commit, config=DIGEST, started=datetime.now(timezone.utc).isoformat(),
                    versions=C['versions'], resumes=0)
    lock.write_text(json.dumps(meta))
    dispositions, candidates = {}, {}
    with ThreadPoolExecutor(4) as pool:
        for i, errors in pool.map(fetch, [(i, folder) for i in sorted(iso)]):
            row = dispositions[i] = dict(id=i, errors=errors)
            path = folder / str(i)
            if not path.exists():
                row['status'] = 'transfer failure'
                continue
            try:
                candidates[i] = inspect(path.read_bytes(), iso[i], row)
            except (ValueError, OverflowError) as e:
                row['status'] = str(e) if str(e) in (
                    'size','MD5','nonfinite','cadence','short history/horizon',
                    'no unique latched transition') else 'schema'
    accepted = select(candidates, dev, dispositions)
    secondary = []
    for i, (x, start) in accepted.items():
        row = dispositions[i]
        view = list(scores(x[start:start+151]))
        ab = interior(view)
        row.update(primary(*ab))
        if start:
            hist = interior(list(scores(x[:start+151], start)))
            row.update(history_max_diff=float(abs(hist-ab).max()), history_both=primary(*hist)['both'])
        secondary.extend(alarms(i, view))
    for name, rows in [('files', list(dispositions.values())), ('alarms', secondary)]:
        pd.DataFrame(rows).to_csv(folder/(name+'.csv'), index=False, float_format='%.12g')
    meta['results'] = {}
    for label, subset in [('all', accepted), ('no_shared_iso', [i for i in accepted if
                            not dispositions[i]['shared_iso']]), ('no_shared_either',
                            [i for i in accepted if not dispositions[i]['shared_iso']
                             and not dispositions[i]['shared_dev']])]:
        rows = [dispositions[i] for i in subset]
        spread = [r['spread'] for r in rows]
        meta['results'][label] = dict(n=len(rows), **{k:sum(r[k] for r in rows)
                                      for k in ('before','after','both')},
                                      median=float(np.median(spread)) if rows else None,
                                      maximum=max(spread, default=None))
    return meta


if __name__ == '__main__':
    start_time = time.monotonic()
    parser = argparse.ArgumentParser()
    parser.add_argument('dev', type=Path)
    parser.add_argument('--execute', nargs=2, metavar=('COMMIT','STATE'))
    args = parser.parse_args()
    require([platform.python_version(),np.__version__,scipy.__version__,pd.__version__]
            == C['versions'], 'runtime')
    iso = inventory()
    dev = dev_index(args.dev)
    print('Preflight', len(iso), len(dev[0]), DIGEST, flush=True)
    if args.execute:
        commit, folder = args.execute
        meta = execute(Path(folder), commit, iso, dev)
        usage = resource.getrusage(resource.RUSAGE_SELF)
        meta.update(elapsed=time.monotonic()-start_time, cpu=usage.ru_utime+usage.ru_stime,
                    rss_kib=usage.ru_maxrss, finished=datetime.now(timezone.utc).isoformat())
        (Path(folder)/'complete').write_text(json.dumps(meta, indent=2)+'\n')
        print(meta)
