"""Pixel-only motion, cross-modal agreement and simulated telemetry."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import cv2,numpy as np
cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)

def packets(d,i):
    j=21*i
    return [d['jpg'][l:r].tobytes() for l,r in zip(d['ptr'][j:j+21],d['ptr'][j+1:j+22])]

def decode(payload):
    frame=cv2.imdecode(np.frombuffer(payload,np.uint8),cv2.IMREAD_GRAYSCALE)
    if frame is None or frame.shape!=(72,128):raise ValueError('invalid camera')
    return frame

def optical(prev,img):
    pts=cv2.goodFeaturesToTrack(prev,80,.008,3)
    if pts is None:return np.zeros(9)
    end,ok,err=cv2.calcOpticalFlowPyrLK(prev,img,pts,None,winSize=(11,11),maxLevel=2)
    mask=(ok.ravel()==1)&(err.ravel()<25)
    if not mask.any():return np.zeros(9)
    u=pts[mask,0];delta=end[mask,0]-u
    v=np.median(delta,axis=0)
    dev=np.linalg.norm(delta-v,axis=1)
    center=np.abs(u[:,0]-64)<28
    expansion=np.sum(delta*(u-[64,32]),axis=1)/(np.sum((u-[64,32])**2,axis=1)+25)
    return np.r_[v,np.median(dev),np.percentile(dev,90),np.median(expansion),
                 np.median(dev[center]) if center.any() else 0,
                 np.median(dev[~center]) if (~center).any() else 0,mask.mean(),len(u)/80]

def observe(images):
    out=[]
    for j,img in enumerate(images):
        if j:
            diff=cv2.absdiff(prev,img)
            out.append(np.r_[optical(prev,img),diff.mean()/255,diff[:,38:90].mean()/255,
                             cv2.resize(img,(12,8),interpolation=cv2.INTER_AREA).ravel()/255])
        prev=img
    return np.stack(out)

def telemetry(x):
    a=np.diff(x,axis=0)*10
    return np.c_[x[1:],a,np.diff(a,axis=0,prepend=a[:1])*10]

def summarize(m):
    return np.r_[m.mean(0),m.std(0),m.min(0),m.max(0),np.abs(np.diff(m,axis=0)).max(0),m[-1]-m[0]]

def agreement(s,v):
    # Standardized impulse shape and lag. Optical tracks have no metric speed interpretation.
    def norm(a):return (a-a.mean())/(a.std()+1e-6)
    a=norm(np.linalg.norm(s[:,3:5],axis=1))
    b=norm(np.abs(np.diff(v[:,3],prepend=v[0,3]))+v[:,5])
    corr=np.correlate(a,b,'full')[17:22]/20
    return np.r_[corr[2],corr.max(),abs(np.argmax(a)-np.argmax(b))/20,
                 np.max(a*b),np.mean(v[:,7]),np.mean(v[:,8])]

def family(f):
    d=dict(np.load(f'family{f}.npz'))
    z=np.stack([observe(map(decode,packets(d,i))) for i in range(len(d['t']))])
    assert np.isfinite(z).all()
    np.save(f'motion{f}.npy',z)
    print('motion',f,z.shape,flush=True)

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as ex:list(ex.map(family,range(5)))
