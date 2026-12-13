"""Offline integrity checks on published aggregates only. No signal loading."""
import csv
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'docs/research'


def records(name):
    with (DOC / name).open() as f:
        return list(csv.DictReader(f))


class ReceiptTests(unittest.TestCase):
    def test_dispositions(self):
        receipt = json.loads((DOC / 'p03f_receipt.json').read_text())
        cfg = (ROOT / 'configs/p03f.json').read_bytes()
        self.assertEqual(hashlib.sha256(cfg).hexdigest(), receipt['config'])
        rows = records('p03f_files.csv')
        self.assertEqual([int(r['id']) for r in rows], json.loads(cfg)['ids'])
        self.assertEqual(len(set(r['sha256'] for r in rows)), 25)
        dev = {r['tsv_sha256'] for r in records('DARUS_3301_dev.csv')}
        self.assertFalse(dev.intersection(r['sha256'] for r in rows))
        for r in rows:
            self.assertEqual(r['integrity'], 'pass')
            self.assertEqual(int(r['pre'])+int(r['from_onset']), int(r['rows']))
            if r['status'] == 'short history/horizon':
                self.assertTrue(int(r['pre']) < 50 or int(r['from_onset']) < 101)
                self.assertEqual(r['both'], '')
        included = [r for r in rows if r['status'] == 'included']
        result = receipt['results']['all']
        self.assertEqual(len(included), result['n'])
        for field in ['before', 'after', 'both']:
            self.assertEqual(sum(int(r[field]) for r in included), result[field])
        for r in included:
            self.assertEqual(int(r['both']), int(r['before'])*int(r['after']))

    def test_alarm_partitions(self):
        ids = [r['id'] for r in records('p03f_files.csv') if r['status']=='included']
        rows = records('p03f_alarms.csv')
        keys = [(r['id'],r['rule'],int(r['ms'])) for r in rows]
        self.assertCountEqual(keys, [(i,k,t) for i in ids for k in
                                     ('jerk','paired_peak','shared') for t in (12,50)])
        for r in rows:
            n = 9 if r['rule']=='shared' else 10
            self.assertEqual(int(r['phases']), n)
            for side in ('before_', 'after_'):
                self.assertEqual(sum(int(r[side+k]) for k in
                                     ('hit','miss','late','early','unavailable')), n)
                h = int(r[side+'hit'])
                self.assertEqual(int(r[side+'all']), int(h==n))
                self.assertEqual(int(r[side+'any']), int(h>0))
                self.assertAlmostEqual(float(r[side+'mean']), h/n)
