"""All candidates map observed slots to nominal slots. -1 is abstention."""
from functools import lru_cache
import numpy as np
from .geometry import P,TURN,index
from .gates import support,planar,center,MIN_SAMPLES,RATIO
from .projections import negative,penalties
from .baselines import anchored
METHODS='GB2 GLocLS GSpec B3_g M1 M1_aniso Dual Dual_P2'.split()
UNG='B2_ung LocLS_ung Spec_ung'.split()
@lru_cache
def operators(flat,joint,lower):
    r=np.array(flat).reshape(8,3)
    ids=TURN if joint else np.arange(24)
    v=np.array([r[index(i,joint)] for i in ids])
    if lower:v=v[:,:4,:2]
    inv=np.linalg.pinv(v)
    return ids,v,inv,np.eye(v.shape[1])-v@inv,(v[0]**2).sum(0)
def costs(a,noise,ops):
    ids,v,inv,proj,w=ops
    d=len(w)
    if d==2:a,noise=center(a[:,:4]),center(noise[:,:4])
    gram=np.einsum('tik,tjk->ij',a,a)/len(a)
    e=np.maximum(0,np.einsum('kij,ij->k',proj,gram))
    iso,aniso,power=np.zeros((3,len(ids)))
    def skew(h):return .5*(h[...,0,1]-h[...,1,0])
    for start in range(0,len(a),1024):
        h=inv[:,None]@a[None,start:start+1024,:,:d]
        power+=(skew(h)**2).sum(1)
        s=.5*(h+h.swapaxes(-1,-2))
        if d==2:iso+=min(w)*negative(s).sum(1)
        else:
            x,y=penalties(s,w)
            iso+=x.sum(1)
            aniso+=y.sum(1)
    ref=(skew(inv[:,None]@noise[None,:,:,:d])**2).mean(1)
    return e,e+iso/len(a),e+aniso/len(a),power/len(a)>16*ref
def rank(c):
    i,k=np.argsort(c)[:2]
    if c[k]-c[i]<=1e-12*max(1,c[k]):return -1,1.
    return i,c[k]/max(c[i],1e-30)
def decide(data,r,joint=False):
    a,noise,f,count=data
    out=dict.fromkeys(METHODS+UNG,-1)
    out.update(active=len(a),supported=count,p2_count=0)
    out.update({k+'_ratio':1. for k in METHODS[:6]+['fusion']})
    if not len(a):return out
    flat=tuple(r.ravel())
    full=operators(flat,joint,False)
    ids,v=full[:2]
    e,m,an,exc=costs(a,noise,full)
    face=operators(flat,False,True)
    _,b,_,lexc=costs(a,noise,face)
    loc,spec=anchored(a,noise,v)
    win={}
    for k,c in zip(METHODS[:6]+['fusion'],[e,loc,spec,b,m,an,np.sqrt(m*b[ids])]):
        i,ratio=rank(c)
        label=int(i if k=='B3_g' or i<0 else ids[i])
        win[k]=label
        out[k+'_ratio']=float(ratio)
        if k in METHODS[:3]:out[UNG[METHODS.index(k)]]=label
        if k!='fusion' and i>=0 and count>=MIN_SAMPLES and ratio>=RATIO and (lexc if k=='B3_g' else exc)[i]:
            out[k]=label
    j=win['fusion']
    dual=out['M1']
    if (j>=0 and j==win['M1']==win['B3_g'] and out['fusion_ratio']>=RATIO
        and count>=MIN_SAMPLES and exc[np.where(ids==j)[0][0]] and lexc[j]):dual=j
    out['Dual']=dual
    if dual>=0:
        out['p2_count']=planar(a,noise,f,r[P[dual],:2])
        if out['p2_count']>=MIN_SAMPLES:out['Dual_P2']=dual
    return out
