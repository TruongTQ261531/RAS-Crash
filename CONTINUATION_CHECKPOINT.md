# V3 checkpoint 2 • 2026-12-16

Acquisition and duplicate screen at db6c7fb3aab990c0ee9e6c37c3d38aa58d632016. Initial recovery COMPLETED / FAIL. See docs/research/recovery_v3/results96.json. Corrected FPs cost recall. CNN stronger in pooled outer predictions than unstable inner selector. Mmean above prevalence but pairing benefit unresolved. Keep holdouts sealed.

From private run directory with intermediate scores run `python offline_run.py adapt.py`. Three seeds for CNN, temporal MobileNet and DINO heads. Compare seed average CNN, equal RF/dynamic/CNN pool, RF ending at peak on available prefix as sensitivity, each with Mmean, temporal heads and additive/asymmetric corrections. Check a more conservative training recall target of .95 alongside .90 to diagnose recall shortfall. No selection on final test. Run real development-only engineering replay separately.
