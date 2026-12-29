from methods import compare
from kmr_select import filt,P,skew
from ig_cfd import layout
from scipy.spatial.transform import Rotation
from itertools import product
from concurrent.futures import ProcessPoolExecutor
from probe import ROOT
import pandas as pd,numpy as np
def witness(rest,x,r,fs):
    # Known upper map. Triangle + Minkowski bounds for perturbations to the skew.
    u=r[4:,:2]
    H=np.linalg.pinv(u)
    b=round(fs/4)
    stat=rest[:,4:]-rest[:,4:].mean(0)
    rms=lambda v:np.sqrt(np.mean(v**2))
    noise=rms(skew(H@filt(stat,fs)[b:-b,:,:2]))
    a=x[:,4:]
    power=rms(skew(H@a[:,:,:2]))
    c=2*np.sin(np.deg2rad(5)/2)
    bound=rms((np.linalg.norm(a,axis=2)@np.linalg.norm(H,axis=0))*c/2)
    return dict(yaw=power,mount=bound,rest_rms=noise,allow=bool(power>bound+4*noise))

def trial(params):
    mode,deg,state=params
    rng=np.random.default_rng(3617003)
    t=np.arange(240)/40-2
    active=t>=0
    moving=state in ['pitch','combined']
    b=np.deg2rad(10)*active*(np.sin(np.pi*t/2)**2 if moving else float(state=='held'))
    db=np.deg2rad(10)*active*np.pi/2*np.sin(np.pi*t)*moving
    ddb=np.deg2rad(10)*active*np.pi**2/2*np.cos(np.pi*t)*moving
    dz=1.2*active*np.sin(np.pi*t)**2*(state=='combined')
    ddz=1.2*active*np.pi*np.sin(2*np.pi*t)*(state=='combined')
    s,c=np.sin(b),np.cos(b)
    w=np.c_[-s*dz,db,c*dz][:,None]
    alpha=np.c_[-c*db*dz-s*ddz,ddb,c*ddz-s*db*dz][:,None]
    g=9.80665*np.c_[-s,b*0,c]
    r=layout(.116,.166,.08)
    rows=[]
    for sd,j in product([.005,.00912,.03],range(24)):
        def unit():
            v=rng.normal(size=(8,3))
            return v/np.linalg.norm(v,axis=1,keepdims=True)
        p=r.copy();p[:4]=r[P[j]]
        axis=unit()
        if mode=='paired':
            axis*=0;axis[:,2]=np.sign(p[:,0])
        p+=unit()*.0015
        mat=Rotation.from_rotvec(axis*np.deg2rad(deg)).as_matrix()
        common=g+active[:,None]*np.sin(t[:,None]*rng.uniform(1,8,3))*[3.,.4,.2]
        clean=common[:,None,:]+np.cross(alpha,p)+np.cross(w,np.cross(w,p))
        obs=np.einsum('sij,tsj->tsi',mat,clean)+rng.normal(0,sd,clean.shape)
        obs-=obs[:80].mean(0)
        x=filt(obs,40)[80:]
        info=witness(obs[:80],x,r,40)
        d=compare(obs[:80],x,r,40)
        rows.append(dict(mode=mode,deg=deg,state=state,perm=j,sd=sd,truth=-2 if state in ['level','held'] else j,
            **info,**d,guarded=d['Dual'] if info['allow'] else -1))
    return pd.DataFrame(rows)
if __name__=='__main__':
    from real_eval import load
    out=ROOT/'results'
    with ProcessPoolExecutor(3) as pool:
        b=pd.concat(pool.map(trial,product(['random','paired'],[2,2.5,3,5],['level','held','pitch','combined'])))
    b.to_csv(out/'guard.csv.gz',index=False,compression={'method':'gzip','mtime':0})
    real=pd.read_csv(out/'observed.csv')
    rows=[]
    for v in real.itertuples():
        info=witness(*load(v.source))
        rows.append(dict(key=v.key,group=v.group,**info,Dual=v.Dual,guarded=v.Dual if info['allow'] else -1))
    pd.DataFrame(rows).to_csv(out/'guard_real.csv',index=False)
