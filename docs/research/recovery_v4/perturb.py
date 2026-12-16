"""Fixed effects, no tuning. Hold each family out of fit and calibration."""
from fusion import *
from concurrent.futures import ProcessPoolExecutor

def visual(f):
    d=dict(np.load(f'family{f}.npz'))
    rows=[]
    for i in range(len(d['t'])):
        u=np.stack(list(map(decode,packets(d,i))))
        occ=u.copy();occ[:,24:52,44:84]=100
        blur=np.stack([cv2.GaussianBlur(b,(5,5),1.5) for b in u])
        jpeg=[decode(cv2.imencode('.jpg',a,[cv2.IMWRITE_JPEG_QUALITY,15])[1].tobytes()) for a in u]
        rows.append([observe(w)[:,:11] for w in [blur,(u*.55).astype(np.uint8),jpeg,occ,u[(np.arange(21)//2)*2]]])
    np.save(f'perturb{f}.npy',np.stack(rows))
    print(f,flush=True)

def variants(x):
    a=np.deg2rad(10)
    rot=x@np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
    smooth=x.copy();smooth[:,1:-1]=(x[:,:-2]+2*x[:,1:-1]+x[:,2:])/4
    smooth[:,1::2]=(smooth[:,:-1:2]+smooth[:,2::2])/2
    clip=x.copy()
    clip[:,1:,0]=x[:,0,0,None]+np.cumsum(np.clip(np.diff(x[:,:,0]),-.3,.3),axis=1)
    return {'noise':x+np.random.default_rng(491).normal(size=x.shape)*[.2,.2,.02],
            'rotation':rot,'low_rate':smooth,'clip':clip}

def sweep():
    assert PREFIX==''
    x,v,y,f,g=load()
    s,z,r=inputs(x,v)
    a=np.concatenate([np.load(f'perturb{k}.npy') for k in range(5)])
    conditions={'clean':(x,v[:,:,:11])}
    for j,key in enumerate(['blur','dark','jpeg','occlusion','frame_hold']):conditions[key]=(x,a[:,j])
    for key,xx in variants(x).items():conditions[key]=(xx,v[:,:,:11])
    conditions['combined']=(conditions['noise'][0],a[:,0])
    bc=json.load(open('base.json'));fc=json.load(open('fusion.json'))
    pred={};metrics_all={}
    for k,t,b,i in folds(f,g):
        sf,_=forest(z,y,t);vf,_=forest(r,y,t);h=fit(y,f,t,z,r,s,v)['motion']
        for key,(xx,vv) in conditions.items():
            si,zi,ri=inputs(xx[i],vv[i])
            ps=sf.predict_proba(zi)[:,1];pv=vf.predict_proba(ri)[:,1]
            pf=h.predict_proba(design(ps,pv,np.stack(list(map(agreement,si,vv[i]))),'motion'))[:,1]
            for model,p,threshold in [('rf',ps,bc['folds'][k]['thresholds']['rf']),('motion',pf,fc['folds'][k]['cuts']['motion'])]:
                pred.setdefault(key+'_'+model,np.zeros((len(y),2)))[i]=np.c_[p,p>=threshold]
    for name,p in pred.items():
        r=metrics(y,*p.T)
        r.update(coverage=len(y),unresolved=0)
        if name.endswith('_motion'):
            veto=(pred[name[:-6]+'rf'][:,1]>0)&(p[:,1]==0)
            r['unresolved']=int(veto.sum());r['provisional_crashes_unconfirmed']=int(y[veto].sum())
        metrics_all[name]=r
    for model,file in [('motion','fusion'),('rf','base')]:
        assert np.allclose(pred['clean_'+model],np.load(file+'.npz')[model])
    Path('robustness.json').write_text(json.dumps(metrics_all,allow_nan=False,indent=1)+'\n')

if __name__=='__main__':
    with ProcessPoolExecutor(3) as ex:list(ex.map(visual,range(5)))
    sweep()
