import numpy as np, json, sys, hashlib
from pathlib import Path
IDs=[9,10,11,15,5,7,8,12]
def geometry(c):
    # Fig.7 + Table 2, captions of Figs 4-5 define x=length, y=width
    sign=np.array([[-1,1,-1],[1,-1,-1],[1,1,-1],[-1,-1,-1],
                   [-1,-1,1],[1,1,1],[-1,1,1],[1,-1,1]])
    span=np.array({2:[24.7,35,16.5],3:[23.3,33.2,32.7]}[c])-[1.5,1.8,.5]
    return sign*span/200
def check():
    for c in [2,3]:
        r=geometry(c)
        X=np.c_[np.ones(8),r]
        assert np.linalg.matrix_rank(X)==4 and np.allclose(r[:4]+r[[7,6,4,5]],0)
        print(c,r.tolist(),'cond',np.linalg.cond(X),'spatial rank',3*np.linalg.matrix_rank(X))
        w=np.array([.2,-.5,.6])
        for v in (w,-w):
            assert np.allclose(np.cross(v,np.cross(v,r)),r@(np.outer(w,w)-w@w*np.eye(3)))
        print('cal rotation unknowns 21 after fixing one frame; static only cannot separate tilt/bias, constant offsets absorbable by intercepts. test dynamic projected Jacobian on shake.')
if __name__=='__main__': check()
