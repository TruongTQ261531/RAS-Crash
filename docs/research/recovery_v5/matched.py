"""M6. Offline oracle knows the stressor for every arm. No DEV threshold fitting."""
from rescue import *
import rescue as r
def matched():
    r.d=e.d=d=data();e.panel=os.environ.get('MOUNT','rigid')
    y=e.y=d['y'];N=len(y);K=len(conditions)
    t,b,i=[np.flatnonzero(m) for m in (d['d']==0,d['d']==1,d['d']>=2)]
    e.i=i
    r.B=B=np.load('latent.npz')['B']
    w=dict(np.load('robust.npz'))
    H=w['h'];A=w['A'];Y=np.tile(y,K)
    X=feat(A,np.tile(B,K),H)
    dom=np.tile(d['d'],K);T=np.flatnonzero(dom==0)
    shared=lr(X,Y,T)
    shared_scores,sh=calc(Y,prob(shared,X),np.flatnonzero(dom==1))
    clean=rf(np.stack([sense(u)[0] for u in d['x'][t]]),y,t)
    zz=[np.concatenate([distort(d['x'][j],name,k) for j,k in zip((t,b,i),(732,733,731))]) for name in conditions]
    tc=np.mean([conv(np.concatenate(zz),Y,t,seed)[0] for seed in seeds],0)
    assert np.allclose(tc[:N],np.load('scores.npz')['tcn'][:,0],atol=1e-6)
    detail=[];pairs=[]
    for l,name in enumerate(conditions):
        idx=np.arange(N)+l*N;x=zz[l];h=H[idx];p=w['p'][idx]
        z=np.stack([sense(u)[0] for u in x])
        s=prob(rf(z,y,t),z)
        for a,j in GroupKFold(4).split(z[t],y[t],d['g'][t]):
            s[t[j]]=prob(rf(z,y,t[a]),z[t[j]])
        u=log(s)[:,None];aa=lr(u,y,t,c=1).decision_function(u)
        physical_scores={'peak':1-np.exp(-p.max(1)/15),'jerk':1-np.exp(-abs(np.diff(x[:,:,:2],axis=1)).max((1,2))/8)}
        base={'specialist':s,'augmented':w['s'][idx],'rf':prob(clean,z),'temporal':tc[idx],**physical_scores}
        allcuts={k:calc(y,v,b) for k,v in base.items()}
        def keep(a):return not np.any(a[b,1][y[b]==0])
        selected=[v for v,cut in allcuts.values() if keep(v)]
        if not selected:raise ValueError('no calibration-safe comparator')
        anchor=union(*selected)
        allcuts['anchor']=(anchor,None)
        F=feat(aa,B,h);model=lr(F,y,t)
        late=np.c_[aa,B]
        matched_scores,th=calc(y,prob(model,F),b)
        add,ah=calc(y,prob(lr(late,y,t),late),b)
        allcuts.update(shared=(shared_scores[idx],sh),matched=(matched_scores,th),late=(add,ah))
        for k,fn,a,cut in [('shared',shared,A[idx],sh),('matched',model,aa,th)]:
            current=union(anchor,allcuts[k][0])
            allcuts[k+'Rescue']=(current,None)
            def record(ref,v):
                pairs.append(dict(condition=name,**e.compare(i,k,ref,v,current)))
            record('anchor',anchor)
            record('anchor+late',union(anchor,add))
            for seed in seeds:
                ctrl=control(fn,p,a,allcuts[k][0],cut,seed)
                record('control'+str(seed),union(anchor,ctrl))
        for k,(v,cut) in allcuts.items():
            for sub,j in [('CAL',b),('dev',i),('A',i[d['d'][i]==2]),('B',i[d['d'][i]==3])]:
                detail.append(dict(panel=e.panel,condition=name,model=k,subset=sub,threshold=cut,
                       in_anchor=k in base and keep(v),**metrics(y[j],v[j])))
        print(e.panel,name,[(k,int(v[i,1]@y[i]),int(v[i,1]@(1-y[i]))) for k,(v,_) in allcuts.items() if k in ['anchor','sharedRescue','matchedRescue']],flush=True)
    e.write('matched_metrics',detail);e.write('matched_pairs',pairs)
if __name__=='__main__':matched()
