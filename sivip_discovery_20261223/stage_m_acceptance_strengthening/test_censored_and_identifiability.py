"""Frozen mathematical/synthetic verification only. No data-acquisition or benchmark claim."""
from pathlib import Path
import sys,json
P=Path(__file__).resolve();sys.path.insert(0,str(P.parent));sys.path.insert(0,str(P.parents[1]));sys.path.insert(0,str(P.parents[1]/'stage_j_hardening'));sys.path.insert(0,str(P.parents[1]/'stage_g'));sys.path.insert(0,str(P.parents[1]/'stage_k_scientific_strengthening'))
import numpy as np
from censored_baseline import solve_censored_gaussian,censored_terms
from kmrds.data_io import FROZEN_GYRO_CFG as cfg
from run_phase4_fairness_and_stats import b4_matched_viblp_qgap
from candidate_kmrds.solver_cand import KMRDSCandidateConfig,solve_kmrds_cand_1d

def rmse(a,b): return float(np.sqrt(np.mean((a-b)**2)))
def main():
    # No test outcomes consulted when specifying these fixtures.
    t=np.arange(400)*.005;t2=t[::2]+.001; true=.035*np.sin(2*np.pi*.4*t)+.12*np.exp(-((t-.96)/.18)**2)
    y2=np.interp(t2,t,true)+.007; y1=true.copy(); tau=.08
    # Derivative checks at positive/negative rail, feasible/infeasible states and deep tails.
    p=np.array([-10.,-.4,.075,.085,.4,10.]);s=np.array([1.,1.,1.,-1.,-1.,-1.]);sig=.02;eps=1e-5
    v,d,h=censored_terms(p,s,tau,sig)
    vp,dp,_=censored_terms(p+eps,s,tau,sig);vm,dm,_=censored_terms(p-eps,s,tau,sig)
    assert np.all(np.isfinite(v)) and np.all(h>=0) and np.allclose(d,(vp-vm)/(2*eps),rtol=1e-4,atol=1e-7)
    assert np.allclose(h,(dp-dm)/(2*eps),rtol=5e-4,atol=2e-6)
    # In the no-censoring case, identical quadratic as B4.
    base=solve_censored_gaussian(t,t,y1,t2,y2,cfg,None)
    ref=b4_matched_viblp_qgap(t,t,y1,t2,y2,cfg)
    assert np.max(np.abs(base['x']-ref))<1e-8
    assert base['status']=='CONVERGED_LINEAR'
    clipped=np.clip(y1,-tau,tau)
    new=solve_censored_gaussian(t,t,clipped,t2,y2,cfg,tau)
    mask=np.abs(np.abs(clipped)-tau)>tau*1e-5
    b4mask=b4_matched_viblp_qgap(t,t[mask],clipped[mask],t2,y2,cfg)
    assert new['status']=='CONVERGED_NEWTON' and np.all(np.isfinite(new['x']))
    assert new['censored_count']>0 and np.all(np.diff(new['objective_history'])<=1e-9)
    reverse=solve_censored_gaussian(t,t,-clipped,t2,-y2,cfg,tau)
    assert reverse['status']=='CONVERGED_NEWTON' and np.max(abs(reverse['x']+new['x']))<1e-9
    # Exact two-world ambiguity. Shared input, two possible clean truths, exactly one faulty channel per world.
    z0=.02*np.sin(2*np.pi*.65*t); z1=z0+.15*np.where((t>=.5)&(t<1.5),1.,0.)
    # Both possible physical yaw trajectories on this grid; second sensor sampled at same grid here
    # to keep the observational equality exact. The ambiguity exists in the synchronous submodel.
    candcfg=KMRDSCandidateConfig(**vars(cfg));hpred=solve_kmrds_cand_1d(t,t,z0,t,z1,candcfg,tau1=None)['x']
    radius=rmse(z0,z1)/2
    e0,e1=rmse(hpred,z0),rmse(hpred,z1)
    midpoint=(z0+z1)/2
    assert max(e0,e1)+1e-12>=radius and abs(rmse(midpoint,z0)-radius)<1e-12 and abs(rmse(midpoint,z1)-radius)<1e-12
    result={'status':'PASS','classification':'synthetic mechanism/optimization/identifiability fixtures only','tests':5,
      'derivative_max_abs_error':float(np.max(np.abs(d-(vp-vm)/(2*eps)))),
      'noncensor_exact_B4_max_error':float(np.max(np.abs(base['x']-ref))),
      'rail_sign_symmetry_max_error':float(np.max(np.abs(reverse['x']+new['x']))),
      'censored_solver':{'status':new['status'],'n_rail':new['censored_count'],'objective_start':new['objective_history'][0],'objective_end':new['objective_history'][-1],'grad_inf':new['gradient_inf'],'rmse_fixture':rmse(new['x'],true),'mask_rmse_fixture':rmse(b4mask,true)},
      'ambiguity':{'candidate_RMSE_world0':e0,'candidate_RMSE_world1':e1,'exact_minimax_RMSE':radius,'midpoint_world0_RMSE':rmse(midpoint,z0)}}
    print(json.dumps(result,indent=2));return result
if __name__=='__main__': main()
