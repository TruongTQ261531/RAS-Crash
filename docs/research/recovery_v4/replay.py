"""Offline R4 motion adapter. Single client, 21 paired simulator ticks."""
import time
START=time.perf_counter()
from motion import *
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import base64,gzip,hashlib,json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'recovery_v3'))
from reference_contract import probability

DIGEST='a6a40c9c5f986e50e77688bf9299453593252e350b44384f1fe4cee1e66776a4'
UNITS=['m/s','m/s','rad/s']

def score(trees,x):
    a=x.astype(np.float32)
    total=0.
    for tree in trees:
        j=0
        while tree[j][0]>=0:
            axis,cut,left,right,_=tree[j]
            j=left if float(a[axis])<=cut else right
        total+=tree[j][4]
    return probability(total/len(trees))

def read_weights(blob):
    if hashlib.sha256(blob).hexdigest()!=DIGEST:raise ValueError('weight mismatch')
    return json.loads(gzip.decompress(blob))

def clock(t):
    if not isinstance(t,list) or len(t)!=21 or any(type(k) is not int or not 0<=k<10**14 for k in t):return False
    return all(b-a==100 for a,b in zip(t,t[1:]))

class Replay:
    def __init__(self):
        data=base64.b64decode(Path(__file__).with_name('fold0.b64').read_bytes())
        self.model=read_weights(data)
        self.pool=ThreadPoolExecutor(1)
        self.job=None
        self.budget=.2

    def close(self):
        self.pool.shutdown(wait=True,cancel_futures=True)

    def visual(self,frames,s,ps):
        for x in frames:
            if type(x) is not bytes or not 4<len(x)<=40000 or not x.endswith(b'\xff\xd9'):raise ValueError()
            # Reject dimensions before allocating decoded image buffers.
            from PIL import Image
            from io import BytesIO
            with Image.open(BytesIO(x)) as im:
                if im.format!='JPEG' or im.size!=(128,72):raise ValueError()
        v=observe(map(decode,frames))
        c=agreement(s,v)
        if c[4]<.2 or c[5]<.03:return None
        pv=score(self.model['camera'],summarize(v[:,:11]))
        pr=np.clip([ps,pv],.001,.999)
        a,b=np.log(pr/(1-pr))
        z=np.r_[a,b,b*c[4],b*c[5],c[:4],b*c[1]]
        return probability(float(1/(1+np.exp(-np.clip(self.model['bias']+z@self.model['coef'],-50,50)))))

    def run(self,r):
        deadline=time.perf_counter()+self.budget
        m=self.model
        out=dict(event_id=None,model_version=m['version'],sha256=DIGEST,reason='invalid_sensor',status='unresolved',
                 sensor_score=None,provisional_alert=False,vision_invoked=False,fused_score=None)
        def emit():return json.dumps(out,allow_nan=False,separators=(',',':'))
        try:
            name=r['event_id']
            if not isinstance(name,str) or not name or len(name)>100 or not name.isprintable():return emit()
            out['event_id']=name
            if not clock(r['ms']) or r['units']!=UNITS:return emit()
            x=r['sensor']
            if not isinstance(x,list) or len(x)!=21 or any(not isinstance(q,list) or len(q)!=3 or
                    any(type(z) not in (int,float) or not abs(z)<1e5 for z in q) for q in x):return emit()
            s=telemetry(np.array(x,float))
            ps=score(m['sensor'],summarize(s))
        except (TypeError,ValueError,KeyError,OverflowError):return emit()
        alert=ps>=m['st']
        out.update(sensor_score=ps,provisional_alert=alert,status='provisional' if alert else 'unresolved')
        def fail(reason):
            out['reason']=reason
            return emit()
        frames=r.get('frames')
        if not isinstance(frames,list) or len(frames)!=21:return fail('missing_vision')
        if not clock(r.get('frame_ms')) or r['frame_ms']!=r['ms']:return fail('unaligned')
        if self.job is not None and not self.job.done():return fail('busy')
        try:
            out['vision_invoked']=True
            self.job=self.pool.submit(self.visual,frames,s,ps)
            p=self.job.result(timeout=max(0,deadline-time.perf_counter()))
            if time.perf_counter()>=deadline:return fail('timeout')
            if p is None:return fail('low_tracking_quality')
        except TimeoutError:return fail('timeout')
        except Exception:return fail('invalid_vision')
        out.update(fused_score=p,reason='fusion',status='confirmed' if p>=m['ft'] else ('unresolved' if alert else 'negative'))
        return emit()

def sample(d,i):
    ts=d['clock'].tolist()
    return dict(event_id=f'replay-{i}',units=UNITS,ms=ts,frame_ms=ts,sensor=d['x'][i].tolist(),frames=packets(d,i))

if __name__=='__main__':
    engine=Replay()
    try:
        if '--example' in sys.argv:
            r=sample(dict(np.load('family0.npz')),0)
            r['jpeg_b64']=[base64.b64encode(x).decode() for x in r.pop('frames')]
            print(json.dumps(r))
        else:
            for line in sys.stdin:
                try:
                    r=json.loads(line)
                    if isinstance(r,dict):
                        r.pop('frames',None)
                        if 'jpeg_b64' in r:
                            try:r['frames']=[base64.b64decode(x,validate=True) for x in r.pop('jpeg_b64')]
                            except (ValueError,TypeError):r['frames']=None
                    print(engine.run(r),flush=True)
                except (ValueError,RecursionError):print(engine.run({}),flush=True)
    finally:engine.close()
