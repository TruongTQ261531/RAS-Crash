"""Read archived aggregates only. No datasets, split arrays, checkpoints or model imports."""
from pathlib import Path
from hashlib import sha256
import csv, json, math
R=Path(__file__).resolve().parents[1]
D=R/'qaf_sv_t1_aug_diag'
P=R/'paa_paper_bundle'
V=R/'qaf_sv_v3_1'
def sha(p):
    return sha256(p.read_bytes()).hexdigest()
def read(p):
    with p.open() as stream:
        return list(csv.DictReader(stream))
def same(x,y):
    assert math.isclose(float(x),float(y),abs_tol=1e-12,rel_tol=0),(x,y)
def key(r):
    return (r['mode'],r['scenario'],r['protocol'],float(r['alpha']))

def validate_clusters(t1, v31):
    """Bound cluster membership from archived counts without loading a split."""
    v2 = json.loads((R / 'qaf_sv_v2/audit.json').read_text())
    assert v2['split_sha256'] == v31['split_sha256'] == t1['split_sha256']
    grouping = v2['clusters']['0.90']
    n, groups, largest = v2['input']['imu'][0], grouping['total'], grouping['largest']
    assert (n, groups, largest) == (6528, 5837, 574)
    outside = (n - largest) - (groups - 1)
    assert outside == 118
    draws = t1['draws']
    assert [d['fold'] for d in draws] == list(range(5))
    assert [d['clusters'] for d in draws] == [640, 79, 77, 79, 79]
    assert [d['class_cluster_counts'][0] for d in draws] == [508, 6, 5, 6, 6]
    assert [d['rejected_no_negatives'] for d in draws] == [0, 0, 9, 2, 1]
    assert all(d['rejected_no_positives'] == 0 for d in draws)
    for d, fold in zip(draws, v2['folds']):
        assert d['n_tune'] == sum(fold['tune']) == 653
        excess = d['n_tune'] - d['clusters']
        # Within a fold each cluster is assigned whole.
        if d['fold'] == 0:
            assert excess < largest - 1
        else:
            assert excess > outside
            assert round(100 * largest / d['n_tune'], 1) == 87.9
    print('Aggregate cluster bounds verified. Excess outside largest:', outside,
          'Largest cluster share in tune folds 1-4: 87.9%, absent in fold 0.')


