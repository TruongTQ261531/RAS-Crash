"""Independent linear regression of each assignment on the selected support."""
import numpy as np
import pandas as pd
from kmr_select import P, filt, diff
from real import load


def decompose(key,n):
    rest,x,r,fs,_=load(key)
    b=round(fs/4)
    tau=np.quantile(np.linalg.norm(diff(filt(rest[:,:n]-rest[:,:n].mean(0),fs)[b:-b]),axis=(1,2)),.999)
    a=x[:,:n]
    a=a[np.linalg.norm(diff(a),axis=(1,2))>tau]
    k=2 if n==4 else 3
    D=r[:n,:k]
    beta=np.linalg.eigvalsh(D.T@D).min()
    y=a.transpose(1,0,2).reshape(n,-1)
    terms=[]
    for j,perm in enumerate(P):
        design=np.c_[np.ones(n),D]
        design[:4]=design[perm]
        weights=np.linalg.lstsq(design,y,rcond=None)[0]
        E=np.sum((y-design@weights)**2)/len(a)
        H=weights[1:].reshape(k,-1,3).transpose(1,0,2)[:,:,:k]
        lam=np.linalg.eigvalsh((H+H.transpose(0,2,1))/2)
        target=np.minimum(lam,0) if k==2 else np.zeros_like(lam)
        if k==3:target[:,:2]=np.minimum(0,lam[:,:2].mean(1,keepdims=True))
        W=beta*np.sum((lam-target)**2)/len(a)
        terms.append(dict(key=key,method='B3' if n==4 else 'M1',n=len(a),index=j,E=E,W=W,J=E+W))
    t=pd.DataFrame(terms).sort_values('J')
    t['c0']=t.E.min()
    t['ratio']=t.J/t.J.iloc[0]
    t['without_floor']=(t.J-t.c0)/(t.J.iloc[0]-t.c0)
    return t


if __name__=='__main__':
    import sys,real
    from pathlib import Path
    if len(sys.argv)>1:real.CACHE=Path(sys.argv[1])
    a=pd.concat([decompose(key,n) for key in ('CH4','CB0') for n in (4,8)])
    s=pd.read_csv('decisions.csv')
    for (key,method),b in a.groupby(['key','method']):
        d=s[(s.key==key)&(s.method==method)].iloc[0]
        assert b.iloc[0]['index']==d.top and b.iloc[0].n==d.n
        np.testing.assert_allclose([b.E.iloc[0],b.W.iloc[0],b.ratio.iloc[1]],[d.affine,d.penalty,d.ratio],rtol=1e-10)
        print(b.head(2).to_string(index=False))
    a.to_csv('decomposition.csv',index=False)
