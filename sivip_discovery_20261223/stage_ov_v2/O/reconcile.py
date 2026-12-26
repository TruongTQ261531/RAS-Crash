import pandas as pd, numpy as np, json
from scipy.stats import rankdata
from itertools import product
from pathlib import Path
def read(name):return pd.read_csv('O/data/'+name+'.csv',float_precision='round_trip')
ab='KMRDS_Cand_AB'; v1='KMRDS_v1_ScenarioTau'; b='B2_Secondary_LP10'
keys=['track','win_id','channel','scenario']
d=read('scores').set_index(keys+['method']).sort_index()
k=read('PROSPECTIVE_EVALUATION').set_index(d.index.names).sort_index()
assert len(d)==6160 and len(k)==5720 and d.index.is_unique and k.index.is_unique
for metric in ['rmse_all','rmse_fault']:
 assert np.array_equal(k[metric],d.loc[k.index,metric],equal_nan=True)
assert d.rmse_all.notna().all() and (d.rmse_fault.isna()==(d.n_fault==0)).all()
p=d.prediction_sha256.unstack()
assert p.notna().all().all() and p.shape==(440,14)
same=p[ab]==p[v1]; f=p.index.get_level_values('scenario').str[:2]; yaw=p.index.get_level_values('channel')=='wz'
cap=d.iterations.unstack()[ab]==15
r=read('NATURAL_RMSE')
audit=dict(equal=int(same.sum()),outside=int(same[~f.isin(['F4','F7'])].sum()),yaw_same=int(same[yaw&f.isin(['F5','F8'])].sum()),cap=int(cap.sum()),yaw_cap=int(cap[yaw].sum()),yaw_f8_cap=int(cap[yaw&(f=='F8')].sum()),natural=int((r.matched_gaussian<r.v1.fillna(r.AB)).sum()))
print(audit);Path('O/identity.json').write_text(json.dumps(audit,indent=2))
raw=d.reset_index();raw.track=raw.track.str.extract('(5[AB][12])')[0];raw.scenario=raw.scenario.str[:2]
rows=[]
for (t,c,s),g in raw.groupby(['track','channel','scenario']):
 for m in ['rmse_all','rmse_fault']:
  a=g.pivot(index='win_id',columns='method',values=m)
  assert a.isna().all(axis=1).equals(a.isna().any(axis=1))
  a=a.dropna(); x=a[ab]
  for j,y in a.items():
   rows.append(dict(track=t,axis=c,fault=s,metric=m,method=j,n=len(x),AB=x.mean(),control=y.mean(),wins=(x<y).sum(),ties=(x==y).sum(),losses=(x>y).sum(),delta=x.mean()-y.mean(),excess_pct=100*(x.mean()/y.mean()-1) if y.mean()>0 else None))
z=pd.DataFrame(rows);z.to_csv('O/paired.csv',index=False)
h=z.query("axis=='wz' and metric=='rmse_fault' and method==@b").pivot(index='track',columns='fault',values='delta')
print(h.F8/(h.F8-h.F5))
(h.F8/(h.F8-h.F5)).to_csv('O/prevalence.csv',header=['step_share_crossover'])
stats=read('phase5_prospective_fixed_stats'); assert len(stats)==210
out=[]
for (t,j),group in stats.groupby(['track','comp']):
 pv=[]
 for row in group.itertuples():
  a=d.rmse_all.unstack().xs((t,row.ch,row.sc),level=['track','channel','scenario'])
  x=a[ab]-a[j];assert len(x)==row.n_win and (x<0).sum()==row.wins
  np.testing.assert_allclose([a[ab].mean(),a[j].mean(),100*(1-a[ab].mean()/a[j].mean())],[row.mean_cand,row.mean_comp,row.rel_red_pct],atol=1e-10)
  y=x[x!=0].values;ranks=rankdata(abs(y));perm=np.array(list(product([-1,1],repeat=len(y))))
  pv.append(np.mean(abs(perm@ranks)>=abs(np.sign(y)@ranks)))
 idx=np.argsort(pv); adj=np.ones(len(idx));adj[idx]=np.minimum(1,np.maximum.accumulate(np.array(pv)[idx]*np.arange(len(idx),0,-1)))
 np.testing.assert_allclose(pv,group.p_raw);np.testing.assert_allclose(adj,group.p_holm)
 out.append(group.assign(recomputed=pv,reholm=adj))
pd.concat(out).to_csv('O/signed_rank.csv',index=False)
