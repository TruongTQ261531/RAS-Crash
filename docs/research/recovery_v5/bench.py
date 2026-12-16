"""Serial V5 CPU replay of DEVELOPMENT only. No cached inference features."""
import time
COLD = time.perf_counter()
from runtime import (Replay, MODEL, DIGEST, UNITS, parse, sample, to_line, verify_weights,
                     Path, base64, cv2, json, np)
from collections import Counter, defaultdict
import csv
import platform
import psutil
import resource
import sys
import threading


def describe(a):
    return dict(n=len(a), mean_ms=float(np.mean(a)), per_second=1000/float(np.mean(a)),
                **dict(zip(['p50_ms','p95_ms','p99_ms'],np.percentile(a,[50,95,99]).tolist())))


def guarded_status(p, alert, ft):
    if p is None:
        return 'provisional' if alert else 'unresolved'
    return 'confirmed' if p >= ft else ('unresolved' if alert else 'negative')


def parity(engine, rows, data):
    # Compare the whole deployment policy, including any reliability rejections.
    count = Counter()
    scores = Counter()
    errors = defaultdict(float)
    times = []
    alert_row = None
    for i, req in enumerate(rows):
        t = time.perf_counter()
        raw = engine.run(req)
        times.append((time.perf_counter()-t)*1000)
        out = json.loads(raw)
        assert out['event_id'] == req['event_id'] and out['sha256'] == DIGEST
        pf = float(data['pf'][i])
        ps = float(data['ps'][i])
        assert np.isfinite(ps) and not np.isinf(pf)
        expected = None if np.isnan(pf) else pf
        alert = ps >= engine.st
        expected_status = guarded_status(expected,alert,engine.ft)
        if alert and alert_row is None:
            alert_row = i
        assert out['reason'] == ('quality_rejection' if expected is None else 'fusion'), (i,out['reason'])
        assert out['provisional_alert'] == alert and out['status'] == expected_status, (i,out,ps,pf)
        errors['sensor'] = max(errors['sensor'],abs(out['sensor_score']-ps))
        if expected is None:
            assert out['fused_score'] is None
        else:
            errors['fused'] = max(errors['fused'],abs(out['fused_score']-pf))
        count[out['status']] += 1
        scores['n'] += 1
        scores['positive'] += int(data['y'][i])
        scores['scored'] += int(expected is not None)
        scores['tp'] += int(out['status']=='confirmed' and data['y'][i])
        scores['fp'] += int(out['status']=='confirmed' and not data['y'][i])
        scores['provisional_positive'] += int(alert and data['y'][i])
    assert alert_row is not None and max(errors.values()) <= 1e-6
    return dict(max_error=dict(errors), counts=dict(scores), states=dict(count),
                decision_disagreements=0, ms=describe(times)), alert_row


def verify(engine, r):
    def call(q):
        return json.loads(engine.run(q))
    original = call(r)
    assert original['provisional_alert']
    checks = []
    for label, update in {
        'missing_sensor':dict(sensor=None), 'units':dict(units=['g']*4),
        'nonfinite':dict(sensor=[[1,2,3,float('nan')]]*201),
        'boolean':dict(sensor=[[False,0,0,0]]*201), 'short_shape':dict(sensor=r['sensor'][:-1]),
        'jitter_2ms':dict(ms=[x+2*(j==51) for j,x in enumerate(r['ms'])]),
        'missing_100ms':dict(ms=r['ms'][:50]+r['ms'][60:],sensor=r['sensor'][:50]+r['sensor'][60:]),
        '50Hz':dict(ms=r['ms'][::2],sensor=r['sensor'][::2]),
        'bad_id':dict(event_id=''),
    }.items():
        out = call(dict(r,**update))
        assert out['status']=='unresolved' and out['sensor_score'] is None and not out['vision_invoked']
        checks.append(label)
    assert call(parse('{'))['reason']=='invalid_input'
    checks.append('malformed_json')
    wrong = cv2.imencode('.jpg',np.zeros((18,32),np.uint8))[1].tobytes()
    blank = cv2.imencode('.jpg',np.zeros((72,128),np.uint8))[1].tobytes()
    cases = {
        'blank_frame_sequence':dict(frames=[blank]*21),
        'missing_vision':dict(frames=None),
        'missing_frame':dict(frames=r['frames'][:-1]),
        'shift_100ms':dict(frame_ms=[a+100 for a in r['frame_ms']]),
        'damaged':dict(frames=[r['frames'][0][:-2]]+r['frames'][1:]),
        'too_large':dict(frames=[b'a'*40001]*21),
        'geometry':dict(frames=[wrong]*21),
    }
    def retained(a):
        assert a['provisional_alert'] and a['status']=='provisional'
        assert a['sensor_score']==original['sensor_score'] and a['fused_score'] is None
    for label, update in cases.items():
        out = call(dict(r,**update))
        retained(out)
        if label=='blank_frame_sequence':
            assert out['reason']=='quality_rejection'
        if label in ('missing_vision','missing_frame','shift_100ms'):
            assert not out['vision_invoked']
        checks.append(label)
    assert call(parse(to_line(r)))==original
    checks.append('base64_jsonl_roundtrip')
    old = engine.visual
    budget = engine.budget
    release = threading.Event()
    try:
        # Deterministic injection at the worker boundary only.
        engine.visual = lambda *args: (None,{})
        rejected = call(r)
        retained(rejected)
        assert rejected['reason']=='quality_rejection'
        checks.append('injected_quality_rejection')
        engine.visual = lambda *args: (0.,{})
        veto = call(r)
        assert veto['status']=='unresolved' and veto['provisional_alert']
        checks.append('injected_negative_preserves_alert')
        engine.visual = lambda *args: release.wait(2)
        engine.budget = .03
        expired = call(r)
        retained(expired)
        assert expired['reason']=='timeout'
        engine.budget = budget
        busy = call(r)
        retained(busy)
        assert busy['reason']=='busy' and not busy['vision_invoked']
        checks.extend(['deadline','busy'])
    finally:
        release.set()
        engine.visual,engine.budget = old,budget
        if engine.job and not engine.job.done():
            engine.job.result()
    assert call(r)==original
    checks.append('recovery')
    try:
        verify_weights(MODEL.read_bytes()+b'!')
    except ValueError:
        checks.append('integrity')
    else:
        raise AssertionError('modified model accepted')
    return checks


