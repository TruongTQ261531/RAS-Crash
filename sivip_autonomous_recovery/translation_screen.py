"""Follow-up, not part of the original external transfer."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import numpy as np
import pandas as pd
from ig_cfd import Diagnostic,layout,P
from sim_identifiability import generate,summary

def rms(x):
    return np.sqrt(np.mean(np.sum(x*x,axis=-1)))

def exclude_translation(rest,dyn,angle_cap=2.):
    a=dyn-rest.mean(0)
    delta=2*np.sin(np.deg2rad(angle_cap)/2)
    scale=delta/np.cos(np.deg2rad(angle_cap))
    eps=1.5*rms(rest-rest.mean(0))
    common=a.mean(1,keepdims=True)
    return rms(a-common)>scale*rms(common)+(1+scale)*eps

def run(ratio):
    rng=np.random.default_rng(27000+round(100*ratio))
    r=layout(.15*ratio,.15,.10)
    g=Diagnostic(r,40)
    t=np.arange(240)[:,None]/40
    rows=[]
    for sigma,deg,mm,amp,rep,j in product([.005,.03,.1],[0,1,2],[0,1.5,3],[0,.003,.04,.2,.8],range(4),range(24)):
        freq=2*np.pi*rng.uniform(.45,1.6,3)
        ph=(t-2)*freq
        mag=amp*np.array([.45,.55,1.])*rng.choice([-1,1],3)
        w=mag*np.sin(ph)**2*(t>=2)
        alpha=freq*mag*np.sin(2*ph)*(t>=2)
        f=np.sin((t-2)*rng.uniform(1,10,3))*(t>=2)*1.5
        v,_=generate(rng,r,j,w,alpha,f,sigma,deg,mm)
        original=g(v[:80],v[80:])['label']
        ok=exclude_translation(v[:80],v[80:])
        rows.append([ratio,sigma,deg,mm,amp,rep,j,original,ok,original if ok else -1])
    return pd.DataFrame(rows,columns='ratio sigma deg mm amp rep truth original excluded_translation label'.split())

def aggregate(d):
    out=[]
    for field in ['original','label']:
        z=d.assign(label=d[field])
        out.append(dict(method=field,amplitude=-1,**summary(z)))
        for amp,v in z.groupby('amp'):out.append(dict(method=field,amplitude=amp,**summary(v)))
    return pd.DataFrame(out)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        df=pd.concat(pool.map(run,[.5,.75,1.,1.5,2.]),ignore_index=True)
    df.to_csv('upgrade/guard_trials.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    a=aggregate(df)
    a.to_csv('upgrade/guard.csv',index=False)
    print(a.to_string(index=False))
