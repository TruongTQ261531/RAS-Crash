# Temporal pilot — BLOCKED_DEV_INPUT

Preflight stopped at the input inventory on PR #1, commit 83c21ea. No dedicated train, tune and calibration inputs for the five locked folds were available. The combined feature archive cannot serve as a development-only input. No archive, split, checkpoint or prediction file was opened.

No arm was fitted or evaluated. Mean64 replay, paired intervals, visual controls and stopping gates remain unassessed. There is no evidence here for or against sequential features. M1_IMU_HistGB remains the default. Held-out evaluation, v3.2, Q5 and submission remain on hold.

Resumption requires separately supplied, fold-scoped development data with verifiable provenance, original row order, global scene-cluster keys, labels, IMU signals and ordered frame embeddings with quality scores. Each fold must exclude its held-out rows. Any future tune results would remain exploratory because of model selection and shared clusters.
