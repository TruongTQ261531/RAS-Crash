# Current actions — Q3-first
S1 pilot COMPLETE ([actual results](docs/research/S1_VZCRASH_RESULTS.md)). S2 full train/validation workflow triggered on commit. Do not duplicate active jobs or repeat S1.
1. Read S2 workflow aggregate on completion; assess clean and stress AP, FPR, per-modality ablation and resource cost. If job fails, fix only necessary technical errors (max two attempts).
2. Select compact candidates and comparisons on validation, freeze config and exact code/revision, then one official test run. No test-based tuning. Existing automation RAS-Crash S1–S2 continues this sequence. No model/raw signals/identifiers in Git.
3. Scientific assessment and manuscript Q3-first from actual results. No compulsory Q2, SSL, new dataset or simulator.
