import numpy as np
from scipy.signal import butter,sosfiltfilt
from functools import lru_cache
ANGLE=2.
RATIO=1.50
MIN_SAMPLES=10
def leakage(f,n=1):
    return np.sqrt(n)*2*np.sin(np.deg2rad(ANGLE)/2)*np.linalg.norm(f,axis=-1)
def dynamic(y,rest):
    return y-rest.mean(0)
@lru_cache
def sos(fs):return butter(4,4,fs=fs,output='sos')
def filter4(x,fs):return sosfiltfilt(sos(fs),x,axis=0)
def center(x):return x-x.mean(1,keepdims=True)
def support(rest,y,fs,start):
    b=round(fs/4)
    noise=center(filter4(dynamic(rest,rest),fs)[b:-b])
    tau=np.quantile(np.linalg.norm(noise,axis=(1,2)),.999)
    x=filter4(dynamic(y,rest),fs)[start:]
    z=center(x)
    magnitude=np.linalg.norm(z,axis=(1,2))
    active=magnitude>tau
    f=x.mean(1)
    passed=magnitude>tau+leakage(f,8)
    return z[active],noise,f[active],int(passed.sum())
def planar(a,noise,f,xy):
    """Projection on orthonormal lower-face sign axes. Singular values in acceleration units."""
    q=xy/np.linalg.norm(xy,axis=0)
    bound=np.quantile(np.linalg.norm(center(noise[:,:4]),axis=(1,2)),.999)+leakage(f,4)
    h=q.T@a[:,:4]
    g=h@h.transpose(0,2,1)
    small=.5*(g[:,0,0]+g[:,1,1]-np.hypot(g[:,0,0]-g[:,1,1],2*g[:,0,1]))
    return int(np.sum(small>bound**2))
