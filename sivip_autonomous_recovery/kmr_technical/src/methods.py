"""No source labels, misalignment angles, reference gyros or signal names enter scoring."""
from functools import lru_cache
import numpy as np
from kmr_select import P,TURN,operators,distance,rank,diff,skew,filt
from leakage import supported

@lru_cache(maxsize=64)
def matrices(flat,group):
    return operators(np.asarray(flat).reshape(-1,3),group)

def scores(rest,x,r,fs,group):
    op,proj,beta=matrices(tuple(r.ravel()),group)
    b=round(fs/4)
    y=diff(filt(rest-rest.mean(0),fs)[b:-b])
    tau=np.quantile(np.linalg.norm(y,axis=(1,2)),.999)
    z=diff(x)
    a=z[np.linalg.norm(z,axis=(1,2))>tau]
    n=max(1,len(a))
    gram=np.einsum('tim,tjm->ij',a,a)/n
    E=np.maximum(0,np.einsum('kij,ij->k',proj,gram))
    W=np.zeros(len(op))
    power=W.copy()
    d=op.shape[1]
    for i in range(0,len(a),512):
        h=op[:,None]@a[None,i:i+512,:,:d]
        W+=distance((h+h.swapaxes(-1,-2))/2).sum(1)
        power+=(skew(h)**2).sum(1)
    noise=np.mean(skew(op[:,None]@y[None,:,:,:d])**2,axis=1)
    return E,E+beta*W/n,(len(a)>=round(fs))&(power/n>16*noise),tau,a,y

def anchored(r,a,y):
    # Anchor top coordinates. Estimate horizontal field and vertical slope by face means.
    # Columns of A are samples of the unknown field. Centering removes the intercept.
    if len(a)==0:return [-1,-1]
    z=a.transpose(1,0,2).reshape(8,-1)
    h=np.linalg.pinv(r[4:,:2])@z[4:]
    v=z[:4]-z[:4].mean(0)
    # Continuous LS on lower coordinates then nearest bijection.
    loc=np.linalg.lstsq(h.T,v.T,rcond=None)[0].T
    err=((loc[None]-r[P,:2])**2).sum((1,2))
    geo=rank(err)['top']
    # Liu & Scaglione (8)-(9), plug-in latent moment, lower-only permutation group.
    hz=(z[4:].mean(0)-z[:4].mean(0))/(r[4,2]-r[0,2])
    ref=r@np.vstack([h,hz])
    noise=y.transpose(1,0,2).reshape(8,-1)
    lam,V=np.linalg.eigh(ref@ref.T/ref.shape[1])
    _,U=np.linalg.eigh(z@z.T/z.shape[1]-noise@noise.T/noise.shape[1])
    take=[i for i in (7,6,5) if lam[i]>0 and np.min(abs(lam[i]-np.delete(lam,i)))>1e-10*lam[-1]]
    if not take:return [geo,-1]
    score=np.sum(np.abs(V[:4,take][P])*np.abs(U[:4,take])[None],axis=(1,2))
    return geo,rank(score.max()-score)['top']

def compare(rest,x,r,fs,group='lower'):
    e,j,exc,tau,a,y=scores(rest,x,r,fs,group)
    # B3's own 24-way face score (same as R2).
    _,l,lexc,*_=scores(rest[:,:4],x[:,:4],r[:4],fs,'lower')
    ids=np.asarray(TURN if group=='joint' else range(24))
    gate,n=supported(x,tau,fs)
    b,m,b3=rank(e),rank(j),rank(l)
    # Equal log weight per channel set. Preserve original acceptances.
    g=rank(np.sqrt(j*l[ids]))
    def keep(row):
        i=row['top']
        return int(ids[i]) if i>=0 and exc[i] and row['ratio']>=1.5 else -1
    bp,mp=keep(b),keep(m)
    out=dict(veto=int(gate),support=n,b_ratio=b['ratio'],m_ratio=m['ratio'],face_ratio=b3['ratio'],fused_ratio=g['ratio'],
        B2=int(ids[b['top']]) if b['top']>=0 else -1,B2_pre=bp,Gated_B2=bp if gate else -1,
        M1_pre=mp,M1=mp if gate else -1)
    rescue=(keep(g)>=0 and g['top']==m['top'] and ids[g['top']]==b3['top'] and lexc[b3['top']])
    out['Dual']=out['M1'] if out['M1']>=0 or not(gate and rescue) else keep(g)
    if group=='lower':out['Geometry'],out['Spectral']=anchored(r,a,y)
    return out
