"""Post-run code checks. No model fitting on the pilot."""
import numpy as np
from temporal import blocks
from spatial import C,skew
from scipy.linalg import solveh_banded

def test_normal_matrix():
    rng=np.random.default_rng(7)
    w=rng.normal(size=(7,3))*.1
    y=rng.normal(size=(7,9))
    R=rng.normal(size=(9,9))
    R=R@R.T+np.eye(9)
    dt=.01
    def residual(w):
        pred=np.c_[np.diff(w,axis=0)/dt,C(w[:-1])]
        E=np.linalg.solve(np.linalg.cholesky(R),(pred-y[:-1]).T).T
        last=np.linalg.solve(np.linalg.cholesky(R[3:,3:]),C(w[-1])-y[-1,3:])
        jerk=.1*np.diff(w,n=2,axis=0)/dt/np.sqrt(np.diag(R)[:3])
        return np.r_[E.ravel(),last,jerk.ravel(),w[[0,-1]].ravel()*1000]
    e=residual(w)
    weights=np.ones_like(e)
    weights[:54]=np.minimum(1,1.5/abs(e[:54]))
    J=np.array([(residual(w+h.reshape(w.shape))-residual(w-h.reshape(w.shape)))/2e-6
                for h in np.eye(w.size)*1e-6]).T
    _,g,A=blocks(y,R,dt,w,True)
    np.testing.assert_allclose(g.ravel(),J.T@(weights*e),atol=1e-6)
    step=np.linalg.solve((J.T*weights)@J,-g.ravel())
    np.testing.assert_allclose(solveh_banded(A,-g.ravel(),lower=True),step,atol=1e-8)

def test_reference_counterfactual(tmp_path,monkeypatch):
    import magfid_io as io, pandas as pd, json,hashlib
    from preflight import IDs
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(io,'root',tmp_path)
    def load(seed):
        rng=np.random.default_rng(seed)
        rows=[]
        for k in IDs:
            f=tmp_path/f'2_{k}.csv'
            a=np.arange(20)*8333
            x=np.c_[a,a,a,a,rng.normal(size=(20,3))]
            pd.DataFrame(x,columns=['SampleTimeFine [micro_sec]']+[f'Acc_{i} [m_sec_2]' for i in 'XYZ']+[f'Gyr_{i} [dps]' for i in 'XYZ']).to_csv(f)
            rows.append(dict(local=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
        (tmp_path/'manifest.json').write_text(json.dumps(rows))
        return io.array(2,{})
    a,b=load(1),load(2)
    assert all(np.array_equal(i,j) for i,j in zip(a,b))
