"""Independent calculation from trial-level columns before rebuilding exhibits."""
import numpy as np,pandas as pd
from pathlib import Path
from statistics import mean
from U.verify import rows,check
def split(f):
 return [[j.strip() for j in line.strip().strip(chr(92)).split('&')] for line in Path('V/'+f+'.tex').read_text().splitlines()]
def check_paper():
 a=rows('T/ALL_METHOD_RESULTS.csv');e=rows('T/EVENT_LEVEL_RESULTS.csv')
 matched=rows('O/data/phase4_matched_controls_study1.csv')
 g={'G':matched+rows('O/data/study1_real_dropouts.csv'),'J':rows('O/data/phase5_natural_dropouts.csv'),'K':rows('O/data/phase5_boreas_rt_natural_dropouts.csv')}
 for r in rows('O/data/NATURAL_RMSE.csv'):
  for k,j in [('linear','B0_DMU_Linear'),('matched_gaussian','B4_Matched_VibLP_QGap'),('v1','KMRDS_Proposed'),('AB','KMRDS_Cand_AB')]:
   if r[k]:check(mean(float(i['rmse_gap']) for i in g[r['stage']] if i['channel']==r['channel'] and i['method']==j),r[k])
 for fname in ['fault','rmse','outside']:
  for label,*numbers in split(fname):
   for c,x in enumerate(numbers):
    axis='wz' if c<2 else 'ay'
    values=[float(r[fname]) for r in a if r['method']==label and r['axis']==axis and r['case'] not in ['healthy','compound','rail'] and ('04-12-19' in r['record'])==bool(c%2)]
    assert len(values)==60 and x==format(mean(values),'.5f' if c<2 else '.4f')
 for name,*vals in split('attribution'):
  sub=[r for r in e if ('04-12-19' in r['record'])==(name[0]=='S') and r['axis']==name[-2:]]
  sm=lambda k:sum(int(r[k]) for r in sub)
  p=1-sm('false_alerts')/sm('alerts');rec=sm('hits')/sm('events')
  assert [format(v,'.3f') for v in [p,rec,2*p*rec/(p+rec),sm('correct')/sm('single'),sm('correct')/(sm('correct')+sm('wrong'))]]==vals
 for i,(_,met,miss) in enumerate(split('checks'),1):
  s=[r['status'] for r in rows('T/HYPOTHESIS_VERDICT_MATRIX.csv') if r['hypothesis']==f'H-V2-{i}']
  assert [s.count('PASS'),s.count('FAIL')]==[int(met),int(miss)]
 assert sum(r['status']=='HOLD' for r in a)==53
 assert len(set(r['sequence'] for r in rows('O/gaps.csv')))==15
 ct=rows('U/AB_CAP_DIAGNOSTIC.csv')
 assert len(ct)==91 and sum(v['met15']=='True' for v in ct)==1 and sum(v['met50']=='False' for v in ct)==43
 for r in rows('T/risk_curve.csv'):
  sub=[z for z in rows('T/SELECTIVE_RISK_RESULTS.csv') if z['cut']==r['cut'] and z['axis']==r['axis'] and ('04-12-19' in z['record'])==(r['record']=='Skyway')]
  n=sum(int(z['accepted']) for z in sub)
  check(n/(600*len(sub)),r['coverage']);check(np.sqrt(sum(float(z['selected_sse']) for z in sub)/n),r['selective'])
 a=pd.read_csv('P/IDENTIFIABILITY_PHASE_DIAGRAMS/map.csv')
 assert len(a)==1344 and np.allclose(a.correct+a.wrong+a.ambiguous,1)
 assert len(rows('U/trace_points.csv'))==400
 print('Five table fragments and underlying numerical checks passed')
if __name__=='__main__':check_paper()
