import itertools
from spatial import *
from preflight import IDs
from scipy.signal import butter,sosfiltfilt
perms=np.array(list(itertools.permutations(range(4))))
def match(x,r,mode='raw'):
    # candidate bottom positions, upper layout fixed; rigid affine residual
    D=np.broadcast_to(r,(24,8,3)).copy()
    D[:,:4]=r[perms]
    if mode=='lp':x=sosfiltfilt(butter(4,4,fs=1/.008333,output='sos'),x,axis=0)
    x=x-x.mean(1,keepdims=True)
    G=np.einsum('tim,tjm->ij',x,x)/len(x)
    J=np.eye(8)-D@np.linalg.pinv(D)
    cost=np.einsum('ij,kij->k',G,J)
    # opposite-pair invariant
    top=np.array([7,6,4,5])[perms]
    dist=G.diagonal()[:,None]+G.diagonal()[None,:]+2*G
    pair=dist[np.arange(4),top].sum(1)
    return D,cost,pair
