"""Recheck stored development outputs only, without estimator calls."""
from pathlib import Path
import json,hashlib
import pandas as pd
import numpy as np
for l in Path('lock.sha256').read_text().splitlines():
    h,k=l.split('  ')
    assert hashlib.sha256(Path(k).read_bytes()).hexdigest()==h
root=Path('results')
df=pd.read_csv(root/'metrics.csv',float_precision='round_trip')
assert len(df)==216
for c in [2,3]:
    d=np.load(root/f'pred{c}.npz',allow_pickle=False)
    s=json.load(open(f'schema{c}.json'))['alignment']
    lag=s['MRU_minus_DOT_s']
    u=d['reference_time']
    g=d['reference']
    t=d['t']
    mask=(u>=26)&(u<t[-1]-2)
    for r in df[df.conf==c].itertuples():
        dt={'plus5ms':.005,'minus5ms':-.005,'alt':s['alternate'][0]-lag}.get(r.ref,0)
        truth=g[mask].copy()
        if r.ref in ['early','late']:
            lo=2 if r.ref=='early' else 6
            truth-=g[(u+lag>=lo)&(u+lag<lo+4)].mean(0)
        v=np.sqrt((truth**2).sum(1))
        ix={'all':v>=0,'static':v<.02,'weak':(v>=.02)&(v<.2),'strong':v>=.2}[r.region]
        assert ix.sum()==r.n
        if r.n==0:
            assert pd.isna(r.vector)
            continue
        def check(name):
            out=np.array([np.interp(u[mask][ix]-dt,t,a) for a in d[name].T]).T
            err=out-truth[ix]
            return np.r_[np.sqrt((err**2).mean(0)),np.sqrt((err**2).sum()/len(err))]
        values=check(r.method)
        v0=check(r.comparator)[3]
        np.testing.assert_allclose([r.x,r.y,r.z,r.vector,r.gain_abs,r.gain_pct],
          np.r_[values,v0-values[3],100*(v0-values[3])/(values[3]+(v0-values[3]))],atol=1e-9,rtol=1e-12)
    print(c,'checked',len(df[df.conf==c]),'rows')
