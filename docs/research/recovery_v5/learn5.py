from features import *
import json
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import average_precision_score as ap,roc_auc_score
from scipy.special import expit,logit
from sklearn.model_selection import GroupKFold
from pathlib import Path
for q in ('recovery_v3','v4'):
    p=Path(__file__).resolve().parent.parent/q
    if (p/'recovery_checks.py').exists():sys.path.insert(0,str(p));break
from recovery_checks import fixed_validation_threshold as boundary,within_stratum_derangement
from reference_contract import paired_counts
seeds=[1567,1568,1569]
def data():
    d=[dict(np.load(n+'.npz')) for n in names]
    a={k:np.concatenate([w[k] for w in d]) for k in ['x','g','f','t','j','hump']}
    if os.environ.get('MOUNT')=='tray':
        from slider import mounted
        a['x']=mounted(a['x'])[0]
    a['y']=(a['t']>0).astype(int)
    a['v']=np.concatenate([np.load(n+'.npy') for n in names])
    a['d']=np.repeat(np.arange(4),[len(w['g']) for w in d])
    return a
def rf(x,y,t):
    return RandomForestClassifier(n_estimators=112,min_samples_leaf=2,n_jobs=1,random_state=1567).fit(x[t],y[t])
def lr(x,y,t,c=.1):
    return make_pipeline(StandardScaler(),LogisticRegression(C=c,max_iter=500)).fit(x[t],y[t])
def prob(m,x):return m.predict_proba(x)[:,1]
def log(p):return logit(np.clip(p,.001,.999))
def evaluate(y,p,alarms):
    assert np.isfinite(p).all()
    pos=int(y.sum());neg=len(y)-pos
    tp=int(sum(alarms[y==1]));fp=int(sum(alarms[y==0]))
    bins=np.minimum((10*p).astype(int),9)
    return dict(n=len(y),positive=pos,negative=neg,tp=tp,fp=fp,recall=tp/pos if pos else None,
       fpr=fp/neg if neg else None,precision=tp/max(tp+fp,1),f1=2*tp/max(pos+tp+fp,1),
       ap=float(ap(y,p)) if min(pos,neg) else None,auc=float(roc_auc_score(y,p)) if min(pos,neg) else None,
       brier=float(((p-y)**2).mean()),loss=float(-np.log(np.clip(np.where(y,p,1-p),1e-10,1)).mean()),
       ece=float(sum(abs((p-y)[bins==k].sum()) for k in range(10))/len(y)))
def metrics(y,a):return evaluate(y,a[:,0],a[:,1].astype(int))
def calc(y,p,b,mask=None):
    h=boundary(y[b].tolist(),p[b].tolist())
    return np.c_[p,(p>=h) if mask is None else (p>=h)&mask],h
def effect(d,i,a,b):
    def rows(m):return [(str(d['g'][j])+'-'+str(d['j'][j]),int(d['y'][j]),int(m[j,1])) for j in i]
    r=paired_counts(rows(a),rows(b))
    r['delta_ap']=float(ap(d['y'][i],b[i,0])-ap(d['y'][i],a[i,0]))
    r['mean_delta_p']=float((b[i,0]-a[i,0]).mean())
    return r
def conv(x,y,t,seed):
    import torch
    from torch import nn
    torch.manual_seed(seed);torch.set_num_threads(1)
    a=torch.tensor(np.clip((x-x[t].mean((0,1)))/(x[t].std((0,1))+1e-5),-12,12).transpose(0,2,1),dtype=torch.float32)
    m=nn.Sequential(nn.Conv1d(a.shape[1],20,5,padding=2),nn.BatchNorm1d(20),nn.GELU(),
        nn.Conv1d(20,28,3,dilation=2,padding=2),nn.BatchNorm1d(28),nn.GELU(),
        nn.AdaptiveMaxPool1d(1),nn.Flatten(),nn.Dropout(.15),nn.Linear(28,1))
    opt=torch.optim.AdamW(m.parameters(),lr=.003)
    for _ in range(12):
        for j in torch.tensor(t)[torch.randperm(len(t))].split(64):
            opt.zero_grad();nn.functional.binary_cross_entropy_with_logits(m(a[j]).flatten(),torch.tensor(y[j],dtype=torch.float32)).backward();opt.step()
    m.eval()
    with torch.no_grad():return m(a).flatten().sigmoid().numpy().astype(float),m[:8](a).numpy().astype(float)
def network():
    d=data();y=d['y'];t=np.where(d['d']==0)[0]
    out={};x=d['x'];v=d['v']
    for a,seed in enumerate(seeds):
        u,hs=conv(x,y,t,seed);w,hv=conv(v,y,t,seed)
        out['tcn'+str(a)]=u;out['visual'+str(a)]=w
        h=np.c_[hs,hv]
        out['staged'+str(a)]=prob(lr(h,y,t),h)
        print(seed,flush=True)
    for k in ['tcn','visual','staged']:out[k]=np.mean([out[k+str(j)] for j in range(3)],0)
    np.savez('neural.npz',**out)
if __name__=='__main__':network()
