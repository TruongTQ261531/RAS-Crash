"""Regression tests on synthetic inputs and the archived scores only."""
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_practical_value as audit
import replay_cached as replay
import test_censored_and_identifiability as fixtures


def synthetic_job(scenarios):
    t = np.arange(1000) * .005
    b = t[::2] + .001
    rate = .27*np.sin(3*t)
    accel = 2.1*np.cos(2*t)
    return ('fixture', 'synthetic', 'test', 'w0', t, t, rate, accel, b,
            np.interp(b, t, rate)+.002, np.interp(b, t, accel)+.01,
            rate, accel, scenarios, 20261229)


def test_fixture_receipt():
    receipt = fixtures.main()
    expected = json.loads((replay.HERE/'SYNTHETIC_RECEIPT.json').read_text())
    def compare(actual, reference):
        if isinstance(reference, dict):
            assert reference.keys() == actual.keys()
            for key, value in reference.items():
                compare(actual[key], value)
        elif isinstance(reference, float):
            assert math.isclose(actual, reference, abs_tol=1e-12, rel_tol=1e-7)
        else:
            assert actual == reference

    compare(receipt, expected)


def test_existing_scores(tmp_path, monkeypatch):
    monkeypatch.setattr(audit, 'OUT', tmp_path)
    audit.evaluate()
    for name in ('PRACTICAL_VALUE_ALL_COMPARISONS.csv','F1_F5_CONDITIONAL_TRADEOFF.csv',
                 'PRACTICAL_VALUE_RECEIPT.json'):
        assert (tmp_path/name).read_bytes() == (replay.HERE/name).read_bytes()
    with (tmp_path/'PRACTICAL_VALUE_ALL_COMPARISONS.csv').open() as f:
        cells = list(csv.DictReader(f))
    assert len(cells) == 1008
    assert sum(not r['relative_reduction_pct'] for r in cells) == 11
    for r in cells:
        assert sum(int(r[k]) for k in ('strict_wins','ties','losses')) == int(r['n'])


def test_cache_rejects_absent_and_corrupt_files(tmp_path):
    audit = replay.cache_audit(tmp_path)
    assert audit['status'] == 'BLOCKED_INPUT'
    assert len(audit['files']) == 8
    assert sum(f['expected_bytes'] for f in audit['files']) == 255591214
    p = tmp_path/audit['files'][0]['name']
    p.parent.mkdir()
    p.write_bytes(b'invalid fixture')
    assert replay.cache_audit(tmp_path)['files'][0]['status'] == 'MISMATCH'


def test_all_scenarios_match_frozen_evaluator():
    job = synthetic_job(replay.frozen.SCENARIOS)
    original = replay.frozen._eval_one_window(job)
    rows = list(replay.evaluate(job))
    assert len(rows) == 16*14
    control = [r for r in rows if r['method']!=replay.NEW]
    index = lambda r: (r['channel'],r['scenario'],r['method'])
    assert len(original) == len(control) == len(set(map(index,control))) == 16*13
    for r, ref in zip(sorted(control,key=index), sorted(original,key=index), strict=True):
        assert index(r) == index(ref)
        for metric in ['rmse_all','rmse_fault']:
            if math.isnan(ref[metric]):
                assert r[metric] is None and r['n_fault']==0
            else:
                assert r[metric] == pytest.approx(ref[metric], abs=1e-12, rel=1e-10)
    new = [r for r in rows if r['method']==replay.NEW]
    assert len(new) == 16
    assert all(r['status'] in ('CONVERGED_LINEAR','CONVERGED_NEWTON') for r in new)
    assert all(len(r['prediction_sha256'])==64 for r in rows)


def test_hold_and_empty_mask_are_visible():
    job = list(synthetic_job(['F4_DMU_Saturation']))
    job[6] = job[7] = np.zeros(1000)
    held = dict(x=np.zeros(1000), status='NUMERICAL_HOLD', iterations=60)
    with patch.object(replay,'solve_censored_gaussian',return_value=held):
        new = [r for r in replay.evaluate(job) if r['method']==replay.NEW]
    assert len(new)==2
    for r in new:
        assert r['status']=='NUMERICAL_HOLD' and r['iterations']==60
        assert r['rmse_fault'] is None and r['n_fault']==0
        assert r['prediction_sha256']==hashlib.sha256(bytes(8000)).hexdigest()


def test_disposable_dispatch(tmp_path, monkeypatch):
    # No raw records: stub only preparation and check the intercept and write boundary.
    original = replay.frozen.OUT
    expected = list(range(32))

    def prepare():
        dest = Path(replay.frozen.OUT)
        assert dest != replay.K and dest.is_relative_to(Path.cwd())
        assert Path(replay.frozen.CACHE_K) == tmp_path
        for line in (dest/'SHA256SUMS_V2_RFU_FIX.txt').read_text().splitlines():
            digest, path = line.split()
            assert replay.sha(Path(path)) == digest
        name = 'phase5_navinst_verified_alignment.json'
        (dest/name).write_bytes((replay.K/name).read_bytes())
        with replay.frozen.ProcessPoolExecutor(max_workers=4) as ex:
            ex.map(replay.frozen._eval_one_window, expected)
        pytest.fail('Stage K output code must never run')

    monkeypatch.setattr(replay.frozen, 'main', prepare)
    assert replay.jobs_from_cache(tmp_path) == expected
    assert original == replay.frozen.OUT