def validate():
    members={n:h for h,n in (s.split('  ',1) for s in (D/'evidence.sha256').read_text().splitlines())}
    assert members=={p.name:sha(p) for p in D.iterdir() if p.is_file() and p.name!='evidence.sha256'}
    a=json.loads((D/'t1_audit.json').read_text())
    assert sha(R.parent/'scripts/run_t1_aug_controls.py')==a['script_sha256']
    before={str(p.relative_to(R.parent)):sha(p) for folder in ('qaf_sv_lite','qaf_sv_v2','qaf_sv_v3','qaf_sv_v3_1','paa_paper_bundle') for p in (R/folder).rglob('*') if p.is_file()}
    assert len(before)==65 and before==a['before']==a['after'] and a['unchanged']
    assert a['test_indices_accessed'] is False and set(a['split_keys_read'])=={'groups'}|{f'{i}_{k}' for i in range(5) for k in ('train','tune','cal')}
    t={k:read(D/(k+'.csv')) for k in a['counts']}
    assert {k:len(v) for k,v in t.items()}==a['counts']
    cal=t['t1_calibration_check']
    original={(r['mode'],r['fold'],r['model'],r['protocol'],r['alpha']):r for r in read(V/'calibration.csv')}
    replay=[]
    assert len(cal)==a['cal_checks']==600 and a['over_budget']==0
    for r in cal:
        n=int(r['n0'])
        assert int(r['fp'])<=int(r['budget'])==max(0,n-math.ceil((n+1)*(1-float(r['alpha'])))) and r['over_budget']=='False'
        if r['source']=='locked_replayed':
            ref=original[tuple(r[k] for k in ('mode','fold','model','protocol','alpha'))]
            assert all(ref[k]==r[k] for k in ('fp','n0','budget'))
            replay.append(r)
    z=a['locked_threshold_replay']
    assert len(replay)==z['verified_fp_counts']==420
    assert sum(float(r['threshold_abs_error'])==0 for r in replay)==z['exact']==403
    assert z['atol']==1e-12 and z['rtol']==0 and z['max_abs_error']<=z['atol']
    print('Calibration rows',len(cal),'FP budget violations',a['over_budget'],'replay audit',z)
    print('Rejected single-class draws by fold',[d['rejected_no_negatives']+d['rejected_no_positives'] for d in a['draws']])
    assert max(float(r['threshold_abs_error']) for r in replay)==z['max_abs_error']
    assert sum(int(r['boundary_changes_vs_stored_tau']) for r in replay)==z['boundary_changes_if_stored_threshold_used']
    for m,num in z['discrepancies_by_model'].items():
        assert sum(r['model']==m and float(r['threshold_abs_error'])>0 for r in replay)==num
    assert sum(d['rejected_no_negatives']+d['rejected_no_positives'] for d in a['draws'])==12
    mm,half,pc,sh=[t['t1_'+k+'_tune'] for k in ('means','sensitivity_5050','paired_ci','video_shuffle')]
    assert list(map(len,(mm,half,pc,sh)))==[648,72,864,768]
    assert len({r['model'] for r in mm})==9 and {r['model'] for r in half}=={'M1_IMU_HistGB_aug_5050'}
    means={(key(r),r['model']):r for r in mm+half}
    pairs={(key(r),r['candidate'],r['reference']):r for r in pc}
    shuffle={(key(r),r['model'],r['how'],r['seed']):r for r in sh}
    assert (len(means),len(pairs),len(shuffle))==(720,864,768)
    for r in mm+half+pc+sh:
        assert r['partition']=='tune'
        assert (r['scenario_protocol']=='True')==((r['scenario']=='imu_degraded')==(r['protocol']=='cal_shifted'))
    for r in pc+sh:
        for m in ('recall','ap','fpr'):
            if 'candidate' in r:
                left=means[key(r),r['candidate']][m]
                right=means[key(r),r['reference']][m]
                same(left,r['candidate_'+m])
                same(right,r['reference_'+m])
            else:
                left=means[key(r),r['model']][m]
                right=r['shuffled_'+m]
                same(left,r['matched_'+m])
                if r['seed']=='mean':
                    same(right,sum(float(shuffle[key(r),r['model'],r['how'],str(i)]['shuffled_'+m]) for i in a['shuffle_seeds'])/3)
            same(float(left)-float(right),r['delta_'+m])
            assert float(r['delta_'+m+'_low'])<=float(r['delta_'+m+'_high'])
    results=a['results']
    for label,n in [('degraded',6),('tradeoffs',12),('shuffle',16)]:
        assert len(results[label])==n
        for r in results[label]:
            other=(shuffle[key(r),r['model'],r['how'],r['seed']] if label=='shuffle'
                   else pairs[key(r),r['candidate'],r['reference']])
            for k,v in other.items():
                if type(r[k]) in (float,int):
                    same(r[k],v)
                else:
                    assert str(r[k])==v
            if label=='degraded':
                assert r['condition1']==(r['delta_recall_low']>0)
                assert r['condition2']==(r['delta_fpr']<=.0025 and r['candidate_fpr']<=.025)
                assert r['both']==(r['condition1'] and r['condition2'])
            elif label=='tradeoffs':
                assert r['condition3']==(min(r['delta_recall_low'],r['delta_ap_low'])>=-.005 and r['delta_fpr']<=.0025)
            elif r['condition4'] is not None:
                assert r['condition4']==(r['delta_recall_low']>0)
    wins=[r['reference'] for r in results['degraded'] if r['candidate']==a['rules']['primary'] and r['both']]
    assert wins==results['observed_advantage_over'] and results['branch']==a['branch']==('B' if wins else 'A')
    print('SHA-256 T1 members',len(members),'protected',len(before),'per-file paths and hashes unchanged')
    print('CSV rows',a['counts'],'audit comparisons',sum(len(results[k]) for k in ('degraded','tradeoffs','shuffle')))
    print('Stored FP counts matched',len(replay),'T1 branch',a['branch'],'archived unit-test record',a.get('tests','MISSING'))
    assert a['branch']=='A'
    primary = [r for r in results['degraded'] if r['candidate']=='M6_QREF_jitter']
    assert len(primary)==2 and {r['reference'] for r in primary}=={'M1_IMU_HistGB_aug','B1_EarlyConcat_aug'}
    for r in primary:
        assert key(r)==('post_event_verification','imu_degraded','cal_shifted',.02)
        assert r['delta_recall_low'] < 0 < r['delta_recall_high'] and r['condition2']
    print('Primary pairs matched the audit, both paired recall intervals contain zero.')
    print('Historical test evidence and current unit verification are separate.')
    ph=json.loads((V/'audit.json').read_text())
    validate_clusters(a, ph)
    counts=ph['class_counts_near_crash_then_crash']
    print('Archived class totals, negatives then positives',[sum(f['test'][j] for f in counts) for j in range(2)])
    q=json.loads((V/'phase2_audit.json').read_text())
    print('Locked endpoints',q['gate_b'])
    for r in read(V/'paired_ci.csv'):
        if key(r)==('post_event_verification','occlusion','cal_clean',.02) and r['comparator']=='M6_no_ood_fallback':
            print('Occlusion FPR contrast (pp)',[float(r['delta_fpr'+suffix])*100 for suffix in ('','_low','_high')])
    tex=Path(__file__).with_name('manuscript_paa_t4b.tex').read_text()
    abstract=tex.split('draftabstract}{%')[1].split('}')[0]
    words=len(abstract.split())
    assert 150<=words<=250
    tables=list((P/'tables').glob('tab*.tex'))
    figures=list((P/'figures').glob('fig*.pdf'))
    assert len(tables)==5 and len(figures)==3
    assert all(tex.count(t.name)==1 for t in tables+figures)
    print('Direct references to locked files',len(tables),'tables',len(figures),'figures')
    print('Abstract word count',words,'PASS')
if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O')
    validate()
