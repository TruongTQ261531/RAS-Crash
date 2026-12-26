import numpy as np,json
from concurrent.futures import ProcessPoolExecutor
from Q.router import library,features,config
from S.sim import simulate,faults
def train(a):
 obs,y,_,_,meta=simulate(*a);c,t=config(a[0])
 out,e,_,st=library(obs,c,t)
 outlist=[]
 for ident in (False,True):
  X,A=features(out,e,c,ident)
  Y=np.minimum(abs(A-y[:,None])/c.sig1_nom,100)
  outlist.extend([X.T@X,X.T@Y])
 return outlist,st['RCL'][0]
if __name__=='__main__':
 with ProcessPoolExecutor(3) as pool:
  data=list(pool.map(train,[(x,f,i) for x in ['wz','ay'] for i in range(4) for f in faults if f not in ('compound','simultaneous','skew')]))
 z=list(zip(*[a for a,_ in data]))
 fit={str(i>0):np.linalg.solve(sum(z[i])+10*np.eye(len(z[i][0])),sum(z[i+1])).tolist() for i in (0,2)}
 fit['n']=len(data);fit['RCL_holds']=sum(s=='HOLD' for _,s in data)
 json.dump(fit,open('S/FROZEN_V2_CANDIDATE/ridge.json','w'),indent=2)
 print(fit['n'],fit['RCL_holds'])
