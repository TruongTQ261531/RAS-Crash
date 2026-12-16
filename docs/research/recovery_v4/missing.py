"""Replay rejection paths on each fold with that fold's fitted sensor."""
from train import *
from replay import Replay,sample
from export import pack
from collections import Counter

x,v,y,f,g=load()
s,z,r=inputs(x,v)
labels=np.load('base.npz')['rf']
cfg=json.load(open('base.json'))
groups=['absent','gap','offset','no_sensor','corrupt','nonuniform','untrackable']
tally={k:Counter() for k in groups}
blank=cv2.imencode('.jpg',np.zeros((72,128),np.uint8))[1].tobytes()
engine=Replay()
try:
    for k,t,b,i in folds(f,g):
        model,_=forest(z,y,t)
        engine.model.update(sensor=pack(model),st=cfg['folds'][k]['thresholds']['rf'])
        d=dict(np.load(f'family{k}.npz'))
        for j,ix in enumerate(i):
            req=sample(d,j)
            for key,params in zip(groups,[dict(frames=None),dict(frames=req['frames'][:20]),dict(frame_ms=list(range(100,2200,100))),
                    dict(sensor=None),dict(frames=[b'bad']*21),dict(ms=[0]*21),dict(frames=[blank]*21)]):
                out=json.loads(engine.run(dict(req,**params)))
                assert out['fused_score'] is None
                if key in ['no_sensor','nonuniform']:assert out['sensor_score'] is None
                else:assert abs(out['sensor_score']-labels[ix,0])<1e-7 and out['provisional_alert']==labels[ix,1]
                total=tally[key];total['n']+=1;total['positive']+=int(y[ix])
                total[out['status']]+=1
                total['provisional_tp']+=int(out['provisional_alert'] and y[ix])
                total['provisional_fp']+=int(out['provisional_alert'] and not y[ix])
                total['confirmed_tp']+=int(out['status']=='confirmed' and y[ix])
                total['confirmed_fp']+=int(out['status']=='confirmed' and not y[ix])
finally:engine.close()
Path('missing.json').write_text(json.dumps(tally,indent=1)+'\n')
