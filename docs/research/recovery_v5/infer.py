"""Portable M1 research candidate. No arbitrary object loader."""
from features import *
import base64,gzip,hashlib,json
DIGEST='4bfe3e76c4b930ce3dd2468e015f333d4658188572b90bcb949abb0a86c77be6'
def logits(p):
    p=np.clip(p,.001,.999)
    return np.log(p/(1-p))
def sigmoid(x):return 1/(1+np.exp(-np.clip(x,-50,50)))
def dot(head,z):return head[0]+np.asarray(z)@head[1]
def score(forest,x):
    x=x.astype(np.float32);result=0.
    for nodes in forest:
        j=0
        while nodes[j][0]>=0:
            dim,threshold,left,right,_=nodes[j]
            j=left if float(x[dim])<=threshold else right
        result+=nodes[j][4]
    return result/len(forest)
def physical(o):
    return .15+.85*np.max(o[...,:3],axis=-1)
def reliability(q):
    return np.clip(q[...,0]*np.minimum(1,q[...,1]*4),0,1)
def correction(a,b,o,q,h,mode):
    # Nested ablation: same base change with no gate, visual reliability, or both gates.
    z=np.stack([b,a*b,b*np.abs(a)],axis=-1)
    w=np.ones_like(a)
    if mode!='residual':w=w*reliability(q)
    if mode in ('oacc','align','adaptive'):w=w*physical(o)
    if mode=='adaptive':z=np.concatenate([z,b[...,None]*o],axis=-1)
    if mode=='align':z=np.concatenate([z,h[...,:3],b[...,None]*h[...,:3]],axis=-1)
    return z*w[...,None]
class Engine:
    def __init__(self):
        raw=Path(__file__).with_name('model.b64').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=DIGEST:raise ValueError('weight integrity')
        self.m=json.loads(gzip.decompress(base64.b64decode(raw)))
        self.st=self.m['st'];self.ft=self.m['ft']
    def sensor(self,x,t):
        z,p,o=sense(np.asarray(x,float))
        a=dot(self.m['scale'],[logits(score(self.m['s'],z))])
        return float(sigmoid(a)),(a,p,o)
    def vision(self,images):return view(images)
    def fusion(self,state,v):
        if not guard(v):return None
        a,p,o=state
        b=logits(score(self.m['v'],visrow(v)))
        z=correction(a,b,o,tracking(v),None,'oacc')
        return float(sigmoid(a+dot(self.m['head'],z)))
