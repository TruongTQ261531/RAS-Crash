from Q.router import *
from Q.evidence import duration
from R.mixture import terms
from S.sim import simulate
from T.field import inject
from kmrds.solver import compute_lever_arm_accel
from P.verify import verify
import json,pytest

def test_math():verify()
@pytest.mark.parametrize('pi',[0.,.03])
def test_mixture(pi):
 p=np.array([.1,.6,-.3,-.8,.4]);s=np.array([1.,-1,1,-1,0])
 def fun(x):return terms(x,p*0,s,.2,.05,.02,pi)
 v,d,h=fun(p);eps=1e-6
 np.testing.assert_allclose((fun(p+eps)[0]-fun(p-eps)[0])/(2*eps),d,atol=1e-7)
 assert np.isfinite(h).all() and min(h)>=0
 for f in ['healthy','rail']:
  obs=simulate('wz',f,4)[0];c,t=config('wz')
  r=robust(*obs,c,t,pi)
  assert max(np.diff(r['history']),default=0)<1e-8
  if not pi:np.testing.assert_allclose(r['x'],solve_censored_gaussian(*obs,c,t)['x'],atol=1e-5)
  else:assert np.isfinite(r['x']).all()
def test_no_oracle():
 obs,y,m,owner,meta=simulate('wz','step',5)
 c,t=config('wz')
 def infer():
  a,e,_,_=library(obs,c,t);route(a,e,c,json.loads(Path('S/FROZEN_V2_CANDIDATE/ridge.json').read_text()))
  return a
 before=[v.copy() for v in obs];one=infer()
 y[:]=np.nan;m[:]=False;meta.clear()
 two=infer()
 for key in one:assert np.array_equal(one[key],two[key])
 for v,w in zip(obs,before):assert np.array_equal(v,w)
 assert np.array_equal(one['AB'],one['Stable'])
 assert np.allclose(one['GCL'],one['B4'],atol=1e-6)
def test_geometry():
 g=np.arange(600)*.005;w=np.zeros((len(g),3));w[:,2]=2
 a=compute_lever_arm_accel(g,g,w,[1,0,0])
 np.testing.assert_allclose(a[:,0],-4,atol=1e-7)
 w[:,2]=g
 a=compute_lever_arm_accel(g,g,w,[1,0,0],0)
 np.testing.assert_allclose(a[:,1],1)
def test_invalid():
 obs=simulate('ay','healthy',1)[0];obs[1][1]=obs[1][0]
 with pytest.raises(ValueError):library(obs,*config('ay'))
def test_field():
 g=np.arange(600)*.005;u=g[::2]
 data=(g,g,np.sin(g),u,np.cos(u))
 for f in 'healthy step hold rail gap drift spike compound secondary'.split():
  obs,ref,m,owner=inject(data,'wz',f,123)
  assert np.array_equal(ref,data[2]) and m.any()==(f!='healthy')
