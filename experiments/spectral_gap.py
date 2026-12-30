"""Relative nearest positive gap of the design Gram, not the measured acceleration covariance."""
from fractions import Fraction as F
from src.geometry import layout
import numpy as np,pandas as pd
def diagnostic():
    rows=[]
    for key,origins in [('C1',True),('C2',False),('C3',False),('C2',True),('C3',True),('square',True),('board',True),('proxy',True)]:
        r=layout('board' if key=='square' else key,origins)
        if key=='square':r=r[:4,:2]
        eig=sorted([len(r)*F(str(round(abs(x),8)))**2 for x in r[0]],reverse=True)
        np.testing.assert_allclose(np.linalg.eigvalsh(r@r.T)[::-1],list(map(float,eig))+[0.]*(len(r)-len(eig)),atol=1e-14)
        gap=min(x-y for x,y in zip(eig,eig[1:]))/eig[0]
        rows.append(dict(design=key+(' origin' if origins else ' box') if key in ('C2','C3') else key,
                         exact=';'.join(map(str,eig)),zeros=len(r)-len(eig),gap=100*float(gap),
                         cond=float(eig[0]/eig[-1]),**{'e'+str(i):float(x) for i,x in enumerate(eig)}))
    return pd.DataFrame(rows)
if __name__=='__main__':diagnostic().to_csv('results/gaps.csv',index=False)