def strict_sweep(engine, rows, data):
    # Separate raw-input behavior from scientific sensitivity after resampling.
    blank = cv2.imencode('.jpg',np.zeros((72,128),np.uint8))[1].tobytes()
    results = defaultdict(Counter)
    for j,r in enumerate(rows):
        for label,update in {
            'jitter_2ms':dict(ms=[x+2*(i==51) for i,x in enumerate(r['ms'])]),
            'missing_100ms':dict(ms=r['ms'][:50]+r['ms'][60:],sensor=r['sensor'][:50]+r['sensor'][60:]),
            '50Hz':dict(ms=r['ms'][::2],sensor=r['sensor'][::2]),
            'sensor_absent':dict(sensor=None),
            'vision_absent':dict(frames=None),
            'frame_absent':dict(frames=r['frames'][:-1]),
            'shift_100ms':dict(frame_ms=[a+100 for a in r['frame_ms']]),
            'damaged':dict(frames=[b'bad']+r['frames'][1:]),
            'untrackable':dict(frames=[blank]*21),
        }.items():
            out = json.loads(engine.run(dict(r,**update)))
            y = int(data['y'][j])
            total = results[label]
            total['n'] += 1
            total['positive'] += y
            total['confirmed_tp'] += int(out['status']=='confirmed' and y)
            total['confirmed_fp'] += int(out['status']=='confirmed' and not y)
            total['provisional_tp'] += int(out['provisional_alert'] and y)
            total['provisional_fp'] += int(out['provisional_alert'] and not y)
            total['scored'] += int(out['fused_score'] is not None)
            total[out['status']] += 1
            assert out['fused_score'] is None
            if label=='untrackable':
                assert out['reason']=='quality_rejection'
            if label in ('jitter_2ms','missing_100ms','50Hz','sensor_absent'):
                assert out['sensor_score'] is None and not out['vision_invoked']
            else:
                assert abs(out['sensor_score']-float(data['ps'][j]))<=1e-6
                assert out['provisional_alert']==(float(data['ps'][j])>=engine.st)
    return dict(results)


