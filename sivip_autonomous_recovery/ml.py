import numpy as np
from spatial import I,skew
from temporal import integrate

def spatial_ml(x,r,y,dt,sigma,paired=False):
    # equal variance concentrated ML. Project out intercept and tangential term
    if paired:
        opposite=4+np.linalg.norm(r[:4,None,:]+r[None,4:,:],axis=2).argmin(axis=1)
        assert len(set(opposite))==4 and np.allclose(r[:4],-r[opposite])
        x=(x[:,:4]-x[:,opposite])/2
        r=r[:4]
        sigma/=np.sqrt(2)
    H=-skew(r).reshape(-1,3)
    if not paired:H=np.c_[np.tile(I,(len(r),1)),H]
    P=np.eye(len(H))-H@np.linalg.pinv(H)
    obs=x.reshape(len(x),-1)@P
    # top eigenvector of symmetric tensor, then variable projection GN
    c=y[:,3:]
    M=c[:,[[0,3,4],[3,1,5],[4,5,2]]]
    vals,U=np.linalg.eigh(M)
    w=U[:,:,2]*np.sqrt(np.maximum(1e-10,vals[:,2]-.5*vals.sum(1)))[:,None]
    def system(w):
        k=w@r.T
        pred=k[:,:,None]*w[:,None,:]-(w*w).sum(1)[:,None,None]*r
        v=pred.reshape(len(w),-1)@P-obs
        J=k[:,:,None,None]*I+w[:,None,:,None]*r[:,None,:]-2*r[:,:,None]*w[:,None,None,:]
        J=P@J.reshape(len(w),-1,3)
        return v,J
    for iteration in range(15):
        v,J=system(w)
        D=J.transpose(0,2,1)
        step=np.linalg.solve(D@J+1e-10*I,D@v[:,:,None])[:,:,0]
        base=(v*v).sum(1)
        active=np.ones(len(w),bool)
        for i in range(10):
            idx=np.flatnonzero(active)
            if not len(idx):break
            u=w[idx]-step[idx]/2**i
            p=((u@r.T)[:,:,None]*u[:,None,:]-(u*u).sum(1)[:,None,None]*r).reshape(len(u),-1)
            good=((p@P-obs[idx])**2).sum(1)<=base[idx]
            w[idx[good]]=u[good]
            active[idx[good]]=False
        if np.max(np.linalg.norm(step,axis=1))<1e-7:break
    v,J=system(w)
    sign=np.where((w*integrate(y,dt)).sum(1)<0,-1,1)
    w*=sign[:,None]
    stat=np.linalg.norm((J.transpose(0,2,1)@v[:,:,None])[:,:,0],axis=1)
    if paired:
        cov=sigma**2*np.linalg.inv(J.transpose(0,2,1)@J+1e-14*I)
        w[np.abs(w)<=1.645*np.sqrt(cov.diagonal(axis1=1,axis2=2))]=0
    return w,dict(iterations=iteration+1,nonstationary=int((stat>1e-6).sum()),max_gradient=float(stat.max()))
