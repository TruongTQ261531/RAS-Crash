#!/bin/bash
set -euo pipefail
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1
tmp=$(mktemp -d "$PWD/.tests.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
cp -r ../kmr_technical/{src,records,results,PROTOCOL.md,GUARD_LOCK.md,RATE_LOCK.md} "$tmp/"
pytest -q -p no:cacheprovider "$tmp/src/test_technical.py" -k 'not test_fresh_ledger and not test_secondary_safeguard'
pytest -q -p no:cacheprovider audit/test_stored.py
