"""Stage M post-hoc replay. Read local files only. Never run Stage K's downloader."""
import argparse
import contextlib
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch

import numpy as np

HERE = Path(__file__).resolve().parent
D = HERE.parent
K = D / 'stage_k_scientific_strengthening'
L = D / 'stage_l_final_validation'
sys.path[:0] = [str(p) for p in (HERE, K, D, D/'stage_g', D/'stage_j_hardening')]
import run_phase5_prospective_confirmation_v2 as frozen
from audit_practical_value import CAND, COMPS
from censored_baseline import solve_censored_gaussian

NEW = 'Gaussian_Censored_Likelihood'
OLD = (*COMPS, CAND)
KEY = ('track', 'platform', 'sequence', 'win_id', 'channel', 'scenario', 'method')


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def save(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + '\n')


def cache_audit(cache):
    nav = json.loads((K/'phase5_k_download_receipt.json').read_text())['priority_a_navinst']
    items = [('navinst/urban02_chunks_100_299.bin', nav)]
    for obj in json.loads((K/'phase5_boreas_rt_download_receipt.json').read_text())['objects']:
        items.append(('boreas_rt/' + obj['sequence'] + '/' + obj['relpath'], obj))
    files = []
    for name, spec in items:
        path = cache / name
        actual = sha(path) if path.is_file() else None
        size = path.stat().st_size if actual else None
        ok = size == spec['bytes'] and actual == spec['sha256']
        files.append(dict(name=name, expected_bytes=spec['bytes'], expected_sha256=spec['sha256'],
                          actual_bytes=size, actual_sha256=actual,
                          status='MATCH' if ok else ('MISSING' if not actual else 'MISMATCH')))
    ok = len(files) == 8 and all(f['status']=='MATCH' for f in files)
    return dict(files=files, status='VERIFIED' if ok else 'BLOCKED_INPUT', downloaded_bytes=0)


def jobs_from_cache(cache):
    """Use v2's physical preparation, stopping before job dispatch and score writes."""
    jobs = []

    class Captured(Exception):
        pass

    def capture(fn, args):
        if fn is not frozen._eval_one_window:
            raise ValueError('Unexpected Stage K dispatch')
        jobs.extend(args)
        raise Captured

    with tempfile.TemporaryDirectory() as tmp, contextlib.chdir(tmp):
        dest = Path(tmp) / D.name / K.name
        dest.mkdir(parents=True)
        lock = K/'SHA256SUMS_V2_RFU_FIX.txt'
        shutil.copyfile(lock, dest / lock.name)
        for line in lock.read_text().splitlines():
            _, rel = line.split()
            target = Path(tmp) / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(D.parent/rel, target)
        with patch.object(frozen, 'OUT', str(dest)), patch.object(frozen, 'CACHE_K', str(cache)), \
             patch.object(frozen, 'ProcessPoolExecutor') as pool:
            pool.return_value.__enter__.return_value.map.side_effect = capture
            try:
                frozen.main()
            except Captured:
                pass
        if len(jobs) != 32:
            raise ValueError(f'Expected 32 windows, received {len(jobs)}')
        # The recorded frame/clock calibration must also match.
        name = 'phase5_navinst_verified_alignment.json'
        if json.loads((dest/name).read_text()) != json.loads((K/name).read_text()):
            raise ValueError('Alignment mismatch')
    return jobs


