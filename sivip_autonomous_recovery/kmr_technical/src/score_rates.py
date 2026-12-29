from probe import ROOT,CACHE,DT
from kmr_select import filt
import json,hashlib
import numpy as np,pandas as pd
from scipy.interpolate import interp1d
out=ROOT/'results'
def score():
    for file,h in json.load(open(out/'branch_lock.json')).items():
        assert hashlib.sha256((out/file).read_bytes()).hexdigest()==h
    branches=pd.read_csv(out/'branches.csv')
    old=pd.read_csv(ROOT/'records/rate_records.csv').set_index(['key','method'])
    sync=pd.read_csv(ROOT/'records/sync.csv').set_index('key')
    rows=[]; diag=[]
    for (k,j),d in branches.groupby(['key','layout']):
        assert sync.loc[k,'synced'] and d.selected.sum()==1
        with np.load(out/f'{k}_{j}.npz') as q:
            t=q['t'];lag=sync.loc[k,'lag']
            with np.load(CACHE/(k+'_ref.npz')) as a:
                u,g=a['u'],a['g']
            g-=g[(u>=2)&(u<10)].mean(0)
            mask=(t+lag>=u[0])&(t+lag<=u[-1])
            y=filt(interp1d(u,g,axis=0,bounds_error=True)(t[mask]+lag),1/DT)
            for b,row in enumerate(d.itertuples()):
                x=filt(q[str(b)][mask],1/DT)
                rmse=np.sqrt(((x-y)**2).mean(0))
                v=np.linalg.norm(rmse)
                if b==0:
                    base=old.loc[(k,'drawing' if j==0 else 'registered')]
                    assert mask.sum()==base.n
                    np.testing.assert_allclose(np.r_[rmse,v],base[['x','y','z','vector']].values.astype(float),rtol=0,atol=1e-12)
                rows.append(dict(key=k,layout=j,init=row.init,selected=row.selected,n=mask.sum(),
                    x=rmse[0],y=rmse[1],z=rmse[2],vector=v,cosine=np.dot(x[:,2],y[:,2])/np.linalg.norm(x[:,2])/np.linalg.norm(y[:,2])))
            if k=='TT1' and j==17:
                f=q['forward'][:,2];a=q['skew'][:,2]
                for start,stop in [(30,60),(60,84),(84,96),(96,147),(147,156)]:
                    s,e=np.searchsorted(t,[start,stop])
                    da=DT*a[s:e].sum()
                    diag.append(dict(start=start,stop=stop,forward_start=f[s],forward_end=f[e],integral=da,
                         correction=f[e]-f[s]-da,rts_start=q['rts'][s,2],rts_end=q['rts'][e,2],
                         plus_end=q['0'][e,2],minus_end=q['1'][e,2],reference_end=y[np.searchsorted(t[mask],stop),2]))
    pd.DataFrame(diag).to_csv(out/'TT1_mechanism.csv',index=False)
    pd.DataFrame(rows).to_csv(out/'rates.csv',index=False)
if __name__=='__main__':score()
