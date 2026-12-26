"""Stage M: matched offline Gaussian censored-likelihood comparison.
Not a reproduction of published Tobit filters. Uses the Stage J B4 geometry,
preprocessing, bias and smoothness. Exact rail-band observations become
Gaussian tail-event likelihoods rather than being deleted or point targets.
No fault labels or ground-truth waveform enter the predictor.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from scipy import sparse, special
from scipy.sparse.linalg import spsolve
from kmrds.solver import build_diff_matrices, build_async_obs_matrix, _coverage_mask, _hampel_safe_lp


def censored_terms(p, rail_sign, tau, sig):
    """Scaled negative log likelihood and first/second derivative in p.
    Cost = -sig^2 log Phi(sign*p/sig - tau/sig).
    Tail ratio asymptotic keeps curvature stable at large negative z.
    """
    p=np.asarray(p); s=np.asarray(rail_sign); z=(s*p-tau)/sig
    logcdf=special.log_ndtr(z)
    mil=np.exp(-0.5*z*z-0.5*np.log(2*np.pi)-logcdf)
    far=z < -12
    if np.any(far):
        inv=-1./z[far]
        mil[far]=-z[far]+inv-2*inv**3+10*inv**5-74*inv**7
    curv=mil*(mil+z)
    if np.any(far):
        curv[far]=1-inv**2+6*inv**4-50*inv**6
    return -sig**2*logcdf, -sig*s*mil, np.maximum(curv,0.)


def solve_censored_gaussian(t_grid,t1,y1,t2,y2,cfg,tau=None):
    """Convex MAP-like point estimate (not a posterior mean). Metadata-only rail classification.
    Numerical stopping uses gradient and descent, not performance on any data set.
    Must report convergence, not silently return a failed solve.
    """
    t_grid,t1,y1,t2,y2=map(lambda v:np.asarray(v,dtype=float),(t_grid,t1,y1,t2,y2))
    n=len(t_grid)
    if n<3 or len(y1)!=len(t1) or len(y2)!=len(t2): raise ValueError('Invalid observation shape')
    if not all(np.all(np.isfinite(v)) for v in (t_grid,t1,y1,t2,y2)): raise ValueError('Nonfinite inputs')
    if not all(np.all(np.diff(v)>0) for v in (t_grid,t1,t2)): raise ValueError('Non-increasing clock')
    if not len(t1) and not len(t2): return dict(x=np.zeros(n),status='NO_OBSERVATIONS',iterations=0,gradient_inf=0.)
    if tau is not None and (not np.isfinite(tau) or tau<=0): raise ValueError('Invalid rail')
    sign=np.zeros(len(y1))
    if tau is not None:
        sign[np.abs(y1-tau)<=tau*1e-5]=1
        sign[np.abs(y1+tau)<=tau*1e-5]=-1
    ordinary=sign==0; cens=~ordinary
    y2_use=y2.copy(); sig2=cfg.sig2_nom
    if cfg.enable_mems_vib_lp and cfg.is_accel and len(t2)>=25:
        y2_use,_=_hampel_safe_lp(t2,y2,cfg.vib_lp_hz)
        sig2=max(.55*sig2,.15)
    sig1=cfg.sig1_nom; alpha=(sig1/sig2)**2
    H1=build_async_obs_matrix(t1,t_grid,exact_linear=True)
    H2=build_async_obs_matrix(t2,t_grid,exact_linear=True)
    D1,D2=build_diff_matrices(n)
    # Match the B4 SatMask anchor and gap weighting; retain censored likelihood below.
    c1=_coverage_mask(t1[ordinary],t_grid,max_gap_s=.015)
    c2=_coverage_mask(t2,t_grid,max_gap_s=.025)
    y1_g=np.interp(t_grid,t1[ordinary],y1[ordinary]) if np.any(ordinary) else np.zeros(n)
    y2_g=np.interp(t_grid,t2,y2_use) if len(t2) else np.zeros(n)
    both=c1&c2
    b0=float(np.median(y2_g[both]-y1_g[both])) if np.sum(both)>=5 else 0.
    P=D2.T@sparse.diags(np.where(~c1[1:-1],cfg.q_d2_gap,cfg.q_d2_obs))@D2+1e-9*sparse.eye(n,format='csc')
    if len(t2):
        Q=cfg.q_b*(D1.T@D1)+(1e-8+1e-4)*sparse.eye(n,format='csc')
        P=sparse.block_diag((P,Q),format='csc')
        B1=sparse.hstack((H1,sparse.csc_matrix(H1.shape)),format='csc'); B2=sparse.hstack((H2,H2),format='csc')
        h=np.r_[np.zeros(n),np.full(n,1e-4*b0)]
    else:
        B1=H1;B2=H2;h=np.zeros(n)
    Ho=B1[ordinary]; Hc=B1[cens]
    A=(P+Ho.T@Ho+alpha*B2.T@B2).tocsc()
    rhs=np.asarray(h+Ho.T@y1[ordinary]+alpha*B2.T@y2_use).ravel()
    q=spsolve(A,rhs)
    if not np.any(cens):
        return dict(x=q[:n],status='CONVERGED_LINEAR',iterations=0,gradient_inf=float(np.max(np.abs(A@q-rhs))),censored_count=0)
    def value_grad_hess(q):
        r1=Ho@q-y1[ordinary]; r2=B2@q-y2_use
        cost,d1,d2=censored_terms(Hc@q,sign[cens],tau,sig1)
        val=.5*(r1@r1+alpha*(r2@r2)+q@(P@q))-h@q+np.sum(cost)
        grad=A@q-rhs+Hc.T@d1
        Hess=A+Hc.T@sparse.diags(d2,format='csc')@Hc
        return float(val), np.asarray(grad), Hess.tocsc()
    vals=[];converged=False;gradmax=float('inf')
    for it in range(60):
        val,g,H=value_grad_hess(q); vals.append(val); gradmax=float(np.max(np.abs(g)))
        if gradmax <= 1e-7*max(1.,float(np.max(np.abs(rhs)))):
            converged=True;break
        delta=spsolve(H,-g); directional=float(g@delta)
        if not np.all(np.isfinite(delta)) or directional>=0: break
        step=1.
        while step>=2**-24:
            q_new=q+step*delta;new_val,_,_=value_grad_hess(q_new)
            if new_val <= val+1e-4*step*directional+1e-12*max(1.,abs(val)):
                q=q_new;break
            step*=.5
        else: break
    return dict(x=q[:n],status='CONVERGED_NEWTON' if converged else 'NUMERICAL_HOLD',iterations=int(it+1),gradient_inf=gradmax,censored_count=int(cens.sum()),objective_history=vals)
