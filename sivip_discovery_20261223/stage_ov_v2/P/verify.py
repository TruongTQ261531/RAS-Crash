import numpy as np,pandas as pd
from Q.router import config
from Q.evidence import feasible,dominates,evidence,duration
from kmrds.solver import build_async_obs_matrix
from solver_cand import filter_min_physical_duration
def verify():
 rng=np.random.default_rng(13)
 a=np.geomspace(1e-4,.9999,500);k=1.345;v=2.5;c=2.5
 tests={}
 for name,x,b in [('Huber',k/a,lambda x:np.minimum(1,k/x)),('Student',np.sqrt(v*(1/a-1)),lambda x:v/(v+x*x)),('Welsch',c*np.sqrt(-2*np.log(a)),lambda x:np.exp(-.5*(x/c)**2))]:
  tests[name]=max(abs(b(x)-a))
 tests['Student scale']=max(abs(v/(v+1)*(v+1)/(v+a*a)-v/(v+a*a)))
 x=np.linspace(0,10,200);u=1e8;w=lambda x:np.minimum(1,k/np.maximum(x,1e-12))
 tests['Huber limit']=max(abs(u*w(u-x)/(w(u-x)+.25*w(.5*x))-k/(.25*w(.5*x))))
 tests['Student retained']=max(0,max(100*(v/(v+(100-a)**2))/(v/(v+(100-a)**2)+.25*v/(v+.25*a**2)))-1)
 h=np.arange(200)*.005;z=rng.random(100);H=build_async_obs_matrix(z,h)
 tests['asynchronous']=max(abs(H@h-np.minimum(z,h[-1])))
 U=np.sin(2*h);V=U+.1*np.maximum(0,1-abs(h-.5)*5)
 tests['midpoint']=abs(np.linalg.norm((U+V)/2-U)-np.linalg.norm(U-V)/2)
 assert np.allclose(H@U+H@(V-U),H@V)
 lo=rng.normal(size=3000);hi=lo+rng.random(3000);p=rng.normal(size=3000);q=rng.normal(size=3000)
 Z=np.linspace(lo,hi,50)
 tests['affine']=sum(dominates(q,p,lo,hi)!=(((Z-q)**2-(Z-p)**2).max(0)<0))
 for size in [2,5,10,20,40]:
  m=np.arange(len(h));mask=(m>50)&(m<=50+size)
  p=U+.6*mask
  ok,l,r=feasible(h,p,U,mask,0*h+.02,0*h+.02,2.)
  assert ok[1].all() and (~ok[0][mask]).all()
  tests['step'+str(size)]=sum(~dominates(U,p,l,r)[mask])
 assert max(tests.values())<1e-5,tests
 pd.DataFrame(tests.items(),columns=['check','absolute_error_or_violations']).to_csv('P/THEORY_NUMERICAL_VERIFICATION.csv',index=False)
 rows=[]
 for rate in [100,200]:
  for count in [1,2,3,4]:
   for epoch in [0,1.7e9]:
    grids=[epoch+i*.001+np.arange(20)/rate for i in range(100)]
    m=np.arange(20)<count
    old=sum(filter_min_physical_duration(g,m,.015)[0] for g in grids)
    new=sum(duration(g,m)[0] for g in grids)
    assert new==100*(count/rate>=.015)
    rows.append([rate,count,epoch,old,new])
 pd.DataFrame(rows,columns=['Hz','length','epoch','AB','new']).to_csv('S/translation.csv',index=False)
def phase():
 g=np.arange(400)*.005;c,tau=config('wz');rows=[]
 for rate in [80,200]:
  for v in [.5,2]:
   for lag in [0,.02]:
    for amp in [.006,.08]:
     for dur in [.01,.04,.1,.25,.5,.9]:
      for a in [1,2,4,8,16,32,64]:
       for sensor in [1,2]:
        u=np.arange(.002,2,1/rate);m=(g>=.45)&(g<.45+dur)
        y=amp*np.sin(6*g)
        rng=np.random.default_rng(155+sensor+rate)
        p=y+rng.normal(0,.002,len(g))+(sensor==1)*a*.002*m
        q=amp*np.sin(6*(u-lag))+rng.normal(0,.0035*v,len(u))+(sensor==2)*a*.002*((u>=.45)&(u<.45+dur))
        e=evidence((g,g,p,u,q),c,tau)
        one=(e['prim']|e['iso'])&~e['iso2'];two=(e['sec']|e['iso2'])&~one
        active=one&dominates(e['q'],p,e['lo'],e['hi'])
        x=np.where(active,e['q'],p)
        good,bad=(one,two) if sensor==1 else (two,one)
        vec=[good,bad,~(one|two),abs(x-y)<=.004,abs(x-y)>abs(p-y),~active&(abs(e['q']-y)>abs(p-y))]
        rows.append([rate,v,lag,amp,dur,a,sensor]+[k[m].mean() for k in vec])
 pd.DataFrame(rows,columns='rate noise lag excitation duration size sensor correct wrong ambiguous restored harm prudent'.split()).to_csv('P/IDENTIFIABILITY_PHASE_DIAGRAMS/map.csv',index=False)
if __name__=='__main__':verify();phase()
