#!/bin/sh
# From a checked-out implementation branch. Never stage the scratch directory.
set -eu
src=$(cd "$(dirname "$0")" && pwd)
pilot="$src/../CODEX_01_SENSOR_VISION_20261216"
work=$(mktemp -d)
echo "Private recovery directory $work"
umask 077
cp "$src"/*.py "$src"/*.json "$src"/*.b64 "$src"/smoke.sh "$work/"
cp "$pilot"/fetch.py "$pilot"/pilot.py "$pilot"/offline.py "$work/"
cd "$work"
python recovery_checks.py --self-test
python reference_contract.py
python check_results.py
python fetch.py
cmp receipt.json "$pilot/receipt.json"
python prepare_v3.py --acquire
cmp split.json "$src/split.json"
cmp extended_ranges.json "$src/extended_ranges.json"
python offline_run.py verify_ranges.py
for name in config.json model.safetensors; do
    curl -fsSL --max-time 180 --retry 2 "https://huggingface.co/facebook/dinov2-small/resolve/ed25f3a31f01632728cabb09d1542f84ab7b0056/$name" -o "$name"
done
python offline_run.py extract.py
python offline_run.py audit.py
cmp audit.json "$src/audit.json"
python offline_run.py dino.py
python offline_run.py learn.py sensor
python offline_run.py learn.py vision
for name in evaluate adapt challenge diagnostics spatial calibrate export; do
    python offline_run.py "$name.py"
done
base64 -d dev.json.gz.b64 | cmp - dev.json.gz
sh smoke.sh
for mode in reload_timing reuse_timing reuse; do python offline_run.py bench.py "$mode"; done
python check_results.py
