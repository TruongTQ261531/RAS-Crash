import numpy as np
from scipy.spatial.transform import Rotation
from scipy.linalg import null_space

I=np.eye(3)
def skew(v):
    return np.cross(np.broadcast_to(I,(*v.shape[:-1],3,3)),v[...,None,:])
def sym(M):
    return M[..., [0,1,2,0,0,1],[0,1,2,1,2,2]]
def C(w):
    return sym(w[...,None]*w[...,None,:]-np.sum(w*w,axis=-1)[...,None,None]*I)
def dC(w):
    return np.stack([sym(w[...,None]*v+v[:,None]*w[...,None,:]-2*w[...,i,None,None]*I) for i,v in enumerate(I)],-1)
def design(r):
    X=np.c_[np.ones(len(r)),r]
    if np.linalg.matrix_rank(X)<4:raise ValueError('degenerate geometry')
    return X
def calibrate(t,x,r,adjust=True):
    X=design(r)
    static=(t>=2)&(t<10)
    shake=(t>=13)&(t<19)
    a=x-x[static].mean(0)
    N=null_space(X.T).T
    B=null_space(np.ones((1,len(r))))
    theta=np.zeros((len(r),3))
    scale=max(1e-5,np.std(N@a[static]))
    for _ in range(6):
        V=Rotation.from_rotvec(theta).as_matrix()
        z=a[shake].transpose(1,0,2)@V.transpose(0,2,1)
        z=z.transpose(1,0,2)
        e=(N@z).ravel()
        J=-np.einsum('pi,tijk,iq->tpjqk',N,skew(z),B).reshape(len(e),-1)
        s=np.linalg.svd(J,compute_uv=False)
        noise=max(scale,np.std(e))
        h=J.T@J+np.eye(J.shape[1])*(noise/.03)**2
        step=np.linalg.solve(h,-J.T@e-(noise/.03)**2*(B.T@theta).ravel())
        if adjust:theta+=B@step.reshape(-1,3)
    V=Rotation.from_rotvec(theta).as_matrix()
    out=np.einsum('tij,ikj->tik',a,V)
    sd=noise/max(s[-1],1e-16)
    rank=int(np.linalg.matrix_rank(J))
    return out,dict(rank=rank,dim=len(s),sd_worst=float(sd),cond=float(s[0]/max(s[-1],1e-16)),
                    supported=bool(rank==len(s) and sd<=.03),rotvec=theta.tolist(),
                    static_noise=scale,shake_residual=noise,shake_singular=s.tolist())
def fields(x,r,static,robust=False):
    X=design(r)
    if not np.isfinite(x).all():raise ValueError('missing sensor')
    M=np.linalg.pinv(X)@x
    res=x-X@M
    cutoff=3*max(1e-6,1.4826*np.median(abs(res[static])))
    for _ in range(4 if robust else 0):
        z=np.linalg.norm(res,axis=2)/cutoff
        w=1/(np.maximum(1,z)*np.sqrt(1+z*z))
        A=X.T*w[:,None,:]
        M=np.linalg.solve(A@X,A@x)
        res=x-X@M
    H=M[:,1:].transpose(0,2,1)
    L=(H-H.transpose(0,2,1))/2
    y=np.c_[L[:,2,1],L[:,0,2],L[:,1,0],sym(H-L)]
    S=np.cov(y[static].T)
    R=.9*S+.1*np.diag(S.diagonal())+1e-12*np.eye(9)
    return y,R,res

def guarded(t,x,r):
    corrected,info=calibrate(t,x,r)
    info['candidate_rotvec']=info.pop('rotvec')
    if info['supported']:
        info.update(policy='relative',applied=info['candidate_rotvec'])
        return corrected,info
    static=(t>=2)&(t<10)
    info.update(policy='nominal_static_only',applied=np.zeros((len(r),3)).tolist())
    return x-x[static].mean(0),info
