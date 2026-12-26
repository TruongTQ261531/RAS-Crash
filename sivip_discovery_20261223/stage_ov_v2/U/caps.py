"""Diagnostic only. Resolve final-step vs exhaustion in newly available AB traces."""
import sys
from pathlib import Path
import numpy as np,pandas as pd
from T.field import build
from S.evaluate import digest
from R.variants import make
from Q.router import KMRDSCandidateConfig,replace,config
def run(folder):
 ab=pd.read_csv('T/ALL_METHOD_RESULTS.csv').query("method=='AB' and iterations==15").set_index('seed')
 rows=[]
 for obs,y,m,o,meta in build(folder/'raw'):
  if meta['seed'] not in ab.index:continue
  c,t=config(meta['axis']);cc=KMRDSCandidateConfig(**vars(c))
  tr=[];fn=make(False,False,tr)
  r=fn(*obs,cc,t)
  assert digest(r['x'])==ab.loc[meta['seed'],'sha']
  d=tr[0];d.pop('A')
  long=fn(*obs,replace(cc,n_iter=50),t)
  rows.append(dict(**meta,**d,met15=d['rel']<cc.tol,used50=long['n_iter_used'],met50=tr[0]['rel']<cc.tol,delta=np.sqrt(np.mean((long['x']-r['x'])**2))))
 a=pd.DataFrame(rows);a.to_csv('U/AB_CAP_DIAGNOSTIC.csv',index=False)
 print(a.groupby('axis').agg({'met15':['size','sum'],'met50':'sum','delta':'max'}))
if __name__=='__main__':run(Path(sys.argv[1]))
