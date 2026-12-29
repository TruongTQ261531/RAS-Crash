"""The original test_science.py remains byte-locked by confirm and reserve."""
import numpy as np
import pytest
from ig_cfd import P,algebra,layout,Diagnostic,decision,skew_trace
from support_clock import common,synchronize,variance
from translation_screen import exclude_translation

def test_all_transfers():
    rng=np.random.default_rng(951)
    maxerr=0.
    for ratio in [.5,.75,1.,1.5,2.]:
        X,Y=.15*ratio,.15
        r=layout(X,Y,.1)
        D=np.column_stack([np.ones(8),r])
        base=np.eye(8)-D@np.linalg.pinv(D)
        assert len(set(map(tuple,P)))==24
        for j,perm in enumerate(P):
            M,K=algebra(j)
            q=r.copy()
            q[:4]=r[perm]
            T=np.linalg.lstsq(r[:4,:2],q[:4,:2],rcond=None)[0].T
            assert np.max(abs(T-np.diag([X,Y])@M@np.diag([1/X,1/Y])))<1e-12
            if j==17:np.testing.assert_allclose(T,[[0,ratio],[-1/ratio,0]],atol=1e-12)
            w=rng.uniform(-1,1,(14,3))
            a=rng.uniform(-1,1,(14,3))
            x=np.cross(a[:,None],q)+np.cross(w[:,None],np.cross(w[:,None],q))
            wx,wy,wz=w.T
            A,b,c,d=T.ravel()
            predicted=((A+d)*a[:,2]+(A-d)*wx*wy-c*(wx**2+wz**2)+b*(wy**2+wz**2))/2
            actual=skew_trace(x[:,:4],r[:4])
            maxerr=max(maxerr,abs(actual-predicted).max())
            h=np.cross(a[:,None],np.eye(3)[:2])+np.cross(w[:,None],np.cross(w[:,None],np.eye(3)[:2]))
            H=h*np.array([X,Y])[None,:,None]
            gap=np.einsum('tab,ac,tcb->t',H,K,H)
            maxerr=max(maxerr,abs(gap-np.sum((base@x)**2,axis=(1,2))).max())
            if np.trace(M)==0:
                tangential=np.cross(a[:,None],q)
                assert abs(skew_trace(tangential[:,:4],r[:4])).max()<1e-12
    print('S4 transfer and residual max absolute discrepancy',maxerr)
    assert maxerr<1e-12

def test_quiet():
    rng=np.random.default_rng(812)
    rest=rng.normal(0,.02,(200,8,3))
    d=Diagnostic(layout(.12,.16,.08),100)
    for sigma in [0,.02]:
        a=rng.normal(size=(400,1,3))+rng.normal(0,sigma,(400,8,3))
        assert d(rest,a)['reason']=='ABSTAIN_EXCITATION'
        assert not exclude_translation(rest,a)
    assert decision(dict(windows=3,margin=1.003))[0]==-1
    assert decision(dict(windows=3,margin=2,corr=-1,agreement=.8))[0]==-1

def test_support():
    t=np.arange(12)
    j,q=common(t,t[2:-1],t[2:-1]*2,.5)
    assert j.sum()==8 and q[0]==5 and q[-1]==19
    with pytest.raises(ValueError):common(t,t,t,30)
    with pytest.raises(ValueError):common(t,t[::-1],t,0)

@pytest.mark.parametrize('lag',[-10,-3.033,3.033,10])
def test_large_delay(lag):
    t=np.arange(3100)/100
    def f(z):
        z=z[:,None]-16
        return np.exp(-z**2)*np.sin(z*np.array([13.,32.,47.]))
    res=synchronize(t,f(t),t,f(t-lag))
    assert res['passed'] and abs(res['lag']-lag)<=.001

def test_psd_against_white_noise():
    from support_clock import DT,derivative
    x=np.random.default_rng(2).normal(size=120000)
    freq=np.linspace(0,.5/DT,2001)
    for hz in (2,4,6):
        expected=variance(freq,np.full_like(freq,2*DT),hz)
        observed=np.var(derivative(x,hz)[300:-300])
        assert abs(observed/expected-1)<.08

def test_hardware_schema():
    from pathlib import Path
    import json
    from hardware import screen
    p=Path('upgrade/mimu/exp_1.npz')
    with pytest.raises(ValueError, match='hash mismatch'):
        screen(p,'0'*64,62.5)
    receipt=json.load(open('upgrade/hardware_example.json'))
    with pytest.raises(ValueError, match='clock'):
        screen(p,receipt['sha256'],100.)
    got=screen(p,receipt['sha256'],62.5)
    assert got['label']==0 and got['assigned_lower_slots']==[0,1,2,3]
    for name in ['margin','corr','agreement','noise']:
        assert abs(got[name]-receipt[name])<1e-10
