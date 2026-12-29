"""Descriptive excitation check on the already-scored MIMU4444 runs."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from scipy.signal import butter, sosfiltfilt
from itertools import combinations

def excitation(i):
    with np.load(f'upgrade/mimu/exp_{i}.npz') as z:
        r=z['r']
        raw=z['motion']-z['rest'].mean(0)
        seconds=np.ptp(z['t'])
        static_error=max(z['error'])
    x=sosfiltfilt(butter(4,4,fs=62.5,output='sos'),raw,axis=0)
    gradients=np.einsum('tij,ki->tjk',x,np.linalg.pinv(r))
    def angular(h):
        return np.stack([(h[:,b,a]-h[:,a,b])/2 for a,b in [(1,2),(2,0),(0,1)]],axis=1)
    edges=np.zeros_like(gradients)
    count=np.zeros(3)
    for a,b in combinations(range(8),2):
        v=r[b]-r[a]
        if np.count_nonzero(v)==1:
            j=np.flatnonzero(v)[0]
            edges[:,:,j]+=(x[:,b]-x[:,a])/v[j]
            count[j]+=1
    assert np.all(count==4)
    w=angular(gradients)
    np.testing.assert_allclose(angular(edges/count),w,atol=1e-9,rtol=0)
    return [i,seconds,static_error,*w.std(0)]

if __name__=='__main__':
    p=Path('upgrade/mimu/axes.csv')
    data=pd.DataFrame([excitation(i) for i in range(1,11)],
            columns=['experiment','span_s','max_static_rmse_m_s2','sd_x_rad_s2','sd_y_rad_s2','sd_z_rad_s2'])
    if '--record' in sys.argv:
        data.to_csv(p,index=False,mode='x')
    pd.testing.assert_frame_equal(data,pd.read_csv(p),rtol=1e-12,atol=1e-10)
    print('Stored excitation verified by least squares and opposing edges, ten records.')
