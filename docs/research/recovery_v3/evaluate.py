"""Score development folds only. Cross-fitted components, outer-held comparisons."""
from learn import arrays,splits,CS,SENS,ap,linear
import numpy as np,json,sys
from scipy.special import expit,logit
from scipy.optimize import minimize
from sklearn.metrics import roc_auc_score
from reference_contract import paired_counts
from recovery_checks import fixed_validation_threshold,within_stratum_derangement
from prepare_v3 import digest
SEEDS=[1567,1568,1569]
FUS=['add','offset','interaction','quality']

def log(p):return logit(np.clip(p,.001,.999))

def met(y,p,a):
    assert np.isfinite(p).all() and len(p)==len(a)==len(y)
    tp=int(a[y==1].sum());fp=int(a[y==0].sum()); pos=int(y.sum());neg=len(y)-pos
    bins=np.minimum((10*p).astype(int),9)
    return dict(n=len(y),crash=pos,tp=tp,fp=fp,recall=tp/pos,fpr=fp/neg,precision=tp/max(tp+fp,1),
        f1=2*tp/(tp+fp+pos),ap=float(ap(y,p)),auroc=float(roc_auc_score(y,p)),brier=float(np.mean((p-y)**2)),
        ece=float(sum(abs((p-y)[bins==i].sum()) for i in range(10))/len(y)),
        loss=float(-np.mean(np.log(np.clip(np.where(y==1,p,1-p),1e-12,1)))))

def risk(s,v,q,t,y,mode):
    a=log(s); b=log(v)
    # Standardization fitted on training-side predictions only.
    r=np.clip((q-q[t].mean(0))/(q[t].std(0)+1e-6),-3,3)
    def design(i,j):
        cols=[a[i],b[j]]
        if mode in ['interaction','quality']:cols.append(a[i]*b[j])
        if mode=='quality':cols.extend((b[j,None]*r[j]).T)
        return np.column_stack(cols)
    x=design(t,t)
    if mode=='add':
        head=linear(1.).fit(x,y[t])
        return lambda i,j:head.predict_proba(design(i,j))[:,1]
    mu=x.mean(0);sd=x.std(0)+1e-6
    def matrix(i,j):return np.c_[np.ones(len(i)),(design(i,j)-mu)/sd]
    z=matrix(t,t)
    w=1.+y[t]
    def objective(coef):
        eta=a[t]+z@coef
        loss=(np.logaddexp(0,eta)-y[t]*eta)@w+5*(coef@coef)
        return loss,z.T@((expit(eta)-y[t])*w)+10*coef
    fit=minimize(objective,np.zeros(z.shape[1]),jac=True,method='L-BFGS-B')
    assert fit.success
    return lambda i,j:expit(a[i]+matrix(i,j)@fit.x)

def scores(k,fold,tr,y,extra=None):
    d=dict(np.load(f'sensor{k}_{fold}.npz'))
    vis=dict(np.load(f'vision{k}_{fold}.npz'))
    if extra:vis.update(extra)
    c={}
    for name,v in vis.items():
        j=int(np.argmax([ap(y[tr],p[tr]) for p in v.T]))
        d[name]=v[:,j];c[name]=CS[j]
    def best(names):return max(names,key=lambda m:ap(y[tr],d[m][tr]))
    sm=best(SENS);vm=best([m for m in vis if m not in ['cue','availability']])
    d['sensor']=d[sm];d['visual']=d[vm]
    return d,dict(sensor=sm,visual=vm,C=c)

def bands(y,b,first,second,reps=500):
    # Block sensitivity only. Not an independence-based confidence interval.
    p,a=first.T; q,c=second.T
    rng=np.random.default_rng(1567);res=[]
    blocks=[np.flatnonzero(b==i) for i in np.unique(b)]
    for _ in range(reps):
        i=np.concatenate([blocks[j] for j in rng.integers(len(blocks),size=len(blocks))])
        u=y[i]; neg=i[u==0];pos=i[u==1]
        if not len(pos) or not len(neg):continue
        f=a[neg].mean();g=c[neg].mean()
        ll=lambda z:-np.log(np.clip(np.where(u,z[i],1-z[i]),1e-12,1)).mean()
        res.append([a[pos].mean(),c[pos].mean(),(c[pos]-a[pos]).mean(),f,g,g-f,
            1-g/f if f else np.nan,ap(u,q[i])-ap(u,p[i]),ll(q)-ll(p)])
    return dict(draws=len(res),**dict(zip(['first_recall','second_recall','delta_recall','first_fpr','second_fpr',
        'delta_fpr','relative_reduction','delta_ap','delta_loss'],np.nanpercentile(res,[2.5,97.5],axis=0).T.tolist())))

