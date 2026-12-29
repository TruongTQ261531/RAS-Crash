"""Extract SI clock and rate channels only. Requires authorized local historical inputs."""
import json,sys,hashlib
from pathlib import Path
import numpy as np
import pandas as pd

def extract(root,k,m):
    data=[]
    for f in m['files']:
        p=root/('straw/'+str(m['conf']) if m['role']=='legacy' else 'autodata/'+k)
        p=Path(str(p)+'_'+f['id']+'.csv')
        b=p.read_bytes()
        assert hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()==f['sha']
        if f['id']=='MRU':
            z=pd.read_csv(p,usecols=[1,5,6,7,10]).to_numpy()
            u=z[:,0]
        else:
            a=pd.read_csv(p,usecols=[1,2,3,4,7]).to_numpy()
            if not data:epoch=a[0,0]
            a[:,0]=(a[:,0]-epoch+2**31)%2**32-2**31+epoch
            data.append(a)
    origin=data[1][0,0]
    tick=np.arange(max(a[1,0] for a in data),min(a[-1,0] for a in data)+.1,8333)
    t=(tick-origin)/1e6
    tick=tick[t<24]
    d=np.array([[np.interp(tick,a[1:,0],c) for c in a[1:,1:].T] for a in data])
    g=np.deg2rad(z[:,4])
    return dict(t0=t[0],count=len(t),a=d[:,:3].mean(0).T,rest=np.deg2rad(np.median(d[:,3],axis=0))[(t[t<24]>=2)&(t[t<24]<10)],
                u=u,m=z[u<31,1:4]*9.80665,g=g-g[(u>=2)&(u<10)].mean())

if __name__=='__main__':
    for k,m in json.load(open('inputs.json')).items():
        obj=extract(Path(sys.argv[1]),k,m)
        p=Path('upgrade/time')/(k+'.npz')
        if '--write' in sys.argv:np.savez_compressed(p,**obj)
        with np.load(p) as v:
            for name in v.files:np.testing.assert_array_equal(obj[name],v[name])
        print(k,'clock inputs match',flush=True)
