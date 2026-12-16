from pathlib import Path
import numpy as np, cv2, json,hashlib
from split import rows
FILES=['TRAINA','CALA','DEVELOPMENTA','DEVELOPMENTB']
def digest(x):return hashlib.sha256(x).hexdigest()
def audit():
    seen=set();vid=set();outputs={}
    for name in FILES:
        d=dict(np.load(name+'.npz'));g=d['g'];x=d['x'];j=d['jpg'];y=d['t']>0
        assert np.array_equal(g,np.repeat([e for a,b,e,f in rows() if b+a==name],4))
        assert not seen.intersection(g) and len(set(g))*4==len(x)
        seen.update(g)
        assert np.all(d['imp']>=0) and np.array_equal(y,d['imp']>0) and (d['t'][y]>1).all()
        assert np.isfinite(x).all() and x.shape[1:]==(201,4)
        for frames in j:
            k=digest(b''.join(frames))
            assert k not in vid and len(frames)==21
            vid.add(k)
            for frame in frames:assert cv2.imdecode(np.frombuffer(frame,np.uint8),0).shape==(72,128)
        r=dict(rows=len(x),groups=len(set(g)),contacts=int(sum(y)),mixed_groups=int(np.ptp(y.astype(int).reshape(-1,4),1).sum()),families=[],
            time_ms=np.percentile(5*d['t'][y],[0,50,100]).tolist(),impulse_ns=np.percentile(d['imp'][y],[0,50,100]).tolist(),
            braking_noncontacts=int(sum((x[:,:,0].min(1)<=-4.413)&~y)),hump_noncontacts=int(sum(d['hump']&~y)),
            exactzero_yaw=int(sum(np.abs(x[:,:,3]).max(1)<1e-10)),hashes={k:digest(a.tobytes()) for k,a in d.items()})
        for f in range(4):
            sub=y[d['f']==f];r['families'].append([int(sum(sub)),int(sum(~sub))])
        outputs[name]=r
        print(name,{k:v for k,v in r.items() if k!='hashes'})
    result=dict(sha256=digest(Path('groups.csv').read_bytes()),generator=digest(Path('simulate.py').read_bytes()),
        unique_videos=len(vid),frames=21*len(vid),groups=len(seen),parts=outputs)
    Path('DATA_PROVENANCE.json').write_text(json.dumps(result,indent=1)+'\n')
if __name__=='__main__':audit()
