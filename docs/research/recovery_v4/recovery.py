"""A final training-only correction for noise and clipping sensitivity."""
from perturb import *
from reference_contract import paired_counts

def recover():
    assert PREFIX==''
    x,v,y,f,g=load()
    base=variants(x)
    names=['clean','noise','clip','low_rate']
    n=len(y)
    views=np.concatenate([x,base['noise'],base['clip'],base['low_rate']])
    vv=np.tile(v[:,:,:11],(4,1,1))
    yy,ff,gg=[np.tile(w,4) for w in [y,f,g]]
    s,z,r=inputs(views,vv);pred={};cfg=[]
    for k,t,b,i in folds(ff,gg):
        # Training and calibration get a different noise draw from evaluation.
        u=views.copy()
        for no,subset in enumerate((t,b)):
            ix=subset[(subset>=n)&(subset<2*n)]
            u[ix]=x[ix-n]+np.random.default_rng(910+k+10*no).normal(size=u[ix].shape)*[.2,.2,.02]
        st,zt,_=inputs(u,vv)
        _,ps=forest(zt,yy,t)
        # Only one copy of each image for the vision branch.
        _,pv=forest(r,yy,t[t<n])
        scores={'rf':ps,'tcn':np.mean([net(st,yy,t,seed) for seed in SEEDS],0)}
        # Cross-fitted correction with all related views on the same side.
        inner=np.zeros((len(yy),2))
        for family in np.unique(ff[t]):
            a=t[ff[t]!=family];j=t[ff[t]==family]
            inner[j,0]=forest(zt,yy,a)[1][j]
            inner[j,1]=forest(r,yy,a[a<n])[1][j]
        for mode in ['motion','late']:
            features=design(*inner[t].T,np.stack(list(map(agreement,st[t],vv[t]))),mode)
            head=make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=500)).fit(features,yy[t])
            scores[mode]=head.predict_proba(design(ps,pv,np.stack(list(map(agreement,st,vv))),mode))[:,1]
        winner=max(['rf','tcn'],key=lambda name:ap(yy[b],scores[name][b]))
        scores['sensor']=scores[winner]
        cuts={}
        for name,p in scores.items():
            cuts[name]=min(cut(yy[j],p[j]) for j in np.split(b,4))
            pred.setdefault(name,np.zeros((len(yy),2)))[i]=np.c_[p[i],p[i]>=cuts[name]]
        cfg.append(dict(fold=k,sensor=winner,cuts=cuts))
        print(k,winner,flush=True)
    results=dict(folds=cfg,views={})
    def rows(m):return [(str(g[j])+'-'+str(j%3),int(y[j]),int(a)) for j,a in enumerate(m[:,1])]
    for ix,name in enumerate(names):
        allp={key:np.split(p,4)[ix] for key,p in pred.items()}
        out=dict(metrics={k:metrics(y,*p.T) for k,p in allp.items()})
        out['effects']={}
        for method in ['late','motion']:
            a=allp[method];ref=allp['sensor']
            effect=paired_counts(rows(ref),rows(a));effect['delta_ap']=ap(y,a[:,0])-ap(y,ref[:,0])
            if method=='motion':effect['sensitivity']=interval(y,f,ref,a)
            out['effects'][method]=effect
        results['views'][name]=out
        print(name,[(k,round(m['ap'],4),m['tp'],m['fp']) for k,m in out['metrics'].items()])
    Path('recovery.json').write_text(json.dumps(results,indent=1,allow_nan=False)+'\n')
if __name__=='__main__':recover()
