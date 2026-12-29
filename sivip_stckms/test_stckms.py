import pytest
from preflight import *
from spatial import *
from temporal import *
from ml import spatial_ml

def test_tensor():
    r=geometry(2)
    rng=np.random.default_rng(42)
    w=rng.normal(size=(150,3))
    a=rng.normal(size=w.shape)
    x=np.cross(a[:,None],r)+np.cross(w[:,None],np.cross(w[:,None],r))+rng.normal(size=(150,1,3))
    y=fields(x,r,slice(None),True)[0]
    np.testing.assert_allclose(y,np.c_[a,C(w)],atol=1e-12,rtol=0)
    assert np.array_equal(C(-w),C(w))
    out,_=spatial_ml(x,r,y,.01,.01)
    np.testing.assert_allclose(C(out),C(w),atol=1e-9)
    np.testing.assert_allclose(dC(w)[:,:,1],(C(w+1e-5*I[1])-C(w-1e-5*I[1]))/2e-5,atol=1e-8)

@pytest.mark.parametrize('amp',[0,1e-6,.5])
def test_sign_and_weak(amp):
    t=np.arange(301)*.01
    w=amp*np.sin(t[:,None]*4)*I[2]
    y=np.c_[np.gradient(w,.01,axis=0),C(w)]
    y[:-1,:3]=np.diff(w,axis=0)/.01
    for f in (-1,1):
        v=y.copy()
        v[:,:3]*=f
        o,log=batch(v,np.eye(9),.01)
        assert log['converged'] and max(np.diff(log['objective']))<=0
        np.testing.assert_allclose(o,w*f,atol=1e-4)
    assert not batch(y,np.eye(9),.01,limit=0)[1]['converged']

def test_loss():
    r=geometry(3)
    design(r[:-1])
    with pytest.raises(ValueError):design(r[:4])
    with pytest.raises(ValueError):fields(np.full((10,8,3),np.nan),r,slice(None))

def test_registration():
    r=geometry(3)
    t=np.arange(2000)/100
    rng=np.random.default_rng(42)
    x=(rng.normal(size=(2000,3,3))@r.T).transpose(0,2,1)+rng.normal(size=(2000,1,3))
    x[t<12]=0
    v=rng.normal(size=(8,3))*.01
    v-=v.mean(0)
    raw=np.einsum('tij,ijk->tik',x,Rotation.from_rotvec(v).as_matrix())+rng.normal(size=(8,3))
    a,d=calibrate(t,raw,r)
    assert np.std(a-x)<.0001 and d['supported']
    assert not calibrate(t,raw*0,r)[1]['supported']

def test_correlated_normal_equations():
    rng=np.random.default_rng(1)
    A=rng.normal(size=(9,9))
    R=A@A.T+I[0,0]*np.eye(9)
    y=rng.normal(size=(12,9))
    w=rng.normal(size=(12,3))*.005
    v=rng.normal(size=w.shape)
    q,g,L=blocks(y,R,.01,w,True)
    vals=[blocks(y,R,.01,w+h*v,True,False) for h in [-1e-8,1e-8]]
    np.testing.assert_allclose((vals[1]-vals[0])/2e-8,(g*v).sum(),rtol=1e-6)
    assert np.isfinite(rts(y,R,.01)[1]).all()

def test_reference_isolation():
    import inspect,pilot
    assert list(inspect.signature(pilot.estimate).parameters)==['t','x','r']
    assert 'reference' not in inspect.getsource(pilot.estimate)

def test_isolation_replay(monkeypatch):
    import pilot
    rng=np.random.default_rng(11)
    t=np.arange(2501)*.01
    x=rng.normal(size=(len(t),8,3))*.01
    _,a,_=pilot.estimate(t,x,geometry(2))
    monkeypatch.setattr(pilot,'reference',lambda *args:rng.normal(size=100))
    _,b,_=pilot.estimate(t,x,geometry(2))
    for k in a:assert np.array_equal(a[k],b[k])
