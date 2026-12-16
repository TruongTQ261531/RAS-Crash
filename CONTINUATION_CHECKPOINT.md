# Recovery checkpoint • 2026-12-16

CODEX-01.1–01.4 COMPLETED / FAIL. Engineering replay COMPLETED / HOLD for final integration. No outstanding background jobs required. Do not run CODEX-02–04, tune on reserved events or deploy. Start from the implementation branch tip, read [decision](docs/research/recovery_v3/README.md), then run the following evidence check from the repository root.

```sh
python -m unittest discover -s tests -p test_v3_recovery.py -v
```

For independent CPU reproduction see [runbook](docs/research/recovery_v3/RUN.md). Checkpoint IDs for the acquisition, initial comparison and follow-up models are db6c7fb, 711bfce and 1cedb8b. The private caches can be rebuilt from public ranges. No data or credential transfer required. Resume scientific work only on new evidence addressing pairing utility and group provenance. No claim of independent review.
