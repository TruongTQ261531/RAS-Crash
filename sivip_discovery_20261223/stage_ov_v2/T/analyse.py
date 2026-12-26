"""Paired decisions at traversal by axis resolution. No population tests."""
import numpy as np,pandas as pd,json
from S.evaluate import root
def analyse():
 s=pd.read_csv('T/ALL_METHOD_RESULTS.csv');e=pd.read_csv('T/EVENT_LEVEL_RESULTS.csv')
 q=pd.read_csv('T/SELECTIVE_RISK_RESULTS.csv')
 a=json.loads((root/'choice.json').read_text())['method']
 assert a=='Selective'
 f=[];ver=[]
 for (record,axis),g in s.groupby(['record','axis']):
  z=e[(e.record==record)&(e.axis==axis)]
  k=q[(q.record==record)&(q.axis==axis)]
  sig=.002 if axis=='wz' else .06
  key=dict(record=record,axis=axis)
  def verdict(i,name,value,limit):
   ver.append(dict(**key,hypothesis='H-V2-'+str(i),component=name,value=value,minimum=limit,status='PASS' if value>=limit-1e-12 else 'FAIL'))
  for m in ['fault','rmse','outside']:
   data=g.pivot(index=['case','group'],columns='method',values=m)
   assert not (data.isna().any(axis=1)^data.isna().all(axis=1)).any()
   for case,sub in data.groupby(level=0):
    for j in data.columns:
     x=sub[a].dropna();y=sub[j].dropna();d=x-y
     f.append(dict(**key,metric=m,case=case,control=j,n=len(x),candidate=x.mean(),other=y.mean(),delta=d.mean(),wins=sum(d<0),ties=sum(d==0),losses=sum(d>0),loo_max=(d.sum()-d.min())/(len(d)-1) if len(d)>1 else None,loo_min=(d.sum()-d.max())/(len(d)-1) if len(d)>1 else None))
  acc=z.correct.sum()/z.single.sum()
  for name in ('temporal_correct','raw_correct'):
   verdict(1,name,acc-z[name].sum()/z.single.sum(),.05)
  r=g[g.case.isin(['step','hold','gap','secondary','drift','spike'])].groupby(['method','case']).fault.mean().unstack()
  assert r.notna().all().all()
  r=r.mean(axis=1)
  for j in ['B0','B2','B4','B6','AB','GCL','RCL','TB2','TB6','Markov','Rule','Risk']:
   verdict(2,j,r[j]-r[a],sig/2)
  for j in ['NoGuard','NoDefer','BlindRisk']:
   verdict(6,j,r[j]-r[a],sig/2)
  for case,j,m in [('healthy','B0','rmse'),('gap','B4','fault')]:
   v=g[g.case==case].groupby('method')[m].mean()
   verdict(3,case,v[j]-v[a],-sig/2)
  for j in ['B2','TB2','AB']:verdict(5,j,r[j]-r[a],0.)
  t=k.groupby('cut')[['accepted','harm','overall']].mean()
  verdict(4,'retained',t.loc[.35,'accepted']/max(1e-10,t.loc[0,'accepted']),.9)
  verdict(4,'harm saved per 600',600*(t.loc[0,'harm']-t.loc[.35,'harm']),1.)
  verdict(4,'overall',t.loc[0,'overall']-t.loc[.35,'overall'],-sig/2)
 pd.DataFrame(f).to_csv('T/STATISTICAL_ANALYSIS.csv',index=False)
 ans=pd.DataFrame(ver);ans.to_csv('T/HYPOTHESIS_VERDICT_MATRIX.csv',index=False)
 print(pd.crosstab(ans.hypothesis,ans.status))
if __name__=='__main__':analyse()
