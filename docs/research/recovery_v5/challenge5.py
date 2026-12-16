"""Registered development challengers. All predictions use event inputs only."""
from pilot5 import *
import csv
def geom(a,b,v):
    # Spatial motion contrast, center brightness change and divergence over time.
    return np.c_[a,b,v[:,:,4],v[:,:,5]-v[:,:,6],v[:,:,10]]
def contrast(x,d,t,matched,mine=None):
    y=d['y']; g=d['g']
    pairs=[]
    for u in np.unique(g[t]):
        j=t[g[t]==u]
        ps=[(k,l) for k in j if y[k] for l in j if not y[l]]
        if mine is not None and ps:
            ps=[min(ps,key=lambda kl:mine[kl[0]]-mine[kl[1]])]
        pairs.extend(ps)
    a,b=np.array(pairs).T
    if not matched:
        b=np.roll(b,len(b)//2)
        assert np.all(g[a]!=g[b])
    norm=StandardScaler().fit(x[t])
    z=norm.transform(x)
    gap=z[a]-z[b]
    xx=np.vstack([np.c_[z[t],np.ones(len(t))],np.c_[gap,np.zeros(len(a))],np.c_[-gap,np.zeros(len(a))]])
    yy=np.r_[y[t],np.ones(len(a)),np.zeros(len(a))]
    w=LogisticRegression(C=.1,fit_intercept=False,max_iter=500).fit(xx,yy).coef_[0]
    return lambda x:expit(norm.transform(x)@w[:-1]+w[-1])
def pieces(v,p):
    return np.stack(list(map(tracking,v))),np.stack(list(map(sync,p,v)))
def models(d,correct):
    global t,b,i,y,v,p,o,A,B,q,h
    t,b,i=[np.flatnonzero(u) for u in (d['d']==0,d['d']==1,d['d']>=2)]
    y=d['y'];v=d['v']
    L=dict(np.load('latent.npz'))
    p,o,A,B,q,h=[L[k] for k in ['p','o','A','B','q','h']]
    heads={}
    def delta(mode):
        w=fitdelta(A,correction(A,B,o,q,h,mode),y,t)
        return lambda a,r,c,u,k,s:expit(a+correction(a,r,c,u,k,mode)@w)
    for m in ['oacc','align']+(['adaptive'] if correct else []):heads[m]=delta(m)
    x=geom(A,B,v)
    for mode in ['cross','matched']:
        fn=contrast(x,d,t,mode=='matched')
        def make(fn):
            return lambda a,r,c,u,k,s:fn(geom(a,r,s))
        heads[mode]=make(fn)
        if correct:
            # Use the same training margin to choose pairs in both arms.
            ref=contrast(x,d,t,True)(x)
            heads[mode+'Hard']=make(contrast(x,d,t,mode=='matched',log(ref)))
    if correct:
        # Learn local evidence directly instead of gating by global reliability.
        def local(a,r,k):return np.c_[a,r,k,k[:,:3]*a[:,None]]
        z=local(A,B,h)
        model=lr(z,y,t)
        heads['local']=lambda a,r,c,u,k,s:prob(model,local(a,r,k))
    return heads
def run(correct):
    d=data();heads=models(d,correct)
    scores=dict(np.load('scores.npz'));thresholds={}
    for n,fn in heads.items():
        a,th=calc(y,fn(A,B,o,q,h,v),b,np.array(list(map(guard,v))))
        if n=='oacc':assert np.allclose(scores[n],a)
        scores[n]=a;thresholds[n]=th
        r=metrics(y[i],a[i]);print(n,r['tp'],r['fp'],r['ap'])
    if correct:
        np.savez('challengers.npz',**scores)
        Path('thresholds.json').write_text(json.dumps(thresholds,indent=1)+'\n')
    return d,heads,scores,thresholds
if __name__=='__main__':run('--correct' in sys.argv)
