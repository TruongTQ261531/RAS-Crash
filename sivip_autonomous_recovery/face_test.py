from faces import *
import io,pandas as pd
from urllib.request import Request,urlopen
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
root=Path('/workspace/scratch/facestudy')
root.mkdir(exist_ok=True,mode=0o700)
meta=json.load(open('face_inputs.json'))
def load(row):
    a=root/row['sha']
    if not a.exists():
        url='https://raw.githubusercontent.com/ansfl/MAGF-ID/4db09264c293d72406af65f0851509bd34dc2f2e/'+quote(row['path'])
        with urlopen(Request(url,headers={'Range':'bytes=530000-759999'}),timeout=60) as response:
            assert response.status==206 and response.headers['Content-Range']==f"bytes 530000-759999/{row['size']}",(response.status,response.headers['Content-Range'])
            data=response.read(230001)
            assert len(data)==230000
            with a.open('xb') as f:f.write(data)
    data=a.read_bytes()
    v=np.loadtxt(io.BytesIO(b'\n'.join(data.splitlines()[1:-1])),delimiter=',')
    assert v.shape[1]==8 and np.isfinite(v).all()
    return v,hashlib.sha256(data).hexdigest()
def run():
    res=[]
    for k,r in meta.items():
        with ThreadPoolExecutor(4) as pool:results=list(pool.map(load,r['files']))
        streams=[v for v,_ in results]
        t0=streams[0][0,1]
        for v in streams:
            v[:,1]=(v[:,1]-t0+2**31)%2**32-2**31
            assert np.all(np.diff(v[:,1])==8333)
        t=streams[0][:,1]
        for v in streams[1:]:t=np.intersect1d(t,v[:,1])
        assert np.ptp(t)>8e6
        z=np.stack([v[np.searchsorted(v[:,1],t)] for v in streams],1)
        result=score(z[:,:,2:5],r['c'],z[:,:,7])
        ok=bool(.7<=result['upper']<=1.3 and .7<=result['registered']<=1.3 and abs(result['lower'])<=.3 and min(result['gain'],result['agreement'])>0)
        res.append(dict(key=k,platform=r['platform'],c=r['c'],scenario=r['scenario'],matched=ok,**result))
        print(res[-1],flush=True)
        Path(f'logs/slice_{k}.json').write_text(json.dumps({a['sha']:v for a,(_,v) in zip(r['files'],results)},indent=2))
        np.savez_compressed(f'faces/{k}.npz',acc=z[:,:,2:5],gyro_z=z[:,:,7],ticks=t)
    df=pd.DataFrame(res)
    df.to_csv('faces/results.csv',index=False)
    passed=bool(df.matched.sum()>=5 and df.groupby('platform').matched.sum().min()>=2 and df.gain.median()>=.4 and df.abs_gain.median()>=.025 and df.agreement.median()>=.3)
    Path('faces/decision.json').write_text(json.dumps(dict(passed=passed,records=int(df.matched.sum()),gain=df.gain.median(),absolute=df.abs_gain.median(),agreement=df.agreement.median()),indent=2))
if __name__=='__main__':run()
