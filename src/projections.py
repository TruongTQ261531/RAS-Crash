import numpy as np
def negative(s):
    e=np.linalg.eigvalsh(s)
    return (np.maximum(e,0)**2).sum(-1)
def cone(s):
    """One Frobenius minimizer. eigh chooses the last eigenvector in ties."""
    values,v=np.linalg.eigh(s)
    mu=np.maximum(0,-.5*values[...,:2].sum(-1))
    n=v[...,:,-1:]
    return mu[...,None,None]*(n@n.swapaxes(-1,-2)-np.eye(3))
def penalties(s,weights):
    d=(s-cone(s))**2
    return d.sum((-2,-1))*min(weights),(d.sum(-2)@weights)
