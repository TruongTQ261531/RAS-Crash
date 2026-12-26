"""Observable evidence only. No scoring inputs."""
import numpy as np
from scipy.ndimage import maximum_filter1d,minimum_filter1d,uniform_filter1d,median_filter
def runs(mask):
 return np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape(-1,2)
def duration(t,mask,seconds=.015):
 # Quantize spacings, not epoch timestamps. Microsecond resolution.
 if seconds<=0:return mask.copy()
 out=np.zeros_like(mask)
 if len(t)<2:return out
 dt=np.rint(np.diff(t)*1e6).astype(np.int64)
 h=int(np.rint(np.median(dt)))
 for i,j in runs(mask):
  cuts=np.r_[i,i+1+np.where(dt[i:j-1]>max(3*h,25000))[0],j]
  for a,b in zip(cuts,cuts[1:]):
   if dt[a:b-1].sum()+h>=round(seconds*1e6):out[a:b]=True
 return out

def distance(t,g):
 k=np.searchsorted(t,g).clip(1,len(t)-1)
 a,b=abs(g-t[k-1]),abs(g-t[k])
 return np.minimum(a,b),np.where((g>=t[0])&(g<=t[-1]),2*a*b/np.maximum(a+b,1e-12),np.minimum(a,b))

def feasible(g,p,q,sus,e1,e2,L):
 lo=np.full_like(g,-np.inf);hi=-lo
 for a,b in runs(sus):
  for k in [a-1,b]:
   if 0<=k<len(g):
    r=e1[k]+L*abs(g[a:b]-g[k])
    lo[a:b]=np.maximum(lo[a:b],p[k]-r);hi[a:b]=np.minimum(hi[a:b],p[k]+r)
 low=np.maximum(lo,np.array([p-e1,q-e2]));high=np.minimum(hi,np.array([p+e1,q+e2]))
 ok=low<=high
 return ok,np.where(ok,low,np.inf).min(0),np.where(ok,high,-np.inf).max(0)

def dominates(h,p,lo,hi):
 valid=hi>=lo
 z=np.where(valid,np.where(h>p,lo,hi),0.)
 return valid&((h-p)*(h+p-2*z)<0)

def evidence(obs,c,tau):
 g,t,y,u,z=obs
 p=np.interp(g,t,y);q=np.interp(g,u,z)
 d,a=distance(t,g);f,b=distance(u,g)
 cover=d<.015; cov2=f<.025
 both=cover&cov2
 q-=np.median((q-p)[both]) if both.any() else 0.
 s=c.sig1_nom;v=c.sig2_nom;L=20. if c.is_accel else 1.
 r=p-q; scale=max(np.hypot(s,v),1.4826*np.median(abs(r[both]))) if both.any() else np.hypot(s,v)
 res=abs(r)/scale
 rail=np.interp(g,t,(abs(abs(y)-tau)<=tau*1e-5).astype(float))>.49 if tau else np.zeros(len(g),bool)
 def spread(x):
  m=lambda a:uniform_filter1d(a,21)
  return np.sqrt(np.maximum(0,m(x*x)-m(x)**2))
 def edge(x):
  j=np.arange(len(g));return maximum_filter1d(abs(x-x[np.maximum(j-1,0)]),7)
 ep,eq=edge(p),edge(q)
 sp,sq=spread(p),spread(q)
 freeze=(sp<.25*s)&(sq>2*v)
 freeze2=(sq<.25*v)&(sp>2*s)
 gap=~cover
 sus=maximum_filter1d(((res>3.5)&both)|gap|rail|freeze|freeze2,5)
 ok,lo,hi=feasible(g,p,q,sus,3*s+L*(a+.002),4*v+L*(b+.005),L)
 iso=(~ok[0]&ok[1])&both&sus
 iso2=(ok[0]&~ok[1])&both&sus
 cp=np.zeros_like(sus);dwell=np.zeros(len(g))
 for i,j in runs(sus):
  dwell[i:j]=(j-i)*.005
  ix=np.r_[max(i-3,0):min(i+7,len(g)),max(j-7,0):min(j+3,len(g))]
  cp[i:j]=ep[ix].max()>max(4*s,1.6*eq[ix].max())
 prim=sus&cov2&(gap|rail|freeze|cp|(ep>np.maximum(5*s,2*eq)))
 sec=sus&cover&(freeze2|(eq>np.maximum(5*v,2*ep)))&~prim
 ambiguous=sus&~(prim|sec)
 X=np.column_stack([np.ones(len(g)),res,abs(p)/s,abs(q)/v,ep/s,eq/v,sp/s,sq/v,dwell*10,gap,rail,cp,freeze,freeze2,prim,sec,sus,iso,iso2,~cov2,ambiguous])
 return dict(X=np.log1p(np.minimum(X,100)),p=p,q=q,sus=sus,prim=prim,sec=sec,iso=iso,iso2=iso2,amb=ambiguous,valid=cov2,lo=lo,hi=hi,rail=rail,cp=cp,freeze=freeze,gap=gap,res=res)
