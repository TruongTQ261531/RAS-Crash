# RAS-Crash repository instructions

- Execute in authorized hosted workspaces and standard free GitHub Actions runners. Prefer CPU-compatible methods.
- Use only data releases listed as ELIGIBLE in the [dataset license register](docs/research/DATASET_LICENSE_REGISTER.md). Apply the [open-data policy](docs/research/OPEN_DATA_POLICY.md) before downloading, processing or publishing any data.
- Verify official provenance, ungated public access, a data-specific grant permitting commercial reuse, modification and redistribution, and applicable privacy and third-party rights. Record HOLD for unverified evidence and REJECT for confirmed exclusion.
- Exclude VZCrash and SimRa from all empirical work and derived fixtures. Their published papers are permitted as related work.
- Work without surveys, interviews, recruitment, manual annotation or adjudication, physical device testing, new human-data collection, internal human approval gates, dataset access requests or emails to dataset owners.
- Keep datasets, private records, credentials and large checkpoints out of Git. Review staged changes before publishing.
- Keep synthetic fixtures original and explicitly scoped to software testing. Ground empirical and scientific claims in verified evidence.
- Keep dataset schema, scientific protocol and architecture choices open pending the dataset and novelty workstreams. Use the current status and record verified results as work progresses.

Run `python -m unittest discover -s tests -v` and the synthetic smoke command in the README after modifying the pipeline.
