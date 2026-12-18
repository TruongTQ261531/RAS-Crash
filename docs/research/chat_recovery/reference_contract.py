"""Offline reference contracts. No production model or real data included."""
from dataclasses import dataclass
from math import isfinite
from typing import Callable, Sequence
import json, time, statistics


def probability(x):
    if isinstance(x, bool) or not isinstance(x, (int,float)) or not isfinite(x) or not 0 <= x <= 1:
        raise ValueError('invalid probability')
    return float(x)


def paired_counts(sensor, candidate):
    """Rows (event_id, binary_label, binary_alarm). Explicit ID alignment."""
    def indexed(rows):
        d = {}
        for event,y,a in rows:
            if not isinstance(event,str) or not event or event in d or y not in (0,1) or a not in (0,1):
                raise ValueError('invalid or duplicate evaluation row')
            d[event] = (y,a)
        return d
    s,c=indexed(sensor),indexed(candidate)
    if s.keys()!=c.keys() or any(s[k][0]!=c[k][0] for k in s):
        raise ValueError('evaluation IDs or labels differ')
    pos=sum(y for y,a in s.values()); neg=len(s)-pos
    if not pos or not neg: raise ValueError('both classes required')
    st=sum(y*a for y,a in s.values()); ct=sum(y*a for y,a in c.values())
    sf=sum((1-y)*a for y,a in s.values()); cf=sum((1-y)*a for y,a in c.values())
    flips={k:0 for k in ('fp_corrected','fp_introduced','fn_corrected','fn_introduced')}
    for k,(y,a) in s.items():
        b=c[k][1]
        if a!=b:
            flips[('fn_' if y else 'fp_')+('corrected' if b==y else 'introduced')]+=1
    return dict(n=len(s),positive=pos,negative=neg,sensor_tp=st,candidate_tp=ct,sensor_fp=sf,candidate_fp=cf,
                candidate_recall=ct/pos,recall_delta=(ct-st)/pos,relative_fpr_reduction=None if sf==0 else 1-cf/sf,
                point_gate=ct*10>=9*pos and ct>=st and sf>0 and cf*10<=sf*9,**flips,
                scientific_acceptance='NOT_EVALUATED')

@dataclass(frozen=True)
class Event:
    event_id: str
    timestamps_ms: Sequence[float]
    sensor: Sequence[Sequence[float]] # longitudinal, lateral, vertical acceleration (g), speed (km/h)
    image: bytes | None = None
    image_timestamp_ms: float | None = None

