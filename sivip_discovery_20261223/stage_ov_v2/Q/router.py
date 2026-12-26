import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'R/BASELINE_IMPLEMENTATIONS'))
import numpy as np
from time import process_time
from dataclasses import replace
from kmrds.baselines import b2_aeva_cal_lp,b5_huber_mr_dual_rts,b6_student_t_mr_dual_rts
from kmrds.data_io import FROZEN_GYRO_CFG,FROZEN_ACCEL_CFG
from kmrds.solver import solve_kmrds_1d
from solver_cand import solve_kmrds_cand_1d,KMRDSCandidateConfig
from matched import b4_matched_viblp_qgap,b7_matched_viblp,mmcc_dual_rts_noparity
from censored_baseline import solve_censored_gaussian
from R.mixture import robust
from R.variants import make
from Q.evidence import evidence,dominates
stable=make()
LIB=['B0','B2','B4','B5','B6','v1','AB','GCL','RCL','Stable','TB2']
def config(axis):
 if axis not in ('wz','ay'):raise ValueError(axis)
 return (FROZEN_GYRO_CFG,.2) if axis=='wz' else (FROZEN_ACCEL_CFG,1.8)
def switch(e):
 # MAP path with two states and fixed log switching penalty.
 obs=np.stack([e['gap']*20.+e['prim']*3.,e['sec']*3.+.6+20*(~e['valid'])],1)
 cost=np.zeros(2);back=[]
 for row in obs:
  step=cost[:,None]+np.array([[0,4],[4,0]])
  back.append(step.argmin(0));cost=step.min(0)+row
 k=cost.argmin();path=[]
 for a in reversed(back):path.append(k);k=a[k]
 return np.array(path[::-1],bool)
def library(obs,c,tau,abl=False):
 g,t,y,u,z=obs
 if any(not np.isfinite(x).all() or x.ndim!=1 for x in obs) or len(t)!=len(y) or len(u)!=len(z):raise ValueError('bad stream')
 if any(len(x)<25 or min(np.diff(x))<=0 for x in (g,t,u)) or not np.allclose(np.diff(g),.005,atol=5e-7):raise ValueError('clock or coverage')
 start=process_time()
 e=evidence(obs,c,tau);tm={'detector':process_time()-start};out={};status={}
 def run(name,fn,*args):
  s=process_time();r=fn(*args);tm[name]=process_time()-s
  if isinstance(r,dict):
   status[name]=(r.get('status','RETURNED'),r.get('iterations',r.get('n_iter_used')),r.get('gradient_inf'))
   r=r['x']
  if r.shape!=g.shape or not np.isfinite(r).all():raise ValueError(name)
  out[name]=r
 out['B0']=p=e['p']
 run('B2',b2_aeva_cal_lp,*obs);q=out['B2']
 for key,fn in [('B4',b4_matched_viblp_qgap),('B5',b5_huber_mr_dual_rts),('B6',b6_student_t_mr_dual_rts),('B7',b7_matched_viblp),('MMCC',mmcc_dual_rts_noparity)]:
  run(key,fn,*obs,c)
 if tau:
  keep=abs(abs(y)-tau)>1e-5*tau
  run('MaskT',b6_student_t_mr_dual_rts,g,t[keep],y[keep],u,z,c)
 else:out['MaskT']=out['B6']
 cc=KMRDSCandidateConfig(**vars(c))
 run('v1',solve_kmrds_1d,*obs,c,tau)
 run('AB',solve_kmrds_cand_1d,*obs,cc,tau)
 run('Stable',stable,*obs,cc,tau)
 run('GCL',solve_censored_gaussian,*obs,c,tau)
 run('RCL',robust,*obs,c,tau)
 if abl:
  for name,kw in [('A',dict(min_sat_dur_s=0.)),('B',dict(fix_rail_rhs_and_band=False)),('NoTime',dict(enable_step_fault=False)),('NoBias',dict(enable_bias_track=False)),('Nearest',dict(enable_exact_async=False)),('NoLP',dict(enable_mems_vib_lp=False)),('Student',dict(kernel='student_t')),('Gaussian',dict(kernel='gaussian')),('StudentNoTime',dict(kernel='student_t',enable_step_fault=False))]:
   run(name,solve_kmrds_cand_1d,*obs,replace(cc,**kw),tau)
  run('Cold',make(False,True),*obs,cc,tau)
 sel=e['prim']
 for a in ['B2','B4','B6','Stable','GCL','RCL']:
  run('T'+a,np.where,sel,out[a],p)
 out.update(Residual=np.where(e['res']>4,q,p),Change=np.where(e['cp']|e['gap'],q,p),
            Markov=np.where(switch(e),q,p),Average=.5*(p+q))
 return out,e,tm,status

def features(out,e,c,ident=True):
 X=e['X'].copy()
 if not ident:X[:,17:19]=0
 A=np.stack([out[k] for k in LIB],1)
 return np.c_[X,np.log1p(np.minimum(abs(A-e['p'][:,None])/c.sig1_nom,100))],A

def route(out,e,c,model):
 p=e['p']; primary=(e['prim']|e['iso'])&~e['iso2']&e['valid']
 rule=np.where(e['rail'],out['RCL'],np.where(e['freeze']|e['gap'],out['B2'],out['Stable']))
 out['Rule']=np.where(primary,rule,p)
 for ident in [False,True]:
  X,A=features(out,e,c,ident)
  cost=np.maximum(0,X@np.asarray(model[str(ident)]))
  k=cost.argmin(1)
  hard=A[np.arange(len(p)),k]
  if not ident:
   out['BlindRisk']=hard
   continue
  confidence=(cost[:,0]-cost.min(1))/(1+cost[:,0])
  out['Risk']=hard
  out['Soft']=p+confidence*(hard-p)
 guard=dominates(hard,p,e['lo'],e['hi'])&primary&~(e['gap']|e['rail'])
 accept=primary&((confidence>=.35)|guard|e['gap'])
 out['Guard']=np.where(guard,hard,p)
 out['Selective']=np.where(accept,hard,p)
 out['NoGuard']=np.where(e['prim']&((confidence>=.35)|e['gap']),hard,p)
 out['NoDefer']=np.where(primary,hard,p)
 out['Blend']=np.where(accept,out['Soft'],p)
 return dict(accept=accept,primary=primary,confidence=confidence,guard=guard,k=k,secondary=e['sec']|e['iso2'])
