#!/bin/sh
set -eu
python -m compileall -q ./*.py
python recovery_checks.py --self-test
python reference_contract.py
python check_results.py
python offline_run.py bench.py check
python offline_run.py bench.py example
python offline_run.py replay.py < private_request.jsonl > private_reply.jsonl
python - <<'PY'
import json
a=json.load(open('private_reply.jsonl'))
assert a['event_id']=='demo-000' and a['reason']=='fusion'
assert abs(a['fused_score']-.0013581942656735989)<1e-5
print('Real development replay passed')
PY
