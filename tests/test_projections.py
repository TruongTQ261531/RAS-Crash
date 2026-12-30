import numpy as np
from audit.verify_sympy_s4 import numerical
from src.geometry import layout
from src.projections import penalties
from src.rates import tensor
def test_bfgs():assert numerical()['n']==300
def test_pcb():
    for key,cond in [('proxy',625),('board',89.3025)]:
        r=layout(key)
        w=(r*r).sum(0)
        iso,an=penalties(np.diag([1.,0,0]),w)
        np.testing.assert_allclose(an/iso,cond)
        np.testing.assert_allclose(penalties(tensor([1.,2.,3.]),w),0,atol=1e-25)
        assert penalties(np.diag([0.,0,1]),w)[0]==penalties(np.diag([0.,0,1]),w)[1]
