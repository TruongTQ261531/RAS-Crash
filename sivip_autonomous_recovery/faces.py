"""Independent face test; gyro is only read by scoring harness."""
from preflight import *
from scipy.signal import sosfiltfilt,butter
dt=.008333
def lp(v):
    return sosfiltfilt(butter(4,4,fs=1/dt,output='sos'),v,axis=0)
def project(x,c):
    r=geometry(c)
    def face(v,q):
        return .5*((v[:,:,1]@q[:,0])/(q[:,0]@q[:,0])-(v[:,:,0]@q[:,1])/(q[:,1]@q[:,1]))
    data=lp(x)
    return np.stack([face(data[:,4:],r[4:]),face(data[:,:4],r[:4]),face(data[:,:4],r[[2,3,1,0]])],1)
def score(x,c,g):
    use=slice(120,-120)
    g=np.deg2rad(g)
    v=project(x,c)
    def center(q):
        return q[use]-q[use].mean(0)
    u,b,a=center(v).T
    h=center(np.gradient(lp(np.median(g,axis=1)),dt))
    rms=lambda v:np.mean(v*v)**.5
    beta=lambda y:h@y/(h@h)
    return dict(n=len(u),upper=beta(u),lower=beta(b),registered=beta(a),
        top_error=rms(u-h),bottom_error=rms(b-h),reg_error=rms(a-h),gain=1-rms(a-h)/rms(b-h),
        agreement=1-rms(a-u)/rms(b-u),rms_h=rms(h),abs_gain=rms(b-h)-rms(a-h))
if __name__=='__main__':
    import pandas as pd
    from fetch import meta,path
    for key in ['C0','C1','R0','R1']:
        rows=[pd.read_csv(path(key,k),usecols=[1,2,3,4,7]).values for k in IDs]
        vals=[a[(a[:,0]>a[0,0]+33e6)&(a[:,0]<a[0,0]+48e6)] for a in rows]
        t=np.arange(max(v[0,0] for v in vals),min(v[-1,0] for v in vals),8333)
        a=np.stack([v[np.searchsorted(v[:,0],t)] for v in vals],axis=1)
        print(key,score(a[:,:,1:4],meta[key]['conf'],a[:,:,4]))
