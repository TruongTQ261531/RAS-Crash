from hypothesis import *
from solver import exact,blocks
from spatial import skew
import inspect
def test_physics_and_identified_class():
    for c in [2,3]:
        r=geometry(c)
        actual=r.copy()
        actual[:4]=r[[2,3,1,0]]
        X,Y=abs(r[0,:2])
        rng=np.random.default_rng(c)
        w=rng.normal(size=(250,3))
        a=rng.normal(size=w.shape)
        x=rng.normal(size=(250,1,3))+np.cross(a[:,None],actual)+np.cross(w[:,None],np.cross(w[:,None],actual))
        D,cost,p=match(x,r)
        assert cost.argmin()==p.argmin()==17
        fig,rec=[fields(x,q,slice(None))[0][:,2] for q in [r,actual]]
        pred=-.5*a[:,2]+.25*(Y/X*(w[:,0]**2+w[:,2]**2)+X/Y*(w[:,1]**2+w[:,2]**2))
        np.testing.assert_allclose(rec,a[:,2],atol=1e-12)
        np.testing.assert_allclose(fig-rec,pred,atol=1e-12)
        # Pure translation is an exact degeneracy
        assert np.ptp(match(np.ones_like(x),r)[1])==0
        # 24 possible lower wirings. Columns x,y on a single plate span the two contrasts.
        for j in range(24):
            v=skew(a)@D[j].T
            assert match(v.transpose(0,2,1),r)[1].argmin()==j

def test_hessian():
    rng=np.random.default_rng(12)
    y=rng.normal(size=(22,9))
    w=rng.normal(size=(22,3))
    R=rng.normal(size=(9,9));R=R@R.T+np.eye(9)
    v=rng.normal(size=w.shape)
    f,g,H,A=exact(y,R,.07,w)
    M=np.diag(H[0])
    for i in range(1,7):M+=np.diag(H[i,:-i],i)+np.diag(H[i,:-i],-i)
    (a,b,_),(d,e,_)=[blocks(y,R,.07,w+v*h,False) for h in [1e-6,-1e-6]]
    np.testing.assert_allclose((a-d)/2e-6,(g*v).sum(),rtol=1e-7)
    np.testing.assert_allclose((b-e).ravel()/2e-6,M@v.ravel(),rtol=1e-7,atol=1e-6)
def test_blind():
    for f in [registration,signals,velocity]:
        assert 'score_data' not in inspect.getsource(f)
        assert not set(inspect.signature(f).parameters)&{'u','g','key'}