def evaluate(job):
    tr, platform, seq, win, grid, t1c, w1, a1, t2c, w2, a2, gw, ga, scenarios, seed = job
    rng = np.random.default_rng(seed)
    for ch, y1c, y2c, truth in [('wz', w1, w2, gw), ('ay', a1, a2, ga)]:
        gyro = ch == 'wz'
        cfg = frozen.FROZEN_GYRO_CFG if gyro else frozen.FROZEN_ACCEL_CFG
        rail = .20 if gyro else 1.8
        for sc in scenarios:
            t1, y1, t2, y2, tau, mask, _, _ = frozen.apply_fault_scenario(
                sc, grid, t1c, y1c, t2c, y2c, gyro, rng)
            inputs = grid, t1, y1, t2, y2
            common = dict(track=tr, platform=platform, sequence=seq, win_id=win, channel=ch,
                          scenario=sc, seed=seed, fixed_rail=rail, n_primary=len(t1),
                          n_secondary=len(t2), n_grid=len(grid), n_fault=int(mask.sum()))
            results = {}
            try:
                preds, ab = frozen.run_matched_comparator_suite(*inputs, cfg, rail, tau)
                if set(preds) != set(OLD):
                    raise ValueError('Unexpected control set')
                results = {m: dict(x=x, status='RETURNED', iterations=ab['n_iter_used'] if m==CAND else None)
                           for m,x in preds.items()}
            except Exception as exc:
                results = {m: dict(status='SUITE_ERROR', error=repr(exc)) for m in OLD}
            try:
                results[NEW] = solve_censored_gaussian(*inputs, cfg, rail)
            except Exception as exc:
                results[NEW] = dict(status='SOLVER_ERROR', error=repr(exc))
            for method in (*OLD, NEW):
                info = results[method]
                row = dict(common, method=method, status=info['status'], iterations=info.get('iterations'),
                           censored_count=info.get('censored_count'), gradient_inf=info.get('gradient_inf'),
                           error=info.get('error'), prediction_sha256=None, rmse_all=None, rmse_fault=None)
                if 'x' in info:
                    x = np.asarray(info['x'], dtype='<f8')
                    row['prediction_sha256'] = hashlib.sha256(x.tobytes()).hexdigest()
                    if x.shape != truth.shape or not np.isfinite(x).all():
                        row['status'] = 'INVALID_OUTPUT'
                    else:
                        squared = (x-truth)**2
                        row['rmse_all'] = float(np.sqrt(squared.mean()))
                        if mask.any():
                            row['rmse_fault'] = float(np.sqrt(squared[mask].mean()))
                yield row


def score(jobs, out):
    with (K/'PROSPECTIVE_EVALUATION.csv').open() as f:
        locked = {tuple(r[k] for k in KEY): r for r in csv.DictReader(f)}
    expected = set(locked) | {(*k[:-1], NEW) for k in locked}
    seen, issues = set(), []
    with (out/'scores.csv').open('x', newline='') as f:
        writer = None
        for job in jobs:
            for r in evaluate(job):
                if writer is None:
                    writer = csv.DictWriter(f, fieldnames=list(r))
                    writer.writeheader()
                writer.writerow(r)
                k = tuple(r[a] for a in KEY)
                if k in seen or k not in expected:
                    issues.append([k, 'duplicate or unexpected key'])
                seen.add(k)
                if r['status'] not in ('RETURNED', 'CONVERGED_LINEAR', 'CONVERGED_NEWTON'):
                    issues.append([k, r['status']])
                if k in locked:
                    for metric in ('rmse_all','rmse_fault'):
                        v, old = r[metric], locked[k][metric]
                        if not (v is None and old == '') and not (
                            v is not None and old and np.isclose(v, float(old), rtol=1e-8, atol=1e-11)
                        ):
                            issues.append([k, metric, 'historical mismatch'])
            f.flush()
    issues.extend([k, 'missing'] for k in sorted(expected-seen))
    complete = not issues and len(seen)==6160 and len(locked)==5720
    return dict(status='COMPLETE' if complete else 'HOLD', groups=len({k[:-1] for k in seen}),
                unique_rows=len(seen), issues=issues, scores_sha256=sha(out/'scores.csv'))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--cache', type=Path, default=K/'phase5_k_cache')
    cli.add_argument('--out', type=Path, required=True, help='New directory only')
    cli.add_argument('--check-only', action='store_true')
    args = cli.parse_args()
    cache, out = args.cache.resolve(), args.out.resolve()
    if out.is_relative_to(D) and not out.is_relative_to(HERE):
        cli.error('Do not write inside historical stages')
    out.mkdir(parents=True, exist_ok=False)
    for manifest, root in [(L/'INPUT_SHA256.txt', D.parent), (HERE/'SHA256SUMS.txt', HERE)]:
        for line in manifest.read_text().splitlines():
            h, name = line.split('  ', 1)
            if sha(root/name) != h:
                raise ValueError(f'Input mismatch: {name}')
    audit = cache_audit(cache)
    save(out/'cache.json', audit)
    if audit['status'] != 'VERIFIED':
        raise SystemExit('BLOCKED_INPUT: see cache.json')
    if args.check_only:
        return
    try:
        result = score(jobs_from_cache(cache), out)
        if cache_audit(cache) != audit:
            result['status'] = 'HOLD'
            result['issues'].append('cache changed')
    except Exception as exc:
        save(out/'receipt.json', dict(status='HOLD', error=repr(exc)))
        raise
    result['classification'] = 'post-hoc diagnostic on accessed Stage K recordings'
    save(out/'receipt.json', result)
    if result['status'] != 'COMPLETE':
        raise SystemExit('HOLD: inspect all scores and issues')


if __name__ == '__main__':
    main()
