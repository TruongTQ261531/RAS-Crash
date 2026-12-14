# Current actions — academic Q3-first

VZCrash access verified ([run 49303737500](https://github.com/TruongTQ261531/RAS-Crash/actions/runs/49303737500)), revision 42e1482d005c0e545379d6cfa4939486c9fe4249. S1 pilot implemented; [specification](docs/research/S1_VZCRASH_PILOT.md).

1. Inspect S1 VZCrash CPU pilot workflow logs and aggregate metrics. Do not start duplicate job. No final test access.
2. If pilot supports meaningful fusion/robustness/resource tradeoff, run S2 on full train/validation with bounded tuning (at most 12 configurations). Keep official test untouched until model/config selected. Use existing scheduled task for continuation.
3. Freeze selected experiment; run official test once; prepare manuscript based on actual results, Q3 first. No old gates or extra datasets. No raw data, secrets or restricted models in Git.
