from replay import *
import psutil,resource,collections

def describe(values):
    return dict(n=len(values),mean=float(np.mean(values)),requests_sec=1000/np.mean(values),
                **dict(zip(['p50','p95','p99'],np.percentile(values,[50,95,99]).tolist())))

def verify(engine,rows):
    values=[json.loads(engine.run(r)) for r in rows]
    assert all(a['reason']=='fusion' for a in values),collections.Counter(a['reason'] for a in values)
    err={}
    for name,file,key,cut in [('rf','base','sensor_score','st'),('motion','fusion','fused_score','ft')]:
        p=np.array([a[key] for a in values])
        ref=np.load(file+'.npz')[name][:180]
        err[name]=float(np.max(abs(p-ref[:,0])))
        assert err[name]<1e-7 and np.array_equal(p>=engine.model[cut],ref[:,1])
    j=next(i for i,a in enumerate(values) if a['provisional_alert'])
    sample=rows[j]
    for change in [dict(sensor=None),dict(ms=[0]*21),dict(units=['g']*3),dict(sensor=[[0,0,float('inf')]]*21),
                   dict(sensor=[[False,0,0]]*21)]:
        a=json.loads(engine.run(dict(sample,**change)))
        assert a['status']=='unresolved' and a['sensor_score'] is None and not a['vision_invoked']
    blank=cv2.imencode('.jpg',np.zeros((72,128),np.uint8))[1].tobytes()
    for change in [dict(frames=None),dict(frames=sample['frames'][:-1]),dict(frame_ms=list(range(100,2200,100))),
                   dict(frames=[b'bad']*21),dict(frames=[blank]*21)]:
        a=json.loads(engine.run(dict(sample,**change)))
        assert a['sensor_score']==values[j]['sensor_score'] and a['provisional_alert'] and a['fused_score'] is None
    old=engine.visual
    engine.budget=.01;engine.visual=lambda *args:time.sleep(.06)
    a=json.loads(engine.run(sample))
    assert a['reason']=='timeout' and a['status']=='provisional'
    engine.job.result()
    engine.budget=.2;engine.visual=old
    try:read_weights(b'tampered')
    except ValueError:pass
    else:raise AssertionError()
    return err

def run():
    mark=time.perf_counter()
    engine=Replay()
    ready=time.perf_counter()
    data=dict(np.load('family0.npz'));rows=[sample(data,j) for j in range(len(data['t']))]
    t=time.perf_counter()
    first=json.loads(engine.run(rows[0]))
    cold=1000*(time.perf_counter()-t)
    print('cold',cold,first['reason'],flush=True)
    try:
        errors=verify(engine,rows)
        print('parity',errors,flush=True)
        status=collections.Counter();reasons=collections.Counter()
        rss=[];times=collections.defaultdict(list);proc=psutil.Process();calls=0;validfail=0
        for j in range(2100):
            r=rows[j%len(rows)]
            if j>=1100:kind='sensor'
            elif j%11!=10:kind='paired'
            else:kind=['no_image','bad_image','clock','no_sensor'][j//11%4]
            if kind in ('sensor','no_image'):r=dict(r,frames=None)
            elif kind=='bad_image':r=dict(r,frames=[b'bad']*21)
            elif kind=='clock':r=dict(r,frame_ms=list(range(100,2200,100)))
            elif kind=='no_sensor':r=dict(r,sensor=None)
            t=time.perf_counter()
            text=engine.run(r)
            dt=(time.perf_counter()-t)*1000
            a=json.loads(text);times[kind].append(dt)
            if kind=='sensor':
                assert a['sensor_score']!=None and not a['vision_invoked']
                continue
            times['mixed'].append(dt)
            calls+=a['vision_invoked'];reasons[a['reason']]+=1;status[a['status']]+=1
            if kind=='paired':validfail+=a['reason']!='fusion'
            else:assert a['fused_score'] is None
            rss.append(proc.memory_info().rss/2**20)
        result=dict(artifact=DIGEST,compressed_bytes=len(base64.b64decode(Path('fold0.b64').read_bytes())),distinct=len(rows),
            imports_ms=1000*(mark-START),model_load_ms=1000*(ready-mark),cold_ms=cold,cold_reason=first['reason'],
            max_score_error=errors,ms={k:describe(v) for k,v in times.items()},invocations_mixed=calls,
            paired_failures=validfail,unhandled=0,status=status,reasons=reasons,
            peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,growth_mib=float(np.median(rss[-200:])-np.median(rss[:200])))
        Path('benchmark.json').write_text(json.dumps(result,indent=1)+'\n')
    finally:engine.close()
if __name__=='__main__':run()
