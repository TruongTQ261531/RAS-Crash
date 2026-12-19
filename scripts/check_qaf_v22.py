"""Verify aggregate v2.2 evidence without loading private inputs or running inference."""
from hashlib import sha256
from math import ceil
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1]/"reports/qaf_sv_v2"


def table(name, keys, size):
    df = pd.read_csv(OUT / (name + ".csv"))
    if df.duplicated(keys).any() or len(df) != size:
        raise ValueError("Duplicate or missing rows in " + name)
    return df


def main():
    base = ["mode", "fold"]
    alarm = base + ["protocol", "model", "alpha"]
    cal = table("calibration", alarm, 720)
    cap = [max(0, n - ceil((n + 1) * (1-a))) for n, a in zip(cal.n0, cal.alpha)]
    np.testing.assert_array_equal(cal.budget, cap)
    if not (cal.equal & cal.fp.le(cap) & cal.fixed_fp.le(cal.fp)).all():
        raise ValueError("Calibration invariant violation")
    stress = table("cal_dropout_check", alarm, 240)
    hard = stress[stress.model != "M5_no_fallback"]
    if not (hard.equal & hard.fallback.gt(0) & hard.imu_rows.eq(653)).all():
        raise ValueError("Invalid dropout decision check")
    params = table("parameters", base + ["model"], 40)
    if not (params.b0.between(-10, 10) & params.bI.between(0, 20) & params.bV.between(0, 20)).all():
        raise ValueError("Invalid mixture parameters")
    for q in ["qV", "qI"]:
        if not params.loc[params.model == "M5_no_" + q, "b" + q[-1]].eq(0).all():
            raise ValueError("Ablation constraint failed")
    scores = table("metrics", alarm + ["scenario"], 4320)
    np.testing.assert_allclose(scores.recall, scores.tp/scores.n1)
    np.testing.assert_allclose(scores.fpr, scores.fp/scores.n0)
    sub = scores[scores.scenario == "cam_dropout"]
    check = base + ["protocol", "alpha"]
    ref = sub[sub.model == "M1_IMU_HistGB"].set_index(check).sort_index()
    for m in ("M5_QAF_SV_v2", "M5_no_qI", "M5_no_qV"):
        got = sub[sub.model == m].set_index(check).sort_index()
        np.testing.assert_array_equal(ref[["tp", "fp"]], got[["tp", "fp"]])
    route = table("routing", base + ["scenario"], 60)
    np.testing.assert_allclose(route.not_triggered + route.triggered_fallback + route.triggered_fused, 1)
    table("shuffle", base + ["scenario", "how", "seed", "protocol"], 240)
    controls = table("paired", ["mode", "scenario", "protocol", "comparator", "metric"], 198)
    means = table("means", ["mode", "scenario", "protocol", "alpha", "model"], 864)
    for row in controls.itertuples():
        rows = means[(means.alpha == .02) & (means.scenario == row.scenario)
                     & (means.protocol == row.protocol) & (means["mode"] == row.mode)]
        points = rows.set_index("model")[row.metric.lower()]
        np.testing.assert_allclose(row.delta, points["M5_QAF_SV_v2"] - points[row.comparator], atol=1e-13)
    timings = table("benchmark_runs", ["K", "branch", "run"], 1200)
    if not (timings.ms > 0).all() or not timings.groupby(["K", "branch"]).size().eq(200).all():
        raise ValueError("Benchmark incomplete")
    table("benchmark", ["mode", "scenario", "branch"], 18)
    manifest = OUT / "evidence.sha256"
    if manifest.is_file():
        for line in manifest.read_text().splitlines():
            expected, filename = line.split("  ")
            if sha256((OUT/filename).read_bytes()).hexdigest() != expected:
                raise ValueError(filename)
    print("Calibration, model coverage, dropout, pairing and timing checks passed.")


if __name__ == "__main__":
    main()
