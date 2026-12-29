from probe import ROOT,CACHE
import pandas as pd,numpy as np,json
from kmr_select import geometry,filt,P,TURN
from methods import compare
from concurrent.futures import ProcessPoolExecutor
records=ROOT/'records'
names=dict(zip(*pd.read_csv(records/'development_ids.csv').values.T))
configs={**json.load(open(records/'inputs.json')),**json.load(open(records/'extended.json'))['records']}
def load(k):
    if k.startswith('MM'):
        with np.load(ROOT.parent/'upgrade/mimu'/('exp_'+k[2:]+'.npz')) as a:
            rest,x,r=a['rest'],a['motion'],a['r']
            return rest,filt(x-rest.mean(0),62.5),r,62.5
    with np.load(CACHE/(k+'.npz')) as a:t,x=a['t'],a['x']
    rest=x[(t>=2)&(t<10)]
    fs=1/.008333
    c=configs[k]['conf']
    return rest,filt(x-rest.mean(0),fs)[t>=10],geometry(1 if c=='MC1' else c),fs
def run(k):
    rest,x,r,fs=load(k)
    board=k.startswith('MM')
    group='MIMU' if board else 'historical' if k.startswith(('CH','RH','CB','RB')) else 'MC1' if k.startswith('TT') else 'dev' if k in names else 'robot' if k.startswith('RN') else 'car'
    q=compare(rest,x,r,fs)
    info=dict(key=names.get(k,k),source=k,group=group)
    rows=[]
    if group in ['MIMU','historical']:
        fix=0 if board else 17
        order=np.r_[np.argsort(P[fix]),4:8]
        mapping=np.argmin(((r[4:,None,:2]-r[None,:4,:2])**2).sum(2),axis=1)
        for j in TURN:
            upper=np.argsort(mapping)[P[j][mapping]]
            ix=order[np.r_[P[j],4+upper]]
            rows.append(dict(**info,truth=j,**compare(rest[:,ix],x[:,ix],r,fs,'joint')))
        # Direct, non-dihedral sanity test of all lower-only estimators.
        ix=np.r_[P[3],4:8]
        check=compare(rest[:,ix],x[:,ix],r,fs)
        for name in ['B2','Gated_B2','M1','Dual','Geometry','Spectral']:
            a,b=q[name],check[name]
            assert (a==b==-1) or (a>=0 and b>=0 and np.array_equal(P[a][P[3]],P[b])),(k,name,a,b)
    print(k,q['M1'],q['Dual'],flush=True)
    return dict(**info,**q),rows
if __name__=='__main__':
    old=pd.read_csv(records/'gate_records.csv').set_index('key')
    with ProcessPoolExecutor(2) as pool:
        res=list(pool.map(run,old.index))
    a=pd.DataFrame([v for v,_ in res])
    oldd=pd.read_csv(records/'decisions.csv')
    for name in ['B2','M1']:
        d=oldd[oldd.method==name].set_index('key').loc[a.source]
        np.testing.assert_allclose(a['b_ratio' if name=='B2' else 'm_ratio'],d.ratio,rtol=1e-8)
        np.testing.assert_array_equal(a['B2' if name=='B2' else 'M1_pre'],d.label)
    np.testing.assert_array_equal(a.M1,old.loc[a.source].label)
    b=pd.DataFrame([r for _,rows in res for r in rows])
    assert len(b)==112 and (b.M1==b.truth).all()
    a.to_csv(ROOT/'results/observed.csv',index=False)
    b.to_csv(ROOT/'results/joint.csv',index=False)
