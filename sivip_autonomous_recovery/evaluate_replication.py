from pathlib import Path
import pandas as pd, numpy as np, json
def metrics(df):
    # common 12 recording denominator; no deletion of hard cases
    x=df[df.case=='primary'].sort_values('key').reset_index(drop=True)
    assert len(x)==6 and x.key.nunique()==6 and len(df)==36 and len(x[x.platform=='R'])==3
    assert np.isfinite(x.select_dtypes('number').values).all()
    sync=(x.sync>=.5)&(x.ambiguity_gap>=.05)&(x.lag.abs()<4)
    for i,k in enumerate(x.key):
        a=json.load(open('logs/v2schema_'+k+'.json'))
        sync[i]&=abs(a['alternate'][0]-a['lag'])<=.020000000001
    B1=(x.chosen==17)&(x.margin>=1.20)
    B2=(x['corr']>=.85)&(x.gain_model>=.50)
    win=x.gain>0
    def both(mask):
        return bool(mask.groupby(x.platform).sum().min()>=3 and mask.sum()>=5)
    sens=df.groupby(['case','platform']).gain.median()
    gates=dict(sync=bool(sync.all()),B1=both(B1),B2=bool(B2.sum()>=5 and x.gain_spin.median()>=.20),
         B3=bool(both(win) and x.gain.median()>=.25 and x.absolute.median()>=.025 and sens.min()>0 and x.reg3.median()<x.orig3.median()))
    x['B1']=B1;x['B2']=B2;x['sync_valid']=sync
    x['gain3']=1-x.reg3/x.orig3
    x['gain_irls']=1-x.irls_reg/x.irls_orig
    x['gain_planar']=1-x.planar_reg/x.planar_orig
    x['res_reduction']=1-x.registered_res/x.figure_res
    d=Path('replication_tables');d.mkdir(exist_ok=True)
    x.to_csv(d/'primary.csv',index=False)
    df.to_csv(d/'all_metrics.csv',index=False)
    sens.to_csv(d/'sensitivity.csv')
    rng=np.random.default_rng(42)
    boot=np.hstack([rng.choice(x.index[x.platform==k],(10000,3)) for k in 'CR'])
    out=[]
    for k in ['orig','reg','orig3','reg3','absolute','gain','gain3','gain_irls','gain_planar','corr','gain_model','gain_spin','res_reduction','slope','slope_reg']:
        v=x[k].values
        lo,hi=np.quantile(np.median(v[boot],1),[.025,.975])
        loo=[np.median(np.delete(v,i)) for i in range(len(x))]
        out.append(dict(metric=k,median=np.median(v),lo=lo,hi=hi,loo_min=min(loo),loo_max=max(loo)))
    pd.DataFrame(out).to_csv(d/'intervals.csv',index=False)
    x.groupby(['platform','conf'])[['orig','reg','gain','gain3','gain_model','gain_spin']].median().to_csv(d/'platform.csv')
    print(gates)
    Path('replication_tables/verdict.json').write_text(json.dumps(dict(gates=gates,empirical_B=all(gates.values()),n=6),indent=2))
if __name__=='__main__':
    metrics(pd.concat([pd.read_csv(p) for p in sorted(Path('results/reserve').glob('*/mechanism.csv'))]))
