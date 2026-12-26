"""After scoring, independently compare prediction bytes and squared errors with private traces."""
import sys,hashlib,json
from pathlib import Path
import numpy as np,pandas as pd
def audit(folder,file):
 a=pd.read_csv(file);n=0
 for (k,x,f),g in a.groupby(['group','axis','case']):
  with np.load(folder/f'{k}_{x}_{f}.npz') as z:
   y=z['ref'];m=z['mask']
   for row in g.itertuples():
    p=z[row.method]
    assert hashlib.sha256(p.astype('<f8').tobytes()).hexdigest()==row.sha
    err=p-y
    assert len(y)==row.n and m.sum()==row.fault_n
    assert abs(sum(err**2)-row.sse)<1e-8 and abs(sum(err[m]**2)-row.fault_sse)<1e-8
    np.testing.assert_allclose([np.mean(abs(err)),sum(err)*.005,sum(abs(err))*.005],[row.mae,row.integral,row.iae],atol=1e-10)
    n+=1
 return n
if __name__=='__main__':
 folder=Path(sys.argv[1])
 result={key:audit(folder/key,file) for key,file in [('field','T/ALL_METHOD_RESULTS.csv'),('development','S/ROBUSTNESS_RESULTS.csv')]}
 result['raw_replay']=False
 Path('U/TRACE_CHECK.json').write_text(json.dumps(result,indent=2));print(result)
