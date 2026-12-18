# Rebuild in disposable cloud storage

Run from the implementation branch root on Linux x86-64 with CPython 3.12.16. Copy only code and public research artifacts. This script overwrites outputs inside the temporary directory only. No reserved-data flag exists in the runner. The ordinary CI test validates committed evidence without downloading ML wheels. For live model execution use [ENGINEERING.md](ENGINEERING.md).

```bash
set -eu
work=$(mktemp -d)
cp -R docs/research/recovery_v5 "$work/"
mkdir "$work/recovery_v3" "$work/recovery_v4"
cp docs/research/recovery_v3/{reference_contract,recovery_checks}.py "$work/recovery_v3/"
cp docs/research/recovery_v4/motion.py "$work/recovery_v4/"
cd "$work/recovery_v5"
python3.12 -m venv "$work/venv"
. "$work/venv/bin/activate"
python -m pip install -r requirements.txt
bash run.sh
```

Use Bash. The CPU PyTorch wheel requires access to its public index. Weights ship as compressed JSON in Base64 with a pinned digest. The original 16 December training stack is in requirements.txt. The 18 December AMD run used filelock 4.6.1 in place of 4.2.4. Check hardware and installed versions before interpreting small float changes. Group folds, thresholds, normalization and stress streams are implemented in the source. Thread counts are set at import. The simulator and the training pipeline run on CPU. No sample or weight download is required.

The original Intel tables stay intact. Running the reproduction compares the original and regenerated tables in replication.py. The full MODEL_RESULTS table is details.csv followed by tray/details.csv with one header. ABLATION_RESULTS is the corresponding effects.csv pair. Run the published Intel and AMD hashes against their own artifacts. Neural scores can vary slightly across processors. Exact model checks cover the non-neural M1 export. M2–5 are experimental fits reconstructed by the commands, with no deployment selection. Latency and memory will vary. The CI evidence test is separate from a full training run.

For an independent check of the thresholds see [protocol.md](protocol.md), [N1.md](N1.md) and [recovery.md](recovery.md). The original interrupted augmentation fit is invalid. Its repeated random stream prefix was removed before the reported restart. All reported M5 results use seeds 732/733/731. The clean development group order remains identical. The script never copies external or frozen samples.
