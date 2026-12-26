"""Alternate checks of sufficient statistics, paired design, decisions and exhibits."""
import csv,hashlib,json,itertools,math
from pathlib import Path
from statistics import mean
import numpy as np,pandas as pd
from T.acquire import verify
def rows(f):return list(csv.DictReader(open(f)))
def check(x,y):
 assert math.isclose(float(x),float(y),rel_tol=1e-8,abs_tol=2e-8),(x,y)
def main():
 verify()
 assert hashlib.sha256(Path('T/FROZEN_DEPENDENCY_MANIFEST.csv').read_bytes()).hexdigest()==json.load(open('T/internal_seal.json'))['sha256']
 w=rows('T/windows.csv')
 a=rows('T/ALL_METHOD_RESULTS.csv');e=rows('T/EVENT_LEVEL_RESULTS.csv');q=rows('T/SELECTIVE_RISK_RESULTS.csv')
 d=rows('S/ROBUSTNESS_RESULTS.csv')
 assert len(w)==21 and sum(r['eligible']=='True' for r in w)==20
 assert len({r['seed'] for r in e})==360 and len({r['seed'] for r in d})==216
 assert not set(r['seed'] for r in e)&set(r['seed'] for r in d)
 for s in (a,d):
  assert len(set((r['seed'],r['method']) for r in s))==len(s)
  for r in s:
   n,m=int(r['n']),int(r['fault_n']);u,v=float(r['sse']),float(r['fault_sse'])
   check(math.sqrt(u/n),r['rmse']);check(float(r['sae'])/n,r['mae'])
   if m:check(math.sqrt(v/m),r['fault'])
   else:assert not r['fault']
   if n>m:check(u,v+(n-m)*float(r['outside'])**2)
   else:assert not r['outside']
 for r in q:
  n=int(r['accepted']);check(n/600,r['coverage'])
  if n:check(math.sqrt(float(r['selected_sse'])/n),r['selective_rmse'])
  else:assert not r['selective_rmse']
 key=lambda r:(r['record'],r['axis'])
 matrix=rows('T/HYPOTHESIS_VERDICT_MATRIX.csv')
 tests=rows('T/STATISTICAL_ANALYSIS.csv')
 assert len(matrix)==100 and len(tests)==3456
 for k in set(map(key,e)):
  sig=.002 if k[1]=='wz' else .06
  sub=[r for r in a if key(r)==k]
  def avg(method,metric,case):
   return mean(float(r[metric]) for r in sub if r['case']==case and r['method']==method)
  v={}
  for method in set(r['method'] for r in sub):
   y=[float(r['fault']) for r in sub if r['method']==method and r['case'] not in ('healthy','rail','compound')]
   assert len(y)==60;v[method]=mean(y)
  z=[r for r in e if key(r)==k]
  total=lambda f:sum(int(r[f]) for r in z)
  val=lambda cut,field:mean(float(r[field]) for r in q if key(r)==k and float(r['cut'])==cut)
  for r in matrix:
   if key(r)!=k:continue
   h=r['hypothesis'][-1];j=r['component']
   if h=='1':x=(total('correct')-total(j))/total('single');b=.05
   elif h in ('2','5','6'):x=v[j]-v['Selective'];b=0 if h=='5' else sig/2
   elif h=='3':
    bv,m=('B0','rmse') if j=='healthy' else ('B4','fault')
    x=avg(bv,m,j)-avg('Selective',m,j);b=-sig/2
   elif j=='retained':x=val(.35,'accepted')/val(0,'accepted');b=.9
   elif j=='overall':x=val(0,j)-val(.35,j);b=-sig/2
   else:x=(val(0,'harm')-val(.35,'harm'))*600;b=1
   check(x,r['value']);check(b,r['minimum']);assert (x>=b-1e-12)==(r['status']=='PASS')
  lut={(r['case'],r['method'],r['group']):r for r in sub}
  for r in tests:
   if key(r)!=k:continue
   m=r['metric'];j=r['control'];case=r['case']
   pairs=[(row[m],lut[case,j,row['group']][m]) for row in sub if row['case']==case and row['method']=='Selective']
   assert len(pairs)==10 and all(bool(x)==bool(y) for x,y in pairs)
   x=[float(x) for x,y in pairs if x];y=[float(y) for x,y in pairs if y]
   assert len(x)==int(r['n'])
   if not x:assert not r['candidate'];continue
   check(mean(x),r['candidate']);check(mean(y),r['other']);check(mean(x)-mean(y),r['delta'])
   diff=np.subtract(x,y)
   for col,pred in zip(['wins','losses','ties'],[diff<0,diff>0,diff==0]):check(sum(pred),r[col])
   if len(diff)>1:
    loo=[np.delete(diff,i).mean() for i in range(len(diff))]
    check(min(loo),r['loo_min']);check(max(loo),r['loo_max'])
 assert all(any(r['status']=='FAIL' and r['hypothesis'].endswith(str(i)) for r in matrix) for i in range(1,7))
 p=pd.read_csv('U/conditional.csv')
 assert not (p.harm>p.miss).any()
 assert p.groupby('axis')[['intervals','miss','harm']].sum().values.tolist()==[[764,461,369],[1363,0,0]]
 print(json.dumps(dict(rows=len(a)+len(d),tests=len(tests),gates=len(matrix),curves=len(q),status='PASS')))
if __name__=='__main__':main()
