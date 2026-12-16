import numpy as np, json
from collections import Counter
from prepare_v3 import digest
from scipy.spatial.distance import pdist,squareform

def data():
    blocks=[dict(np.load(f'dev{b}.npz')) for b in range(8)]
    return {k:np.concatenate([x[k] for x in blocks]) for k in blocks[0]}

def audit(d):
    n=len(d['y'])
    assert n==768 and digest(sorted(d['e']))==json.load(open('split.json'))['development']['768']
    ties=set()
    counts=Counter()
    for key in ['fullhash','rounded','hashes']:
        seen={}
        for i,row in enumerate(d[key]):
            for value in np.atleast_1d(row):
                if value and value in seen and seen[value]!=i:
                    ties.add((seen[value],i));counts[key]+=1
                if value:seen[value]=i
    ds=[(i,int(h)) for i,row in enumerate(d['dh']) for h,s in zip(row,d['hashes'][i]) if s]
    for k,(i,a) in enumerate(ds):
        for j,b in ds[k+1:]:
            if i!=j and (a^b).bit_count()<=4:
                ties.add((i,j));counts['near_frame']+=1
    # Near-identical aligned final traces within per-channel absolute tolerances.
    v=np.where(d['valid'])[0]
    vals=d['val'][v].copy()
    for x in vals:
        good=np.flatnonzero(np.isfinite(x[:,3]))
        x[:,3]=np.interp(np.arange(50),good,x[good,3])
    dist=pdist((vals/[.03,.03,.03,1.5]).reshape(len(v),-1),'chebyshev')
    for i,j in zip(*np.where(np.triu(squareform(dist)<=1,1))):
        ties.add((v[i],v[j])); counts['near_window']+=1
    groups=np.arange(n)
    for i,j in sorted(ties):groups[groups==groups[j]]=groups[i]
    # Keep all eligible events. Purge every linked training event at each split.
    np.save('group.npy',groups)
    y=d['y'];mask=d['valid']
    return dict(selected=n,grid=int(d['grid'].sum()),regular_trace=int(d['regular'].sum()),
        counts=[dict(label=i,selected=int(sum(y==i)),valid=int(sum(mask&(y==i))),
            reaction=int(sum((d['hashes'][:,4]!='')&(y==i))),sensor_endpoint=int(sum(d['hit']&(y==i)))) for i in [0,1]],
        missing_regular=(~np.isfinite(d['val'][d['grid']])).sum((0,1)).tolist(),
        frames=len(ds), ties=dict(counts), components=len(set(groups)),
        cross_block_pairs=sum(int(d['b'][i]!=d['b'][j]) for i,j in ties),
        valid_digest=digest(sorted(d['e'][mask])),
        blocks=[[int(sum((d['b']==b)&mask&(y==i))) for i in (0,1)] for b in range(8)])

if __name__=='__main__':
    report=json.dumps(audit(data()),indent=2)
    print(report)
    open('audit.json','w').write(report+'\n')
