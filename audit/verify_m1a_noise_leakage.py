"""Isotropic unit-variance Gaussian diagnostic at the cone apex. No motion trials."""
import json,time,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from src.geometry import layout
from src.projections import penalties

def verify():
    r=layout('board')
    w=np.diag(r.T@r)
    np.testing.assert_allclose(abs(r[0]),[.00945,.00945,.001])
    k=w[0]/w[2]
    assert np.isclose(k,89.3025) and w[1]==w[0]
    # Each gradient entry in row i of H^T has variance 1/w_i.
    v=(1/w[:,None]+1/w[None,:])/4
    np.fill_diagonal(v,1/w)
    theory=np.array([2+4/k,5+k/2+.5/k])
    np.testing.assert_allclose([w.min()*v.sum(),(v*w).sum()],theory)
    n=50000
    seed=20261230
    noise=np.random.default_rng(seed).normal(size=(n,8,3))
    grad=np.linalg.pinv(r)@noise
    s=.5*(grad+grad.transpose(0,2,1))
    pre=np.c_[w.min()*(s*s).sum((1,2)),((s*s).sum(1)@w)]
    assert np.all(abs(pre.mean(0)-theory)<5*pre.std(0)/np.sqrt(n))
    # Full affine residual has 3*(8-4)=12 independent degrees of freedom.
    # Use the exact mean of this independent term for variance reduction.
    floor=12+np.column_stack(penalties(s,w))
    means=floor.mean(0)
    ratio=means[1]/means[0]
    se=(floor[:,1]-ratio*floor[:,0]).std(ddof=1)/np.sqrt(n)/means[0]
    return dict(seed=seed,n=n,kappa=k,analytic_pre=theory.tolist(),empirical_pre=pre.mean(0).tolist(),
                floor=means.tolist(),floor_se=(floor.std(0,ddof=1)/np.sqrt(n)).tolist(),
                ratio=ratio,ratio_se=se,ratio_mc95=[ratio-1.96*se,ratio+1.96*se])
if __name__=='__main__':
    out=json.dumps(verify(),indent=2)
    print(out)
    Path('audit/NOISE.json').write_text(out+'\n')