def run(k,extra=None):
    d,ix=arrays(k);y=d['y'];e=d['e'];q=d['q'][:,:3]
    out={};folds=[];controls={}
    for f,tr,te,inner in splits(d):
        sc,params=scores(k,f,tr,y,None if not extra else extra(f))
        fn={name:risk(sc['sensor'],sc['visual'],q,tr,y,name) for name in FUS}
        # Fixed-encoder alternatives isolate selection instability.
        for name in ['box_hidden','Mtime','Dend','Dmean','Dtime','Ddiff','Mimpact','Dimpact']:
            fn['add_'+name]=risk(sc['sensor'],sc[name],q,tr,y,'add')
        for name,predict in fn.items():
            sc[name]=np.full(len(y),np.nan)
            for subset in [tr,te]:sc[name][subset]=predict(subset,subset)
        thresholds={}
        for name,p in sc.items():
            cut=fixed_validation_threshold(y[tr].tolist(),p[tr].tolist())
            thresholds[name]=cut
            out.setdefault(name,np.full((len(y),2),np.nan))[te]=np.c_[p[te],p[te]>=cut]
        folds.append(dict(fold=f,n=len(te),train=len(tr),purged=len(y)-len(tr)-len(te),
            train_crash=int(y[tr].sum()),inner_purged=[len(tr)-len(t)-len(v) for t,v in inner],**params,thresholds=thresholds))
        if k!=96:continue
        for strat in [False,True]:
            strata=[(int(y[i]),int(np.digitize(sc['sensor'][i],[.2,.5])) if strat else 0) for i in te]
            for seed in SEEDS:
                pairs=within_stratum_derangement(te.tolist(),strata,seed)
                i=np.array(sorted(pairs));j=np.array([pairs[u] for u in i])
                assert np.all(i!=j) and np.array_equal(y[i],y[j]) and set(i)==set(j)
                for name,predict in fn.items():
                    shuffled=predict(i,j)
                    key=('score' if strat else 'label')+'_'+str(seed)+'_'+name
                    controls.setdefault(key,np.full((len(y),2),np.nan))[i]=np.c_[shuffled,shuffled>=thresholds[name]]
    report=dict(folds=folds,ids_sha256=digest(sorted(e)),metrics={},effects={},controls={})
    def rows(v):return list(zip(e.tolist(),y.tolist(),v[:,1].astype(int).tolist()))
    for name,v in out.items():
        assert np.isfinite(v).all()
        report['metrics'][name]=met(y,*v.T)
        if name in fn:
            first=out['sensor']
            a=paired_counts(rows(first),rows(v))
            a['delta_ap']=ap(y,v[:,0])-ap(y,first[:,0])
            if k==96 and name in FUS:a['sensitivity']=bands(y,d['b'],first,v)
            report['effects'][name]=a
    for key,v in controls.items():
        typ,seed,name=key.split('_',2)
        idx=np.flatnonzero(np.isfinite(v[:,0]))
        a=out[name][idx];z=v[idx]
        r=met(y[idx],*a.T);s=met(y[idx],*z.T)
        row=dict(n=len(idx),crash=r['crash'],delta={m:r[m]-s[m] for m in ['ap','loss','fpr','recall']})
        if name in ['quality','add'] and seed=='1567':
            row.update(real=r,shuffled=s,sensitivity=bands(y[idx],d['b'][idx],z,a))
        report['controls'][key]=row
    return report,out

if __name__=='__main__':
    for k in [96,32,64]:
        report,out=run(k)
        np.savez(f'pred{k}.npz',**out)
        open(f'results{k}.json','w').write(json.dumps(report,indent=1,allow_nan=False)+'\n')
        for n,r in report['metrics'].items():print(k,n,round(r['ap'],4),r['tp'],r['fp'],flush=True)
