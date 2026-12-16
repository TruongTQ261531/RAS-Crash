"""Development only. One calibration family, one held family, three fit families."""
from motion import *
import sys, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'recovery_v3'))
from recovery_checks import fixed_validation_threshold
from sklearn.metrics import average_precision_score as ap,roc_auc_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from scipy.special import expit,logit
import torch
from torch import nn
torch.set_num_threads(1)
PREFIX='noise_' if os.environ.get('STRESS')=='1' else ''
SEEDS=[1567,1568,1569]
def load():
    ds=[dict(np.load(f'family{f}.npz')) for f in range(5)]
    y=(np.concatenate([d['t'] for d in ds])>0).astype(int)
    x=np.concatenate([d['x'] for d in ds])
    v=np.concatenate([np.load(f'motion{f}.npy') for f in range(5)])
    if os.environ.get('STRESS')=='1':x=x+np.random.default_rng(491).normal(size=x.shape)*[.2,.2,.02]
    return x,v,y,np.repeat(np.arange(5),180),np.concatenate([d['seed'] for d in ds])

def net(x,y,t,seed):
    torch.manual_seed(seed)
    mean=x[t].mean((0,1));sd=x[t].std((0,1))+1e-6
    a=torch.tensor(np.clip((x-mean)/sd,-8,8).transpose(0,2,1),dtype=torch.float32)
    b=torch.tensor(y,dtype=torch.float32)
    m=nn.Sequential(nn.Conv1d(a.shape[1],24,3,padding=1),nn.BatchNorm1d(24),nn.GELU(),
        nn.Conv1d(24,32,3,dilation=2,padding=2),nn.BatchNorm1d(32),nn.GELU(),
        nn.AdaptiveMaxPool1d(1),nn.Flatten(),nn.Dropout(.15),nn.Linear(32,1))
    opt=torch.optim.AdamW(m.parameters(),lr=.002)
    for _ in range(14):
        for i in torch.tensor(t)[torch.randperm(len(t))].split(64):
            opt.zero_grad()
            nn.functional.binary_cross_entropy_with_logits(m(a[i]).flatten(),b[i]).backward()
            opt.step()
    m.eval()
    with torch.no_grad():p=m(a).flatten().sigmoid().numpy().astype(float)
    return p

def forest(x,y,t):
    m=RandomForestClassifier(n_estimators=160,max_features='sqrt',min_samples_leaf=2,n_jobs=1,random_state=1567)
    m.fit(x[t],y[t])
    return m,m.predict_proba(x)[:,1]

def inputs(x,v):
    s=np.stack(list(map(telemetry,x)))
    z=np.stack(list(map(summarize,s)))
    r=np.stack(list(map(summarize,v[:,:,:11])))
    return s,z,r

def cut(y,p):return fixed_validation_threshold(y.tolist(),p.tolist())
def metrics(y,p,a):
    assert np.isfinite(p).all()
    tp=int(a[y==1].sum());fp=int(a[y==0].sum());pos=int(y.sum());neg=len(y)-pos
    bins=np.minimum((p*10).astype(int),9)
    return dict(n=len(y),positive=pos,tp=tp,fp=fp,recall=tp/pos,fpr=fp/neg,precision=tp/max(1,tp+fp),
        f1=2*tp/(pos+tp+fp),ap=float(ap(y,p)),auc=float(roc_auc_score(y,p)),brier=float(((p-y)**2).mean()),
        ece=float(sum(abs((p-y)[bins==j].sum()) for j in range(10))/len(y)),
        loss=-float(np.log(np.clip(np.where(y,p,1-p),1e-10,1)).mean()))
def folds(f,g):
    for k in range(5):
        i=np.where(f==k)[0];v=np.where(f==(k+1)%5)[0];t=np.where((f!=k)&(f!=(k+1)%5))[0]
        assert len(set(g[t])&set(g[i]))==len(set(g[v])&set(g[i]))==len(set(g[t])&set(g[v]))==0
        yield k,t,v,i

def train():
    x,v,y,f,g=load()
    assert len(y)==900 and len(set(g))==300
    s,z,r=inputs(x,v)
    speed=np.round(np.linalg.norm(x[:,:,:2],axis=2,keepdims=True)*3.6)/3.6
    q=np.stack(list(map(telemetry,speed)))
    allscores={};config=[]
    for k,t,b,i in folds(f,g):
        scores={'peak':1-np.exp(-np.linalg.norm(s[:,:,3:5],axis=2).max(1)/10),
            'jerk':1-np.exp(-np.linalg.norm(s[:,:,6:8],axis=2).max(1)/100)}
        for name,a in [('rf',z),('visionRF',r),('dashRF',np.stack(list(map(summarize,q))))]:
            _,scores[name]=forest(a,y,t)
        for name,a in [('tcn',s),('vision',v),('dash',q),('early',np.concatenate([s,v[:,:,:11]],2))]:
            for j,seed in enumerate(SEEDS):scores[name+str(j)]=net(a,y,t,seed)
            scores[name]=np.mean([scores[name+str(j)] for j in range(3)],0)
        for name,keys in [('sensor',['peak','jerk','rf','tcn']),('camera',['visionRF','vision']),('dashboard',['dash','dashRF'])]:
            chosen=max(keys,key=lambda m:ap(y[b],scores[m][b]))
            scores[name]=scores[chosen]
            print(k,name,chosen,flush=True)
        cfg=dict(fold=k,thresholds={},selected={name:next(key for key in scores if scores[key] is scores[name]) for name in ['sensor','camera','dashboard']})
        for n,p in scores.items():
            threshold=cut(y[b],p[b])
            cfg['thresholds'][n]=threshold
            allscores.setdefault(n,np.full((len(y),2),np.nan))[i]=np.c_[p[i],p[i]>=threshold]
        np.savez(f'{PREFIX}scores{k}.npz',**scores)
        config.append(cfg)
    report=dict(folds=config,metrics={n:metrics(y,*p.T) for n,p in allscores.items()})
    Path(PREFIX+'base.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
    np.savez(PREFIX+'base.npz',**allscores)
    for n,r in report['metrics'].items():print(n,r['ap'],r['tp'],r['fp'])
if __name__=='__main__':train()
