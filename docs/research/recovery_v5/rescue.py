"""M4 and M5. Keep all alarms from the corresponding sensor reference."""
from robustfit import *
from transfer import union
import evaluate5 as e

def feat(a,r,h):return np.c_[a,r,h,h[:,:3]*a[:,None]]
def report(stage,condition,arm,ref,a,z):
    r=e.compare(e.i,arm,ref,a,z)
    rows.append(dict(stage=stage,condition=condition,**r))
    if ref in ('sensor','union','augmented'):print(condition,arm,ref,r['sensor_tp'],r['candidate_tp'],r['sensor_fp'],r['candidate_fp'],flush=True)

def control(m,p,a,source,mt,seed):
    j,k=e.derange(seed)
    assert np.array_equal(j,e.i)
    h=np.stack(list(map(sync,p[j],d['v'][k])))
    r=prob(m,feat(a[j],B[k],h))
    ctrl=source.copy()
    ctrl[j]=np.c_[r,r>=mt]
    return ctrl

def original():
    a=dict(np.load('challengers.npz'));A,p=L['A'],L['p']
    t=np.flatnonzero(d['d']==0)
    x=feat(A,B,L['h']);m=lr(x,e.y,t)
    assert np.allclose(prob(m,x),a['local'][:,0])
    ss=union(*[a[k] for k in ['sensor','peak','jerk','tcn']])
    report('M4','clean','union','sensor',a['sensor'],ss)
    for label,anchor in [('sensor',a['sensor']),('union',ss),('learned',union(a['sensor'],a['tcn']))]:
        z=union(anchor,a['local'])
        report('M4','clean',label+'+local',label,anchor,z)
        if label=='sensor':report('M4','clean','RF+local','strongUnion',ss,z)
        for ref in ['add','residual','reliable','oacc','vision']:
            report('M4','clean',label+'+local',label+'+'+ref,union(anchor,a[ref]),z)
        for seed in seeds:
            ctrl=control(m,p,A,a['local'],json.loads(Path('thresholds.json').read_text())['local'],seed)
            report('M4','clean',label+'+local','control'+str(seed),union(anchor,ctrl),z)
    e.write('m4',rows)

def augmented():
    w=np.load('robust.npz')
    A,p,h,s=[w[k] for k in ['A','p','h','s']]
    N=len(e.y);K=len(conditions)
    R=np.tile(B,K);y=np.tile(e.y,K)
    dom=np.tile(d['d'],K);t,b=[np.flatnonzero(dom==u) for u in [0,1]]
    x=feat(A,R,h);m=lr(x,y,t);late=np.c_[A,R]
    ss,st=calc(y,s,b);mm,mt=calc(y,prob(m,x),b);add,at=calc(y,prob(lr(late,y,t),late),b)
    print('cutoffs',st,mt,at,flush=True)
    tr=np.arange(960);raw=d['x'];th=json.loads(Path('pilot.json').read_text())['thresholds']
    forest=rf(np.stack([sense(u)[0] for u in raw[tr]]),e.y,tr)
    orig=np.load('scores.npz')
    inp=np.concatenate([raw[:1280]]+[distort(raw[e.i],name) for name in conditions])
    pred=np.mean([conv(inp,np.r_[e.y[:1280],np.tile(e.y[e.i],K)],tr,k)[0] for k in seeds],0)
    assert np.allclose(pred[:N],orig['tcn'][:,0],atol=1e-6)
    full={}
    for l,condition in enumerate(conditions):
        idx=np.arange(N)+N*l;jj=e.i
        obs=distort(raw[jj],condition)
        r=pred[jj+l*len(jj)]
        z1=prob(forest,np.stack([sense(u)[0] for u in obs]))
        z2=1-np.exp(-p[idx[jj]].max(1)/15)
        z3=1-np.exp(-abs(np.diff(obs[:,:,:2],axis=1)).max((1,2))/8)
        competitors=[]
        for key,u in zip(['rf','peak','jerk','tcn'],[z1,z2,z3,r]):
            z=orig[key].copy();z[jj]=np.c_[u,u>=th[key]]
            if l==0:assert np.allclose(z,orig[key],atol=1e-6)
            competitors.append(z)
        a=ss[idx];f=mm[idx];base=union(a,*competitors);res=union(base,f)
        for name,ref,u,v in [('augmented','sensor',competitors[0],a),('local','augmented',a,f),('local','late',add[idx],f),('local','union',base,f),('rescue','union',base,res),('rescue','union+late',union(base,add[idx]),res)]:
            report('M5',condition,name,ref,u,v)
        learned=union(a,competitors[0],competitors[3])
        with_local=union(learned,f)
        report('M5',condition,'learned+local','learned',learned,with_local)
        report('M5',condition,'learned+local','learned+late',union(learned,add[idx]),with_local)
        for seed in seeds:
            ctrl=control(m,p[idx],A[idx],f,mt,seed)
            report('M5',condition,'learned+local','control'+str(seed),union(learned,ctrl),with_local)
            report('M5',condition,'local','control'+str(seed),ctrl,f)
            report('M5',condition,'rescue','control'+str(seed),union(base,ctrl),res)
        full[condition]=np.stack([base[jj],res[jj],a[jj],f[jj]])
    np.savez('stress_scores.npz',**full)
    e.write('m5',rows)
if __name__=='__main__':
    rows=[];e.d=d=data();e.y=d['y'];e.i=np.flatnonzero(d['d']>=2)
    e.panel=os.environ.get('MOUNT','rigid')
    L=np.load('latent.npz');B=L['B']
    if '--robust' in sys.argv:augmented()
    else:original()
