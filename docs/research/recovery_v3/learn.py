"""Cross-fitted development scores. No reserved data."""
from audit import data
import json,sys,numpy as np
from pilot import features
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import average_precision_score as ap
from xgboost import XGBClassifier
from scipy.special import expit

CS=[.0001,.001,.01]
SENS=['peak','RF','XGB','CNN','dynamic']
def arrays(k):
    d=data()
    ix=d['valid']&(d['pos']<k)
    d={key:val[ix] for key,val in d.items()}
    d['g']=np.load('group.npy')[ix]
    d['f']=d['b']%4
    return d,ix

def splits(d):
    for fold in range(4):
        test=np.flatnonzero(d['f']==fold)
        train=np.flatnonzero(~np.isin(d['g'],d['g'][test]))
        inner=[]
        for f in range(4):
            if f==fold:continue
            v=train[d['f'][train]==f]
            t=train[~np.isin(d['g'][train],d['g'][v])]
            assert set(d['g'][t]).isdisjoint(d['g'][v])
            inner.append((t,v))
        assert sorted(np.concatenate([v for t,v in inner]))==list(train)
        assert set(d['g'][train]).isdisjoint(d['g'][test])
        yield fold,train,test,inner

def clean(x):
    x=x.copy()
    for a in x:
        good=np.flatnonzero(np.isfinite(a[:,3]))
        a[:,3]=np.interp(np.arange(50),good,a[good,3])
    return x

def dynamic(x):
    a=x[:,:3]
    m=np.linalg.norm(a[:,:2],axis=1)
    jerk=np.linalg.norm(np.diff(a,axis=0),axis=1)
    return np.r_[features(x),np.percentile(m,[50,90,98,100]),np.percentile(jerk,[50,90,98,100]),
                 np.sort(jerk)[-3:],np.argmax(m)/50,np.max(np.abs(a-np.median(a,axis=0)),axis=0),
                 [np.linalg.norm(a[i:]-a[:-i],axis=1).max() for i in (2,4,8)],
                 np.abs(np.diff(x[:,3])).sum()]

def linear(c):
    return make_pipeline(StandardScaler(),LogisticRegression(C=c,max_iter=500,tol=1e-5))

def cnn(x,y,t,v,seed=1567):
    import torch
    from torch import nn
    torch.set_num_threads(1)
    torch.manual_seed(seed)
    u=x[t].reshape(-1,4)
    a=torch.tensor(((x-u.mean(0))/(u.std(0)+1e-6)).transpose(0,2,1),dtype=torch.float32)
    b=torch.tensor(y,dtype=torch.float32)
    model=nn.Sequential(nn.Conv1d(4,24,5,padding=2),nn.BatchNorm1d(24),nn.ReLU(),
                        nn.Conv1d(24,32,3,padding=1),nn.BatchNorm1d(32),nn.ReLU(),
                        nn.AdaptiveMaxPool1d(1),nn.Flatten(),nn.Dropout(.15),nn.Linear(32,1))
    opt=torch.optim.AdamW(model.parameters(),lr=.003)
    loss=nn.BCEWithLogitsLoss(pos_weight=torch.tensor(2.))
    for _ in range(18):
        for ids in torch.as_tensor(t)[torch.randperm(len(t))].split(64):
            opt.zero_grad()
            loss(model(a[ids]).flatten(),b[ids]).backward()
            opt.step()
    model.eval()
    with torch.no_grad():return model(a[v]).flatten().sigmoid().numpy()

def sensor(x,y,t,v):
    f=np.stack(list(map(features,x)))
    z=np.stack(list(map(dynamic,x)))
    peak=np.max(np.linalg.norm(x[:,:,:2],axis=2),axis=1)[:,None]
    def xgb():
        return XGBClassifier(n_estimators=120,max_depth=3,learning_rate=.06,n_jobs=1,random_state=1567)
    models={'peak':(linear(1.),peak),'RF':(RandomForestClassifier(n_estimators=300,min_samples_leaf=2,
        max_features='sqrt',random_state=1567,n_jobs=1),f),'XGB':(xgb(),f),'dynamic':(xgb(),z)}
    scores={name:m.fit(a[t],y[t]).predict_proba(a[v])[:,1] for name,(m,a) in models.items()}
    scores['CNN']=cnn(x,y,t,v)
    return scores

def vision(d,ix):
    h=d['z']; l=d['lg']; q=d['q']
    result={'crop_logits':l[:,4],'crop_hidden':h[:,4],'box_logits':l[:,3],'box_hidden':h[:,3],
            'cue':q,'availability':(d['hashes'][:,4]!='')[:,None].astype(float)}
    net=np.concatenate([np.load('dino%d.npy'%b) for b in range(8)])[ix]
    for prefix,x in [('M',h[:,:4]),('D',net)]:
        for j,n in enumerate(['start','prior','impact','end']):result[prefix+n]=x[:,j]
        result[prefix+'mean']=x.mean(1)
        result[prefix+'diff']=np.diff(x,axis=1).reshape(len(x),-1)
        result[prefix+'time']=np.concatenate([x.mean(1),x[:,3]-x[:,0],x[:,2]-x[:,1]],1)
    return result

def run(k,mode):
    d,ix=arrays(k);y=d['y']
    if mode=='vision':heads=vision(d,ix)
    for fold,tr,te,inner in splits(d):
        scores={}
        for t,v in inner+[(tr,te)]:
            if mode=='sensor':
                res=sensor(clean(d['val']),y,t,v)
                assert d['hit'].all()
                p=np.stack(list(map(features,clean(d['peak']))))
                res['triggerRF']=RandomForestClassifier(n_estimators=300,min_samples_leaf=2,random_state=1567,
                    n_jobs=1).fit(p[t],y[t]).predict_proba(p[v])[:,1]
            else:
                res={name:np.stack([linear(c).fit(x[t],y[t]).predict_proba(x[v])[:,1] for c in CS],1)
                     for name,x in heads.items()}
            for name,a in res.items():
                if name not in scores:scores[name]=np.full((len(y),)+a.shape[1:],np.nan)
                scores[name][v]=a
        assert all(np.isfinite(a[np.r_[tr,te]]).all() for a in scores.values())
        np.savez(f'{mode}{k}_{fold}.npz',**scores)
        print(mode,k,fold,len(tr),len(te),flush=True)

if __name__=='__main__':
    for k in [96,32,64]:run(k,sys.argv[1])
