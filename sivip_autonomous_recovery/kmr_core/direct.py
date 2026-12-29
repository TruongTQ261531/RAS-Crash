"""Physical array row replay to check the group action for every injection."""
import numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
import real,sys
from pathlib import Path
from kmr_select import P,TURN,run

def replay(k):
    rest,x,r,fs,shake=real.load(k)
    fix=0 if k.startswith('MM') else 17
    order=np.r_[np.argsort(P[fix]),4:8]
    q=np.argmin(((r[4:,None,:2]-r[None,:4,:2])**2).sum(2),axis=1)
    results=[]
    for group,ids in [('joint',TURN),('lower',range(24))]:
        for j in ids:
            upper=np.argsort(q)[P[j][q]] if group=='joint' else np.arange(4)
            idx=order[np.r_[P[j],4+upper]]
            est=run(rest[:,idx],x[:,idx],r,fs,group,real.reorder(shake,idx))
            for method,h in est.items():
                results.append([k,group,j,method,h['label'],h['top'],h['ratio']])
    print(k,'28 arrays replayed',flush=True)
    return results

if __name__=='__main__':
    if len(sys.argv)>1:real.CACHE=Path(sys.argv[1])
    target=pd.read_csv('stress.csv')
    with ProcessPoolExecutor(4) as pool:
        rows=list(pool.map(replay,target.key.unique()))
    idx=['key','group','truth','method']
    actual=pd.DataFrame(sum(rows,[]),columns=idx+['label','top','ratio'])
    actual.to_csv('direct.csv',index=False)
    merged=actual.merge(target,on=idx,validate='one_to_one')
    assert len(merged)==len(target)==len(actual)
    assert (merged.label_x==merged.label_y).all() and (merged.top_x==merged.top_y).all()
    np.testing.assert_allclose(merged.ratio_x,merged.ratio_y,rtol=1e-7,atol=1e-10)
    print('PASS',len(actual),'decisions')
