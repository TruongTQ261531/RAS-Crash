from pathlib import Path
import hashlib,json,os,time,traceback,resource
import numpy as np,pandas as pd
from concurrent.futures import ProcessPoolExecutor
from Q.router import library,config,route,LIB
from Q.evidence import runs
from S.sim import simulate,faults
root=Path('S/FROZEN_V2_CANDIDATE')
def rms(x):return float(np.sqrt(np.mean(x*x))) if len(x) else None
def digest(a):return hashlib.sha256(np.asarray(a,dtype='<f8').tobytes()).hexdigest()
def ratio(a,b):return float(a/b) if b else None
def evaluate(data,model,chosen,ablate=False,trace=None):
 obs,y,m,owner,meta=data;axis=meta['axis'];c,t=config(axis)
 assert np.isfinite(y).all() and m.shape==obs[0].shape==y.shape
 st=time.process_time()
 out,e,tm,status=library(obs,c,t,ablate)
 q=route(out,e,c,model);total=time.process_time()-st
 p=e['p'];base=p-y
 if ablate and axis=='ay' and len(data)==5 and 'lever' in meta:
  raise ValueError('lever must be evaluated from raw pair')
 scores=[]
 for key,x in out.items():
  if not np.isfinite(x).all():raise FloatingPointError(key)
  err=x-y;change=abs(x-p)>1e-10
  stat,it,grad=status.get(key,('RETURNED',None,None))
  scores.append(dict(**meta,method=key,n=len(x),fault_n=int(m.sum()),rmse=rms(err),fault=rms(err[m]),outside=rms(err[~m]),
    sae=float(abs(err).sum()),sse=float(err@err),fault_sse=float(err[m]@err[m]),mae=float(abs(err).mean()),median=float(np.median(abs(err))),p95=float(np.quantile(abs(err),.95)),maximum=float(max(abs(err))),
    peak=float(max(abs(x))-max(abs(y))),spectral=rms(abs(np.fft.rfft(x))-abs(np.fft.rfft(y)))/np.sqrt(len(y)),lag_ms=5*(int(np.argmax(np.correlate(x-x.mean(),y-y.mean(),'full')))-len(x)+1),
    integral=float(.005*err.sum()),iae=float(.005*abs(err).sum()),edited=float(change.mean()),unnecessary=ratio(sum(change&~m),sum(~m)),harm=float((change&(abs(err)>abs(base)+1e-10)).mean()),
    normalized=rms(err)/c.sig1_nom,seconds=tm.get(key),status=stat,iterations=it,gradient=grad,sha=digest(x)))
 primary=q['primary'];sec=q['secondary']&~primary;flag=e['sus'];truth1=m&(owner==1);truth2=m&(owner==2)
 correct=(primary&truth1)|(sec&truth2);wrong=(primary&truth2)|(sec&truth1)
 baseline=e['prim'];raw=(e['res']>4)|e['gap']
 intervals=runs(m);alerts=runs(flag)
 hits=sum(any(max(a,c)<min(b,d) for c,d in alerts) for a,b in intervals)
 false=sum(not m[i:j].any() for i,j in alerts)
 event=dict(**meta,owner=owner,events=len(intervals),hits=hits,alerts=len(alerts),false_alerts=false,detected=float(flag.mean()),false_detection=ratio(sum(flag&~m),sum(~m)),false_isolation=ratio(sum((primary|sec)&~m),sum(~m)),single=int((truth1|truth2).sum()),correct=int(correct.sum()),wrong=int(wrong.sum()),conditional=ratio(sum(correct),sum(correct|wrong)),wrong_rate=ratio(sum(wrong),sum(truth1|truth2)),raw_correct=int((truth1&raw).sum()),temporal_correct=int(((truth1&baseline)|(truth2&e['sec'])).sum()),ambiguous=float(e['amb'].mean()),ambiguous_harm=ratio(sum(e['amb']&(abs(out[chosen]-y)>abs(base)+1e-10)),sum(e['amb'])),guard=int(q['guard'].sum()),guard_harm=int((q['guard']&(abs(out['Risk']-y)>abs(base)+1e-10)).sum()),detector_sec=tm['detector'],batch_sec=total,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
 curve=[]
 for cut in [0,.1,.2,.35,.5,.65,.8,1]:
  active=primary&((q['confidence']>=cut)|q['guard']|e['gap'])
  delta=out['Risk']-y
  curve.append(dict(**meta,cut=cut,n=len(p),accepted=int(active.sum()),coverage=float(active.mean()),deferred=float((~active).mean()),selective_rmse=rms(delta[active]),selected_sse=float(delta[active]@delta[active]),overall=rms(np.where(active,delta,base)),harm=float((active&(abs(delta)>abs(base)+1e-10)).mean())))
 if trace:
  np.savez_compressed(trace,g=obs[0],p=p,q=e['q'],ref=y,mask=m,sus=flag,confidence=q['confidence'],accept=q['accept'],**out)
 return scores,event,curve

def work(args):
 data,folder,name,chosen,ablate=args
 p=folder/(name+'.json')
 if p.exists():return json.loads(p.read_text())
 try:
  result=evaluate(data,json.loads((root/'ridge.json').read_text()),chosen,ablate,folder/(name+'.npz'))
  tmp=p.with_suffix('.tmp')
  tmp.write_text(json.dumps(result,allow_nan=False,default=lambda x:x.item()))
  tmp.replace(p);return result
 except Exception:
  p.with_suffix('.error').write_text(traceback.format_exc());raise

def run(jobs,folder,chosen,ablate,output):
 folder.mkdir(parents=True,exist_ok=True)
 args=[(d,folder,'_'.join(str(d[4][k]) for k in ['group','axis','case']),chosen,ablate) for d in jobs]
 assert len(set(a[2] for a in args))==len(args)
 with ProcessPoolExecutor(3) as pool:results=list(pool.map(work,args))
 s=pd.DataFrame([a for row,_,_ in results for a in row]);ev=pd.DataFrame([a for _,a,_ in results]);cur=pd.DataFrame([a for _,_,row in results for a in row])
 for name,df in zip(output,[s,ev,cur]):df.to_csv(name,index=False)
 return s,ev,cur
if __name__=='__main__':
 import sys
 cases=[simulate(axis,f,i) for axis in ['wz','ay'] for i in range(4,8) for f in faults]
 s,e,_=run(cases,Path(sys.argv[1]),'Selective',True,['S/ROBUSTNESS_RESULTS.csv','S/events.csv','S/curves.csv'])
 s.query("case=='healthy'").merge(e,on=['group','case','axis','seed','rate','rate2']).to_csv('S/HEALTHY_SIGNAL_PRESERVATION.csv',index=False)
 table=s.groupby('method').normalized.mean().to_frame().join(s.query("case=='healthy'").groupby('method').edited.mean()).sort_values('normalized')
 print(table);table.to_csv('S/screen.csv')
 eligible=table.query("method in ['Selective','Rule','Risk','Blend'] and edited==0")
 candidate=eligible.index[0] if len(eligible) else 'B0'
 (root/'choice.json').write_text(json.dumps(dict(method=candidate)))
 print('Selected',candidate)
