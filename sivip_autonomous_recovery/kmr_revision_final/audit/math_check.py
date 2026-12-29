from pathlib import Path
import numpy as np, pandas as pd
import itertools, json, sys
from scipy.optimize import minimize
A=Path(__file__).resolve().parent
sys.path.insert(0,str(A.parent/'work'))
from kmr_select import distance
P=list(itertools.permutations(range(4)))
B=np.array([[-1,1],[1,-1],[1,1],[-1,-1]])
def symbolic():
    import sympy as sy
    X,Y=sy.symbols('X Y',positive=True)
    R=sy.Matrix(B)*sy.diag(X,Y)
    Q=R*(R.T*R).inv()*R.T
    v,u=X**2/(X**2+Y**2),Y**2/(X**2+Y**2)
    rows=[]
    for i,p in enumerate(P):
        D=R[list(p),:]
        T=((R.T*R).inv()*R.T*D).T
        err=(sy.eye(4)-Q)*D
        nf=sy.cancel((err.T*err).trace()/(D.T*D).trace())
        cat=next(k for k,t in [('0',0),('X',v),('Y',u)] if sy.simplify(nf-t)==0)
        assert T.rank() and (T.rank()==2)==(cat=='0')
        if cat!='0':assert nf.subs(Y,X)==sy.Rational(1,2)
        rows.append(dict(index=i,permutation=''.join(map(str,p)),nf=str(nf),group=cat,rank=T.rank(),T=str(T)))
    assert [sum(r['group']==k for r in rows) for k in ('0','X','Y')]==[8,8,8]
    return rows

def proj(z):return np.outer(z,z)-z@z*np.eye(3)
def projection_test():
    params=json.load(open(A/'LOCK.json'))
    rng=np.random.default_rng(params['projection_seed'])
    errors=[]; positives=0
    for i in range(params["size"]+40):
        # Normalize before minimization. Starts are independent of the analytic projector.
        u=np.linalg.qr(rng.normal(size=(3,3)))[0]
        eig=[[2,2,-5],[0,0,0],[-1,-1,-1],[1,2,3],[0,-1,-1]][i%5] if i%4==0 else rng.uniform(-2,2,3)
        scale=10.**([-10,-6,0,6,10][i%5])
        S=(u*eig)@u.T*scale
        m=S/scale
        def fun(x):
            E=proj(x)-m
            return np.sum(E**2),4*(E@x-np.trace(E)*x)
        fits=[minimize(fun,x,method='BFGS',jac=True,options={'gtol':1e-11,'maxiter':500}) for x in np.vstack((rng.normal(size=(4,3)),np.zeros(3)))]
        fit=min(fits,key=lambda r:r.fun)
        assert np.linalg.norm(fit.jac)<1e-6
        d=distance(S)
        # Near a zero distance the relative error is undefined. Record absolute
        # error in normalized units for degenerate points on the cone.
        err=abs(fit.fun-d/scale**2)
        rel=err/fit.fun if d/scale**2>1e-24 else err
        positives+=int(d/scale**2>1e-24)
        assert rel<1e-13,(i,d,fit.fun,rel)
        g= rng.normal(size=(2,2)); g=(g+g.T)/2
        l,V=np.linalg.eigh(g)
        c=np.minimum(l,0)
        target=(V*c)@V.T
        w=np.r_[V[:,1]*np.sqrt(c[1]-c[0]),np.sqrt(-c[1])]
        residual=np.linalg.norm(proj(w)[:2,:2]-target)
        assert residual<1e-12 and abs(distance(g)-np.sum((target-g)**2))<1e-12
        errors.append((rel,residual,err,np.linalg.norm(fit.jac)))
    S=np.diag([2.,2.,-5.])
    for i in [0,1]:assert np.isclose(np.sum((S-proj(np.eye(3)[i]*np.sqrt(1.5)))**2),28.5)
    assert distance(S)==28.5 and distance(proj(np.eye(3)[0])+proj(np.eye(3)[1]))>0
    assert distance(np.diag([3.,2.,-1.]))==14
    assert distance(np.diag([3.,2.,-2.]))==17
    assert positives>=300
    return dict(positive_tests=positives,tests=len(errors),**dict(zip(['max_relative_or_zero_abs','max_completion','max_normalized_abs','max_grad'],np.max(errors,axis=0))))
def algebra():
    maxerr=0
    rng=np.random.default_rng(1002)
    for rho in [.5,1,1.5,2,3]:
        R=B*[rho,1]
        Q,U=np.linalg.qr(R)
        for i,p in enumerate(P):
            a,b,c,d=(B[list(p)].T@B/4).ravel()
            for _ in range(4):
                w=rng.uniform(-1,1,3)
                h=rng.uniform(-1,1)
                G=proj(w)[:2,:2]+np.array([[0,-h],[h,0]])
                Y=R[list(p)]@G.T
                H=np.linalg.solve(U,Q.T@Y).T
                expect=a*G[0,0]+d*G[1,1]+(rho*b+c/rho)*w[0]*w[1]+(rho*b-c/rho)*h
                maxerr=max(maxerr,abs(np.trace(H)-expect))
                # Coordinate changes preserve the unconstrained field for D4.
                if abs(a*d-b*c)==1:
                    np.testing.assert_allclose(R@H.T,Y,rtol=0,atol=1e-14)
    assert maxerr<=1e-14
    H=np.array([[-1,2],[-2,-1]])@np.array([[0,.5],[-2,0]])
    rect=np.linalg.eigvalsh((H+H.T)/2)
    assert rect.max()<0
    def sym(w,p):
        F=proj(np.array(w))[:2,:2]@(B[list(p)].T@B/4)
        return np.linalg.eigvalsh((F+F.T)/2)
    assert np.allclose(sym([1,1,0],P[1]),[-2,0])
    assert sym([1,1,0],(2,1,0,3)).max()>0
    assert sym([1,0,0],P[16]).max()==sym([0,1,0],P[23]).max()==0
    # Independent continuous-location fit in a known motion frame
    G=np.array([[-1.,-2],[2.,-1]])
    Y=B[list(P[17])]@G.T
    fitted=np.linalg.solve(G,Y.T).T
    assert np.allclose(fitted,B[list(P[17])]) and not np.allclose(fitted,B)
    t=np.arange(25000)/1000
    w=2.5*np.sin(2*np.pi*.08*t)
    v=np.where(t<6.25,w,-w)
    assert np.max(abs(w*w-v*v))==0
    return dict(qr_error=maxerr,rectangle=rect.tolist(),diagonal=P[1],proposed2103=sym([1,1,0],(2,1,0,3)).tolist(),
        known_motion_fit=np.linalg.norm(fitted-B[list(P[17])]),zero_rmse=np.sqrt(np.mean(w*w)),
        sign_rmse=np.sqrt(np.mean((w-v)**2)),derivative_peak=2.5*2*np.pi*.08,
        derivative_gap_peak=2*2.5*2*np.pi*.08,derivative_gap_rms=np.sqrt(np.mean(np.gradient(w-v,.001)**2)))
if __name__=='__main__':
    pd.DataFrame(symbolic()).to_csv(A/'symbolic.csv',index=False)
    rec=dict(algebra=algebra(),projection=projection_test())
    (A/'math.json').write_text(json.dumps(rec,indent=2));print(rec)
