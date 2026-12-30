import numpy as np
from src.gates import leakage,planar,dynamic
from src.geometry import layout
from src.selectors import decide

def test_c2():
    rest=np.tile([0,0,9.80665],(80,8,1))
    raw=rest+[1.5,0,0]
    val=dynamic(raw,rest)[0].mean(0)
    contrast=.184*np.hypot(.4**2,.8)
    bound=leakage(val)
    naive=leakage(raw[0].mean(0))
    np.testing.assert_allclose([contrast,bound,naive,leakage([1,0,0],8)],[.1501,.0524,.3464,.098726],atol=.00013)
    np.testing.assert_allclose([contrast/bound,contrast/naive],[2.87,.43],atol=.005)
    assert bound<contrast<naive

def test_p2():
    r=layout('C2')
    f=np.zeros((10,3))
    a=np.tile(np.cross([0,1,0],r),(10,1,1))
    n=a*0
    assert planar(a,n,f,r[:4,:2])==0
    a=np.tile(np.cross([0,0,1],r),(10,1,1))
    assert planar(a,n,f,r[:4,:2])==10
    assert planar(a,n,f+20,r[:4,:2])==0
    assert decide((a,n,f,9),r)['Dual_P2']==-1
    assert decide((a,n,f,10),r)['Dual_P2']==0
