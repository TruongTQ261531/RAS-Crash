#!/bin/sh
set -eu
unset STRESS
umask 077
src=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
echo "Working directory $work"
cp "$src"/*.py "$src"/*.json "$src"/fold0.b64 "$work/"
cp "$src"/../recovery_v3/reference_contract.py "$src"/../recovery_v3/recovery_checks.py "$work/"
cd "$work"
python recovery_checks.py --self-test
python reference_contract.py
python check.py
if [ "${PILOT:-0}" = 1 ]; then
    mkdir rejected
    (cd rejected && python ../pilot_sim.py)
    python audit.py rejected pilot.json
    cmp pilot.json "$src/pilot.json"
fi
python sim.py
python audit.py . cohort.json
cmp cohort.json "$src/cohort.json"
python motion.py
for name in train fusion staged; do
    python "$name.py"
    STRESS=1 python "$name.py"
done
for name in base fusion staged noise_base noise_fusion noise_staged; do
    cmp "$name.json" "$src/$name.json"
done
python perturb.py
python recovery.py
python export.py
cmp fold0.b64 "$src/fold0.b64"
python missing.py
python replay.py --example > request.jsonl
python replay.py < request.jsonl
python benchmark.py
python check.py
