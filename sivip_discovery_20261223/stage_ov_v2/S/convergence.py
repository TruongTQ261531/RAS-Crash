import time,numpy as np,pandas as pd
from Q.router import config,KMRDSCandidateConfig,replace
from R.variants import make,cond
from S.sim import simulate
np.random.seed(55)
rows=[]
for axis in ('wz','ay'):
 for case in ('healthy','hold','step','rail','compound','low','common'):
  c,tau=config(axis)
  obs=simulate(axis,case,4)[0]
  for init in [False,True]:
   trace=[];fn=make(False,init,trace)
   for budget in [50,30,15,10,5]:
    cc=replace(KMRDSCandidateConfig(**vars(c)),n_iter=budget)
    t=time.process_time();r=fn(*obs,cc,tau);dt=time.process_time()-t
    diag=trace[0];A=diag.pop('A');n=r['n_iter_used']
    if budget==50:ref=r['x']
    if budget==50 and not init:warm=ref
    rows.append(dict(axis=axis,case=case,cold=init,budget=budget,used=n,stop='tol' if n>=6 and diag['rel']<cc.tol else 'cap',seconds=dt,condition_est=cond(A),finite=bool(np.isfinite(r['x']).all()),vs50=np.linalg.norm(r['x']-ref)/np.sqrt(len(ref)),vsWarm50=np.linalg.norm(r['x']-warm)/np.sqrt(len(ref)),**diag))
pd.DataFrame(rows).to_csv('S/CONVERGENCE_AUDIT.csv',index=False)
