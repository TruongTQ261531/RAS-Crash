"""Public CI uses only standard library and committed aggregate evidence."""
from pathlib import Path
import json,hashlib,base64,gzip,math
def read(name):return json.loads(Path(name+'.json').read_text())
def sha(blob):return hashlib.sha256(blob).hexdigest()
def compare(q):
    assert q['n']==900 and q['positive']==405 and q['negative']==495
    assert q['candidate_tp']==q['sensor_tp']+q['fn_corrected']-q['fn_introduced']
    assert q['candidate_fp']==q['sensor_fp']-q['fp_corrected']+q['fp_introduced']
    assert q['point_gate']==(10*q['candidate_tp']>=9*405 and q['candidate_tp']>=q['sensor_tp'] and
            q['sensor_fp']>0 and 10*q['candidate_fp']<=9*q['sensor_fp'])
def check():
    for audit,file in [('pilot','pilot_manifest'),('cohort','manifest')]:
        a=read(audit);g=read(file)
        assert a['manifest']==sha(Path(file+'.json').read_bytes())
        assert len({u['seed'] for u in g})==480
        assert all(u['role']==('development' if u['family']<5 and u['seed']%100<60 else 'reserved') for u in g)
        assert a['decoded']==18900 and a['unique_streams']==900 and a['cross_group_exact_frame_repeats']==0
    assert sum(v['impact'] for v in a['families'])==405
    assert all(v['braking_negative']==v['no_contact'] and v['contact_ms'][0]>0 for v in a['families'])
    for prefix in ['', 'noise_']:
        for stem in ['base','fusion','staged']:
            r=read(prefix+stem)
            for item in r['metrics'].values():
                assert item['n']==900 and item['positive']==405
                assert math.isclose(item['tp']/405,item['recall']) and math.isclose(item['fp']/495,item['fpr'])
            for q in r.get('comparisons',{}).values():compare(q)
        r=read(prefix+'fusion')
        for name,folds in r['held'].items():
            for key in ['tp','fp','n','positive']:assert sum(f[key] for f in folds)==r['metrics'][name][key]
        assert r['comparisons']['motion_vs_sensor']['relative_fpr_reduction'] is None
    for v in read('recovery')['views'].values():
        for q in v['effects'].values():compare(q)
    for row in read('missing').values():
        assert row['n']==900 and row['confirmed_tp']==row['confirmed_fp']==0
        assert row.get('provisional',0)+row['unresolved']==900
    b=read('benchmark')
    blob=base64.b64decode(Path('fold0.b64').read_bytes())
    assert b['artifact']==sha(blob) and b['compressed_bytes']==len(blob)
    assert json.loads(gzip.decompress(blob))['version']=='r4-clean-motion-fold0'
    assert max(b['max_score_error'].values())<1e-7 and not b['unhandled'] and not b['paired_failures']
    assert b['ms']['paired']['n']==b['ms']['sensor']['n']==1000
    assert sum(b['status'].values())==b['ms']['mixed']['n']==1100
    print('R4 public evidence and artifact integrity passed')
if __name__=='__main__':check()
