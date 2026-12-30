"""Metres. Face order follows DOT 9,10,11,15 then 5,7,8,12."""
from itertools import permutations
import numpy as np
P=np.array(list(permutations(range(4))))
TURN=np.array([0,17,7,22])
SIGNS=np.array([[-1,1,-1],[1,-1,-1],[1,1,-1],[-1,-1,-1],
                [-1,-1,1],[1,1,1],[-1,1,1],[1,-1,1]])
# Table 2 external dimensions for simulations. Subtract the paper's offset for sensor origins.
LENGTHS={'C1':(.160,.115,.150),'C2':(.247,.350,.165),'C3':(.233,.332,.327),
         'MC1':(.160,.115,.150),'board':(.0189,.0189,.002),'proxy':(.04,.022,.0016)}
def layout(key,origins=True):
    d=np.array(LENGTHS[key])
    if origins and key in ('C2','C3'):d-=[.015,.018,.005]
    return SIGNS*d/2
def index(j,joint=False):
    upper=np.arange(4)
    if joint:
        # Match xy signs between differently ordered faces.
        match=np.array([3,2,0,1])
        upper=np.argsort(match)[P[j][match]]
    return np.r_[P[j],4+upper]