def stress(engine, rows):
    # Pair and sensor budgets use the same sequence of requests.
    indices = np.resize(np.random.default_rng(731).permutation(len(rows)),1000)
    times = defaultdict(list)
    reasons,states = Counter(),Counter()
    rss = []
    process = psutil.Process()
    calls = valid_calls = unexpected = 0
    paired = 0
    for j in range(2100):
        if j>=1100:
            kind = 'sensor'
            r = dict(rows[indices[j-1100]],frames=None)
        elif j%11==10:
            kind = ['missing_image','damaged','shift','missing_sensor'][j//11%4]
            r = rows[j%len(rows)]
            change = {'missing_image':dict(frames=None), 'damaged':dict(frames=[b'bad']*21),
                      'shift':dict(frame_ms=[a+100 for a in r['frame_ms']]),
                      'missing_sensor':dict(sensor=None)}[kind]
            r = dict(r,**change)
        else:
            kind = 'paired'
            r = rows[indices[paired]]
            paired += 1
        profile = {}
        start = time.perf_counter()
        raw = engine.run(r,profile)
        elapsed = (time.perf_counter()-start)*1000
        out = json.loads(raw)
        times[kind].append(elapsed)
        if kind=='sensor':
            assert out['sensor_score'] is not None and not out['vision_invoked']
            continue
        times['mixed'].append(elapsed)
        states[out['status']] += 1
        reasons[out['reason']] += 1
        calls += int(out['vision_invoked'])
        if kind=='paired':
            valid_calls += int(out['vision_invoked'])
            unexpected += int(out['reason'] not in ('fusion','quality_rejection'))
            for key,value in profile.items():
                times['paired_'+key.removesuffix('_ms')].append(value)
        elif kind=='missing_sensor':
            assert out['sensor_score'] is None and out['status']=='unresolved'
        else:
            assert out['sensor_score'] is not None and out['fused_score'] is None
        rss.append(process.memory_info().rss/2**20)
    return dict(timings={key:describe(a) for key,a in times.items()}, calls_mixed=calls,
                calls_paired=valid_calls, unexpected_paired=unexpected, reasons=dict(reasons),
                states=dict(states), unhandled=0, paired_over_200ms=sum(t>200 for t in times['paired']),
                sensor_over_50ms=sum(t>50 for t in times['sensor']),
                rss_change_mib=float(np.median(rss[-200:])-np.median(rss[:200])),
                peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)


def smoke():
    # Same first DEVELOPMENT A encounter as the replay, regenerated in memory.
    from simulate import trial
    x,frames,_,_,_ = trial('A',102000,0,-2.2)
    r = dict(event_id='dev-0',units=UNITS,ms=list(range(0,2001,10)),
             sensor=x.tolist(),frame_ms=list(range(0,2001,100)),frames=frames)
    engine = Replay()
    try:
        out = json.loads(engine.run(parse(to_line(r))))
        assert out['reason']=='fusion' and out['status']=='confirmed', out
        assert abs(out['sensor_score']-.9982118373233366)<=1e-6
        assert abs(out['fused_score']-.9989943646904236)<=1e-6
        checks = verify(engine,r)
        print(json.dumps(dict(example=out, checks=checks)))
    finally:
        engine.close()


def run():
    setup = time.perf_counter()
    engine = Replay()
    ready = time.perf_counter()
    try:
        with np.load('dev.npz',allow_pickle=False) as archive:
            data = {key:archive[key] for key in ['x','jpg','ps','pf','y']}
        rows = [sample(data,i) for i in range(len(data['y']))]
        started = time.perf_counter()
        first = engine.run(rows[0])
        cold_ms = (time.perf_counter()-started)*1000
        print('First call',cold_ms,json.loads(first)['reason'],flush=True)
        policy,i = parity(engine,rows,data)
        checks = verify(engine,rows[i])
        print('Guarded parity',policy,flush=True)
        rss_metrics = stress(engine,rows)
        sweep = strict_sweep(engine,rows,data)
        # Transport and JSON parsing are outside the prepared-event measurement.
        line = to_line(rows[i])
        parsing = []
        for _ in range(100):
            t = time.perf_counter()
            parse(line)
            parsing.append((time.perf_counter()-t)*1000)
        report = dict(model_sha256=DIGEST, model_file_bytes=MODEL.stat().st_size,
                      cpu=next(s.split(':',1)[1].strip() for s in Path('/proc/cpuinfo').read_text().splitlines()
                               if s.startswith('model name')), python=platform.python_version(), opencv=cv2.__version__,
                      imports_ms=1000*(setup-COLD), setup_ms=1000*(ready-setup), cold_ms=cold_ms,
                      cold_reason=json.loads(first)['reason'],checks=checks,
                      parse_example=describe(parsing),policy=policy,strict_sweep=sweep,**rss_metrics)
        Path('bench.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
        with open('LATENCY_BENCHMARK.csv','w',newline='') as target:
            writer = csv.writer(target,lineterminator='\n')
            writer.writerow(['workload',*report['timings']['paired'].keys()])
            for name,values in report['timings'].items():
                writer.writerow([name,*values.values()])
        assert report['unexpected_paired']==0 and report['calls_paired']==1000
        assert report['rss_change_mib']<=32
        assert report['timings']['paired']['p95_ms']<=200
        assert report['timings']['sensor']['p95_ms']<=50
        print('V5 CPU tests passed')
    finally:
        engine.close()


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Tests require Python assertions')
    if sys.argv[1:]==['--smoke']:
        smoke()
    elif len(sys.argv)==1:
        run()
    else:
        raise SystemExit('Usage: python -B bench.py [--smoke]')
