"""Synthetic model. Common random numbers across matched stress levels."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import numpy as np,pandas as pd
from scipy.spatial.transform import Rotation
from src.geometry import layout,index,TURN
from src.gates import support
from src.selectors import decide
SEEDS=dict(standard=37841219,joint=71382651,tilt=48169273,jitter=60482913,independent=90831257,coherent=17269543)
def cells(name):
    if name=='standard':return product(['multi'],[0,.003,.04,.2,.8],[0,1,2],range(1080))
    if name=='joint':return product(['multi'],[.8],[0,1,2],range(800))
    if name=='tilt':return product(['level_trans','held_tilt','cont_pitch'],[0],[1,2,2.5,3,4,5],range(480))
    if name=='jitter':return product(['level_trans','car_turn'],[0,2,5,10],[1.5],range(600))
    return product(['weak_turn'],[0,.08,.18] if name=='independent' else [0,.05,.1,.15,.2],[1.5],range(1200))
def trial(name,cell):
    mode,x,deg,i=cell
    rng=np.random.default_rng([SEEDS[name],i,int(1000*x) if name=='standard' else 0])
    joint=name=='joint'
    j=int(TURN[i%4]) if joint else i%24
    r=layout('C2',False)
    def unit():
        u=rng.normal(size=(8,3))
        return u/np.linalg.norm(u,axis=1,keepdims=True)
    p=r[index(j,joint)]
    paired=name=='tilt' and (i//24)%2
    axes=unit()
    if paired:
        axes[:]=0
        axes[:,2]=np.sign(p[:,0])
    mm=[0,1.5,3][(i//24)%3] if name=='standard' else 0
    p=p+mm*.001*unit()
    rot=Rotation.from_rotvec(axes*np.deg2rad(deg)).as_matrix()
    delays=rng.uniform(-.5,.5,(1,8,1))*(x*.001 if name=='jitter' else 0)
    t=(np.arange(240)/40-2)[:,None,None]+delays
    on=t>=0
    f=on*np.sin(t*rng.uniform(1,8,3))*[3,.4,.2]
    angle=0*t
    w=np.zeros_like(f)
    a=w.copy()
    if mode=='multi':
        freq=2*np.pi*rng.uniform(.45,1.6,3)
        scale=x*np.array([.45,.55,1])*rng.choice([-1,1],3)
        w=scale*np.sin(freq*t)**2*on
        a=scale*freq*np.sin(2*freq*t)*on
        f=on*1.5*np.sin(t*rng.uniform(1,10,3))
    if mode in ('held_tilt','cont_pitch'):
        peak=np.deg2rad(10)
        angle=peak*on
        if mode=='cont_pitch':
            angle=angle*np.sin(np.pi*t/2)**2
            w[:,:,1:2]=peak*np.pi/2*on*np.sin(np.pi*t)
            a[:,:,1:2]=peak*np.pi**2/2*on*np.cos(np.pi*t)
    if mode in ('weak_turn','car_turn'):
        amp=.4 if mode=='car_turn' else rng.uniform(.08,.24)
        k=2 if mode=='car_turn' else rng.uniform(1.2,2.4)
        w[:,:,2:]=amp*on*np.sin(k*t)**2
        a[:,:,2:]=amp*k*on*np.sin(2*k*t)
        f*=.4 if mode=='car_turn' else .15
    f=f+9.80665*np.concatenate([-np.sin(angle),0*t,np.cos(angle)],2)
    force=np.cross(a,p)+np.cross(w,np.cross(w,p))
    y=f+force
    if mode=='weak_turn':
        n=4 if name=='independent' else 1
        y[:,4:]+=x*np.sqrt(2)*np.sin(2*np.pi*t[:,4:]*rng.uniform(1,4,(n,3))+rng.uniform(0,2*np.pi,(n,3)))*on[:,4:]
    y=np.einsum('sij,tsj->tsi',rot,y)+rng.normal(0,.00912,y.shape)
    truth=-2 if mode in ('held_tilt','level_trans') or (mode=='multi' and not x) else j
    return dict(grid=name,mode=mode,level=x,deg=deg,rep=i,paired=int(paired),perm=j,truth=truth,
                snr=np.sqrt((force[80:]**2).mean())/.00912,**decide(support(y[:80],y,40,80),r,joint))
def batch(item):
    name,rows=item
    return [trial(name,row) for row in rows]
def run(names):
    from experiments.lock import check
    check('SIM_LOCK')
    with ProcessPoolExecutor(3) as pool:
        for name in names:
            todo=list(cells(name))
            batches=pool.map(batch,[(name,todo[i:i+60]) for i in range(0,len(todo),60)])
            d=pd.DataFrame([r for b in batches for r in b])
            d.to_csv('results/'+name+'.csv.gz',index=False,compression={'method':'gzip','mtime':0})
            print(name,len(d),flush=True)
