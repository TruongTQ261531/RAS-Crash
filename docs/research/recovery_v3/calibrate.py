"""Last development falsification. Control for recalibration of the CNN score."""
from evaluate import *
from pathlib import Path

def run_calibration():
    d,_=arrays(96); y=d['y']; e=d['e'].tolist()
    out={}; pool={};cuts={}
    for f,t,v,inner in splits(d):
        raw=dict(np.load(f'adapt{f}.npz'))
        a,m,h=[np.mean([raw[key+str(j)] for j in range(3)],0) for key in 'CMD']
        def design(i,j,mode):
            s=log(a[i])
            sensor=np.c_[s,np.maximum(0,s-log(.2)),np.maximum(0,s)]
            if mode=='recal':return sensor
            visual=log(np.c_[m[j],h[j]])
            if mode=='stack':return np.c_[sensor,visual]
            return np.c_[sensor,visual,visual*(4*a[i]*(1-a[i]))[:,None]]
        for name in ['recal','stack','joint']:
            head=linear(.1).fit(design(t,t,name),y[t])
            def pred(i,j):return head.predict_proba(design(i,j,name))[:,1]
            cut=fixed_validation_threshold(y[t].tolist(),pred(t,t).tolist())
            cuts.setdefault(name,[]).append(cut)
            p=pred(v,v)
            out.setdefault(name,np.full((len(y),2),np.nan))[v]=np.c_[p,p>=cut]
            if name=='recal':continue
            for by in [0,1]:
                strata=[(int(y[i]),by*int(np.digitize(a[i],[.2,.5]))) for i in v]
                for seed in SEEDS:
                    mp=within_stratum_derangement(v.tolist(),strata,seed)
                    i=np.array(sorted(mp));j=np.array([mp[u] for u in i])
                    assert np.all(i!=j) and np.array_equal(y[i],y[j]) and set(i)==set(j)
                    z=pred(i,j)
                    pool.setdefault(f'{name}_{by}_{seed}',np.full((len(y),2),np.nan))[i]=np.c_[z,z>=cut]
    info=dict(folds=cuts,metrics={},effects={},controls={})
    def rows(a):return list(zip(e,y.tolist(),a[:,1].astype(int).tolist()))
    for name,z in out.items():
        info['metrics'][name]=met(y,*z.T)
        if name=='recal':continue
        ref=out['recal']
        r=paired_counts(rows(ref),rows(z));r['sensitivity']=bands(y,d['b'],ref,z)
        info['effects'][name]=r
    for key,z in pool.items():
        i=np.flatnonzero(np.isfinite(z[:,0]))
        a=out[key.split('_')[0]][i]
        first=met(y[i],*a.T);second=met(y[i],*z[i].T)
        info['controls'][key]=dict(n=len(i),crash=first['crash'],delta={k:first[k]-second[k] for k in ['ap','loss','fpr','recall']})
        if key.endswith('1567'):info['controls'][key]['sensitivity']=bands(y[i],d['b'][i],z[i],a)
    print(info['metrics'])
    Path('calibration.json').write_text(json.dumps(info,indent=1,allow_nan=False)+'\n')

if __name__=='__main__':run_calibration()
