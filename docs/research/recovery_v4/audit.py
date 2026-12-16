"""Audit labels, frames and counterfactual groups. No fitted model."""
import numpy as np,cv2,json,hashlib,sys
from pathlib import Path
def digest(x):return hashlib.sha256(x).hexdigest()
def inspect(base):
    expected=[g for g in json.loads((base/'manifest.json').read_text()) if g['role']=='development']
    index=[];seen={};cross=0;seq=set();n=0
    for f in range(5):
        d=dict(np.load(base/f'family{f}.npz'))
        a=d['x'];y=d['t']>0
        assert np.array_equal(d['seed'],np.repeat([g['seed'] for g in expected if g['family']==f],3))
        assert np.array_equal(d['clock'],np.arange(21)*100)
        assert np.array_equal(y,d['impulse']>0) and a.shape==(180,21,3) and np.isfinite(a).all()
        assert len(d['ptr'])==len(y)*21+1
        for i,s in enumerate(d['seed']):
            s=int(s)
            for j in range(21*i,21*(i+1)):
                im=d['jpg'][d['ptr'][j]:d['ptr'][j+1]]
                assert cv2.imdecode(im,0).shape==(72,128)
                n+=1
                h=digest(im)
                if h in seen and seen[h]!=s:cross+=1
                seen[h]=s
            seq.add(digest(d['jpg'][d['ptr'][21*i]:d['ptr'][21*(i+1)]]))
        index.append(dict(family=f,n=len(y),impact=int(y.sum()),no_contact=int(sum(~y)),
            braking_negative=int(sum((a[~y,0,0]-a[~y,-1,0])>2)),mixed_triples=int(np.ptp(y.astype(int).reshape(-1,3),1).sum()),
            yaw_only_correct=int(sum((abs(a[:,:,2]).max(1)>1e-10)==y)),
            contact_ms=np.percentile(5*d['t'][y],[0,50,100]).tolist(),
            impulse_Ns=np.percentile(d['impulse'][y],[0,50,100]).tolist(),
            hashes={k:digest(v.tobytes()) for k,v in d.items()}))
    return dict(manifest=digest((base/'manifest.json').read_bytes()),families=index,unique_streams=len(seq),
                decoded=n,cross_group_exact_frame_repeats=cross)
if __name__=='__main__':
    result=inspect(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result,indent=1)+'\n')
    print(result['decoded'],result['unique_streams'],result['cross_group_exact_frame_repeats'])
    for r in result['families']:print({k:v for k,v in r.items() if k!='hashes'})
