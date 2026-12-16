from learn5 import *
from infer import correction,physical,reliability
from scipy.optimize import minimize
import hashlib,gzip,base64

def pack(m):
    return [list(zip(t.tree_.feature.tolist(),t.tree_.threshold.tolist(),t.tree_.children_left.tolist(),
                     t.tree_.children_right.tolist(),t.tree_.value[:,0,1].tolist())) for t in m.estimators_]

def affine(m):
    a,b=m.steps[0][1],m.steps[1][1];w=b.coef_[0]/a.scale_
    return [float(b.intercept_[0]-w@a.mean_),w.tolist()]
def fitdelta(a,z,y,t):
    scale=np.sqrt(np.mean(z[t]**2,axis=0)+1e-6)
    u=z[t]/scale
    def fn(w):
        r=a[t]+u@w
        return np.sum(np.logaddexp(0,r)-y[t]*r)+5*w@w,u.T@(expit(r)-y[t])+10*w
    res=minimize(fn,np.zeros(u.shape[1]),jac=True,method='L-BFGS-B')
    assert res.success
    return res.x/scale

def setup(d):
    y=d['y'];x=d['x'];v=d['v']
    t,b,i=[np.flatnonzero(u) for u in (d['d']==0,d['d']==1,d['d']>=2)]
    z,p,o=map(np.stack,zip(*map(sense,x)))
    r=np.stack(list(map(visrow,v)));q=np.stack(list(map(tracking,v)))
    aligned=np.stack(list(map(sync,p,v)))
    ss=rf(z,y,t);vv=rf(r,y,t)
    ps=prob(ss,z);pv=prob(vv,r)
    for a,j in GroupKFold(4).split(z[t],y[t],d['g'][t]):
        assert set(d['g'][t[a]]).isdisjoint(d['g'][t[j]])
        ps[t[j]]=prob(rf(z,y,t[a]),z[t[j]])
        pv[t[j]]=prob(rf(r,y,t[a]),r[t[j]])
    scale=lr(log(ps)[:,None],y,t,c=1)
    A=scale.decision_function(log(ps)[:,None]);B=log(pv)
    return t,b,i,p,o,q,ps,pv,A,B,aligned,ss,vv,scale

def main():
    d=data();x=d['x'];y=d['y'];v=d['v']
    t,b,i,p,o,q,ps,pv,A,B,h,ss,vv,sc=setup(d)
    np.savez('latent.npz',p=p,o=o,q=q,ps=ps,pv=pv,A=A,B=B,h=h)
    mask=np.array(list(map(guard,v)))
    raw=dict(np.load('neural.npz'))
    raw.update(peak=1-np.exp(-p.max(1)/15),jerk=1-np.exp(-abs(np.diff(x[:,:,:2],axis=1)).max((1,2))/8),
               rf=ps,calibrated=expit(A),cameraRF=pv)
    late=np.c_[A,B]
    raw['add']=prob(lr(late,y,t),late)
    heads={}
    for n in ['residual','reliable','oacc']:
        z=correction(A,B,o,q,h,n)
        w=fitdelta(A,z,y,t)
        heads[n]=[0,w.tolist()]
        raw[n]=expit(A+z@w)
    scores={};thresholds={}
    for name,u in raw.items():
        scores[name],thresholds[name]=calc(y,u,b,mask if name in heads or name=='add' else None)
    for n,keys in [('sensor',['rf','tcn','peak','jerk']),('vision',['cameraRF','visual'])]:
        chosen=max(keys,key=lambda k:ap(y[b],scores[k][b,0]))
        scores[n]=scores[chosen]
        thresholds[n]=chosen
    report=dict(thresholds=thresholds,calibration={k:metrics(y[b],a[b]) for k,a in scores.items()},
                development={k:metrics(y[i],a[i]) for k,a in scores.items()},
                effects={k:effect(d,i,scores['sensor'],scores[k]) for k in ['oacc','reliable','add','residual','staged']})
    for n,r in report['development'].items():print(n,round(r['ap'],5),r['tp'],r['fp'],flush=True)
    print('selected',thresholds['sensor'],thresholds['vision'])
    Path('pilot.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    np.savez('scores.npz',**scores)
    m=dict(st=thresholds['calibrated'],ft=thresholds['oacc'],scale=affine(sc),head=heads['oacc'],s=pack(ss),v=pack(vv))
    raw=base64.encodebytes(gzip.compress(json.dumps(m,separators=(',',':')).encode(),mtime=0))
    Path('model.b64').write_bytes(raw)
    print(hashlib.sha256(raw).hexdigest(),len(raw))
    images=np.concatenate([np.load(n+'.npz')['jpg'] for n in names[2:]])
    np.savez('dev.npz',x=x[i],jpg=images,ps=scores['calibrated'][i,0],pf=np.where(mask[i],scores['oacc'][i,0],np.nan),y=y[i])
if __name__=='__main__':main()