class ReferencePipeline:
    """Adapter reference, not production code. Predictor callbacks must be real model adapters later.
    Caller supplies an endpoint tolerance justified for its own data, never label-derived metadata.
    No automatic dispatch. A high sensor alert remains provisional even if fusion disagrees.
    """
    def __init__(self, sensor: Callable, vision: Callable, fusion: Callable, router: Callable,
                 sensor_threshold=.5, fused_threshold=.5, tolerance_ms=100., max_image_bytes=8_000_000,
                 max_samples=1000, model_version='fixture-only'):
        self.sensor,self.vision,self.fusion,self.router=sensor,vision,fusion,router
        self.st,self.ft=probability(sensor_threshold),probability(fused_threshold)
        if not isfinite(tolerance_ms) or tolerance_ms<0 or max_image_bytes<=0 or max_samples<2: raise ValueError('invalid limits')
        self.tolerance,self.max_bytes,self.max_samples,self.version=tolerance_ms,max_image_bytes,max_samples,model_version
    def infer(self,event):
        out=dict(event_id=event.event_id if isinstance(event,Event) else None,model_version=self.version,
                 status='unresolved',sensor_score=None,fused_score=None,provisional_alert=False,
                 vision_invoked=False,reason=None)
        try:
            if not isinstance(event,Event) or not isinstance(event.event_id,str) or not event.event_id: raise ValueError('invalid_event')
            ts=event.timestamps_ms; v=event.sensor
            if not 2<=len(ts)<=self.max_samples or len(ts)!=len(v): raise ValueError('invalid_shape')
            if not all(isfinite(t) for t in ts) or any(b<=a for a,b in zip(ts,ts[1:])): raise ValueError('invalid_clock')
            if any(len(row)!=4 or not all(isfinite(x) for x in row) or row[3]<0 for row in v): raise ValueError('invalid_sensor')
            ps=probability(self.sensor(event))
        except Exception as exc:
            out['reason']='sensor_or_input_error:'+type(exc).__name__;return out
        out.update(sensor_score=ps,provisional_alert=ps>=self.st)
        def fallback(reason):
            out.update(reason=reason,status='provisional_crash' if ps>=self.st else 'unresolved')
            return out
        if event.image is None: return fallback('image_missing')
        if not isinstance(event.image,bytes) or not 0<len(event.image)<=self.max_bytes: return fallback('invalid_image_payload')
        t=event.image_timestamp_ms
        if not isinstance(t,(int,float)) or not isfinite(t) or t>ts[-1] or ts[-1]-t>self.tolerance: return fallback('image_time_invalid')
        try:
            # Router is deliberately passed only sensor payload, not image bytes.
            route_event=Event(event.event_id,event.timestamps_ms,event.sensor)
            use=self.router(route_event,ps)
            if not isinstance(use,bool): raise ValueError('invalid_router_decision')
            if not use: return fallback('vision_skipped')
            out['vision_invoked']=True
            pv=probability(self.vision(event.image))
            pf=probability(self.fusion(ps,pv))
            out.update(fused_score=pf,status='confirmed_crash' if pf>=self.ft else ('unresolved' if ps>=self.st else 'near_crash'),reason='fusion')
            return out
        except Exception as exc:
            return fallback('vision_or_fusion_error:'+type(exc).__name__)

def fixture_pipeline():
    def sensor(e): return .8 if e.sensor[0][0]>.5 else .2
    def vision(b):
        if b==b'bad': raise ValueError('fixture corrupt')
        return .1 if b==b'low' else .9
    return ReferencePipeline(sensor,vision,lambda s,v:(s+v)/2,lambda e,s:s>.1)

def fixture_events():
    def e(i,x,b,t=100): return Event(i,[0,100],[(x,0,0,10)]*2,b,t)
    return [e('valid',.8,b'high'),e('disagree',.8,b'low'),e('missing',.8,None),e('corrupt',.8,b'bad'),e('future',.8,b'high',101),e('negative',.1,b'low'),Event('invalid',[0,0],[(0,0,0,10)]*2)]

def self_test():
    a=[('a',1,1),('b',0,1),('c',0,0)];b=[('c',0,0),('a',1,1),('b',0,0)]
    x=paired_counts(a,b); assert x['point_gate'] and x['fp_corrected']==1
    for invalid in ([('a',1,1),('b',0,0),('d',0,0)],[('a',0,1),('b',0,0),('c',0,0)],[b[0],b[0],b[1]]):
        try: paired_counts(a,invalid)
        except ValueError: pass
        else: raise AssertionError('invalid pairs accepted')
    assert not paired_counts(b,b)['point_gate']
    pipe=fixture_pipeline();events=fixture_events();out=[pipe.infer(e) for e in events]
    assert [o['status'] for o in out]==['confirmed_crash','unresolved','provisional_crash','provisional_crash','provisional_crash','near_crash','unresolved']
    assert out[1]['provisional_alert'] and not out[2]['vision_invoked'] and out[3]['vision_invoked'] and not out[4]['vision_invoked']
    skipped=ReferencePipeline(lambda e:.8,lambda b: (_ for _ in ()).throw(AssertionError('unexpected vision')),lambda s,v:.9,lambda e,s:e.image is not None)
    assert not skipped.infer(events[0])['vision_invoked']
    for i in range(1000):
        o=pipe.infer(events[i%len(events)]);json.dumps(o,allow_nan=False)
        assert o==out[i%len(events)]
    print(json.dumps({'paired_id_checks':'PASS','fallback_and_alert_checks':'PASS','deterministic_fixture_requests':1000,'real_model_benchmark':False,'engineering_acceptance':'NOT_EVALUATED'}))
if __name__=='__main__': self_test()
