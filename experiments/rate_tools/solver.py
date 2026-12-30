"""Active-set curvature for the old Huber objective. Retain banded structure."""
from .temporal import *
from scipy.linalg import cholesky_banded,cho_solve_banded
from scipy.sparse.linalg import onenormest,LinearOperator
def exact(y,R,dt,w):
    f,g,A=blocks(y,R,dt,w,False)
    W=np.linalg.inv(np.linalg.cholesky(R))
    e=(np.c_[np.diff(w,axis=0)/dt,C(w[:-1])]-y[:-1])@W.T
    U=np.linalg.inv(np.linalg.cholesky(R[3:,3:]))
    D=np.vstack((np.clip(e,-1.5,1.5)@W[:,3:],(C(w[-1])-y[-1,3:])@U.T@U))
    # add residual curvature, remove IRLS surrogate where Huber is linear
    diag=np.einsum('ta,iaj->tij',D,dC(I))
    K=W[:,:3]/dt
    J=W[:,3:]@dC(w[:-1])-K
    drop=np.where(abs(e)>1.5,1.5/np.maximum(abs(e),1e-15),0)
    L=J.transpose(0,2,1)*drop[:,None,:]
    diag[:-1]-=L@J
    diag[1:]-=(K.T*drop[:,None,:])@K
    off=(L@K).transpose(0,2,1)
    H=A.copy()
    for i in range(3):
        for j in range(3):
            if i>=j:H[i-j,j::3]+=diag[:,i,j]
            H[3+i-j,j:-3:3]-=off[:,i,j]
    return f,g,H,A
def cond(A):
    L=cholesky_banded(A,lower=True)
    m=len(A[0])
    fn=lambda v:cho_solve_banded((L,True),v)
    op=LinearOperator((m,m),matvec=fn,rmatvec=fn,dtype=float)
    norms=abs(A).sum(0)
    for i in range(1,len(A)):norms[i:]+=abs(A[i,:-i])
    return norms.max()*onenormest(op,t=1)
def solve(y,R,dt,w,limit=240):
    history=[]
    for k in range(limit+1):
        f,g,H,A=exact(y,R,dt,w)
        scale=A[0]
        norm=abs(g.ravel()/np.sqrt(scale)).max()
        info=dict(i=k,f=f,grad=abs(g).max(),scaled=norm)
        if k==0:info['condition_GN_1']=cond(A)
        history.append(info)
        if norm<1e-5:
            try:info['condition_H_1']=cond(H);return w,True,history
            except np.linalg.LinAlgError:pass
        if k==limit:break
        # Increase blend with positive definite IRLS until descent system exists
        for blend in [0.,.0001,.001,.01,.05,.2,.5,1.]:
            B=(1-blend)*H+blend*A
            try:
                p=solveh_banded(B,-g.ravel(),lower=True).reshape(-1,3)
            except np.linalg.LinAlgError:continue
            dec=-(g*p).sum()
            if dec<=0:continue
            alpha=1.
            for _ in range(20):
                new=w+alpha*p
                q=blocks(y,R,dt,new,False,False)
                if q<=f-.0001*alpha*dec:
                    w=new
                    info.update(blend=blend,step=abs(p).max()*alpha,alpha=alpha,rho=(f-q)/(dec*alpha*(1-.5*alpha)))
                    break
                alpha*=.5
            else:continue
            break
        else:break
    return w,False,history
