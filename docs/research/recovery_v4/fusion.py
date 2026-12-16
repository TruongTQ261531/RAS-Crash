"""Cross-fit RF branches on training families. Compare matched corrections."""
from train import *
from reference_contract import paired_counts
from recovery_checks import within_stratum_derangement

def design(ps,pv,match,mode):
    a=logit(np.clip(ps,.001,.999));b=logit(np.clip(pv,.001,.999))
    if mode=='recal':return a[:,None]
    if mode=='late':return np.c_[a,b]
    if mode=='reliable':return np.c_[a,b,b*match[:,4],b*match[:,5]]
    return np.c_[a,b,b*match[:,4],b*match[:,5],match[:,:4],b*match[:,1]]

def fit(y,f,t,z,r,s,v):
    base=np.zeros((len(y),2))
    for ix in np.unique(f[t]):
        train=t[f[t]!=ix]; held=t[f[t]==ix]
        for j,x in enumerate([z,r]):base[held,j]=forest(x,y,train)[1][held]
    match=np.stack(list(map(agreement,s[t],v[t])))
    return {name:make_pipeline(StandardScaler(),LogisticRegression(C=.1,max_iter=500)).fit(
        design(*base[t].T,match,name),y[t]) for name in ['recal','late','reliable','motion']}

def interval(y,f,ref,a):
    # family cluster bootstrap, descriptive only
    rng=np.random.default_rng(1567);blocks=[np.where(f==j)[0] for j in np.unique(f)]
    vals=[]
    for _ in range(500):
        i=np.concatenate([blocks[j] for j in rng.integers(len(blocks),size=len(blocks))])
        pos=i[y[i]==1];neg=i[y[i]==0]
        def ll(p):return -np.mean(np.log(np.clip(np.where(y[i],p[i,0],1-p[i,0]),1e-8,1)))
        vals.append([p[j,1].mean() for p in [ref,a] for j in (pos,neg)]+[
            (a[pos,1]-ref[pos,1]).mean(),(a[neg,1]-ref[neg,1]).mean(),ap(y[i],a[i,0])-ap(y[i],ref[i,0]),ll(a)-ll(ref)])
    return dict(zip(['recall_ref','fpr_ref','recall','fpr','d_recall','d_fpr','d_ap','d_loss'],np.percentile(vals,[2.5,97.5],axis=0).T.tolist()))

def run():
    x,v,y,f,g=load();s,z,r=inputs(x,v)
    base=dict(np.load(PREFIX+'base.npz')); out={};neg={};config=[]
    ids=[str(seed)+'-'+str(j%3) for j,seed in enumerate(g)]
    for k,t,b,i in folds(f,g):
        sc=dict(np.load(f'{PREFIX}scores{k}.npz'))
        heads=fit(y,f,t,z,r,s,v)
        def predict(ii,jj,mode,shift=0):
            vv=np.roll(v[jj],shift,axis=1) if shift else v[jj]
            match=np.stack(list(map(agreement,s[ii],vv)))
            return heads[mode].predict_proba(design(sc['rf'][ii],sc['visionRF'][jj],match,mode))[:,1]
        cuts={}
        for name in heads:
            h=cut(y[b],predict(b,b,name))
            cuts[name]=h
            p=predict(i,i,name)
            out.setdefault(name,np.full((len(y),2),np.nan))[i]=np.c_[p,p>=h]
            if name=='recal':continue
            for seed in SEEDS:
                mp=within_stratum_derangement(i.tolist(),y[i].tolist(),seed)
                ii=np.array(sorted(mp));jj=np.array([mp[q] for q in ii])
                assert np.all(ii!=jj) and np.array_equal(y[ii],y[jj]) and set(ii)==set(jj)
                p=predict(ii,jj,name)
                neg.setdefault(f'{name}_{seed}',np.full((len(y),2),np.nan))[ii]=np.c_[p,p>=h]
            if name=='motion':
                for lag in [-3,3]:
                    p=predict(i,i,name,lag)
                    neg.setdefault('motion_shift'+str(lag),np.full((len(y),2),np.nan))[i]=np.c_[p,p>=h]
        config.append(dict(fold=k,cuts=cuts))
    def pairs(a):return list(zip(ids,y.tolist(),a[:,1].astype(int).tolist()))
    report=dict(folds=config,metrics={},comparisons={},controls={},held={})
    for name,a in {**out,'early':base['early'],'sensor':base['sensor'],'rf':base['rf'],'tcn':base['tcn']}.items():
        report['metrics'][name]=metrics(y,*a.T)
        report['held'][name]=[metrics(y[f==k],*a[f==k].T) for k in range(5)]
        for ref in ['sensor','rf','tcn']:
            effect=paired_counts(pairs(base[ref]),pairs(a))
            effect['delta_ap']=ap(y,a[:,0])-ap(y,base[ref][:,0])
            if name=='motion' and ref in ['sensor','rf']:effect['sensitivity']=interval(y,f,base[ref],a)
            report['comparisons'][name+'_vs_'+ref]=effect
        print(name,report['metrics'][name]['ap'],report['metrics'][name]['tp'],report['metrics'][name]['fp'],flush=True)
    for key,ctrl in neg.items():
        ii=np.flatnonzero(np.isfinite(ctrl[:,0]));a=out[key.split('_')[0]][ii]
        u=metrics(y[ii],*a.T);w=metrics(y[ii],*ctrl[ii].T)
        report['controls'][key]=dict(n=len(ii),correct_minus_control={m:u[m]-w[m] for m in ['ap','loss','recall','fpr']})
        if key=='motion_1567':report['controls'][key]['sensitivity']=interval(y[ii],f[ii],ctrl[ii],a)
    Path(PREFIX+'fusion.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    np.savez(PREFIX+'fusion.npz',**out)
if __name__=='__main__':run()
