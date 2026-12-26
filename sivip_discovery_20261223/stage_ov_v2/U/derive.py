import pandas as pd,numpy as np,json
from pathlib import Path
cases=['step','hold','gap','secondary','drift','spike']
fixed='B0 B2 B4 B5 B6 v1 AB Stable GCL RCL MMCC MaskT'.split()
names={'boreas-2024-12-03-13-34':'Regional','boreas-2024-12-04-12-19':'Skyway'}
def read(name):
 d=pd.read_csv('T/'+name+'.csv');d.record=d.record.map(names);assert d.record.notna().all();return d
def summary():
 a=read('ALL_METHOD_RESULTS');e=read('EVENT_LEVEL_RESULTS');q=read('SELECTIVE_RISK_RESULTS')
 keys=['record','axis'];idx=['group','case','axis']
 assert len(a)==11520 and len(e)==360 and not a.duplicated(idx+['method']).any()
 assert a.rmse.notna().all() and (a.fault.isna()==(a.fault_n==0)).all()
 assert a.groupby(idx).fault_n.nunique().eq(1).all()
 a[a.case=='healthy'].merge(e,on=keys+['group','case','seed']).to_csv('T/HEALTHY.csv',index=False)
 d=a[a.case.isin(cases)]
 z=d.groupby(keys+['method'])[['fault','rmse','outside','harm','edited']].mean().reset_index()
 z.to_csv('T/primary.csv',index=False)
 e['classified']=e.correct+e.wrong
 g=e.groupby(keys)[['events','hits','alerts','false_alerts','single','correct','wrong','classified','guard','guard_harm']].sum()
 g['recall']=g.hits/g.events;g['precision']=1-g.false_alerts/g.alerts
 g['F1']=2*g.recall*g.precision/(g.recall+g.precision)
 g['attribution']=g.correct/g.single;g['conditional']=g.correct/g.classified
 g.to_csv('T/detection.csv')
 qq=q.groupby(keys+['cut']).agg(coverage=('coverage','mean'),harm=('harm','mean'),overall=('overall','mean'),accepted=('accepted','sum'),sse=('selected_sse','sum'))
 qq['selective']=np.sqrt(qq.sse/qq.accepted.replace(0,np.nan))
 qq.to_csv('T/risk_curve.csv')
 regret=[]
 for (rec,ax),df in d.groupby(keys):
  w=df.pivot(index=['group','case'],columns='method',values='fault')
  for pool in [fixed,fixed+['TB2','TB6','Markov','Change','Rule','Risk','Selective']]:
   best=w[pool].mean().idxmin();baseline=w[best].mean()
   oracle=w[pool].min(axis=1);x=w.Selective
   regret.append(dict(record=rec,axis=ax,pool='fixed' if pool==fixed else 'expanded',best=best,best_risk=baseline,candidate=x.mean(),oracle=oracle.mean(),absolute=x.mean()-oracle.mean(),relative=x.mean()/oracle.mean()-1,captured=(baseline-x.mean())/(baseline-oracle.mean()),worst_excess=max(x-oracle),worst_case=x.groupby(level=1).mean().idxmax()))
 pd.DataFrame(regret).to_csv('T/regret.csv',index=False)
 mix=d[d.method.isin(['Selective','AB','TB2','B2','Risk'])&d.case.isin(['step','hold'])].groupby(keys+['method','case']).fault.mean().unstack()
 pd.concat([mix.assign(step_share=v,expected=v*mix.step+(1-v)*mix.hold) for v in np.linspace(0,1,21)]).to_csv('T/prevalence.csv')
 cnt=read('HYPOTHESIS_VERDICT_MATRIX').groupby(['hypothesis','status']).size().unstack()
 cnt.to_csv('T/gates.csv')
 b=pd.read_csv('S/ROBUSTNESS_RESULTS.csv')
 base=b.pivot(index=idx,columns='method',values='rmse')
 dif={}
 for i,j in [('AB','A'),('AB','B'),('AB','v1'),('AB','NoTime'),('AB','NoBias'),('AB','Nearest'),('AB','Cold'),('AB','NoLP'),('AB','Student'),('AB','Gaussian'),('RCL','GCL'),('TB2','B2'),('TB2','TB4'),('TB2','TB6'),('Risk','BlindRisk'),('Selective','NoGuard'),('Selective','NoDefer'),('Selective','Blend'),('Selective','Rule'),('Risk','Soft'),('Selective','TB2')]:
  dif[i+' minus '+j]=base[i]-base[j]
 dif['A x B']=base.AB-base.A-base.B+base.v1
 dif['temporal x kernel']=base.AB-base.NoTime-base.Student+base.StudentNoTime
 pd.DataFrame(dif).groupby(['axis','case']).mean().to_csv('R/COMPONENT_ATTRIBUTION.csv')
 return z
if __name__=='__main__':summary()
