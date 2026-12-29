import numpy as np
import spatial,temporal
from preflight import geometry
from pilot import estimate

def test_veto(monkeypatch):
    t=np.arange(24.)
    x=np.random.default_rng(1).normal(size=(24,8,3))
    monkeypatch.setattr(spatial,'calibrate',lambda *args:(x*100,dict(supported=False,rotvec=np.ones((8,3)).tolist())))
    a,info=spatial.guarded(t,x,geometry(2))
    assert np.array_equal(a,x-x[2:10].mean(0))
    assert not np.any(info['applied'])

def test_seed(monkeypatch):
    y=np.random.default_rng(2).normal(size=(80,9))*.1
    R=np.eye(9)
    w=temporal.rts(y,R,.01)[1]
    saved=w.copy()
    monkeypatch.setattr(temporal,'integrate',lambda *args: 1/0)
    out,d=temporal.batch(y,R,.01,w)
    assert np.array_equal(w,saved) and d['trace'][0]['objective']==temporal.blocks(y,R,.01,w,False)[0]
    assert d['final_objective']<=d['trace'][0]['objective'] and d['iterations']<=60
    assert d['converged']

def test_reject(monkeypatch):
    monkeypatch.setattr(temporal,'solveh_banded',lambda B,g,lower:np.ones_like(g))
    _,d=temporal.batch(np.zeros((10,9)),np.eye(9),.01,np.zeros((10,3)))
    assert not d['converged'] and len(d['trace'])==16 and d['reason']=='backtracking_exhausted'

def test_joint_input(monkeypatch):
    import pilot
    import hashlib
    t=np.arange(2501)*.01
    x=np.random.default_rng(10).normal(size=(len(t),8,3))*.01
    old=pilot.batch
    def check(v,S,dt,initial):
        assert np.array_equal(initial,temporal.rts(v,S,dt)[1])
        return old(v,S,dt,initial)
    monkeypatch.setattr(pilot,'batch',check)
    monkeypatch.setattr(pilot,'reference',lambda *a:1/0)
    _,out,d=estimate(t,x,geometry(2))
    assert d['initial_sha256']==hashlib.sha256(out['IRLS-RTS'].tobytes()).hexdigest()
