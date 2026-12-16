"""Selected development entries only. All caches private."""
import csv, zipfile, json, numpy as np, cv2
from concurrent.futures import ThreadPoolExecutor
from prepare_v3 import layout, freeze, digest
from image_net import render,mobile,encode
from pilot import CHANNELS,fingerprint

NAMES=['Start','Prior','Impact','End','Reaction']

def records():
    _,chosen=layout()
    labels={}
    with open('original.csv',encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            e=row['Event_ID']
            if e in chosen:
                assert e not in labels
                labels[e]=int({'Crash':1,'Near-Crash':0}[row['Event_type']]),float(row['Event_end'])
    assert labels.keys()==chosen.keys()
    return [(e,*v,*labels[e]) for e,v in chosen.items()]

def raw(sig,info,end):
    trace=json.loads(sig.read(info))
    win=[p for p in trace if end-5000<p['TimeStamp']<=end]
    clock=np.array([p['TimeStamp'] for p in trace])
    assert end==int(end)
    return trace,win,clock

def block(b):
    net=mobile()
    result=[]
    with zipfile.ZipFile('frames.zip') as frames,zipfile.ZipFile('signals.zip') as signals:
        for e,group,pos,info,traceinfo,y,end in selected:
            if b!=group:continue
            trace,win,t=raw(signals,traceinfo,end)
            grid=np.array_equal([p['TimeStamp'] for p in win],end+np.arange(-4900,1,100))
            vals=np.array([[p[c] for c in CHANNELS] for p in win],float) if grid else np.full((50,4),np.nan)
            usable=grid and np.isfinite(vals[:,:3]).all() and np.isfinite(vals[:,3]).any()
            cl=np.diff(t)
            peak=np.zeros_like(vals)
            hits=[]
            for k in range(49,len(trace)):
                if t[k]>end:break
                cand=trace[k-49:k+1]
                if t[k]-t[k-49]==4900 and np.all(cl[k-49:k]==100):
                    a=np.array([[p[c] for c in CHANNELS] for p in cand],float)
                    if np.isfinite(a[:,:3]).all() and np.isfinite(a[:,3]).any():
                        hits.append((np.linalg.norm(a[-1,:2]),a))
            if hits:peak=max(hits,key=lambda x:x[0])[1]
            full=np.array([[p[c] for c in CHANNELS] for p in trace],float)
            hashes=[]; dh=[]; z=[]; lg=[]; quality=[]; pixels=[]
            for name in NAMES:
                key=info.filename.replace('End.jpg',name+'.jpg')
                if key not in frames.NameToInfo:
                    assert name=='Reaction'
                    hashes.append('');dh.append(0);continue
                jpeg=frames.read(key)
                rgb=cv2.cvtColor(cv2.imdecode(np.frombuffer(jpeg,np.uint8),cv2.IMREAD_REDUCED_COLOR_2),cv2.COLOR_BGR2RGB)
                thumb=cv2.resize(cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY),(9,8),interpolation=cv2.INTER_AREA)
                hashes.append(fingerprint(jpeg))
                dh.append(int.from_bytes(np.packbits(thumb[:,1:]>thumb[:,:-1]).tobytes(),'big'))
                if name=='Reaction':continue
                for box in ([True,False] if name=='End' else [True]):
                    batch=render(rgb,box)
                    logits,hidden=encode(net,batch)
                    z.append(hidden);lg.append(logits)
                    if box:pixels.append(batch[0])
                if name=='End':
                    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
                    quality=[gray.mean(),gray.std(),cv2.Laplacian(gray,cv2.CV_32F).var(),len(jpeg)]
            result.append(dict(e=e,b=b,pos=pos,y=y,grid=grid,valid=usable,val=vals,peak=peak,hit=bool(hits),
                fullhash=fingerprint(full.tobytes()),rounded=fingerprint(np.round(full/[.02,.02,.02,1]).tobytes()),
                regular=np.all(cl==100),hashes=hashes,dh=np.array(dh,np.uint64),z=z,lg=lg,q=quality,pix=pixels))
    data={k:np.array([r[k] for r in result]) for k in result[0]}
    np.save('pixels%d.npy'%b,data.pop('pix'))
    np.savez('dev%d.npz'%b,**data)
    print('ok',b,sum(data['valid']),flush=True)

if __name__=='__main__':
    assert json.loads(json.dumps(freeze()))==json.load(open('split.json'))
    selected=records()
    with ThreadPoolExecutor(4) as workers:list(workers.map(block,range(8)))
