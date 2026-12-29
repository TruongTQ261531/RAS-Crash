"""Paired, post-selection MC1 diagnostic. No reference is read by estimate()."""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from scipy.interpolate import interp1d
from kmr_select import geometry, P, filt
sys.path.insert(1,str(Path(__file__).resolve().parent.parent))
from solver import solve
from spatial import fields
from temporal import rts

DT=.008333
AXES=['x','y','z','vector']


def estimate(x,rest,j):
    r=geometry(1)
    r[:4]=r[P[j]]
    y,R,_=fields(x,r,rest,True)
    start=rts(y,R,DT)[1]
    rate,ok,trace=solve(y,R,DT,start,limit=240)
    assert np.isfinite(rate).all()
    return rate,bool(ok),trace


def record(item):
    root,key,lag,label=item
    print(key,'start',flush=True)
    np.random.seed(47+int(key[2:]))  # condition-number estimator
    with np.load(root/(key+'.npz')) as a:
        t,x=a['t'],a['x']
    rest=(t>=2)&(t<10)
    x=x-x[rest].mean(0)
    estimates={}
    for method,j in [('drawing',0),('registered',label)]:
        estimates[method]=estimate(x,rest,j)
        _,ok,hist=estimates[method]
        print(key,method,ok,hist[-1]['i'],flush=True)
    with np.load(root/(key+'_ref.npz')) as a:
        u,g=a['u'],a['g']
    g=g-g[(u>=2)&(u<10)].mean(0)
    mask=(t+lag>=u[0])&(t+lag<=u[-1])
    ref=filt(interp1d(u,g,axis=0,bounds_error=True)(t[mask]+lag),1/DT)
    rows=[]
    traces={}
    for method,(w,ok,hist) in estimates.items():
        pred=filt(w[mask],1/DT)
        mse=np.mean((pred-ref)**2,axis=0)
        rows.append(dict(key=key,method=method,converged=ok,iterations=hist[-1]['i'],
                         n=mask.sum(),scaled=hist[-1]['scaled'],**dict(zip(AXES,np.sqrt(np.r_[mse,mse.sum()])))))
        traces[key+'_'+method]=hist
    return rows,traces


if __name__=='__main__':
    root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/workspace/scratch/kmr/signal')
    labels=pd.read_csv('gate_records.csv').set_index('key')
    sync=pd.read_csv('sync.csv').query("configuration=='MC1' and synced")
    assert len(sync)==6
    tasks=[]
    for row in sync.itertuples():
        r=labels.loc[row.key]
        assert r.original==r.label and r.label>=0
        tasks.append((root,row.key,row.lag,r.label))
    with ProcessPoolExecutor(3) as pool:
        outputs=list(pool.map(record,tasks))
    data=pd.DataFrame([r for rows,_ in outputs for r in rows])
    data.to_csv('rate_records.csv',index=False)
    Path('rate_traces.json').write_text(json.dumps({k:v for _,d in outputs for k,v in d.items()},allow_nan=False,default=float)+'\n')
    print(data.to_string(index=False))
