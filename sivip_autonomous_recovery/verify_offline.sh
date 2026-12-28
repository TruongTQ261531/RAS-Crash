#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
python -B -c 'import replay; replay.locks(); print("SHA-256: source and study locks verified")'
python -B crosscheck.py
python -B independent.py
python -B measurement_checks.py
python -B verify_summary.py
