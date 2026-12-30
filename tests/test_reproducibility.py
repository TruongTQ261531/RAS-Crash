import numpy as np
from experiments.lock import check
from experiments.simulation import trial
from src.selectors import decide,METHODS
from src.geometry import layout,index,P
def test_repeat():
    check();check('SIM_LOCK')
    args=('tilt',('cont_pitch',0,2,20))
    assert trial(*args)==trial(*args)
def test_equivariance():
    rng=np.random.default_rng(25)
    r=layout('C2')
    a=np.cross(rng.normal(size=(100,1,3)),r)+np.cross([0,0,1],np.cross([0,0,1],r))+rng.normal(size=(100,8,3))*.001
    noise=rng.normal(size=a.shape)*.001
    for joint in [False,True]:
        for j in ([0,17,7,22] if joint else range(24)):
            ix=index(j,joint)
            s=decide((a[:,ix],noise[:,ix],np.zeros((100,3)),100),r,joint)
            for k in METHODS:
                assert s[k]==(-1 if joint and k in METHODS[:3] else j),(j,k,s)
