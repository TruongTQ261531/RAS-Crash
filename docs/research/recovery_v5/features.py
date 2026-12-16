"""Shared training and serving features. The label clock is never passed here."""
import os,sys
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
from pathlib import Path
for name in ['recovery_v4','v4']:
    p=Path(__file__).resolve().parent.parent/name
    if (p/'motion.py').exists():sys.path.insert(0,str(p));break
import numpy as np,cv2
from motion import observe,summarize,decode
def sense(x):
    jerk=np.diff(x[:,:3],axis=0)
    h=np.linalg.norm(x[1:,:2],axis=1)
    j=np.linalg.norm(jerk[:,:2],axis=1)
    pulse=h.reshape(20,10).max(1)
    # Support in samples at half peak and vertical/horizontal shock balance.
    width=np.sum(h>=.5*h.max())
    vertical=np.max(abs(x[:,2]))
    obs=np.array([float(width<=2),float(h.max()<9.81),float(vertical>h.max()),
                  width/200,vertical/(h.max()+.1),float(np.mean(h>19.62))])
    z=np.r_[summarize(x),summarize(jerk),h.max(),j.max(),x[:,:3].sum(0)*.01,
            np.std(h),np.std(j),np.percentile(h,[50,90,99]),obs]
    return z,pulse,obs

def view(images):
    v=observe(images)
    return v

def visrow(v):
    return np.r_[summarize(v[:,:11]),v[-1,11:],v[:,11:].std(0)]

def tracking(v):
    return np.array([v[:,7].mean(),v[:,8].mean(),np.std(v[:,11:]),v[:,9].mean()])

def guard(v):
    q=tracking(v)
    return bool(q[0]>=.2 and q[1]>=.03 and q[2]>.015 and q[3]>1e-4)

def sync(p,v):
    a=p/(np.linalg.norm(p)+1e-7)
    cue=np.abs(np.diff(v[:,4],prepend=v[0,4]))*30+abs(v[:,5]-v[:,6])
    b=cue/(np.linalg.norm(cue)+1e-7)
    k=np.argmax(a);loc=v[max(0,k-1):k+2,:11]
    return np.r_[a@b,np.max(np.correlate(a,b,'full')[18:21]),abs(k-np.argmax(cue))/20,
            loc.mean(0),loc.max(0),np.average(v[:,:11],axis=0,weights=a+.001)]

def gen(names):
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex:list(ex.map(part,names))
def part(name):
    d=np.load(name+'.npz')
    a=np.stack([view(list(map(decode,row))) for row in d['jpg']])
    assert np.isfinite(a).all()
    np.save(name+'.npy',a)
    print(name,a.shape,sum(map(guard,a)),flush=True)

names=['TRAINA','CALA','DEVELOPMENTA','DEVELOPMENTB']
if __name__=='__main__':gen(names)
