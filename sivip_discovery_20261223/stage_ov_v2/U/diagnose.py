"""Post-lock diagnostics only. Inputs are existing checkpoints and raw cache."""
from T.field import build
from Q.router import config
from Q.evidence import evidence
from pathlib import Path
import numpy as np,pandas as pd,sys
def run(folder):
 jobs=build(folder/'raw')
 stats=[];cal=[];illustrate=[]
 for obs,y,m,owner,meta in jobs:
  key='_'.join(str(meta[k]) for k in ['group','axis','case'])
  with np.load(folder/'field'/(key+'.npz')) as z:
   x=z['Selective'];p=z['p'];score=z['confidence']
   assert np.array_equal(y,z['ref']) and np.array_equal(m,z['mask'])
   e=evidence(obs,*config(meta['axis']))
   assert np.array_equal(e['sus'],z['sus'])
   outside=(y<e['lo'])|(y>e['hi'])
   guard=(z['Guard']!=p)
   harm=guard&(abs(z['Guard']-y)>abs(p-y)+1e-10)
   assert not (harm&~outside).any()
   stats.append(dict(**meta,intervals=int(guard.sum()),miss=int((guard&outside).sum()),harm=int(harm.sum()),support=int(m.sum()),no_flag=int((m&~e['sus']).sum()),primary_mad=np.median(abs(p-np.median(p))),delta=np.mean(abs(x-y)-abs(p-y))))
   for lo,hi in [(0,.1),(.1,.35),(.35,.65),(.65,.9),(.9,1.01)]:
    a=(score>=lo)&(score<hi)
    cal.append(dict(**meta,lower=lo,count=int(a.sum()),accepted=int(z['accept'][a].sum()),better=int((abs(z['Risk'][a]-y[a])<abs(p[a]-y[a])-1e-10).sum()),worse=int((abs(z['Risk'][a]-y[a])>abs(p[a]-y[a])+1e-10).sum())))
   if meta['group'] in [0,10000] and meta['axis']=='wz' and meta['case']=='step':
    # Sparse illustration, transformed observations, not raw data objects.
    illustrate.append(pd.DataFrame({k:z[k][::3] for k in ['g','p','q','ref','B2','AB','Selective','mask','sus','confidence','accept']}).assign(group=meta['group']))
 pd.concat(illustrate).to_csv('U/trace_points.csv',index=False)
 pd.DataFrame(stats).to_csv('U/conditional.csv',index=False)
 pd.DataFrame(cal).to_csv('U/confidence_bins.csv',index=False)
 print(pd.DataFrame(stats).groupby('axis')[['intervals','miss','harm']].sum())
if __name__=='__main__':run(Path(sys.argv[1]))
