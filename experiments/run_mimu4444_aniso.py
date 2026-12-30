import numpy as np,pandas as pd,h5py,time,resource
from experiments.lock import check,sha
from experiments.record import replay
from audit.verify_mimu_license import dest
from src.geometry import layout
ORDER=np.array([2,8,6,4,3,5,1,7])-1
def parse(path):
    xyz=np.loadtxt(dest/'experimental_data_calibration_IMU_positions.csv',delimiter=',',skiprows=1,usecols=range(1,9))
    r=layout('board')
    np.testing.assert_allclose(xyz.T[ORDER],r)
    with h5py.File(path) as f:
        np.testing.assert_array_equal(f.attrs['active_imus'].ravel(),[3,4,5,6,27,28,29,30])
        t=f['dynamic/time'][:].flatten()
        np.testing.assert_allclose(np.diff(t),.016,rtol=0,atol=1e-6)
        def acc(key):
            return np.stack([f[key][:,6*i:6*i+3] for i in ORDER],axis=1)
        static=[acc(f'static/{j:02}') for j in range(1,21)]
        dyn=acc('dynamic/measurements')
    assert len(t)==len(dyn)
    g=np.stack([s.mean(0) for s in static])
    tf=[]
    for i in range(8):
        A=np.column_stack((g[:,i],np.ones(20)))
        m,_,rank,_=np.linalg.lstsq(A,g[:,4],rcond=None)
        if rank!=4:raise ValueError('static poses lack rank')
        tf.append(m)
    tf=np.array(tf)
    def align(x):return np.einsum('tij,ijk->tik',x,tf[:,:3])+tf[:,3]
    return align(static[0]),align(dyn),r
def run():
    check()
    results=[]
    for line in open('manifests/board.sha256'):
        h,key=line.split()
        assert sha(dest/key)==h
        start=time.process_time()
        rest,dyn,r=parse(dest/key)
        rows=list(replay(rest,dyn,62.5,0,r,0))
        elapsed=1000*(time.process_time()-start)
        results.extend(dict(key=key[:-4],platform='PCB',config='board',ms=elapsed,rss_kib=resource.getrusage(0).ru_maxrss,**row) for row in rows)
    pd.DataFrame(results).to_csv('results/board.csv',index=False)
if __name__=='__main__':run()
