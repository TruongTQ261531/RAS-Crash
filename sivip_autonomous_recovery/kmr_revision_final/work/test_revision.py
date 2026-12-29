import numpy as np
from scipy.spatial.transform import Rotation
from leakage import KAPPA,supported,guarded
from kmr_select import geometry
from kmr_final import run


def test_tight_cone():
    # Four pairs at opposite edges attain the conservative bound.
    rot=Rotation.from_euler('z',np.array([2.,-2.]*4).reshape(8,1),degrees=True)
    a=rot.apply([1.,0.,0.])
    assert np.isclose(np.linalg.norm(a-a.mean(0)),KAPPA*np.linalg.norm(a.mean(0)),rtol=0,atol=1e-14)
    assert supported(np.repeat(a[None],100,axis=0),1e-8,40)==(False,0)


def test_one_second_veto_only():
    a=np.zeros((60,8,3))
    a[:40,0,0]=1.
    accepted=dict(label=17,tau=.01,status='ACCEPT')
    assert guarded(accepted,a,40)['label']==17
    assert guarded(accepted,a[1:],40)['label']==-1
    assert guarded(dict(accepted,label=-1,status='INSUFFICIENT_EXCITATION'),a,40)['label']==-1
    assert accepted['label']==17


def test_final_measured_interface():
    r=geometry(1)
    rest=np.zeros((80,8,3))
    f=np.tile([1.,2.,3.],(200,8,1))
    assert run(rest,f,r,40)['M1']['status']=='TRANSLATION_NOT_EXCLUDED'
