"""Run with OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1."""
import hashlib
import json
import os
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from threadpoolctl import threadpool_limits

from . import data, eval as ev, fusion, micro, preflight as pf, v22 as v


def calibration_rows(y, out, limits, context, stress=False):
    n0 = int((y == 0).sum())
    for a in ev.ALPHAS:
        m1 = v.decisions(out, limits, v.M1, a)
        for k in v.MODELS:
            p, s = out[k]
            alerts = v.decisions(out, limits, k, a)
            fp = int((alerts & (y == 0)).sum())
            cap = ev.budget(n0, a)
            mask = s != 2 if s is not None else np.zeros(len(y), bool)
            equal = np.array_equal(alerts[mask], m1[mask])
            if not equal or not np.isfinite(p).all() or (not stress and fp > cap):
                raise RuntimeError(f"BLOCKED cal verification {context} {k} {a} {fp}/{cap}")
            if stress and k in v.ROUTED[:3] and (not np.any(s == 1) or not mask.all()):
                raise RuntimeError("BLOCKED empty dropout check")
            yield dict(**context, model=k, alpha=a, n0=n0, budget=cap, fp=fp,
                       tau=limits[k][a], tau_i=limits[v.M1][a], imu_rows=mask.sum(),
                       fixed_fp=(alerts & mask & (y == 0)).sum(), equal=equal,
                       fallback=(s == 1).sum() if s is not None else 0)


def step2(y, x, vision, split):
    locked, params = {}, []
    for mode in data.MODES:
        for fold in range(5):
            tr, tu, ca = [split[f"{fold}_{k}"] for k in pf.NAMES[:3]]
            train = v.batch(x, vision, tr, mode, "clean", 0)
            tune = v.mixed([v.batch(x, vision, tu, mode, name, 1000+fold) for name in v.MIX])
            pilot = v.Pilot(train, y[tr], split["groups"][tr], tune, np.tile(y[tu], len(v.MIX)), 42+fold)
            thresholds = {}
            for protocol, name in v.PROTOCOLS.items():
                batch = v.batch(x, vision, ca, mode, name, 2000+fold)
                thresholds[protocol] = v.lock(y[ca], pilot.score(batch)[0])
            locked[mode, fold] = pilot, thresholds
            for kind, beta in pilot.gates.items():
                params.append(dict(mode=mode, fold=fold, model=kind, b0=beta[0], bV=beta[1], bI=beta[2],
                    trigger=pilot.trigger, exposure_cut=pilot.cut[0], contrast_cut=pilot.cut[1],
                    C=pilot.lr.C, stack_C=pilot.stack.C, temp_i=pilot.ti, temp_v=pilot.tv,
                    cnn_epoch=pilot.epochs[0], gmu_epoch=pilot.epochs[1],
                    **{"tune_fallback_"+k: r for k, r in pilot.tune_rates.items()}))
            print("Locked", mode, fold, flush=True)
    pd.DataFrame(params).to_csv(pf.OUT/"parameters.csv", index=False)
    return locked


def verify_real_cal(locked, y, x, vision, split):
    checks, stress = [], []
    for (mode, fold), (pilot, limits) in locked.items():
        idx = split[f"{fold}_cal"]
        for protocol, name in v.PROTOCOLS.items():
            batch = v.batch(x, vision, idx, mode, name, 2000+fold)
            context = dict(mode=mode, fold=fold, protocol=protocol)
            checks.extend(calibration_rows(y[idx], pilot.score(batch)[0], limits[protocol], context))
            # Stress decision equivalence with the same real cal IMU. Not a calibration distribution.
            off = v.Batch(batch.x, np.zeros_like(batch.frames), np.zeros_like(batch.quality), True)
            stress.extend(calibration_rows(y[idx], pilot.score(off)[0], limits[protocol], context, True))
    if len(checks) != 720 or len(stress) != 720:
        raise RuntimeError("Incomplete calibration matrix")
    pd.DataFrame(checks).to_csv(pf.OUT/"calibration.csv", index=False)
    pd.DataFrame([r for r in stress if r["model"] in v.ROUTED]).to_csv(pf.OUT/"cal_dropout_check.csv", index=False)
    print("Verified all real calibration budgets and IMU decisions", flush=True)


def single_pass(locked, y, x, vision, split):
    with (pf.CACHE/"test.opened").open("x") as marker:
        marker.write("v2.2 single pass\n")
    for (mode, fold), (pilot, limits) in locked.items():
        idx = split[f"{fold}_test"]
        truth = y[idx]
        for name in ev.SCENARIOS:
            batch = v.batch(x, vision, idx, mode, name, 3000+fold)
            scores, qi, qv, fallback = pilot.score(batch)
            arrays = dict(y=truth, groups=split["groups"][idx], qi=qi, qv=qv, fallback=fallback)
            for model, (p, state) in scores.items():
                arrays[model] = p
                if state is not None:
                    arrays[model+"_state"] = state
                for protocol, t in limits.items():
                    decisions = np.stack([v.decisions(scores, t, model, a) for a in ev.ALPHAS])
                    arrays[model+protocol] = decisions
            if name in ("clean", "imu_degraded"):
                for within in (False, True):
                    for seed in (42, 43, 44):
                        perm = ev.shuffle(truth, within, seed)
                        control = pilot.score(batch.shuffle(perm), only_m5=True)[0]
                        key = ("within_class" if within else "global")+str(seed)
                        arrays[key] = control[v.M5][0]
                        for protocol, t in limits.items():
                            arrays[key+protocol] = v.decisions(control, t, v.M5, .02)
            np.savez(pf.CACHE/f"{mode}-{fold}-{name}.npz", **arrays)
        print("Test locked predictions saved", mode, fold, flush=True)


def main():
    if (pf.CACHE/"test.opened").exists():
        sys.exit("Test already opened. Use cached predictions only.")
    audit = json.loads((pf.OUT/"audit.json").read_text())
    path = pf.CACHE/"split.npz"
    if audit["status"] != "PASS" or hashlib.sha256(path.read_bytes()).hexdigest() != audit["split_sha256"]:
        sys.exit("BLOCKED preflight")
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_qaf_sv.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    if not result.wasSuccessful() or result.skipped:
        sys.exit("BLOCKED Gate A")
    torch.set_num_threads(1)
    with threadpool_limits(limits=1):
        y, x, vision = pf.load()
        with np.load(path) as split:
            locked = step2(y, x, vision, split)
            verify_real_cal(locked, y, x, vision, split)
            reference = os.getenv("QAF_LOCK_REFERENCE")
            if reference:
                for name in ("parameters.csv", "calibration.csv", "cal_dropout_check.csv"):
                    if (pf.OUT/name).read_bytes() != (Path(reference)/name).read_bytes():
                        raise RuntimeError(f"BLOCKED changed lock: {name}")
                print("Identical parameters, thresholds and calibration checks", flush=True)
            peers = {mode: (locked[mode, 0][0], locked[mode, 0][1]["cal_clean"]) for mode in data.MODES}
            times = micro.benchmark_server_cpu_micro(peers, x[split["0_cal"]], n_runs=200)
            times.to_csv(pf.OUT/"benchmark_runs.csv", index=False)
            print("Microbenchmark complete", flush=True)
            single_pass(locked, y, x, vision, split)


if __name__ == "__main__":
    main()
