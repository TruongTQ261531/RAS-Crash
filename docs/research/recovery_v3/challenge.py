"""Post-diagnostic development challenges. No gate changes."""
from evaluate import *

def challenge():
    d,_=arrays(96);y=d['y'];q=d['q'][:,:3];e=d['e'].tolist()
    out={};negative={};cuts={}
    for f,tr,te,inner in splits(d):
        sc,_=scores(96,f,tr,y)
        h=dict(np.load(f'adapt{f}.npz'))
        for key in 'CMD':h[key]=np.mean([h[key+str(i)] for i in range(3)],0)
        h['pool']=(h['C']+sc['RF']+sc['dynamic'])/3
        h['prefix']=sc['triggerRF'];h['mean']=sc['Mmean']
        def record(name,p,r=.9):
            cut=fixed_validation_threshold(y[tr].tolist(),p[tr].tolist(),r)
            cuts.setdefault(name,[]).append(cut)
            out.setdefault(name,np.full((len(y),2),np.nan))[te]=np.c_[p[te],p[te]>=cut]
            return cut
        for name,p in h.items():record(name,p)
        for s in ['C','pool','prefix']:
            record(s+'95',h[s],.95)
            for v in ['mean','M','D']:
                for m in ['add','quality']:
                    name='_'.join([s,v,m])
                    fn=risk(h[s],h[v],q,tr,y,m)
                    p=np.full(len(y),np.nan)
                    for i in [te,tr]:p[i]=fn(i,i)
                    cut=record(name,p)
                    record(name+'95',p,.95)
                    for byscore in [0,1]:
                        strata=[(int(y[i]),byscore*int(np.digitize(h[s][i],[.2,.5]))) for i in te]
                        for seed in SEEDS:
                            mp=within_stratum_derangement(te.tolist(),strata,seed)
                            i=np.array(sorted(mp));j=np.array([mp[u] for u in i])
                            assert (i!=j).all() and (y[i]==y[j]).all() and set(i)==set(j)
                            shuffled=fn(i,j)
                            key=(name,byscore,seed)
                            negative.setdefault(key,np.full((len(y),2),np.nan))[i]=np.c_[shuffled,shuffled>=cut]
    report=dict(cuts=cuts,metrics={},effects={},controls={})
    def rows(a):return list(zip(e,y.tolist(),a[:,1].astype(int).tolist()))
    for name,a in out.items():
        r=met(y,*a.T)
        report['metrics'][name]=r
        print(name,round(r['ap'],4),r['tp'],r['fp'],flush=True)
        if '_' in name:
            other=out[name.split('_')[0]+('95' if name.endswith('95') else '')]
            z=paired_counts(rows(other),rows(a))
            z['delta_ap']=r['ap']-ap(y,other[:,0])
            if z['point_gate'] or name in ['C_mean_add','pool_M_quality','C_D_quality','prefix_mean_add']:
                z['sensitivity']=bands(y,d['b'],other,a)
            report['effects'][name]=z
    for (name,by,seed),a in negative.items():
        i=np.where(np.isfinite(a[:,0]))[0]
        u=met(y[i],*out[name][i].T);v=met(y[i],*a[i].T)
        info=dict(n=len(i),pos=u['crash'],real_minus_shuffled=[u[k]-v[k] for k in ['ap','loss','fpr','recall']])
        if seed==1567 and (name in ['C_mean_add','C_D_add','C_D_quality'] or report['effects'][name]['point_gate']):
            info['sensitivity']=bands(y[i],d['b'][i],a[i],out[name][i])
        report['controls'][name+'_'+str(by)+'_'+str(seed)]=info
    open('challenge.json','w').write(json.dumps(report,allow_nan=False,indent=1)+'\n')
    np.savez('challenge.npz',**out)

if __name__=='__main__':challenge()
