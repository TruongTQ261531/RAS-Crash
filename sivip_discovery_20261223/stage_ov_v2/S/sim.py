import numpy as np
from Q.router import config
faults='healthy step negative start end hold low noisy partial drift ramp spike burst rail clipped intermittent gap jitter offset skew calibration precision secondary secondhold simultaneous common compound'.split()
def simulate(axis,fault,group):
 idx=faults.index(fault)
 seed=120700+group*100+50*(axis=='ay')+idx
 rng=np.random.default_rng(seed);c,tau=config(axis)
 shift=group>=4
 g=np.arange(500)*.005
 rate=([200,100,200,100,125,200,80,160])[group]
 rate2=([100,200,100,100,80,125,160,80])[group]
 t=np.arange(0,2.5,1/rate);u=np.arange(.0017,2.5,1/rate2)
 freq=rng.uniform(.25,.95) if not shift else rng.uniform(.85,1.7)
 amp=tau*(.02 if fault=='low' else 1.5 if fault in ['rail','compound'] else rng.uniform(.2,.7))
 phi=rng.uniform(-3,3)
 def wave(t):return amp*(np.sin(6.28*freq*t+phi)+.13*np.cos(14.5*t+phi))
 s=c.sig1_nom;v=c.sig2_nom
 y=wave(t)+rng.normal(0,s*(1.35 if shift else 1),len(t))
 z=wave(u)+v*.4+rng.normal(0,v*(2.5 if fault=='precision' else .65 if shift else 1),len(u))
 dur=rng.uniform(.15,1.1);on=rng.uniform(.1,2.4-dur)
 if fault=='start':on=0
 if fault=='end':on=2.5-dur
 size=(1 if fault!='negative' else -1)*s*rng.uniform(*((7,60) if not shift else (4,85)))
 def region(x):return (x>=on)&(x<on+dur)
 m=region(t);n=region(u);mask=region(g);owner=1
 if fault in ['step','negative','start','end']:y[m]+=size
 elif fault in ['hold','low','noisy','partial']:
  a=.65 if fault=='partial' else 1
  y[m]=(1-a)*y[m]+a*y[m][0]+rng.normal(0,s*(.15 if fault=='noisy' else 0),m.sum())
 elif fault in ['ramp','drift']:y[m]+=size*((t[m]-on)/dur)**(2 if fault=='drift' else 1)
 elif fault in ['spike','burst','clipped']:
  ix=np.flatnonzero(m)[:(6 if fault=='burst' else 1)]
  y[ix]+=rng.choice([-1,1],len(ix))*2*tau
  if fault=='clipped':y[ix]=np.clip(y[ix],-tau,tau)
  mask=(abs(g[:,None]-t[ix])<=.005).any(1)
 elif fault in ['rail','compound']:
  if fault=='compound':y[np.where(m)[0][::4]]+=2*tau
  mask=np.interp(g,t,(abs(y)>=tau).astype(float))>.01
  y=np.clip(y,-tau,tau)
 elif fault in ['gap','intermittent']:
  if fault=='intermittent':m&=(t%.09<.045);mask&=(g%.09<.045)
  t,y=t[~m],y[~m]
 elif fault in ['secondary','secondhold','simultaneous','common']:
  owner=2
  if fault=='secondhold':z[n]=z[n][0]
  else:z[n]+=size
  if fault in ['simultaneous','common']:
   owner=3;y[m]+=size if fault=='common' else -size
 elif fault=='healthy':mask[:]=False;owner=0
 else:
  owner=2;mask[:]=True
  if fault=='jitter':u+=rng.uniform(-.0015,.0015,len(u))
  if fault=='skew':u*=1.003
  if fault=='offset':u+=.025
  if fault=='calibration':z*=1.14
 return (g,t,y,u,z),wave(g),mask,owner,dict(axis=axis,case=fault,group=group,seed=seed,rate=rate,rate2=rate2)
