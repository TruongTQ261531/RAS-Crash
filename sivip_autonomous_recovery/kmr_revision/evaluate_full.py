"""Reference checks consume completed labels, never pass any reference to decision code."""
import json,sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from scipy.signal import butter,sosfiltfilt
from scipy.interpolate import interp1d
import numpy as np
import pandas as pd
from kmr_select import filt,geometry,P
BASE=Path(sys.argv[1]) if __name__=='__main__' and len(sys.argv)>1 else Path('/workspace/scratch/kmr/signal')
dt=.008333
fs=1/dt
def center(t,x):
    return x-x[(t>=2)&(t<10)].mean(0)

def align(t,x,u,m):
    def wave(t,a):
        return sosfiltfilt(butter(3,12,fs=1/np.median(np.diff(t)),output='sos'),center(t,a),axis=0)
    j=(t>=12)&(t<20)
    a=wave(t,x.mean(1))[j].ravel()
    m=wave(u,m)
    f=interp1d(u,m,axis=0,bounds_error=True)
    def cosine(i):
        b=f(t[j]+i*.001).ravel()
        return (a@b)/(np.linalg.norm(a)*np.linalg.norm(b))
    grid=np.arange(-5000,5001,10)
    v=np.array(list(map(cosine,grid)))
    def refine(i):
        return range(max(-5000,i-10),min(5000,i+10)+1)
    best,k=max((cosine(j),j) for j in refine(grid[v.argmax()]))
    second=max(cosine(i) for i in refine(grid[np.where(abs(grid-k)>50,v,-np.inf).argmax()]) if abs(i-k)>50)
    return dict(lag=k*.001,peak=best,gap=best-second,synced=bool(abs(k)<5000 and best>=.50 and best-second>=.05))

def contrasts(a,r):
    h=np.linalg.pinv(r[:,:2])@a[:,:,:2]
    return (h[:,0,1]-h[:,1,0])/2,h[:,0,0]+h[:,1,1]

def rms(a):return np.sqrt(np.mean(a*a))
def compare(k):
    d=np.load(BASE/(k+'.npz'))
    t,x=d['t'],d['x']
    ref=np.load(BASE/(k+'_ref.npz'))
    u=ref['u']
    geo={**json.load(open('../inputs.json')),**json.load(open('extended.json'))['records']}[k]['conf']
    r=geometry(1 if geo=='MC1' else geo)
    sync=align(t,x,u,ref['m'])
    sync.update(key=k,configuration=geo,primary_clock=not k.startswith('RN'))
    t_gyro=np.median(center(t,ref['upper']),axis=1)
    motion=filt(center(t,x),fs)
    y,_=contrasts(motion[:,4:],r[4:])
    z,tr=contrasts(motion[:,:4],r[:4])
    xlen,ylen=abs(r[0,:2])
    labels=pd.read_csv('decisions.csv').query("key==@k and method in ['B1','B2','B3','M1']")
    rows=[]
    for src in ('upper','external'):
        mask=np.ones(len(t),bool)
        g=t_gyro
        if src=='external':
            if not sync['synced']:continue
            query=t+sync['lag']
            mask=(query>=u[0])&(query<=u[-1])
            g=interp1d(u,center(u,ref['g']),axis=0,bounds_error=True)(query[mask])
        h=np.gradient(filt(g,fs)[:,2],dt)
        ideal=-filt(g[:,0]**2+g[:,1]**2+2*g[:,2]**2,fs)
        dual=(xlen/ylen+ylen/xlen)*h+(xlen/ylen-ylen/xlen)*filt(g[:,0]*g[:,1],fs)
        for b in labels.itertuples():
            row=dict(key=k,source=src,method=b.method,label=b.label,n=mask.sum(),seconds=np.ptp(t[mask]),removed=(~mask).sum(),
                upper=rms(y[mask]-h),drawing=rms(z[mask]-h),disagreement=rms(y[mask]-z[mask]),
                positive_D=np.mean(tr[mask]>0),err_D=rms(tr[mask]-ideal),err_cycle17=rms(tr[mask]-dual))
            w=trace=np.full_like(t,np.nan)
            if b.label>=0:
                w,trace=contrasts(motion[:,:4],r[P[b.label]])
                row.update(selected=rms(w[mask]-h),after=rms(y[mask]-w[mask]),
                    positive_R=np.mean(trace[mask]>0),err_R=rms(trace[mask]-ideal))
                row.update(gain=1-row['selected']/row['drawing'],inter_gain=1-row['after']/row['disagreement'])
            rows.append(row)
            if b.method=='M1' and k in ['CB0','TT0']:
                np.savez_compressed('trace_'+k+'_'+src+'.npz',t=t[mask],D=tr[mask],R=trace[mask],ideal=ideal,dual=dual,h=h)
    print(k,sync['synced'],flush=True)
    return sync,rows

if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        out=list(pool.map(compare,pd.read_csv('support.csv').key))
    pd.DataFrame([q for q,_ in out]).to_csv('sync.csv',index=False)
    pd.DataFrame([r for _,rows in out for r in rows]).to_csv('full.csv',index=False)
