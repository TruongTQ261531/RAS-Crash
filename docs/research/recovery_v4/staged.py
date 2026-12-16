"""Development comparison of staged temporal fusion and aligned feature products."""
from fusion import *

def stage(s,v,t,y,seed):
    torch.manual_seed(seed)
    def branch(x):
        a=torch.tensor(np.clip((x-x[t].mean((0,1)))/(x[t].std((0,1))+1e-6),-8,8).transpose(0,2,1),dtype=torch.float32)
        stem=nn.Sequential(nn.Conv1d(x.shape[-1],16,3,padding=1),nn.BatchNorm1d(16),nn.GELU(),
            nn.Conv1d(16,16,3,padding=1),nn.BatchNorm1d(16),nn.GELU())
        pre=nn.Sequential(stem,nn.AdaptiveMaxPool1d(1),nn.Flatten(),nn.Linear(16,1))
        learn(pre,a,9)
        stem.eval()
        with torch.no_grad():return stem(a)
    def learn(model,a,epochs):
        opt=torch.optim.AdamW(model.parameters(),lr=.003)
        for _ in range(epochs):
            for i in torch.tensor(t)[torch.randperm(len(t))].split(64):
                opt.zero_grad()
                nn.functional.binary_cross_entropy_with_logits(model(a[i]).flatten(),torch.tensor(y[i],dtype=torch.float32)).backward()
                opt.step()
        model.eval()
    u,w=branch(s),branch(v)
    result={}
    for name in ['staged','product']:
        def join(a,b):return torch.cat([a,b,a*b],1) if name=='product' else torch.cat([a,b],1)
        h=nn.Sequential(nn.Conv1d(48 if name=='product' else 32,20,1),nn.GELU(),
                    nn.AdaptiveMaxPool1d(1),nn.Flatten(),nn.Linear(20,1))
        learn(h,join(u,w),8)
        with torch.no_grad():result[name]=h(join(u,w)).flatten().sigmoid().numpy().astype(float)
    return result

def run_stage():
    x,v,y,f,g=load()
    s,z,r=inputs(x,v)
    speed=np.round(np.linalg.norm(x[:,:,:2],axis=2,keepdims=True)*3.6)/3.6
    q=np.stack(list(map(telemetry,speed)))
    base=np.load(PREFIX+'base.npz')
    out={};cuts={}
    for k,t,b,i in folds(f,g):
        for tag,u in [('full',s),('scalar',q)]:
            seeds=[stage(u,v,t,y,h) for h in SEEDS]
            for n in ['staged','product']:
                for j,p in enumerate([d[n] for d in seeds]+[np.mean([d[n] for d in seeds],0)]):
                    name=tag+'_'+n+('' if j==3 else str(j))
                    threshold=cut(y[b],p[b])
                    cuts.setdefault(name,[]).append(threshold)
                    out.setdefault(name,np.full((len(y),2),np.nan))[i]=np.c_[p[i],p[i]>=threshold]
        print('fold',k,flush=True)
    report=dict(cuts=cuts,metrics={},comparisons={})
    def rows(p):return [(str(g[j])+'-'+str(j%3),int(y[j]),int(a)) for j,a in enumerate(p[:,1])]
    for name,p in out.items():
        m=metrics(y,*p.T)
        report['metrics'][name]=m
        if name[-1].isdigit():continue
        ref=base['sensor' if name.startswith('full') else 'dashboard']
        effect=paired_counts(rows(ref),rows(p));effect['sensitivity']=interval(y,f,ref,p)
        effect['delta_ap']=m['ap']-ap(y,ref[:,0])
        report['comparisons'][name]=effect
        print(name,m['ap'],m['tp'],m['fp'],flush=True)
    Path(PREFIX+'staged.json').write_text(json.dumps(report,indent=1,allow_nan=False)+'\n')
if __name__=='__main__':run_stage()
