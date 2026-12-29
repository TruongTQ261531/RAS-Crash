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
