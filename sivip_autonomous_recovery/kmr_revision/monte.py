import sys
from pathlib import Path
sys.path.insert(1,str(Path(__file__).resolve().parent.parent))
from sim_identifiability import generate
from kmr_select import run,filt
from ig_cfd import layout
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import numpy as np
import pandas as pd

def trial(ratio):
    rng=np.random.default_rng(48000+round(100*ratio))
    r=layout(.15*ratio,.15,.10)
    t=np.arange(240)[:,None]/40-2
    rows=[]
    for noise,angle,mm,amp,j in product([.005,.03,.1],[0,1,2],[0,1.5,3],[0,.003,.04,.2,.8],range(24)):
        freq=2*np.pi*rng.uniform(.45,1.6,3)
        scale=amp*np.array([.45,.55,1])*rng.choice([-1,1],3)
        w=scale*np.sin(freq*t)**2*(t>=0)
        alpha=scale*freq*np.sin(2*freq*t)*(t>=0)
        f=1.5*np.sin(t*rng.uniform(1,10,3))*(t>=0)
        x,snr=generate(rng,r,j,w,alpha,f,noise,angle,mm)
        x-=x[:80].mean(0)
        estimates=run(x[:80],filt(x,40)[80:],r,40)
        for method,v in estimates.items():
            rows.append(dict(aspect=ratio,noise_a=noise,deg=angle,mm=mm,amp=amp,snr=snr*np.sqrt(1.5),truth=j,method=method,**v))
    print(ratio,len(rows),flush=True)
    return pd.DataFrame(rows)
if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        data=pd.concat(pool.map(trial,[.5,.75,1,1.5,2]),ignore_index=True)
    data.to_csv('mc.csv.gz',index=False)
