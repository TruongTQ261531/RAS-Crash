import itertools,json
from collections import Counter
from pathlib import Path
import numpy as np
import sympy as s
from scipy.optimize import minimize
from src.geometry import P,layout
from src.projections import cone,negative
from src.rates import tensor
from src.selectors import costs,operators

def algebra():
    X,Y=s.symbols('X Y',positive=True)
    B=s.Matrix([[-1,1],[1,-1],[1,1],[-1,-1]])
    R=B*s.diag(X,Y)
    projection=s.eye(4)-B*B.T/4
    counts=Counter()
    for p in itertools.permutations(range(4)):
        C=R[list(p),:]
        nf=s.factor((projection*C).norm()**2/R.norm()**2)
        counts[nf]+=1
    assert counts=={0:8,X**2/(X**2+Y**2):8,Y**2/(X**2+Y**2):8}
    rho=s.symbols('rho',positive=True)
    h,u,p,q=s.symbols('h u p q',real=True)
    G=s.Matrix([[-p,u-h],[u+h,-q]])
    D=s.diag(rho,1)
    M=B[list(P[17]),:].T*B/4
    A=G*D*M*D.inv()
    assert s.simplify(A.trace()-((rho+1/rho)*h+(rho-1/rho)*u))==0
    assert s.simplify(rho+1/rho-2-(rho-1)**2/rho)==0
    assert s.simplify(abs(A.trace().expand().coeff(u))-abs(rho-1/rho))==0
    def eig(a):return np.linalg.eigvalsh(np.array((a+a.T)/2,float))
    bad=-A.subs({p:1,q:1,h:2,u:0,rho:s.Rational(1,2)})
    np.testing.assert_allclose(eig(bad),[-4.177050983,-.822949017],atol=1e-8)
    steady=A.subs({p:1,q:1,h:0,u:0,rho:1})
    for sign in [1,-1]:assert not eig(sign*steady).any()
    cyclic=B[[3,1,2,0],:]
    for corners,perm in [(cyclic,[2,1,0,3]),(B,[0,1,3,2])]:
        m=corners[perm,:].T*corners/4
        assert m.det()==-1
        np.testing.assert_allclose(eig(s.Matrix([[-1,1],[1,-1]])*m),[-2,0])
    r=layout('C2')
    a=np.stack([np.cross([0,t,0],r)+r@tensor([0,1+t,0]) for t in (.2,.7)])
    zero={(0,1,2,3),(0,2,1,3),(3,1,2,0),(3,2,1,0)}
    b2,m1,_,_=costs(a,a,operators(tuple(r.ravel()),False,False))
    b3=costs(a,a,operators(tuple(r.ravel()),False,True))[1]
    for row in [b2,m1,b3]:
        near=row<1e-14
        assert set(map(tuple,P[near]))==zero and row[~near].min()>1e-3
        for perm in P[near]:
            alt=r.copy();alt[:4]=r[perm]
            assert np.array_equal(alt[:,0],r[:,0]) and np.array_equal(alt[:,2],r[:,2])
    return {str(k):v for k,v in counts.items()}

def numerical(n=300):
    rng=np.random.default_rng(37768)
    for a in (np.diag([0.,-1,-1]),np.diag([-1.,0,-1])):assert np.allclose(cone(a),a)
    a=np.diag([-1.,-1,-2])
    assert not np.allclose(a,cone(a))
    a=np.diag([2.,2,-5])
    for v in np.eye(3)[:2]:
        assert np.sum((a-1.5*tensor(v))**2)==28.5
    assert np.sum((a-cone(a))**2)==28.5
    rel=err=0.
    for _ in range(n):
        b=rng.normal(size=(3,3));a=(b+b.T)/2
        def objective(w):
            delta=tensor(w)-a
            return np.sum(delta**2),4*(delta@w-np.trace(delta)*w)
        opts=[minimize(objective,x,jac=True,method='BFGS',options={'gtol':1e-10}) for x in np.eye(3)]
        best=min(opts,key=lambda v:v.fun)
        assert np.linalg.norm(best.jac)<1e-6
        exact=np.sum((a-cone(a))**2)
        rel=max(rel,abs(best.fun-exact)/exact)
        l,v=np.linalg.eigh(a[:2,:2])
        l0,l1=np.minimum(l,0)
        w=np.r_[np.sqrt(l1-l0)*v[:,1],np.sqrt(-l1)]
        delta=tensor(w)[:2,:2]-v@np.diag([l0,l1])@v.T
        err=max(err,np.linalg.norm(delta))
        np.testing.assert_allclose(np.sum((tensor(w)[:2,:2]-a[:2,:2])**2),negative(a[:2,:2]),atol=1e-12)
    assert rel<1e-13 and err<1e-12
    return dict(n=n,max_relative=rel,max_planar=err)
if __name__=='__main__':
    obj=dict(split=algebra(),projection=numerical())
    print(obj)
    Path('results/algebra.json').write_text(json.dumps(obj,indent=1))
