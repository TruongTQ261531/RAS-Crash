"""Descriptive, post-selection diagnostics only."""
import numpy as np
import pandas as pd
import json,sys
from pathlib import Path
from scipy.interpolate import interp1d
from scipy.signal import butter,sosfiltfilt
from preflight import geometry
from spatial import C,fields
from temporal import rts
from solver import solve
from ig_cfd import P

def calculate(k,root):
    from scipy.fft import rfft,rfftfreq,irfft
    with np.load(root/(k+'.npz')) as b:
        t,x=b['t'],b['x']
    with np.load(root/(k+'_score.npz')) as b:
        u,g=b['u'],b['g']
    r=geometry(json.load(open('inputs.json'))[k]['conf'])
    r[:4]=r[P[17]]
    s=(t>=2)&(t<10)
    x=x-x[s].mean(0)
    y=fields(x,r,s)[0][t>=24]
    z,R,_=fields(x,r,s,True)
    z=z[t>=24]
    dt=.008333
    start=rts(z,R,dt)[1]
    st,ok,trace=solve(z,R,dt,start,120)
    assert ok
    a=np.r_[y[:,:3],-y[::-1,:3]]
    omega=2*np.pi*rfftfreq(len(a),dt)
    ridge=irfft(rfft(a,axis=0)*(-1j*omega[:,None])/(omega[:,None]**2+(2*np.pi*.05)**2),axis=0)[:len(y)]
    grid=t[t>=24]
    j=(u>=26)&(u<t[-1]-2)
    support=(grid>=26)&(grid<t[-1]-2)
    q=C(interp1d(u,g,axis=0,bounds_error=True)(grid[support]))
    filt=lambda a:sosfiltfilt(butter(4,4,fs=1/dt,output='sos'),a,axis=0)
    return dict(h=g[j],st=interp1d(grid,st,axis=0)(u[j]),ridge=interp1d(grid,ridge,axis=0)(u[j]),
                tensor=filt(q),observed=filt(z[support,3:]),dt=np.median(np.diff(u[j])))

def spectrum(x,dt):
    n=len(x)
    f=np.fft.fftfreq(n,dt)
    p=np.sum(abs(np.fft.fft(x,axis=0)/n)**2,axis=1)
    bands=[p[abs(f)<.1].sum(),p[(abs(f)>=.1)&(abs(f)<=4)].sum(),p[abs(f)>4].sum()]
    np.testing.assert_allclose(sum(bands),np.mean(np.sum(x*x,axis=1)),rtol=1e-12)
    return np.array(bands)

def metrics(k,f):
    ref=f['h']
    s=spectrum(ref,float(f['dt']))
    diff=f['observed']-f['tensor']
    row=dict(key=k,low_fraction=1-s[2]/s.sum(),tensor_ratio=np.linalg.norm(diff)/np.linalg.norm(f['tensor']),
             condition=json.load(open(f'results/reserve/{k}/registered.json'))['trace'][0]['condition_GN_1'])
    tab=pd.read_csv(f'results/reserve/{k}/rates.csv')
    for m in ('st','ridge'):
        powers=spectrum(f[m]-ref,float(f['dt']))
        oracle=tab[(tab.method==('ST' if m=='st' else m))&(tab.layout=='registered')].rmse.item()
        np.testing.assert_allclose(np.sqrt(powers.sum()),oracle,rtol=0,atol=1e-10)
        for name,p in zip(['slow','mid','high'],powers):row[m+'_'+name]=np.sqrt(p)
    return row

def run(root=None,write=False):
    rows=[]
    for k in pd.read_csv('replication_tables/primary.csv').key:
        p=Path('upgrade/rate')/(k+'.npz')
        if root:
            data=calculate(k,root)
            if write:np.savez_compressed(p,**data)
            with np.load(p) as locked:
                for name,v in data.items():np.testing.assert_allclose(v,locked[name],rtol=0,atol=1e-10)
        with np.load(p) as f:rows.append(metrics(k,f))
        print(k,'verified',flush=True)
    d=pd.DataFrame(rows)
    if write:d.to_csv('upgrade/power.csv',index=False)
    pd.testing.assert_frame_equal(d,pd.read_csv('upgrade/power.csv'),rtol=1e-12,atol=1e-12)
    print(d.median(numeric_only=True))
if __name__=='__main__':run(Path(sys.argv[1]) if len(sys.argv)>1 else None,'--write' in sys.argv)
