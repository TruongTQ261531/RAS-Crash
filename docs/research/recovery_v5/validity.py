"""Shortcut, physical and transfer checks on development only."""
from learn5 import *
import hashlib,csv
import evaluate5 as e
def main():
    assert not os.getenv('MOUNT')
    d=e.d=data();x=d['x'];y=d['y'];dom=d['d'];g=d['g']
    t,b,i=[np.flatnonzero(mask) for mask in (dom==0,dom==1,dom>1)]
    result={}
    assert len(set(hashlib.sha256(q.tobytes()).digest() for q in x))==len(x)
    for domain in [2,3]:
        j=i[dom[i]==domain];pos=j[y[j]==1];neg=j[y[j]==0]
        pp=np.linalg.norm(x[:,:,0:2],axis=2).max(1)
        result['AB'[domain-2]]=dict(pos_groups=len(set(g[pos])),neg_groups=len(set(g[neg])),
              late_100ms=int(sum(d['t'][pos]>380)),contact_quantiles=np.percentile(pp[pos],[0,10,50,90,100]).tolist(),
              braking_quantiles=np.percentile(pp[neg],[0,10,50,90,100]).tolist())
    first=np.vstack([np.stack([decode(w[0]).reshape(18,4,32,4).mean((1,3)).ravel() for w in np.load(n+'.npz')['jpg']]) for n in names])
    assert d['t'][y==1].min()>40
    for k,z in {'initial_pixels':first,'100ms_pixels':d['v'][:,0,11:],'last_pixels':d['v'][:,-1,11:],
                'first200ms':x[:,:21].reshape(len(y),-1),'prohibited_metadata':np.c_[d['j'],d['f'],d['hump']]}.items():
        p=prob(rf(z,y,t),z)
        a,h=calc(y,p,b)
        result[k]=metrics(y[i],a[i])
    scores=np.load('challengers.npz')
    result['variant_counts']=[int(y[i][d['j'][i]==u].sum()) for u in range(4)]
    result['late_tp']={k:int(scores[k][i,1][d['t'][i]>380].sum()) for k in ['sensor','oacc','local']}
    # Symmetry, contact and impulse response on isolated equal-mass bodies.
    from simulate import engines
    for name in 'AB':
        def collision(gap):
            u=np.array([[0.,0.,0.,10.,0.,0.],[4.4+gap,0.,0.,5.,0.,0.]])
            step=engines(name,[1500.,1500.],u)
            inp=[]
            for k in range(100):
                u,imp=step([(0.,0.,0.)]*2)
                inp.append(imp)
                assert abs(u[:,3].sum()-15.)<1e-6
            return u,np.array(inp)
        a,h=collision(1.);z,n=collision(5.)
        assert n.sum()==0 and abs(np.flatnonzero(h>0)[0]-40)<=2 and abs(h.sum()-1500*(10-a[0,3]))<1e-4
        assert np.sum(a[:,3]**2)<=125.0001
        result['solver'+name]=dict(first_interval=int(np.flatnonzero(h>0)[0]),impulse_ns=float(h.sum()),velocities=a[:,3].tolist())
    # Cluster all seven recurrent views in the same resampled encounter.
    W=e.boot(i);u=np.load('stress_scores.npz');z=np.stack([u[k] for k in u.files])
    vv=z[:,:,:,1].mean(0)
    result['robust_average']={}
    for j,k in enumerate(['union','rescue','augmented','local']):
        result['robust_average'][k]=dict(recall=float(vv[j,y[i]==1].mean()),fpr=float(vv[j,y[i]==0].mean()))
    delta=(W@(y[i]*(vv[1]-vv[0])))/(W@y[i])
    result['robust_average']['delta_95']=np.percentile(delta,[2.5,97.5]).tolist()
    sub=[]
    for j,k in enumerate(['union','rescue','augmented','local']):
        for l,cond in enumerate(u.files):
            for label,a in [('all',np.ones(len(i),bool)),('A',dom[i]==2),('B',dom[i]==3)]+[(str(q)+str(f),(dom[i]==q)&(d['f'][i]==f)) for q in [2,3] for f in range(4)]:
                sub.append(dict(model=k,condition=cond,domain=label,**metrics(y[i][a],z[l,j,a])))
    e.write('m5_metrics',sub)
    Path('validity.json').write_text(json.dumps(result,indent=1)+'\n')
if __name__=='__main__':main()
