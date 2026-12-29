"""Build separate acceleration and score arrays. Never include GNSS or absolute civil time."""
from pathlib import Path
import numpy as np,pandas as pd,hashlib,json,sys
from scipy.interpolate import interp1d
from concurrent.futures import ProcessPoolExecutor
BASE=Path(sys.argv[1]) if __name__=='__main__' and len(sys.argv)>1 else Path('/workspace/scratch')
RAW=BASE/'kmr/raw'
CACHE=BASE/'kmr/signal'
EXT=json.load(open('extended.json'))['records']
OLD=json.load(open('../inputs.json'))


def rescue(data):
    ref=data['10']
    cut=ref[(ref[:,0]-ref[0,0]>=12e6)&(ref[:,0]-ref[0,0]<20e6)]
    def unit(x):
        y=(x-x.mean(0)).ravel()
        return y/np.linalg.norm(y)
    a=unit(cut[:,1:4])
    rows=[]
    for i,d in data.items():
        if i in ('6','10'):continue
        delta=ref[-1,0]-d[-1,0]
        fn=interp1d(d[1:,0]+delta,d[1:,1:4],axis=0,bounds_error=True)
        peak,j=max((a@unit(fn(cut[:,0]-j*8333)),j) for j in range(-48,49))
        d[:,0]+=delta+j*8333
        rows.append([i,delta/1e6,j,peak,bool(peak>=.50 and abs(j)<48)])
    return rows
def parse(item):
    k,record=item
    data={}
    for f in record['files']:
        i=f['id']
        if k in EXT: p=RAW/f'{k}_{i}.csv'
        elif record['role']=='legacy':p=BASE/'straw'/f"{record['conf']}_{i}.csv"
        else:p=BASE/'autodata'/f'{k}_{i}.csv'
        raw=p.read_bytes()
        assert len(raw)==f['size'] and hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==f['sha'],p
        if i=='MRU':
            if k.startswith('TT'):
                v=pd.read_csv(p,usecols=range(2,9))
                u=pd.to_datetime(v.iloc[:,0],format='mixed')
                u=(u-u.iloc[0]).dt.total_seconds().to_numpy()
                g=v.iloc[:,1:4].to_numpy(float)
                m=v.iloc[:,4:7].to_numpy(float)
            else:
                v=pd.read_csv(p,usecols=[1,5,6,7,8,9,10])
                u=v.iloc[:,0].to_numpy(float)
                m=v.iloc[:,1:4].to_numpy(float)
                g=v.iloc[:,4:7].to_numpy(float)
            assert np.all(np.diff(u)>0) and np.isfinite(m).all() and np.isfinite(g).all()
        else:
            v=pd.read_csv(p,usecols=list(range(1,8))).to_numpy(float)
            assert np.isfinite(v).all()
            if i=='9':anchor=v[0,0]
            v[:,0]=anchor+(v[:,0]-anchor+2**31)%2**32-2**31
            assert np.min(np.diff(v[:,0]))>0
            data[i]=v
    if k.startswith("RN"): clocks[k]=rescue(data)
    arr=[data[str(i)] for i in [9,10,11,15,5,7,8,12]]
    grid=np.arange(max(a[1,0] for a in arr),min(a[-1,0] for a in arr)+.1,8333)
    t=(grid-data['10'][0,0])/1e6
    values=np.stack([interp1d(a[1:,0],a[1:,1:],axis=0,bounds_error=True)(grid) for a in arr],1)
    assert t[0]<2 and t[-1]>24
    np.savez(CACHE/(k+'.npz'),t=t,x=values[:,:,:3])
    np.savez(CACHE/(k+'_ref.npz'),u=u,m=m*9.80665,g=np.deg2rad(g),upper=np.deg2rad(values[:,4:,3:]))
    return dict(key=k,conf=record['conf'],n=len(t),start=t[0],end=t[-1],ref_n=len(u),ref_end=u[-1],
                ceiling_n=len(data.get('6',[])),max_dot_step_us=max(np.diff(a[:,0]).max() for a in arr),
                ref_max_step_s=np.diff(u).max())
if __name__=='__main__':
    clocks={}
    BASE=Path(sys.argv[1]) if len(sys.argv)>1 else Path('/workspace/scratch')
    RAW=BASE/'kmr/raw'
    CACHE=BASE/'kmr/signal'
    CACHE.mkdir(exist_ok=True,parents=True)
    rows=[]
    for k,v in {**OLD,**EXT}.items():
        rows.append(parse((k,v)))
    pd.DataFrame(rows).to_csv('support.csv',index=False)
    pd.DataFrame([[k,*a] for k,v in clocks.items() for a in v],columns=['key','id','end_adjust_s','step','peak','pass']).to_csv('clock_exception.csv',index=False)
