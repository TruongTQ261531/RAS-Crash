"""Separate verification path for primary inference. No estimator imports."""
import hashlib,json,itertools
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.signal import butter,sosfiltfilt
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def rms(v):return np.sqrt(np.mean(v*v))
def check(k,phase,raw):
    f=Path('results')/phase/k
    row=pd.read_csv(f/'mechanism.csv').iloc[0]
    assert row.key==k and row['case']=='primary'
    z=np.load(f/'wave.npz')
    h,n,m,p=[z[a] for a in ('mrualpha','figure','registered','predicted')]
    d=n-m
    np.testing.assert_allclose([row.orig,row.reg,row['corr'],row.gain_model,row.gain_spin,row.gain,row.absolute],
       [rms(n-h),rms(m-h),np.corrcoef(d,p)[1,0],1-rms(d-p)/rms(d),1-rms(d-p)/rms(d+h/2),1-rms(m-h)/rms(n-h),rms(n-h)-rms(m-h)],atol=1e-12,rtol=0)
    assert int(pd.read_csv(f/'assignments.csv').affine.idxmin())==row.chosen
    if not raw:return
    # Re-read CSV columns; no GPS, no reuse of interpolation cache
    meta=json.load(open('inputs.json'))[k]
    a=[]
    for item in meta['files']:
        path=Path('/workspace/scratch/autodata')/(k+'_'+item['id']+'.csv')
        if meta['role']=='legacy':path=Path('/workspace/scratch/straw')/(str(meta['conf'])+'_'+item['id']+'.csv')
        b=path.read_bytes()
        assert hashlib.sha1(('blob %d\0'%len(b)).encode()+b).hexdigest()==item['sha']
        if item['id']=='MRU':
            mr=pd.read_csv(path,usecols=[1,8,9,10]).values
        else:
            v=pd.read_csv(path,usecols=[1,2,3,4]).values
            v[:,0]=np.unwrap(v[:,0],period=2**32)
            a.append(v)
    tick=a[1][0,0]
    for v in a:v[:,0]+=round((tick-v[0,0])/2**32)*2**32
    samples=np.arange(max(v[1,0] for v in a),min(v[-1,0] for v in a)+.01,8333)
    data=np.stack([np.stack([np.interp(samples,v[1:,0],v[1:,i]) for i in [1,2,3]],axis=1) for v in a],axis=1)
    t=(samples-tick)*1e-6
    data-=data[(t>=2)&(t<10)].mean(0)
    X,Y,Z=([.116,.166,.08] if meta['conf']==2 else [.109,.157,.161])
    positions=np.array([[-X,Y,-Z],[X,-Y,-Z],[X,Y,-Z],[-X,-Y,-Z],[-X,-Y,Z],[X,Y,Z],[-X,Y,Z],[X,-Y,Z]])
    sos=butter(4,4,fs=1/.008333,output='sos')
    def lp(v):return sosfiltfilt(sos,v,axis=0)
    shake=lp(data[(t>=13)&(t<19)])
    errors=[]
    idx=(t>=26)&(t<t[-1]-2)
    np.testing.assert_allclose(t[idx],z['t'],rtol=0,atol=1e-10)
    for j,order in enumerate(itertools.permutations(range(4))):
        v=positions.copy();v[:4]=positions[list(order)]
        q,_=np.linalg.qr(np.column_stack((np.ones(8),v)))
        errors.append(np.sum((shake-q@(q.T@shake))**2)/len(shake))
        if j in (0,17):
            estimate=lp(.5*(data[:,:,1]@v[:,0]/(8*X**2)-data[:,:,0]@v[:,1]/(8*Y**2)))
            np.testing.assert_allclose(estimate[idx],n if j==0 else m,atol=1e-9,rtol=0)
    np.testing.assert_allclose(errors,pd.read_csv(f/'assignments.csv').affine,atol=1e-9,rtol=0)
    L=mr[:,0]
    g=np.deg2rad(mr[:,1:])
    g-=g[(L>=2)&(L<10)].mean(0)
    w=np.stack([np.interp(t+row.lag,L,i) for i in g.T],1)
    alt=np.diff(lp(w[:,2]),n=1)/.008333
    href=.5*(alt[1:]+alt[:-1])
    np.testing.assert_allclose(href[idx[1:-1]],h,atol=1e-8,rtol=0)
    # derive the transfer via the full matrix rather than the scalar formula
    T=(positions[[2,3,1,0,4,5,6,7]].T@positions)@np.linalg.inv(positions.T@positions)
    L=lp(np.cross(w[:,None,:],np.cross(w[:,None,:],np.eye(3))).transpose(0,2,1))
    ax=np.gradient(lp(w),.008333,axis=0)
    F=L+np.cross(np.eye(3),ax[:,None,:])
    Q=F@(T-np.eye(3))
    np.testing.assert_allclose((Q[:,1,0]-Q[:,0,1])[idx]/2,p,atol=1e-8,rtol=0)
if __name__=='__main__':
    import sys
    for key,v in json.load(open('inputs.json')).items():
        phase='dev' if v['role']=='legacy' else v['role']
        check(key,phase,'--raw' in sys.argv)
        print(key,'ok',flush=True)
