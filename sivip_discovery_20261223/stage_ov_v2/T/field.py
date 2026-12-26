"""Single locked replay on real IMU traces, controlled scalar edits only."""
from pathlib import Path
import sys,json
import numpy as np,pandas as pd
from S.evaluate import run,root
from Q.router import config
from kmrds.solver import compute_lever_arm_accel
from T.acquire import acquire
CASES='healthy step hold gap rail compound secondary drift spike'.split()
def load(path):
 def mat(name):
  a=np.loadtxt(path/'calib'/('T_'+name+'.txt')).reshape(4,4)
  if not np.isfinite(a).all() or abs(np.linalg.det(a[:3,:3])-1)>.01:raise ValueError('transform')
  return a
 td=mat('applanix_dmu')
 ta=mat('applanix_lidar')@np.linalg.inv(mat('aeva_lidar'))@np.linalg.inv(mat('imu_aeva'))
 def stream(name,T,unit,lag):
  df=pd.read_csv(path/'imu'/(name+'_imu.csv'))
  t=df.time.to_numpy(dtype=float)*unit+lag
  a=df[['ax','ay','az']].to_numpy()@T[:3,:3].T
  w=df[['wx','wy','wz']].to_numpy()@T[:3,:3].T
  if not np.isfinite(np.c_[t,w,a]).all():raise ValueError('non-finite')
  order=np.argsort(t,kind='stable')
  take=order[np.r_[True,np.diff(t[order])>0]]
  return t[take],w[take],a[take],len(t)-len(take)
 return stream('dmu',td,1e-9,0),stream('aeva',ta,1e-6,-.011),ta[:3,3]-td[:3,3]
def inject(obs,axis,case,seed):
 g,t,y,u,z=[a.copy() for a in obs]
 ref=np.interp(g,t,y);c,tau=config(axis)
 rng=np.random.default_rng(seed);sign=rng.choice([-1,1])
 on=rng.uniform(.4,1.55);length=rng.uniform(.6,1.3)
 size=sign*rng.uniform(.45,.95)*tau
 def block(x):return (x>=on)&(x<on+length)
 m=block(t);n=block(u);mask=block(g)
 owner=1
 if case=='healthy':mask[:]=False;owner=0
 elif case=='step':y[m]+=size
 elif case=='hold':y[m]=y[m][0]
 elif case=='drift':y[m]+=size*(t[m]-on)/length
 elif case=='secondary':z[n]+=size;owner=2
 elif case=='gap':t,y=t[~m],y[~m]
 elif case in ['compound','rail','spike']:
  if case!='rail':
   ix=np.flatnonzero(m)[::19];y[ix]+=sign*2*tau
  if case!='spike':y=np.clip(y,-tau,tau)
  mask=np.interp(g,t,(y!=obs[2]).astype(float))>.01
 else:raise ValueError(case)
 return (g,t,y,u,z),ref,mask,owner
def build(cache):
 jobs=[];log=[]
 for j,name in enumerate(acquire(cache)):
  (t,w,a,d1),(u,b,z,d2),r=load(cache/name)
  start=max(t[0],u[0])+30;end=min(t[-1],u[-1]);good=[]
  for i,s in enumerate(np.arange(start,end-3,10)):
   if len(good)==10:break
   p=(t>=s)&(t<s+3);q=(u>=s)&(u<s+3)
   l=t[p]-s;v=u[q]-s;g=np.arange(600)*.005
   eligible=len(l)>=540 and len(v)>=250 and max(np.diff(np.r_[0,l,3]))<.02 and max(np.diff(np.r_[0,v,3]))<.04
   log.append(dict(record=name,index=i,eligible=eligible,n1=len(l),n2=len(v),duplicates1=d1,duplicates2=d2))
   if not eligible:continue
   good.append(i)
   lever=compute_lever_arm_accel(g,v,b[q],r)
   for k,axis in enumerate(['wz','ay']):
    x=w[p,2] if k==0 else a[p,1]
    y=b[q,2] if k==0 else z[q,1]-np.interp(v,g,lever[:,1])
    obs=(g,l,x,v,y)
    for h,case in enumerate(CASES):
     seed=70300+j*100000+i*100+k*10+h
     jobs.append((*inject(obs,axis,case,seed),dict(group=j*10000+i,record=name,axis=axis,case=case,seed=seed)))
  if len(good)<6:raise RuntimeError('insufficient complete blocks')
 pd.DataFrame(log).to_csv('T/windows.csv',index=False)
 return jobs
if __name__=='__main__':
 jobs=build(Path(sys.argv[1]))
 choice=json.loads((root/'choice.json').read_text())['method']
 run(jobs,Path(sys.argv[2]),choice,False,['T/ALL_METHOD_RESULTS.csv','T/EVENT_LEVEL_RESULTS.csv','T/SELECTIVE_RISK_RESULTS.csv'])
