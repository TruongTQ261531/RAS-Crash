"""Post hoc diagnostic only. Preserve measured candidate sets and never change decisions."""
from pathlib import Path
import sys, os
import numpy as np, pandas as pd
A=Path(__file__).resolve().parent
os.chdir(A.parent/'work')
sys.path.insert(0,'.')
from real import load
from kmr_select import diff,P,distance
keys={'CH4':'CH4','D3':'C1','CB0':'CB0','CN0':'CN0'}
ledger=pd.read_csv('decisions.csv').set_index(['key','method'])
raw=pd.read_csv(A/'TABLE7_RAW_J1_J2_DIAGNOSTIC.csv').set_index('id')
results=[]
for k,old in keys.items():
    _,x,r,_,_=load(old)
    masks=[np.linalg.norm(diff(x[:,:n]),axis=(1,2))>ledger.loc[(old,method),'tau'] for n,method in [(4,'B3'),(8,'M1')]]
    common=x[masks[0]&masks[1]]
    assert len(common)>0
    for i,p in enumerate(P):
        d={'id':k,'permutation':i,'n_common':len(common)}
        for n,key in [(4,'B3'),(8,'M1')]:
            dim=2 if n==4 else 3
            D=r[:n,:dim].copy()
            D[:4]=D[p]
            beta=np.linalg.eigvalsh(D.T@D)[0]
            a=diff(common[:,:n])
            h=np.linalg.pinv(D)@a
            residual=a-D@h
            E=np.square(residual).sum(1).mean(0)
            for axis,val in zip('xyz',E):d[key+'_E'+axis]=val
            T=h[:,:,:dim]
            d[key+'_W']=beta*distance((T+T.swapaxes(1,2))/2).mean()
            d[key+'_J']=E.sum()+d[key+'_W']
        for tag in ('Ex','Ey','Ez','W','J'):d['offset_'+tag]=d['M1_'+tag]-d['B3_'+tag]
        assert abs(d['offset_J']-sum(d['offset_'+j] for j in ('Ex','Ey','Ez','W')))<1e-12
        results.append(d)
z=pd.DataFrame(results)
z.to_csv(A/'COMMON_SUPPORT.csv',index=False)
for k,q in z.groupby('id'):
    print(k,q.n_common.iloc[0])
    for key in ['B3','M1']:
        v=q.sort_values(key+'_J').iloc[:2]
        c=v[key+'_J'].to_numpy()
        print(key,v.permutation.to_list(),c,c[1]/c[0])
    print(q.filter(like='offset').agg(['min','max']).to_string())
