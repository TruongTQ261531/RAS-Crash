"""Robust censored Gaussian contamination mixture. Shared construction with M."""
import numpy as np
from scipy import sparse,special
from scipy.sparse.linalg import spsolve
from censored_baseline import censored_terms
from kmrds.solver import build_async_obs_matrix,build_diff_matrices,_coverage_mask,_hampel_safe_lp
def terms(p,y,sign,tau,sig,unit,pi=.03):
 if not 0<=pi<1: raise ValueError('invalid mixture fraction')
 lp=[];g=[];h=[]
 for sd in [sig,10*sig]:
  r=p-y
  a=-.5*(r/sd)**2-np.log(sd*np.sqrt(2*np.pi));b=r/sd**2;c=np.full_like(p,1/sd**2)
  m=sign!=0
  if m.any():
   val,grad,curv=censored_terms(p[m],sign[m],tau,sd)
   a[m]=-val/sd**2;b[m]=grad/sd**2;c[m]=curv/sd**2
  lp.append(a);g.append(b);h.append(c)
 logw=lp[0]+np.log1p(-pi)
 total=np.logaddexp(logw,lp[1]+np.log(pi)) if pi else logw
 w=np.exp(logw-total)
 return -unit**2*total,unit**2*(w*g[0]+(1-w)*g[1]),unit**2*(w*h[0]+(1-w)*h[1])

def robust(t_grid,t1,y1,t2,y2,cfg,tau=None,pi=.03):
 # Geometry and anchor copied from Stage M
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
    B=sparse.vstack((B1,B2),format='csc')
    y=np.r_[y1,y2_use]
    A=P+B.T@sparse.diags(np.r_[np.ones(len(t1)),np.full(len(t2),alpha)])@B
    q=spsolve(A,h+B.T@np.r_[y1,alpha*y2_use])
    def calc(q):
        p=B@q
        v,d,w=terms(p[:len(y1)],y1,sign,tau,sig1,sig1,pi)
        u,e,r=terms(p[len(y1):],y2_use,np.zeros_like(y2),tau,sig2,sig1,pi)
        return float(v.sum()+u.sum()+.5*q@(P@q)-q@h),P@q-h+B.T@np.r_[d,e],np.r_[w,r]
    history=[]
    for i in range(40):
        val,grad,w=calc(q);history.append(val)
        if np.max(abs(grad))<1e-6:break
        direction=spsolve((P+B.T@sparse.diags(w)@B).tocsc(),grad)
        step=1.
        while step>1e-8 and calc(q-step*direction)[0]>val-1e-4*step*(grad@direction):step*=.5
        if step<=1e-8:break
        q-=step*direction
    err=float(np.max(abs(calc(q)[1])))
    return dict(x=q[:n],iterations=i+1,status='CONVERGED' if err<1e-6 else 'HOLD',gradient_inf=err,history=history)
