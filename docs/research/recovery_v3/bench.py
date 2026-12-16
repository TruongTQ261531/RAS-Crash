from replay import *
import zipfile,resource,psutil,collections

def payloads():
    # Previously validated real windows. Anonymous request IDs, raw End JPEG.
    rows=[]
    with zipfile.ZipFile('frames.zip') as frames,zipfile.ZipFile('signals.zip') as signals:
        for b in (3,7):
            with np.load('dev%d.npz'%b) as d:
                for e,x,valid in zip(d['e'],d['val'],d['valid']):
                    if not valid:continue
                    im=frames.read(f'Generated_Keyframes/{e}/End.jpg')
                    raw=json.loads(signals.read(f'Kinematic_Signals/{e}.json'))
                    matches=[i for i in range(49,len(raw)) if raw[i]['Lon_Acc']==x[-1,0] and
                        np.array_equal([[p[k] for k in ('Lon_Acc','Lat_Acc','Ver_Acc','Speed')] for p in raw[i-49:i+1]],x)]
                    assert matches
                    end=raw[matches[0]]['TimeStamp']
                    rows.append(dict(event_id='demo-%03d'%len(rows),timestamps_ms=list(range(int(end)-4900,int(end)+1,100)),
                                     units=UNITS,sensor=x.tolist(),image=im,image_timestamp_ms=end))
    return rows

def stats(a):
    return dict(mean=float(np.mean(a)),**dict(zip(['p50','p95','p99'],np.percentile(a,[50,95,99]).tolist())))

def test(engine,rows):
    expected=np.load('pred96.npz')
    mask=np.concatenate([np.full(np.load(f'dev{b}.npz')['valid'].sum(),b%4==3) for b in range(8)])
    actual=[json.loads(engine.run(r)) for r in rows]
    err={}
    for name,key in [('RF','sensor_score'),('add','fused_score')]:
        assert all(a[key]!=None for a in actual),collections.Counter(r['reason'] for r in actual)
        p=expected[name][mask]
        s=np.array([a[key] for a in actual])
        cut=engine.m['sensor_cut' if name=='RF' else 'fusion_cut']
        err[name]=float(np.max(abs(s-p[:,0])))
        assert err[name]<1e-5 and np.array_equal(s>=cut,p[:,1])
    i=next(i for i,r in enumerate(actual) if r['provisional_alert'])
    sample=rows[i]
    for m in [dict(image=None),dict(image=b'broken'),dict(image_timestamp_ms=-1),dict(image=b'0'*1000001)]:
        a=json.loads(engine.run(dict(sample,**m)))
        assert a['sensor_score']==actual[i]['sensor_score'] and a['provisional_alert'] and a['fused_score'] is None
    for m in [dict(units=['m/s']*4),dict(sensor=None),dict(sensor=[]),dict(timestamps_ms=[1]*50),
              dict(sensor=[[1,2,3,-1]]*50),dict(sensor=[[True,0,1,0]]*50),dict(sensor=[[float('nan')]*4]*50)]:
        assert json.loads(engine.run(dict(sample,**m)))['sensor_score'] is None
    old=engine.limit
    engine.pending=None
    engine.limit=.01
    original=engine.visual
    engine.visual=lambda p:time.sleep(.05)
    a=json.loads(engine.run(sample))
    assert a['reason']=='timeout' and a['provisional_alert'] and a['fused_score'] is None
    if engine.pending:engine.pending.result()
    engine.limit=old;engine.visual=original
    return err

def measure(engine,rows):
    process=psutil.Process()
    times=collections.defaultdict(list);states=collections.Counter();rss=[];reasons=collections.Counter()
    for k in range(1100):
        r=rows[k%len(rows)]
        case=['missing','corrupt','clock','sensor_missing'][k//11%4] if k%11==10 else 'valid'
        if case!='valid':r=dict(r,**{'missing':dict(image=None),'corrupt':dict(image=b'broken'),
                    'clock':dict(image_timestamp_ms=-1),'sensor_missing':dict(sensor=None)}[case])
        t=time.perf_counter()
        text=engine.run(r)
        elapsed=(time.perf_counter()-t)*1000
        a=json.loads(text)
        times['all'].append(elapsed); times[case].append(elapsed)
        states[a['status']]+=1;reasons[a['reason']]+=1
        if case=='valid':assert a['fused_score'] is not None,a['reason']
        elif case=='sensor_missing':assert a['sensor_score'] is None
        else:assert a['sensor_score'] is not None and a['fused_score'] is None
        rss.append(process.memory_info().rss/2**20)
    for k in range(1000):
        r=dict(rows[k%len(rows)],image=None)
        t=time.perf_counter()
        a=engine.run(r)
        times['sensor_only'].append((time.perf_counter()-t)*1000)
        assert json.loads(a)['sensor_score'] is not None
    growth=float(np.median(rss[-200:])-np.median(rss[:200]))
    return dict(ms={k:dict(n=len(v),throughput=1000/np.mean(v),**stats(v)) for k,v in times.items()},
                valid_over_200ms=sum(t>200 for t in times['valid']),sensor_over_50ms=sum(t>50 for t in times['sensor_only']),status=dict(states),reasons=dict(reasons),rss_growth_mib=growth,rss_flag=growth>32,
                peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,unhandled=0)

if __name__=='__main__':
    mode=sys.argv[1]
    t=time.perf_counter()
    engine=Replay(not mode.startswith('reload'),deadline_ms=2000 if mode.endswith('_timing') else 200)
    ready=time.perf_counter()
    rows=payloads()
    if mode=='example':
        r=rows[0].copy()
        r['image_b64']=base64.b64encode(r.pop('image')).decode()
        Path('private_request.jsonl').write_text(json.dumps(r)+'\n')
    else:
        t0=time.perf_counter()
        first=json.loads(engine.run(rows[0]))
        first_ms=1000*(time.perf_counter()-t0)
        print('first',first_ms,first['reason'],flush=True)
        err=test(engine,rows)
        print('parity',err,flush=True)
        if mode!='check':
            result=dict(version=WEIGHTS,mode=mode,distinct=len(rows),load_ms=1000*(ready-t),imports_ms=1000*(t-START),
                        first_ms=first_ms,first_reason=first['reason'],max_error=err,
                        bytes=sum(Path(p).stat().st_size for p in ['visual.onnx','dev.json.gz']),**measure(engine,rows))
            Path('bench_'+mode+'.json').write_text(json.dumps(result,indent=1)+'\n')
    engine.close()
