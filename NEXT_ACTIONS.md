# Current actions — academic Q3-first

The user configured HF_TOKEN as a GitHub Actions repository secret (screenshot, not yet validated). Follow the [current plan](docs/research/ACADEMIC_Q3_PLAN.md).

1. S1 started: [.github/workflows/s1-vzcrash.yml](.github/workflows/s1-vzcrash.yml) verifies authenticated reads of one train and one validation Parquet footer only. It prints schema/counts, no secrets or records. Trigger on relevant main push or manually. Do not access test. Access success is not yet recorded.
2. On successful access, confirm current documented label mapping and sensor units, implement and run the small CPU peak/feature-classifier train/validation pilot. No raw artifacts, no test tuning, no unnecessary research gates.
3. If access genuinely unavailable, use the DaRUS fallback in the current plan. Keep Q3 first; Q2 only if same evidence suffices.
