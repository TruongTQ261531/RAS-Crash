from challenge5 import *
import challenge5 as c
from collections import defaultdict
def balanced(u):
    yy=y[b]
    def key(th):
        z=u[b]>=th
        r=z[yy==1].mean()
        return r>=.9,r-z[yy==0].mean(),r,th
    return max(np.unique(u[b]),key=key)
def boot(j):
    rng=np.random.default_rng(712)
    samples=[]
    for dom in [2,3]:
        g=d['g'][j][d['d'][j]==dom]
        _,m=np.unique(g,return_inverse=True)
        n=m.max()+1
        samples.append(rng.multinomial(n,np.ones(n)/n,500)[:,m])
    assert np.all(np.diff(d['d'][j])>=0)
    return np.hstack(samples)
def bootstat(j,a,W):
    p=a[j,0];k=a[j,1];yy=y[j]
    ix=np.argsort(-p);end=np.flatnonzero(np.r_[np.diff(p[ix])!=0,True])
    allw=W[:,ix].cumsum(1)[:,end]
    tp=(W[:,ix]*yy[ix]).cumsum(1)[:,end]
    aa=(np.diff(tp,axis=1,prepend=0)*tp/np.maximum(1,allw)).sum(1)/tp[:,-1]
    return np.stack([W@(yy*k)/(W@yy),W@((1-yy)*k)/(W@(1-yy)),aa,W@p/W.sum(1)],1)
def compare(j,n,ref,u,z):
    r=effect(d,j,u,z)
    w=boot(j)
    a=bootstat(j,z,w)-bootstat(j,u,w)
    for k,v in enumerate(['recall','fpr','ap','prob']):
        for suffix,h in zip(['lo','hi','upper95'],[2.5,97.5,95]):r[v+'_'+suffix]=np.percentile(a[:,k],h)
    r.update({k+'_'+key:val for k,l in [('ref',u),('model',z)] for key,val in metrics(y[j],l[j]).items() if key in ['ap','ece','brier','recall','fpr','loss']})
    r['mean_abs_delta_p']=np.abs(u[j,0]-z[j,0]).mean()
    return dict(panel=panel,model=n,reference=ref,excluded=len(i)-len(j),groups=len(set(d['g'][j])),**r)
def derange(seed):
    # Permute within class/domain/family/road. Forbid even distinct siblings.
    bins=defaultdict(list)
    for j in i:bins[y[j],d['d'][j],d['f'][j],d['hump'][j]].append(j)
    rng=np.random.default_rng(seed);mapping={}
    for z in bins.values():
        g=d['g'][z]
        gs,counts=np.unique(g,return_counts=True)
        if max(counts)*2>len(z):continue
        order=np.hstack([rng.permutation(np.array(z)[g==u]) for u in rng.permutation(gs)])
        off=rng.integers(max(counts),len(z)-max(counts)+1)
        mapping.update(zip(order,np.roll(order,off)))
    j=np.array(sorted(mapping));k=np.array([mapping[l] for l in j])
    assert set(j)==set(k) and np.all(d['g'][j]!=d['g'][k])
    for h in ['y','d','f','hump']:assert np.array_equal(d[h][j],d[h][k])
    return j,k
def shifted(s):
    # Shift the observed camera descriptor stream, wrapping to keep its marginal.
    v=np.roll(c.v[i],s,axis=1)
    r=np.stack(list(map(visrow,c.v)))
    m=rf(r,y,c.t)
    assert np.allclose(log(prob(m,r))[i],c.B[i])
    return i,v,log(prob(m,np.stack(list(map(visrow,v)))))
def write(name,rows):
    with open(name+'.csv','w') as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
if __name__=='__main__':
    panel=os.environ.get('MOUNT','rigid')
    d,heads,scores,th=run(True);i,b,y=c.i,c.b,c.y
    th.update(json.loads(Path('pilot.json').read_text())['thresholds'])
    alt={}
    rows=[];pairs=[]
    weak=physical(c.o)==1
    slices={'dev':i,'cal':b,'support_flag':i[weak[i]],'other':i[~weak[i]]}
    for u,label in [(2,'A'),(3,'B')]:
        jj=np.flatnonzero(d['d']==u)
        slices[label]=jj
        for f in range(4):slices[label+str(f)]=jj[d['f'][jj]==f]
    for n,a in scores.items():
        h=balanced(a[:,0]);alt[n]=np.c_[a[:,0],a[:,0]>=h]
        assert all(map(guard,c.v[i])) if n=='oacc' else True
        for op,z,cut in [('primary',a,th[n]),('sensitivity',alt[n],h)]:
            for name,j in slices.items():
                if not len(j) or (op=='sensitivity' and name not in ['dev','cal','A','B']):continue
                rows.append(dict(panel=panel,model=n,rule=op,threshold=cut,subset=name,groups=len(set(d['g'][j])),
                    **metrics(y[j],z[j])))
    for n in list(heads)+['add','reliable','residual','staged','vision','tcn','peak']:
        pairs.append(compare(i,n,'sensor',scores['sensor'],scores[n]))
        pairs.append(compare(i,n,'sensitivity_sensor',alt['sensor'],alt[n]))
        if n in heads:
            for ref in ['reliable','residual','add','vision','staged']+(['crossHard' if 'Hard' in n else 'cross'] if n.startswith('matched') else []):
                pairs.append(compare(i,n,ref,scores[ref],scores[n]))
    for control in seeds+[-3,3]:
        if control in seeds:
            j,k=derange(control);v,r=c.v[k],c.B[k]
        else:j,v,r=shifted(control)
        q,h=pieces(v,c.p[j])
        assert all(map(guard,v))
        for n,fn in heads.items():
            u=fn(c.A[j],r,c.o[j],q,h,v)
            z=scores[n].copy()
            z[j]=np.c_[u,u>=th[n]]
            pairs.append(compare(j,n,'control'+str(control),z,scores[n]))
    write('details',rows);write('effects',pairs)
