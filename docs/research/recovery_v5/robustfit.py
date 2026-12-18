"""M5. Cross-fit all sibling and stress variants under the same group ID."""
from challenge5 import *
from stress5 import distort
from concurrent.futures import ProcessPoolExecutor
conditions='clean 50Hz drop jitter rotation noise clip'.split()
def block(name):
    d=data()
    x=np.concatenate([distort(a,name,seed) for a,seed in zip(np.split(d['x'],[960,1280]),[732,733,731])])
    z,p,o=map(np.stack,zip(*map(sense,x)))
    h=np.stack(list(map(sync,p,d['v'])))
    print(name,flush=True)
    return z,p,o,h
def stage():
    with ProcessPoolExecutor(4) as ex:z,p,o,h=[np.concatenate(a) for a in zip(*ex.map(block,conditions))]
    d=data();k=len(conditions);y=np.tile(d['y'],k);g=np.tile(d['g'],k);dom=np.tile(d['d'],k)
    t=np.flatnonzero(dom==0)
    s=prob(rf(z,y,t),z)
    for a,j in GroupKFold(4).split(z[t],y[t],g[t]):
        assert not set(g[t[a]])&set(g[t[j]])
        s[t[j]]=prob(rf(z,y,t[a]),z[t[j]])
    u=log(s)[:,None];A=lr(u,y,t,c=1).decision_function(u)
    np.savez('robust.npz',A=A,p=p,o=o,h=h,s=s)
if __name__=='__main__':stage()
