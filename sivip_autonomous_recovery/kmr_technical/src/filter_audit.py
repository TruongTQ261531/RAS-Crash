"""Decompose the actual TT1 prediction into signed inertial and tensor-update effects."""
from probe import ROOT,prepare,DT
from spatial import C,dC,I
import pandas as pd,numpy as np
t,y,R,f,w=prepare('TT1',17)
A,B,D=R[:3,:3],R[:3,3:],R[3:,3:]
P=I*1e-6
u=np.zeros(3)
meas=[];cross=[]
for i,v in enumerate(y):
    H=dC(u)
    F=P@H.T
    G=F-DT*B
    S=np.linalg.inv(H@F+D)
    inn=v[3:]-C(u)
    meas.append(F@S@inn)
    cross.append(-DT*B@S@inn)
    u=u+DT*v[:3]+G@S@inn
    P=P+DT**2*A-G@S@G.T
    P=(P+P.T)/2
meas=np.array(meas);cross=np.array(cross)
np.testing.assert_allclose(np.diff(f,axis=0),DT*y[:-1,:3]+meas[1:]+cross[:-1],rtol=0,atol=1e-12)
rows=[]
for lo,hi in [(30,60),(60,84),(84,96),(96,147),(147,156)]:
    s,e=np.searchsorted(t,[lo,hi])
    rows.append(dict(start=lo,end=hi,skew=DT*y[s:e,2].sum(),innovation=meas[s+1:e+1,2].sum(),
        cross=cross[s:e,2].sum(),forward=f[e,2]-f[s,2],rts=w[e,2]-w[s,2]))
pd.DataFrame(rows).to_csv(ROOT/'results/filter_audit.csv',index=False)
