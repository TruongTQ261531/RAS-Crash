"""Locked factorial experiment and isolated retrospective example."""
from pathlib import Path
from itertools import product
import numpy as np
import pandas as pd
from scipy.spatial.transform import Rotation
from ig_cfd import Diagnostic,P,algebra,layout

def table():
    rows=[]
    for i,p in enumerate(P):
        m,k=algebra(i)
        a,b,c,d=m.ravel()
        rows.append([i,''.join(map(str,p)),a,b,c,d,(a+d)/2,(a-d)/2,-c/2,b/2,
                     k[0,0],k[0,1],k[1,1],np.linalg.matrix_rank(m)])
    return pd.DataFrame(rows,columns='id order a b c d alpha xy xxzz yyzz k11 k12 k22 rank'.split())

def generate(rng,r,j,w,alpha,translation,sigma,deg,mm):
    def direction():
        v=rng.normal(size=(8,3))
        return v/np.linalg.norm(v,axis=1)[:,None]
    physical=r.copy()
    physical[:4]=r[P[j]]
    physical+=direction()*mm/1000
    rot=Rotation.from_rotvec(direction()*np.deg2rad(deg)).as_matrix()
    gyro=w[:,None,:]
    force=np.cross(alpha[:,None,:],physical)+np.cross(gyro,np.cross(gyro,physical))
    ideal=force+translation[:,None,:]
    obs=np.einsum('sij,tsj->tsi',rot,ideal)
    return obs+rng.normal(0,sigma,obs.shape),np.sqrt(np.mean(force**2))/sigma

def experiment(ratio):
    fs=40
    r=layout(.15*ratio,.15,.10)
    diag=Diagnostic(r,fs)
    rng=np.random.default_rng(14000+int(ratio*100))
    rows=[]
    t=np.arange(6*fs)[:,None]/fs
    active=t>=2
    for sigma,deg,mm,amp,rep,j in product([.005,.03,.1],[0,1,2],[0,1.5,3],
                                          [0,.003,.04,.2,.8],range(4),range(24)):
        freq=2*np.pi*rng.uniform(.45,1.6,3)
        phase=(t-2)*freq
        # Smooth start from rest, zero rate and acceleration at t=2.
        scale=amp*np.array([.45,.55,1.])*rng.choice([-1,1],3)
        w=scale*np.sin(phase)**2*active
        alpha=freq*scale*np.sin(2*phase)*active
        f=np.sin((t-2)*rng.uniform(1,10,3))*active*1.5
        v,snr=generate(rng,r,j,w,alpha,f,sigma,deg,mm)
        result=diag(v[:2*fs],v[2*fs:])
        rows.append(dict(ratio=ratio,sigma=sigma,deg=deg,mm=mm,amp=amp,rep=rep,
                         truth=j,snr=snr*np.sqrt(1.5),**result))
    return pd.DataFrame(rows)

def summary(df):
    acc=df.label>=0
    wrong=acc&((df.label!=df.truth)|(df.amp==0))
    return dict(n=len(df),accepted=acc.sum(),wrong=wrong.sum(),coverage=acc.mean(),
                selective_accuracy=1-wrong.sum()/acc.sum() if acc.any() else np.nan,
                risk=wrong.sum()/acc.sum() if acc.any() else np.nan,far=wrong.mean())

def outputs(raw):
    grid=[]
    for k in ['amp','ratio','sigma','mm','deg','truth']:
        for v,d in raw.groupby(k):grid.append(dict(axis=k,value=v,**summary(d)))
    for tau in (1.,1.05,1.1,1.2,1.5,2.,3.,5.,10.,20.,50.):
        keep=(raw.windows>=2)&(raw.margin>=tau)&(raw['corr']>=.8)&(raw.agreement>=.20)
        grid.append(dict(axis='tau',value=tau,**summary(raw.assign(label=raw.best.where(keep,-1)))))
    return pd.DataFrame(grid)

def main():
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as pool:
        data=pd.concat(pool.map(experiment,[.5,.75,1.,1.5,2.]),ignore_index=True)
    data.to_csv('upgrade/trials.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    outputs(data).to_csv('upgrade/simulation.csv',index=False)
    table().to_csv('upgrade/s4.csv',index=False)
    print(summary(data))
    a=np.load('upgrade/cb0_shake.npz')
    d=Diagnostic(layout(.109,.157,.161),1/.008333)
    rows=[]
    for i,j in [(13,19),(12,20)]:
        t,x=a['t'],a['x']
        rows.append(dict(start=i,end=j,**d(x[(t>=2)&(t<10)],x[(t>=i)&(t<j)])))
    print(rows)
    pd.DataFrame(rows).to_csv('upgrade/cb0.csv',index=False)
if __name__=='__main__':main()
