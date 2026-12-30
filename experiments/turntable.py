"""Independent replay of the six synchronized historical sign diagnostics."""
from concurrent.futures import ProcessPoolExecutor
import numpy as np,pandas as pd
from scipy.interpolate import interp1d
from src.geometry import P,layout
from src.gates import filter4
from experiments.inventory import inventory
from experiments.run_magfid_full115 import prepare
from experiments.rate_tools.spatial import fields
from experiments.rate_tools.temporal import rts
from experiments.rate_tools.solver import solve
from experiments.lock import check
DT=.008333
def task(job):
    key,j,lag=job
    np.random.seed(47+int(key[2:]))
    files=next(f for info,f in inventory() if info['key']==key)
    t,x=prepare(files)
    m=(t>=2)&(t<10)
    r=layout('MC1');r[:4]=r[P[j]]
    y,R,_=fields(x-x[m].mean(0),r,m,True)
    _,w=rts(y,R,DT)
    integral=np.vstack([np.zeros(3),np.cumsum(y[:-1,:3]*DT,axis=0)])
    fits=[];scores=[]
    for sign in (1,-1):
        fit,ok,h=solve(y,R,DT,sign*w,limit=240)
        fits.append(fit)
        d=fit-integral
        scores.append(np.mean([np.mean(np.sum((d[k:]-d[:-k])**2,axis=1)) for k in [60,240,960]]) if ok else np.inf)
    assert np.isfinite(min(scores))
    win=int(scores[1]+1e-12<scores[0])
    ref=files[9].parents[2]/'MEMSense3025'/files[9].name.replace('DOT 9','MEMSense 3025')
    df=pd.read_csv(ref,usecols=range(2,9))
    stamp=pd.to_datetime(df.iloc[:,0],format='mixed')
    u=(stamp-stamp.iloc[0]).dt.total_seconds().to_numpy()
    g=np.deg2rad(df.iloc[:,1:4].to_numpy(float))
    g-=g[(u>=2)&(u<10)].mean(0)
    mask=(t+lag>=u[0])&(t+lag<=u[-1])
    truth=filter4(interp1d(u,g,axis=0)(t[mask]+lag),1/DT)
    rows=[]
    for b,fit in enumerate(fits):
        x=filter4(fit[mask],1/DT)
        err=np.sqrt(((x-truth)**2).mean(0))
        rows.append(dict(key=key,layout=j,init=1-2*b,selected=b==win,n=mask.sum(),x=err[0],y=err[1],z=err[2],
                         vector=np.linalg.norm(err),cosine=x[:,2]@truth[:,2]/np.linalg.norm(x[:,2])/np.linalg.norm(truth[:,2])))
    print(key,j,win,rows[win]['vector'],flush=True)
    return rows
if __name__=='__main__':
    check()
    jobs=[(r.key,j,r.lag) for r in pd.read_csv('manifests/tt_sync.csv').itertuples() if r.synced for j in (0,17)]
    with ProcessPoolExecutor(2) as pool:d=pd.DataFrame([v for pair in pool.map(task,jobs) for v in pair])
    d.to_csv('results/rates.csv',index=False)
    ref=pd.read_csv('results/rates_prior.csv')
    pd.testing.assert_frame_equal(d,ref,atol=1e-7,rtol=1e-7)
