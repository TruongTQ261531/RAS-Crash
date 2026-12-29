"""From work/. Acceleration only, dev display aliases, no selection changes."""
import sys
sys.path.insert(0,'.')
from compression import decompose
from real import load
from kmr_select import P,diff,filt
import numpy as np
import pandas as pd
from concurrent.futures import ProcessPoolExecutor
alias=dict(zip(['C0','R0','C1','R1'],['D1','D2','D3','D4']))
saved=pd.read_csv('decisions.csv')
def inspect(k):
    rest,x,r,fs,_=load(k)
    v={'id':alias.get(k,k),'cohort18':k.startswith(('CH','RH','CB','RB'))}
    grids=[]
    for n,m in [(4,'B3'),(8,'M1')]:
        d=saved[(saved.key==k)&(saved.method==m)].iloc[0]
        a=decompose(k,n)
        j,l=a['index'].iloc[:2]
        assert j==d.top
        np.testing.assert_allclose([a.iloc[0].E,a.iloc[0].W,a.iloc[1].ratio],[d.affine,d.penalty,d.ratio],rtol=1e-9)
        b=round(fs/4)
        s=rest[:,:n]-rest[:,:n].mean(0)
        z=diff(filt(s,fs)[b:-b])
        noise=np.mean(z*z)
        q=x[:,:n]
        sel=np.linalg.norm(diff(q),axis=(1,2))>d.tau
        assert sel.sum()==d.n
        A=q[sel]
        R=r[:n,:(2 if n==4 else 3)].copy()
        R[:4]=R[P[j]]
        D=np.c_[np.ones(n),R]
        err=(np.eye(n)-D@np.linalg.pinv(D))@A
        e=np.mean(np.sum(err**2,axis=1),axis=0)
        np.testing.assert_allclose(e.sum(),d.affine,rtol=1e-9)
        for col,val in dict(J1=a.J.iloc[0],J2=a.J.iloc[1],first=j,second=l,ratio=d.ratio,decision=int(d.label),
                noise_variance=noise,margin=(a.J.iloc[1]-a.J.iloc[0])/noise,
                Ex=e[0],Ey=e[1],Ez=e[2],z_fraction=e[2]/e.sum(),samples=int(d.n)).items():v[m+'_'+col]=val
        grids.append(a.set_index('index').sort_index().J.values)
    h,g=grids
    c=g-h
    i,j=np.argsort(h)[:2]
    r0=np.sort(g)[0]-h[i]
    v.update(rank_offset=r0,relative_offset=r0/h[i],constant_prediction=1+(h[j]/h[i]-1)/(1+r0/h[i]),
        paired_c1=c[i],paired_c2=c[j],c_min=c.min(),c_max=c.max(),shared_pair=set(np.argsort(g)[:2])=={i,j},
        same_pair_delta=(g[j]-g[i])-(h[j]-h[i]))
    np.testing.assert_allclose(v['same_pair_delta'],c[j]-c[i],atol=1e-14)
    return v, [dict(id=v['id'],permutation=l,B3=h[l],M1=g[l],offset=c[l]) for l in range(24)]
if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:out=list(pool.map(inspect,pd.read_csv('support.csv').key))
    t=pd.DataFrame([a for a,_ in out])
    assert t.cohort18.sum()==18
    t.to_csv('../audit/TABLE7_RAW_J1_J2_DIAGNOSTIC.csv',index=False)
    pd.DataFrame([u for _,rows in out for u in rows]).to_csv('../audit/TABLE7_all_permutations.csv',index=False)
    print(t[t.id.isin(['CH4','CB0','D3','CN0'])].T)
