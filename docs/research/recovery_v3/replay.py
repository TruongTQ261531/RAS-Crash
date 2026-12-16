"""Single-client CPU reference. No dispatch, no live camera inference."""
import time
START=time.perf_counter()
from concurrent.futures import ThreadPoolExecutor,TimeoutError
import gzip,json,io,math,hashlib,base64,sys
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from image_net import mobile,render,encode
from reference_contract import Event,ReferencePipeline

WEIGHTS='9a1004c54d4486efa332a6cc6c9177663984cc3e3e10a7186077af5465fdf9f1'
UNITS=['g','g','g','km/h']

def sig(head,x):
    t=head[0]+np.dot(head[1],x)
    return float(1/(1+np.exp(-np.clip(t,-40,40))))

def fuse(head,s,v):
    p=np.clip([s,v],.001,.999)
    return sig(head,np.log(p/(1-p)))

def forest(trees,values):
    a=np.asarray(values,dtype=float)
    delta=np.diff(a,axis=0)
    x=np.concatenate([a.mean(0),a.std(0),a.min(0),a.max(0),*np.percentile(a,[10,50,90],axis=0),
                      np.abs(delta).max(0),delta.std(0),a[-1]-a[0]]).astype(np.float32)
    total=0.
    for nodes in trees:
        k=0
        while nodes[k][0]>=0:
            j,cut,left,right,_=nodes[k]
            k=left if float(x[j])<=cut else right
        total+=nodes[k][4]
    return total/len(trees)

def number(x):
    return type(x) in (int,float) and math.isfinite(x) and abs(x)<1e12

class Replay:
    def __init__(self,reuse=True,deadline_ms=200):
        buf=Path('dev.json.gz').read_bytes()
        if hashlib.sha256(buf).hexdigest()!=WEIGHTS:raise ValueError('weight mismatch')
        m=json.loads(gzip.decompress(buf))
        if hashlib.sha256(Path('visual.onnx').read_bytes()).hexdigest()!=m['encoder']:raise ValueError('encoder mismatch')
        self.m=m
        self.net=mobile() if reuse else None
        self.executor=ThreadPoolExecutor(1)
        self.pending=None
        self.limit=deadline_ms/1000
        self.pipe=ReferencePipeline(lambda e:forest(m['forest'],e.sensor),self.timed,
            lambda a,b:fuse(m['fusion'],a,b),lambda e,s:True,m['sensor_cut'],m['fusion_cut'],
            tolerance_ms=0,max_image_bytes=1_000_000,max_samples=50,model_version=m['version'])
    def close(self):
        self.executor.shutdown(wait=True,cancel_futures=True)
    def visual(self,payload):
        if not payload.endswith(b'\xff\xd9'):raise ValueError('truncated')
        with Image.open(io.BytesIO(payload)) as im:
            if im.format!='JPEG' or im.size!=(1920,1080):raise ValueError('format')
        rgb=cv2.cvtColor(cv2.imdecode(np.frombuffer(payload,np.uint8),cv2.IMREAD_REDUCED_COLOR_2),cv2.COLOR_BGR2RGB)
        _,h=encode(self.net if self.net is not None else mobile(),render(rgb,True))
        return sig(self.m['visual'],h)
    def timed(self,payload):
        if self.pending is not None and not self.pending.done():raise TimeoutError('busy')
        if time.perf_counter()>=self.until:raise TimeoutError('deadline')
        self.pending=self.executor.submit(self.visual,payload)
        return self.pending.result(timeout=max(0,self.until-time.perf_counter()))
    def run(self,request):
        self.until=time.perf_counter()+self.limit
        e=None
        try:
            ts=request['timestamps_ms'];v=request['sensor'];name=request['event_id']
            if not isinstance(name,str) or not name or len(name)>128 or not name.isprintable():raise ValueError()
            if not isinstance(ts,list) or not isinstance(v,list) or not all(isinstance(row,list) for row in v):raise ValueError()
            if request['units']!=UNITS or len(ts)!=50 or len(v)!=50:raise ValueError()
            if not all(number(t) for t in ts) or any(b-a!=100 for a,b in zip(ts,ts[1:])):raise ValueError()
            if any(len(r)!=4 or not all(number(u) for u in r) or r[3]<0 for r in v):raise ValueError()
            image=request.get('image')
            t=request.get('image_timestamp_ms')
            e=Event(name,ts,v,image,t if number(t) else None)
        except (ValueError,TypeError,KeyError,OverflowError,IndexError):pass
        result=self.pipe.infer(e)
        if result['vision_invoked'] and time.perf_counter()>=self.until:
            result.update(fused_score=None,status='provisional_crash' if result['provisional_alert'] else 'unresolved',reason='timeout')
        result['model_sha256']=WEIGHTS
        return json.dumps(result,allow_nan=False,separators=(',',':'))

if __name__=='__main__':
    engine=Replay()
    try:
        for line in sys.stdin:
            try:
                r=json.loads(line)
                if isinstance(r,dict) and 'image_b64' in r:
                    try:r['image']=base64.b64decode(r.pop('image_b64'),validate=True)
                    except (ValueError,TypeError):r['image']=b''
                print(engine.run(r),flush=True)
            except (ValueError,RecursionError):print(json.dumps({'status':'unresolved','reason':'invalid_json'}),flush=True)
    finally:engine.close()
