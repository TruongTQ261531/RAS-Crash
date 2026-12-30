"""Real replay via exact relabelling of permutation-equivariant scores."""
import numpy as np
from src.geometry import P,TURN
from src.gates import support
from src.selectors import METHODS,decide
def replay(rest,y,fs,start,r,fix):
    data=support(rest,y,fs,start)
    raw=decide(data,r)
    yield dict(search='raw',truth=fix,**raw)
    for joint in (False,True):
        if joint:
            a,n,f,count=data
            order=np.r_[np.argsort(P[fix]),4:8]
            original=decide((a[:,order],n[:,order],f,count),r,True)
        else:original=raw
        for j in TURN if joint else range(24):
            perm=P[j] if joint else np.argsort(P[fix])[P[j]]
            row=original.copy()
            for k in METHODS+['B2_ung','LocLS_ung','Spec_ung']:
                if row[k]>=0:row[k]=int(np.flatnonzero((P==P[row[k]][perm]).all(1))[0])
            yield dict(search='joint' if joint else 'lower',truth=j,**row)
