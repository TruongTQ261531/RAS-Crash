"""One family out. Every prediction comes from the other three families."""
from collections import defaultdict
from robustfit import *
import evaluate5 as e
def union(*views):return np.maximum.reduce(views)
def fold(f):
    d=data();y=d['y'];x=d['x']
    j=np.flatnonzero((d['f']!=f)|(d['d']>=2))
    subset={k:a[j] for k,a in d.items()}
    t,b,i,p,o,q,ps,pv,A,B,h,*_=setup(subset)
    Y=y[j];X=x[j]
    z=np.c_[A,B,h,h[:,:3]*A[:,None]]
    u=prob(lr(z,Y,t),z)
    tc=np.mean([conv(X,Y,t,k)[0] for k in seeds],0)
    vals=[ps,tc,1-np.exp(-p.max(1)/15),1-np.exp(-abs(np.diff(X[:,:,:2],axis=1)).max((1,2))/8),u]
    rf0,cn,ph,jk,loc=[calc(Y,k,b)[0] for k in vals]
    assert set(d['f'][j[t]])==set(d['f'][j[b]])==set(range(4))-{f}
    keep=i[d['f'][j[i]]==f]
    ss=union(rf0,cn,ph,jk)
    print(f,len(keep),flush=True)
    return j[keep],{k:v[keep] for k,v in dict(rf=rf0,tcn=cn,local=loc,rfLocal=union(rf0,loc),sensorUnion=ss,unionLocal=union(ss,loc)).items()}
if __name__=='__main__':
    e.d=data();e.y=e.d['y'];e.i=np.flatnonzero(e.d['d']>=2);e.panel='rigid'
    scores=defaultdict(lambda:np.zeros((len(e.y),2)))
    seen=[]
    with ProcessPoolExecutor(2) as ex:
        for j,a in ex.map(fold,range(4)):
            seen.extend(j)
            for k,u in a.items():scores[k][j]=u
    assert np.array_equal(sorted(seen),e.i)
    rows=[]
    for k,a in scores.items():
        for dom in [2,3,0]:
            for f in ([0,1,2,3] if dom else [-1]):
                j=e.i[(e.d['d'][e.i]==dom)&(e.d['f'][e.i]==f)] if dom else e.i
                rows.append(dict(model=k,domain=dom,family=f,groups=len(set(e.d['g'][j])),**metrics(e.y[j],a[j])))
    e.write('TRANSFER',rows)
    e.write('transfer_effects',[e.compare(e.i,n,r,scores[r],scores[n]) for n,r in [('local','rf'),('rfLocal','rf'),('rfLocal','sensorUnion'),('unionLocal','sensorUnion')]])
