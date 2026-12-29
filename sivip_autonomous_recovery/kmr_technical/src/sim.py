from pathlib import Path
from itertools import product
import numpy as np,pandas as pd
from scipy.spatial.transform import Rotation
from concurrent.futures import ProcessPoolExecutor
from ig_cfd import layout
from sim_identifiability import generate
from kmr_select import filt,P
from methods import compare
ROOT=Path(__file__).resolve().parents[1]
t=np.arange(240)[:,None]/40-2
def score(x,r):
    centered=x-x[:80].mean(0)
    return compare(centered[:80],filt(centered,40)[80:],r,40)
def fresh(i):
    rng=np.random.default_rng(np.random.SeedSequence([8149913,i]))
    aspect=[.5,.75,1,1.5,2][i]
    r=layout(.15*aspect,.15,.10)
    for noise,deg,mm,amp,j in product([.005,.03,.1],[0,1,2],[0,1.5,3],[0,.003,.04,.2,.8],range(24)):
        freq=2*np.pi*rng.uniform(.45,1.6,3)
        scale=amp*np.array([.45,.55,1])*rng.choice([-1,1],3)
        w=scale*np.sin(freq*t)**2*(t>=0)
        alpha=scale*freq*np.sin(2*freq*t)*(t>=0)
        f=1.5*np.sin(t*rng.uniform(1,10,3))*(t>=0)
        x,snr=generate(rng,r,j,w,alpha,f,noise,deg,mm)
        yield dict(aspect=aspect,noise=noise,deg=deg,mm=mm,amp=amp,perm=j,truth=j if amp else -2,
                   snr=snr*np.sqrt(1.5),**score(x,r))

def stress(i):
    mode,tilt,deg=list(product(['random','paired'],['level','held','rolling'],[1,2,2.1,2.5,3,4,5]))[i]
    rng=np.random.default_rng(7819201)
    r=layout(.116,.166,.08)
    # 10-degree incline acquired after rest during an omitted interval, or continuous body pitch.
    active=(t>=0)
    k=np.pi
    peak=np.deg2rad(10)
    angle=peak*active*(np.sin(k*t/2)**2 if tilt=='rolling' else float(tilt=='held'))
    w=np.zeros((240,3));alpha=w.copy()
    if tilt=='rolling':
        w[:,1:2]=peak*k/2*np.sin(k*t)*active
        alpha[:,1:2]=peak*k*k/2*np.cos(k*t)*active
    gravity=9.80665*np.hstack([-np.sin(angle),angle*0,np.cos(angle)])
    for sd,mm,j in product([.005,.00912,.03],[0,1.5,3],range(24)):
        def unit():
            v=rng.normal(size=(8,3))
            return v/np.linalg.norm(v,axis=1,keepdims=True)
        p=r.copy();p[:4]=r[P[j]]
        axes=unit()
        if mode=='paired':
            axes[:]=0;axes[:,2]=np.sign(p[:,0])
        p+=unit()*mm/1000
        rot=Rotation.from_rotvec(axes*np.deg2rad(deg)).as_matrix()
        common=gravity+active*np.sin(t*rng.uniform(1,8,3))*[3.,.4,.2]
        x=common[:,None,:]+np.cross(alpha[:,None],p)+np.cross(w[:,None],np.cross(w[:,None],p))
        obs=np.einsum('sij,tsj->tsi',rot,x)+rng.normal(0,sd,x.shape)
        yield dict(mode=mode,tilt=tilt,deg=deg,sd=sd,mm=mm,perm=j,truth=j if tilt=='rolling' else -2,**score(obs,r))
def batch(task):
    kind,i=task
    d=pd.DataFrame((fresh if kind=='fresh' else stress)(i))
    print(kind,i,len(d),flush=True)
    return d
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        for kind,count in [('fresh',5),('stress',42)]:
            a=pd.concat(pool.map(batch,[(kind,i) for i in range(count)]))
            a.to_csv(ROOT/'results'/(kind+'.csv.gz'),index=False,compression={'method':'gzip','mtime':0})
