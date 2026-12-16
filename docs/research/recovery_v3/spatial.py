"""Can local evidence lost by global pooling rescue a strong CNN?"""
from evaluate import *
import cv2,onnx
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
cv2.setNumThreads(1)
cv2.ocl.setUseOpenCL(False)

def maps(b):
    model=onnx.load('visual.onnx')
    for dim,size in zip(model.graph.input[0].type.tensor_type.shape.dim,(1,3,224,224)):dim.dim_value=size
    name=model.graph.node[-6].input[0]
    del model.graph.node[-6:]
    del model.graph.output[:]
    model.graph.output.extend([onnx.helper.make_tensor_value_info(name,onnx.TensorProto.FLOAT,[1,576,7,7])])
    onnx.checker.check_model(model)
    net=cv2.dnn.readNetFromONNX(np.frombuffer(model.SerializeToString(),np.uint8))
    rows=[]
    for x in np.load(f'pixels{b}.npy',mmap_mode='r'):
        a=[]
        for u in x:
            net.setInput(u[None]);a.append(net.forward()[0])
        a=np.stack(a)[:,:,2:5,:]
        norm=a/(1e-6+np.linalg.norm(a,axis=1,keepdims=True))
        change=1-(norm[:-1]*norm[1:]).sum(1)
        center=a[:,:,:,2:5].mean((2,3))
        rows.append(np.r_[change.flatten(),center.mean(0),center[3]-center[2]])
    return np.stack(rows)

def run_spatial():
    d,ix=arrays(96);y=d['y'];q=d['q'][:,:3]
    with ThreadPoolExecutor(3) as ex:z=np.concatenate(list(ex.map(maps,range(8))))[ix]
    np.save('roi.npy',z)
    out={};controls={};folds=[]
    for f,t,v,inner in splits(d):
        cnn=dict(np.load(f'adapt{f}.npz'))
        s=np.mean([cnn['C'+str(j)] for j in range(3)],0)
        cands=np.full((len(y),3),np.nan)
        for a,b in inner+[(t,v)]:
            for j,c in enumerate(CS):
                cands[b,j]=linear(c).fit(z[a],y[a]).predict_proba(z[b])[:,1]
        best=np.argmax([ap(y[t],p[t]) for p in cands.T])
        vis=cands[:,best]
        thresholds={}
        for name in ['sensor','local','add','quality']:
            fn=None
            if name in ['sensor','local']:p=s if name=='sensor' else vis
            else:
                fn=risk(s,vis,q,t,y,name)
                p=np.full(len(y),np.nan)
                for i in [t,v]:p[i]=fn(i,i)
            cut=fixed_validation_threshold(y[t].tolist(),p[t].tolist())
            thresholds[name]=cut
            out.setdefault(name,np.full((len(y),2),np.nan))[v]=np.c_[p[v],p[v]>=cut]
            if fn is None:continue
            for by in [0,1]:
                strata=[(int(y[i]),by*int(np.digitize(s[i],[.2,.5]))) for i in v]
                for seed in SEEDS:
                    mp=within_stratum_derangement(v.tolist(),strata,seed)
                    i=np.array(sorted(mp));j=np.array([mp[u] for u in i])
                    assert np.all(i!=j) and np.array_equal(y[i],y[j]) and set(i)==set(j)
                    a=fn(i,j)
                    controls.setdefault(f'{name}_{by}_{seed}',np.full((len(y),2),np.nan))[i]=np.c_[a,a>=cut]
        folds.append(dict(fold=f,C=CS[best],thresholds=thresholds))
    assert np.array_equal(out['sensor'],np.load('challenge.npz')['C'])
    results=dict(folds=folds,metrics={},effects={},controls={})
    def rows(a):return list(zip(d['e'].tolist(),y.tolist(),a[:,1].astype(int).tolist()))
    for name,p in out.items():
        r=met(y,*p.T);results['metrics'][name]=r
        print(name,r,flush=True)
        if name in ('sensor','local'):continue
        effect=paired_counts(rows(out['sensor']),rows(p))
        effect['sensitivity']=bands(y,d['b'],out['sensor'],p)
        results['effects'][name]=effect
    for key,a in controls.items():
        idx=np.where(np.isfinite(a[:,0]))[0];p=out[key.split('_')[0]][idx]
        u=met(y[idx],*p.T);v=met(y[idx],*a[idx].T)
        results['controls'][key]=dict(n=len(idx),pos=u['crash'],delta={k:u[k]-v[k] for k in ['ap','loss','fpr','recall']})
        if key.endswith('1567'):results['controls'][key]['sensitivity']=bands(y[idx],d['b'][idx],a[idx],p)
    Path('spatial.json').write_text(json.dumps(results,indent=1,allow_nan=False)+'\n')

if __name__=='__main__':run_spatial()
