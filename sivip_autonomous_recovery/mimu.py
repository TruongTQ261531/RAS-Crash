"""H. Carlsson's MIMU4444 dynamic recordings. MIT notice in upgrade/mimu/LICENSE."""
from pathlib import Path
import sys, hashlib
import numpy as np
import pandas as pd
from ig_cfd import P, layout, Diagnostic, skew_trace

BASE=Path('upgrade/mimu')
ORDER=np.array([2,8,6,4,3,5,1,7])-1

def parse(path):
    import h5py
    xyz=np.loadtxt(BASE/'IMU_positions.csv',delimiter=',',skiprows=1,usecols=range(1,9))
    r=layout(.00945,.00945,.001)
    np.testing.assert_allclose(xyz.T[ORDER],r,atol=1e-12)
    with h5py.File(path) as f:
        np.testing.assert_array_equal(f.attrs['active_imus'].ravel(),[3,4,5,6,27,28,29,30])
        t=f['dynamic/time'][:].flatten()
        np.testing.assert_allclose(np.diff(t),.016,rtol=0,atol=1e-6)
        def acc(key):
            # read only XYZ accelerometer columns
            return np.stack([f[key][:,6*i:6*i+3] for i in ORDER],axis=1)
        static=[acc(f'static/{j:02}') for j in range(1,21)]
        dyn=acc('dynamic/measurements')
    assert len(t)==len(dyn)
    g=np.stack([s.mean(0) for s in static])
    tf=[]
    error=[]
    for i in range(8):
        A=np.column_stack((g[:,i],np.ones(20)))
        m,_,rank,_=np.linalg.lstsq(A,g[:,4],rcond=None)
        if rank!=4:raise ValueError('static poses lack rank')
        tf.append(m)
        error.append(np.sqrt(np.mean((A@m-g[:,4])**2)))
    tf=np.array(tf)
    def align(x):return np.einsum('tij,ijk->tik',x,tf[:,:3])+tf[:,3]
    return dict(rest=align(static[0]),motion=align(dyn),r=r,tf=tf,error=error,t=t)

def injections(rest,motion,r,fs):
    diag=Diagnostic(r,fs)
    rows=[]
    for j,order in enumerate(P):
        idx=np.r_[order,4:8]
        result=diag(rest[:,idx],motion[:,idx])
        rows.append(dict(truth=j,**result,correct=result['label']==j))
    return pd.DataFrame(rows)

def evaluate(i,raw=None,write=False):
    path=BASE/f'exp_{i}.npz'
    if raw:
        z=parse(raw/f'exp_{i}.hdf')
        if write:np.savez_compressed(path,**z)
        with np.load(path) as f:
            for k in f.files:np.testing.assert_allclose(z[k],f[k],rtol=0,atol=1e-11)
    with np.load(path) as v:
        a=injections(v['rest'],v['motion'],v['r'],62.5)
        a['experiment']=i
        a['static_rmse']=max(v['error'])
        a['seconds']=np.ptp(v['t'])
        return a

def run(raw=None,write=False):
    if raw:
        files=Path('locks/mimu_inputs.sha256').read_text().splitlines()
        assert len(files)==10
        for line in files:
            sha,p=line.split()
            assert hashlib.sha256((raw/p).read_bytes()).hexdigest()==sha
    df=pd.concat([evaluate(i,raw,write) for i in range(1,11)],ignore_index=True)
    if write:df.to_csv(BASE/'scores.csv',index=False)
    pd.testing.assert_frame_equal(df,pd.read_csv(BASE/'scores.csv'),rtol=1e-11,atol=1e-10)
    print(df[df.truth==0][['experiment','best','windows','noise','margin','corr','agreement','reason']].to_string(index=False))
    print(df.groupby(df.truth==0).agg({'correct':'sum','label':lambda q:(q>=0).sum(),'truth':'size'}))

if __name__=='__main__':
    run(Path(sys.argv[1]) if len(sys.argv)>1 else None,'--write' in sys.argv)
