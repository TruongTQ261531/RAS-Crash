"""Data-free checks for reported gate arithmetic. Run with CPython 3.12."""
import json
from pathlib import Path
from hashlib import sha256
import base64

def read(name):return json.loads(Path(name+'.json').read_text())

def check():
    audit=read('audit')
    assert sum(read('split')['roles'].values())==6531
    assert sum(c['valid'] for c in audit['counts'])==764
    for name in ['results32','results64','results96','challenge','spatial','calibration']:
        r=read(name)
        if name=='results96':assert r['ids_sha256']==audit['valid_digest']
        for k,v in r['effects'].items():
            m=r['metrics'][k]
            assert m['n']==v['n']
            assert v['sensor_tp']+v['fn_corrected']-v['fn_introduced']==v['candidate_tp']==m['tp']
            assert v['sensor_fp']-v['fp_corrected']+v['fp_introduced']==v['candidate_fp']==m['fp']
            assert v['point_gate']==(m['tp']>=v['sensor_tp'] and m['recall']>=.90 and
                v['sensor_fp']>0 and 10*m['fp']<=9*v['sensor_fp'])
    for name in ['bench_reuse','bench_reload_timing','bench_reuse_timing']:
        r=read(name)
        assert r['ms']['valid']['n']==1000 and r['ms']['all']['n']==1100
        assert r['ms']['sensor_only']['n']==1000 and not r['unhandled']
        assert sum(r['status'].values())==1100
        assert max(r['max_error'].values())<1e-5
        assert sha256(base64.b64decode(Path('dev.json.gz.b64').read_bytes())).hexdigest()==r['version']
    print('Development aggregate and export checks passed')

if __name__=='__main__':check()
