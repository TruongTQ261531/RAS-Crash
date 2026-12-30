import numpy as np
from scipy.linalg import solveh_banded
from .spatial import C,dC,I

def integrate(y,dt):
    return np.vstack([np.zeros(3),np.cumsum(y[:-1,:3]*dt,axis=0)])

def rts(y,R,dt,end=False):
    # Condition [omega_k,omega_{k+1}] jointly on the six tensor channels.
    # alpha_meas = alpha + noise_A, so the cross innovation has minus sign.
    n=len(y)
    f=np.zeros((n,3))
    gain=np.zeros((n-1,3,3))
    pred=np.zeros_like(f)
    w=np.zeros(3)
    P=I*1e-6
    A,B,D=R[:3,:3],R[:3,3:],R[3:,3:]
    for k,v in enumerate(y):
        H=dC(w)
        F=P@H.T
        G=F-dt*B
        S=np.linalg.inv(H@F+D)
        inn=v[3:]-C(w)
        f[k]=w+F@S@inn
        if k==n-1:
            if end:
                post=P-F@S@F.T
                f[k]=np.linalg.solve(I+post/1e-6,f[k])
            break
        w=w+dt*v[:3]+G@S@inn
        pred[k+1]=w
        cross=P-F@S@G.T
        P=P+dt**2*A-G@S@G.T
        P=(P+P.T)/2
        gain[k]=cross@np.linalg.inv(P)
    out=f.copy()
    for k in range(n-2,-1,-1):
        out[k]+=gain[k]@(out[k+1]-pred[k+1])
    if not np.isfinite(out).all():raise ArithmeticError('RTS')
    return f,out

def blocks(y,R,dt,w,end,build=True):
    n=len(w)
    W=np.linalg.inv(np.linalg.cholesky(R))
    v=np.c_[np.diff(w,axis=0)/dt,C(w[:-1])]-y[:-1]
    e=v@W.T
    # Terminal tensor has no forward rate difference
    U=np.linalg.inv(np.linalg.cholesky(R[3:,3:]))
    last=U@(C(w[-1])-y[-1,3:])
    t=np.abs(e)
    jerk=.1/(dt*np.sqrt(np.diag(R)[:3]))
    j=np.diff(w,n=2,axis=0)*jerk
    idx=[0,n-1] if end else [0]
    value=np.where(t<=1.5,.5*t*t,1.5*(t-.75)).sum()+.5*(np.sum(j*j)+np.sum(w[idx]**2)*1e6+last@last)
    if not build:return value
    weight=np.minimum(1,1.5/np.maximum(t,1e-15))
    K=W[:,:3]/dt
    J=W[:,3:]@dC(w[:-1])-K
    L=J.transpose(0,2,1)*weight[:,None,:]
    T=K.T*weight[:,None,:]
    diag=np.zeros((n,3,3))
    diag[:-1]=L@J
    diag[1:]+=T@K
    off=(L@K).transpose(0,2,1)
    g=np.zeros_like(w)
    g[:-1]=np.einsum('tij,tj->ti',L,e)
    g[1:]+=np.einsum('tij,tj->ti',T,e)
    lastJ=U@dC(w[-1])
    diag[-1]+=lastJ.T@lastJ
    g[-1]+=lastJ.T@last
    diag[idx]+=I*1e6
    g[idx]+=w[idx]*1e6
    for k,v in enumerate([1,-2,1]):
        diag[k:k+n-2]+=I*(v*jerk)**2
        g[k:k+n-2]+=v*j*jerk
    off[:-1]-=2*I*jerk**2
    off[1:]-=2*I*jerk**2
    ab=np.zeros((7,3*n))
    for i in range(3):
        for h in range(3):
            if i>=h:ab[i-h,h::3]=diag[:,i,h]
            ab[3+i-h,h:-3:3]=off[:,i,h]
        ab[6,i:-6:3]=jerk[i]**2
    return value,g,ab

def batch(y,R,dt,initial):
    """Locked NoEnd LM, the supplied initial trajectory is RTS on these same fields."""
    w=initial.copy()
    if w.shape!=(len(y),3) or not np.isfinite(w).all():
        raise ValueError('invalid RTS initialization')
    damp=.001
    trace=[]
    reason='iteration_limit'
    for it in range(60):
        v,g,A=blocks(y,R,dt,w,False)
        for trial in range(16):
            B=A.copy()
            B[0]*=1+damp
            step=solveh_banded(B,-g.ravel(),lower=True).reshape(-1,3)
            q=blocks(y,R,dt,w+step,False,False)
            accept=bool(np.isfinite(q) and q<=v)
            trace.append(dict(iteration=it+1,trial=trial+1,objective=v,gradient_inf=abs(g).max(),
                              damping=damp,step_inf=abs(step).max(),step_l2=np.linalg.norm(step),
                              proposed=q,accepted=accept,relative_decrease=(v-q)/max(1,v)))
            if accept:
                w+=step
                damp=max(damp/3,1e-12)
                if v-q<1e-8*max(1,v):
                    reason='relative_decrease'
                break
            damp*=10
        else:
            reason='backtracking_exhausted'
        if reason!='iteration_limit':
            break
    val,g,_=blocks(y,R,dt,w,False)
    return w,dict(converged=reason=='relative_decrease',reason=reason,iterations=it+1,
                  final_objective=val,final_gradient_inf=abs(g).max(),next_damping=damp,trace=trace)
