"""Acceleration-only KMR-Select. Candidates map observed slots to nominal positions."""
from itertools import permutations
import numpy as np
from scipy.signal import butter, sosfiltfilt

P=np.array(list(permutations(range(4))))
TURN=[0,17,7,22]
def geometry(c):
    x,y,z=np.array({1:[.160,.115,.150],2:[.232,.332,.160],3:[.218,.314,.322]}[int(c)])/2
    return np.array([[-1,1,-1],[1,-1,-1],[1,1,-1],[-1,-1,-1],
                     [-1,-1,1],[1,1,1],[-1,1,1],[1,-1,1]])*[x,y,z]

def filt(x,fs):
    return sosfiltfilt(butter(4,4,fs=fs,output='sos'),x,axis=0)

def distance(S):
    """Squared Frobenius distance. Last axes symmetric 2x2 or 3x3."""
    if S.shape[-1]==2:
        h=(S[...,0,0]+S[...,1,1])/2
        d=np.hypot(S[...,0,0]-h,S[...,0,1])
        return np.maximum(h+d,0)**2+np.maximum(h-d,0)**2
    lo,mid,hi=np.moveaxis(np.linalg.eigvalsh(S),-1,0)
    return hi**2+.5*(mid-lo)**2+.5*np.maximum(0,mid+lo)**2

def designs(r,group='lower'):
    if group=='joint':
        # Match horizontal signs, not the different row orders of the two faces.
        idx=np.argmin(((r[4:,None,:2]-r[None,:4,:2])**2).sum(2),axis=1)
        assert np.allclose(r[4:,:2],r[idx,:2])
        v=np.repeat(r[None],4,axis=0)
        v[:,:4]=r[P[TURN]]
        v[:,4:,:2]=v[:,idx,:2]
        return v
    v=np.repeat(r[None],24,axis=0)
    v[:,:4]=r[P]
    return v

def operators(r,group):
    v=designs(r,group)
    dim=2 if len(r)==4 else 3
    v=v[:,:,:dim]-v[:,:,:dim].mean(axis=1,keepdims=True)
    inv=np.linalg.pinv(v)
    beta=np.linalg.eigvalsh(v[0].T@v[0])[0]
    assert beta>0
    return inv,np.eye(len(r))-v@inv-1/len(r),beta

def skew(h):
    return (h[...,0,1]-h[...,1,0])*.5 # fitted H transposed

def diff(a):
    return a-a.mean(axis=1,keepdims=True)

def rank(cost,valid=True):
    i,k=np.argsort(cost,kind='stable')[:2]
    tie=abs(cost[i]-cost[k])<=1e-12*max(1.,cost[k])
    ratio=1. if tie else float(cost[k]/max(cost[i],1e-30))
    return dict(top=-1 if tie or not valid else int(i),ratio=ratio,tie=bool(tie))

def shake(x,r,fs,group='lower'):
    if len(x)<20:return dict(top=-1,ratio=1.,tie=True)
    a=diff(filt(x,fs))
    _,proj,_=operators(r,group)
    return rank(np.maximum(0,np.einsum('kij,ij->k',proj,np.einsum('tik,tjk->ij',a,a))/len(x)))

def score(rest,x,r,fs,group='lower'):
    """Input rest and complete stream after rest-mean subtraction. x already filtered."""
    inv,proj,beta=operators(r,group)
    b=round(fs/4)
    y=diff(filt(rest,fs)[b:-b])
    if len(y)<2 or x.shape[1:]!=(len(r),3) or not np.isfinite(x).all():
        raise ValueError('invalid rest or input array')
    tau=float(np.quantile(np.linalg.norm(y,axis=(1,2)),.999))
    a=diff(x)
    a=a[np.linalg.norm(a,axis=(1,2))>tau]
    n=len(a)
    gram=np.einsum('tim,tjm->ij',a,a)/max(1,n)
    e=np.maximum(0,np.einsum('kij,ij->k',proj,gram))
    m=len(inv)
    total=np.zeros(m)
    powers=np.zeros(m)
    dim=inv.shape[1]
    for start in range(0,n,512):
        h=inv[:,None]@a[None,start:start+512,:,:dim]
        powers+=(skew(h)**2).sum(1)
        total+=distance((h+h.swapaxes(-1,-2))*.5).sum(1)
    cost=e+beta*total/max(n,1)
    j=int(np.argmin(cost))
    noise=float(np.mean(skew(inv[j]@y)**2))
    power=float(powers[j]/max(n,1))
    gated=rank(cost,n>0)
    excited=n>=round(fs) and power>16*noise
    gated.update(power=power,noise=noise,n=n,beta=beta,tau=tau,excited=bool(excited),
                 affine=float(e[j]),penalty=float(cost[j]-e[j]))
    return rank(e,n>0),gated

def decide(row,threshold=1.5):
    keep=row['top']>=0 and row.get('excited',True) and row['ratio']>=threshold
    return row['top'] if keep else -1

def run(rest,x,r,fs,group='lower',shock=None):
    rest=rest-rest.mean(axis=0)
    b2,m1=score(rest,x,r,fs,group)
    _,b3=score(rest[:,:4],x[:,:4],r[:4],fs,group if group!='joint' else 'lower')
    if group=='joint':
        # For the full lower S4 search retain permutation IDs, including nonrotations.
        for a in (m1,b2):
            if a['top']>=0:a['top']=TURN[a['top']]
    rows={'B2':b2,'B3':b3,'M1':m1}
    if shock is not None:
        rows['B1']=shake(shock,r,fs,group)
        if group=='joint' and rows['B1']['top']>=0:rows['B1']['top']=TURN[rows['B1']['top']]
    for name,row in rows.items():
        row['label']=decide(row,1.5 if name in ('B3','M1') else 1.)
        row['status']='INSUFFICIENT_EXCITATION' if row['label']<0 else 'ACCEPT'
    return rows
