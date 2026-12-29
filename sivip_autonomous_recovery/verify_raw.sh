#!/usr/bin/env bash
# Two explicit, already populated input directories. No network transfers.
set -euo pipefail
cd "$(dirname "$0")"
PYTHON_BIN="${PYTHON_BIN:-$(command -v python3 || command -v python)}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
raw="${1:?MAGF-ID local input directory required}"
mimu="${2:?MIMU4444 HDF directory required}"
"$PYTHON_BIN" -B replay.py "$raw"
"$PYTHON_BIN" -B replay_checks.py "$raw"
"$PYTHON_BIN" -B prepare_time.py "$raw"
"$PYTHON_BIN" -B mimu.py "$mimu"
# Optional exact replay of the registered-fit spectra from the static cache.
if [[ -n "${3:-}" ]]; then
  manifest="$PWD/locks/rate_input.sha256"
  (cd "$3"; sha256sum --quiet -c "$manifest")
  "$PYTHON_BIN" -B rate_power.py "$3"
fi
