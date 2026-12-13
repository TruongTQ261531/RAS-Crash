"""DEV-only compatibility check. No arguments for ISO, no parameter fit or trace export."""
import csv
import hashlib
import itertools
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd


def verified_training(folder):
    with Path('docs/research/DARUS_3301_dev.csv').open() as f:
        key = next(r for r in csv.DictReader(f) if r['id'] == '172600')
    fields = ['Time', 'CrashLabelML', 'MotoBody_linaccX', 'MotoBody_linvelX',
              'FW_Car_cnt_force', 'RW_Car_cnt_force']
    with (folder / '172600.tsv').open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != key['tsv_sha256']:
            raise ValueError('DEV hash')
        stream.seek(0)
        d = pd.read_csv(stream, sep='\t', usecols=fields, float_precision='round_trip')
    cuts = np.flatnonzero(abs(np.diff(d.Time)-0.0005) > 1e-6)+1
    runs = [a for a in np.split(d[fields].to_numpy(), cuts) if a[:,1].any()]
    assert len(runs) == 180 and all(np.array_equal(a[:,1], np.arange(151)>=50) for a in runs)
    return np.stack(runs)[:,50:]


def original(k, u, z, t):
    # Closed form of P02.11 underdamped compression followed by undamped release.
    mu = 175.
    w = np.sqrt(k/mu)
    a, b = z*w, w*np.sqrt(1-z*z)
    turn = np.arccos(z)/b
    end = turn + np.pi/(2*w)
    x = u*np.exp(-a*t)*np.sin(b*t)/b
    v = u*np.exp(-a*t)*(np.cos(b*t)-a*np.sin(b*t)/b)
    peak_x = u*np.exp(-a*turn)/w
    force = np.where(t < turn, k*x + 2*a*mu*v,
                     np.where(t < end, k*peak_x*np.cos(w*(t-turn)), 0.))
    return -force/200, end


def summary(values):
    return np.percentile(values, [0, 50, 100]).tolist()


def pulse(acc):
    area = np.trapezoid(acc, dx=.0005, axis=1)
    absolute = np.trapezoid(abs(acc), dx=.0005, axis=1)
    return dict(n=len(acc), peak_abs_m_s2=summary(abs(acc).max(axis=1)),
                peak_time_ms=summary(abs(acc).argmax(axis=1)*.5),
                signed_area_m_s=summary(area), abs_area_m_s=summary(absolute),
                net_over_abs=summary(abs(area)/absolute),
                both_signs=int(((acc.min(axis=1)<0) & (acc.max(axis=1)>0)).sum()))


def compare(folder):
    d = verified_training(folder)
    acc, vel = d[:,:,2], d[:,:,3]
    # Offline wheel-force diagnostics only. Neither labels nor detector inputs.
    active = (d[:,:,4:] != 0).any(axis=2)
    seen = active.any(axis=1)
    internal = seen & ~active[:,0] & ~active[:,-1]
    counts = np.diff(np.pad(active.astype(int), ((0,0),(1,1))), axis=1)
    # Span of nonzero sampled support only. Do not convert boundary activity to duration.
    ticks = np.arange(101)
    span = np.ptp(np.array([[ticks[m].min(), ticks[m].max()] for m in active[internal]]), axis=1)
    dev = dict(**pulse(acc), wheel_nonzero=int(seen.sum()),
               first_active=int(active[:,0].sum()), last_active=int(active[:,-1].sum()),
               internal_support=int(internal.sum()),
               multiple_runs=int(((counts==1).sum(axis=1)>1).sum()),
               internal_span_ms=summary(.5*span),
               velocity_change_m_s=summary(vel[:,-1]-vel[:,0]),
               area_mismatch_abs_m_s=summary(abs(np.trapezoid(acc,dx=.0005,axis=1) -
                                                (vel[:,-1]-vel[:,0]))))
    grid = list(itertools.product((1e5,3e5,9e5),(5,10,15),(0,.2,.5)))
    curves, durations = zip(*(original(*params,np.arange(101)*.0005) for params in grid))
    model = dict(**pulse(np.stack(curves)), duration_ms=summary(np.array(durations)*1000),
                 beyond_50ms=sum(int(e>.05) for e in durations))
    # Additional closed-form check against the numerical examples at fixed k and u.
    with Path('docs/research/r3_smoke.json').open() as f:
        smoke = json.load(f)
    assert smoke['scenarios'] == 27 and smoke['runs'] == 81
    errors = []
    for example in smoke['examples']:
        z = example['z']
        _, end = original(3e5, 10, z, np.array([0.]))
        restitution = np.exp(-z*np.arccos(z)/np.sqrt(1-z*z))
        errors.append([abs(end-example['dur']),abs(restitution-example['restitution']),
                       abs(example['dv'] + 8.75*(1+restitution))])
    model['example_max_abs_errors_s_restitution_dv'] = np.max(errors, axis=0).tolist()
    return dict(statistics='min, median, max', development=dev, analytic_grid=model)


if __name__ == '__main__':
    print(json.dumps(compare(Path(sys.argv[1])), indent=2))
