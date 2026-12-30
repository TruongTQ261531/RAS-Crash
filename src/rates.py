import numpy as np
def tensor(w):
    w=np.asarray(w)
    return w[...,None]*w[...,None,:]-(w*w).sum(-1)[...,None,None]*np.eye(3)
def diagnostic(a,r):
    """Instantaneous unsigned axis and magnitude only. No gyros enter the fit."""
    h=np.linalg.pinv(r)@a
    lam,v=np.linalg.eigh((h+h.swapaxes(-1,-2))/2)
    return np.sqrt(np.maximum(0,-lam[:,:2].mean(1)))[:,None]*v[:,:,-1]
