"""Offline sensitivity. Never substitute repaired windows for the runtime validator."""
from learn5 import *
from infer import Engine
from scipy.signal import resample_poly
import csv
def distort(x,name,seed=731):
    r=np.random.default_rng(seed)
    x=x.copy()
    s=np.arange(201.)
    if name=='50Hz':
        sub=resample_poly(x,1,2,axis=1,padtype='line')
        x=np.stack([np.stack([np.interp(s,s[::2],a) for a in u.T],1) for u in sub])
    if name=='clip':x[:,:,:3]=np.clip(x[:,:,:3],-19.62,19.62)
    if name=='rotation':
        a=np.deg2rad(10)
        x[:,:,:2]=x[:,:,:2]@np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
    if name in ['noise','combined']:x+=r.normal(size=x.shape)*[.25,.25,.25,.02]
    if name in ['drop','jitter']:
        j=(s<95)|(s>=105) if name=='drop' else s>=0
        for u in x:
            times=s[j].copy()
            if name=='jitter':times[1:-1]+=r.uniform(-.2,.2,len(times)-2)
            for a in u.T:a[:]=np.interp(s,times,a[j])
    return x
def perturb(name):
    m=Engine()
    d=dict(np.load('dev.npz'));x=d['x'];y=d['y']
    x=distort(x,name)
    cached=np.concatenate([np.load(q+'.npy') for q in names[2:]])
    out=[]
    for u,b,v in zip(x,d['jpg'],cached):
        if name in ['blur','combined','dark','jpeg','block','half','delay']:
            frames=list(map(decode,b))
            if name in ['blur','combined']:frames=[cv2.GaussianBlur(a,(5,5),0) for a in frames]
            if name=='dark':frames=[(a*.55).astype('uint8') for a in frames]
            if name=='jpeg':frames=[decode(cv2.imencode('.jpg',a,[1,15])[1]) for a in frames]
            if name=='block':
                for a in frames:a[18:54,32:96]=0
            if name=='half':frames=[frames[k-k%2] for k in range(21)]
            if name=='delay':frames=[frames[0]]+frames[:-1]
            v=view(frames)
        ps,state=m.sensor(u,None)
        pf=m.fusion(state,v)
        out.append((ps,ps>=m.st,ps if pf is None else pf,pf is not None and pf>=m.ft,pf is not None))
    z=np.asarray(out);res=[]
    for label,j in [('sensor',0),('confirmation',2)]:
        a=z[:,j:j+2]
        res.append(dict(condition=name,branch=label,scored=int(z[:,4].sum()) if j else len(y),
          provisional_unconfirmed=int(sum((z[:,1]>0)&(z[:,3]==0))) if j else 0,**metrics(y,a)))
    print(name,flush=True)
    return res
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex:
        rows=sum(ex.map(perturb,'clean 50Hz drop jitter rotation noise clip blur combined dark jpeg block half delay'.split()),[])
    with open('ROBUSTNESS_RESULTS.csv','w') as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
