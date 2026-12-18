"""Offline CI checks. No training data, imports from ML packages or network."""
import unittest
import json, csv, hashlib, runpy, gzip, base64
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'docs/research/recovery_v5'
def load(name):return json.loads((root/name).read_text(encoding='utf8'))
def table(name):
    with (root/name).open(encoding='utf8') as f:return list(csv.DictReader(f))
def digest(b):return hashlib.sha256(b).hexdigest()

class V5(unittest.TestCase):
    def test_group_ownership_and_release(self):
        rows=list(runpy.run_path(str(root/'split.py'))['rows']())
        self.assertEqual(len(rows),20560)
        self.assertEqual(len(set(r[2] for r in rows)),len(rows))
        manifest='domain,role,seed,family\n'+''.join(','.join(map(str,r))+'\n' for r in rows)
        a=load('DATA_PROVENANCE.json')
        self.assertEqual(digest(manifest.encode()),a['sha256'])
        self.assertEqual(digest((root/'simulate.py').read_bytes()),a['generator'])
        self.assertEqual(set(a['parts']),{'TRAINA','CALA','DEVELOPMENTA','DEVELOPMENTB'})
        self.assertEqual((a['unique_videos'],a['frames'],a['groups']),(2240,47040,560))
        for k,v in a['parts'].items():
            self.assertEqual(v['rows'],4*v['groups'])
            self.assertEqual(v['rows']-v['contacts'],v['braking_noncontacts'])
    def test_portable_weights_and_replay(self):
        raw=(root/'model.b64').read_bytes()
        m=json.loads(gzip.decompress(base64.b64decode(raw)))
        self.assertEqual(len(m['s']),112)
        self.assertEqual(len(m['v']),112)
        self.assertEqual(m['ft'],load('pilot.json')['thresholds']['oacc'])
        for path in ['bench.json','bench_amd.json']:
            r=load(path)
            self.assertEqual(digest(raw),r['model_sha256'])
            self.assertEqual(r['unhandled']+r['policy']['decision_disagreements'],0)
            self.assertEqual(r['policy']['counts']['tp'],544)
            self.assertEqual(len(r['checks']),24)
            for name,limit in [('sensor',50),('paired',200)]:
                self.assertGreaterEqual(r['timings'][name]['n'],1000)
                self.assertLessEqual(r['timings'][name]['p95_ms'],limit)
    def test_paired_controls(self):
        for name in ['m4.csv','tray_m4.csv','m5.csv','tray_m5.csv','ABLATION_RESULTS.csv']:
            for r in table(name):
                self.assertEqual([int(r[k]) for k in ['n','positive','negative','groups']],[960,684,276,240])
                self.assertEqual(int(r['candidate_tp'])-int(r['sensor_tp']),int(r['fn_corrected'])-int(r['fn_introduced']))
                self.assertEqual(int(r['candidate_fp'])-int(r['sensor_fp']),int(r['fp_introduced'])-int(r['fp_corrected']))
                if int(r['sensor_fp'])==0:self.assertEqual(r['relative_fpr_reduction'],'')
        clean={r['reference']:r for r in table('m5.csv') if r['condition']=='clean' and r['model']=='rescue'}
        self.assertEqual(int(clean['union']['sensor_tp']),676)
        self.assertEqual(int(clean['union']['candidate_tp']),677)
        for seed in range(1567,1570):self.assertGreater(int(clean['control'+str(seed)]['sensor_tp']),677)
    def test_matched_and_decision(self):
        for path in ['matched_pairs.csv','tray_matched_pairs.csv']:
            rows=table(path)
            self.assertEqual(len(rows),70)
            for a in rows:
                if a['reference']=='anchor':
                    self.assertEqual(int(a['sensor_fp']),0)
                    self.assertLess(float(a['recall_delta']),0.03)
        f=load('FINAL_ACCEPTANCE.json')
        self.assertFalse(f['final_access'] or f['confirmation_access'] or f['protocol_frozen'])
        self.assertEqual(f['execution'],'BLOCKED')
        for k in f['rubric'].values():
            self.assertAlmostEqual(k['weighted'],sum(w*v for w,v in zip(k['weights'],k['scores'])))
        rows=table('CANDIDATE_REGISTRY.csv')
        self.assertEqual(len(rows),13)
        self.assertFalse(any('OPEN' in row.values() or 'pending' in row.values() for row in rows))

    def test_integrity(self):
        for line in (root/'evidence.sha256').read_text().splitlines():
            h,path=line.split('  ')
            self.assertEqual(h,digest((root/path).read_bytes()),path)

if __name__=='__main__':unittest.main()
