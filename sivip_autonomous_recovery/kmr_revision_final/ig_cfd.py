"""IG-CFD, nominal aligned cuboid, accelerometer input only. SI throughout."""
from itertools import permutations
import numpy as np
from scipy.signal import butter, sosfiltfilt

P = np.array(list(permutations(range(4))))
B = np.array([[-1,1],[1,-1],[1,1],[-1,-1]])

def algebra(i):
    # Assigned B, physical B[P[i]]. T = diag(X,Y) M diag(X,Y)^(-1).
    physical = B[P[i]]
    M = physical.T @ B // 4
    L = physical-B
    K = L.T @ (np.eye(4)-B@B.T/8) @ L
    return M,K

def layout(x,y,z):
    if min(x,y,z)<=0:
        raise ValueError('positive half lengths required')
    return np.array([[-1,1,-1],[1,-1,-1],[1,1,-1],[-1,-1,-1],
                     [-1,-1,1],[1,1,1],[-1,1,1],[1,-1,1]])*[x,y,z]

def skew_trace(v,r):
    return .5*((v[:,:,1]@r[:,0])/(r[:,0]@r[:,0])-
               (v[:,:,0]@r[:,1])/(r[:,1]@r[:,1]))

class Diagnostic:
    def __init__(self,r,fs):
        self.r = np.array(r,dtype=float)
        if not np.allclose(r,layout(*abs(self.r[0]))):
            raise ValueError('use the documented slot order')
        self.width = round(fs)
        self.sos = butter(4,4,fs=fs,output='sos')
        arr = np.repeat(self.r[None],24,axis=0)
        arr[:,:4] = self.r[P]
        self.D = arr
        self.proj = (np.eye(8)-arr@np.linalg.pinv(arr)-1/8).reshape(24,64)

    def features(self,static,motion):
        """Use disjoint rest and motion arrays; never filter across that boundary."""
        n = self.width
        if any(x.shape[1:]!=(8,3) or len(x)<2*n or not np.isfinite(x).all()
               for x in (motion,static)):
            raise ValueError('need finite, synchronized 8 by 3 triads, >=2 s each')
        bias = static.mean(0)
        def filtered(x):
            return sosfiltfilt(self.sos,x-bias,axis=0)
        v = filtered(motion[:len(motion)//n*n])
        upper = lambda a: skew_trace(a[:,4:],self.r[4:])
        noise = np.std(upper(filtered(static)[n//4:-n//4]))
        u = upper(v).reshape(-1,n)
        strength = np.std(u,axis=1)
        floor = max(.15,4*noise)
        high = strength>=floor
        # No assignment is offered for a translation or a single transient.
        info = dict(noise=noise, floor=floor, peak=strength.max(), windows=int(high.sum()),
                    best=-1, margin=0., corr=0., agreement=0.)
        if high.sum()<2:
            return info
        v = v.reshape(-1,n,8,3)[high].reshape(-1,8,3)
        a = v-v.mean(1,keepdims=True)
        G = np.einsum('tim,tjm->ij',a,a)/len(v)
        e = np.maximum(0,self.proj@G.ravel())
        j,k = np.argsort(e)[:2]
        margin = e[k]/max(e[j],1e-14)
        x = upper(v)
        y = skew_trace(v[:,:4],self.D[j,:4])
        def centered(z):return z-z.mean()
        xc,yc = centered(x),centered(y)
        corr = (xc@yc)/max(1e-14,np.linalg.norm(xc)*np.linalg.norm(yc))
        # Identity has no pre/post change; compare to missing lower response.
        base = x-skew_trace(v[:,:4],self.r[:4]) if j else x
        gain = 1-np.linalg.norm(x-y)/max(1e-14,np.linalg.norm(base))
        info.update(best=int(j),margin=margin,corr=corr,agreement=gain)
        return info

    def __call__(self,static,motion):
        info=self.features(static,motion)
        label,reason=decision(info)
        return dict(**info,label=label,reason=reason)

def decision(f,tau=1.20):
    if f['windows']<2:return -1,'ABSTAIN_EXCITATION'
    if f['margin']<tau:return -1,'ABSTAIN_MARGIN'
    if f['corr']<.80 or f['agreement']<.20:return -1,'ABSTAIN_CONSISTENCY'
    return f['best'],'ACCEPT'
