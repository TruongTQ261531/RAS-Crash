#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON_BIN="${PYTHON_BIN:-$(command -v python3 || command -v python || true)}"
command -v "$PYTHON_BIN" >/dev/null || { echo 'Install Python 3.12 or specify PYTHON_BIN.' >&2; exit 2; }
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export SOURCE_DATE_EPOCH=1770000000
"$PYTHON_BIN" -B - <<'PY'
import sys, importlib.util
need = [k for k in 'numpy pandas scipy matplotlib pytest h5py'.split() if importlib.util.find_spec(k) is None]
if need:
    sys.exit(f"Missing modules {need}. Run {sys.executable} -m pip install -r requirements.txt")
print(sys.executable, sys.version)
PY
sha256sum --quiet -c evidence.sha256
for lock in locks/*.sha256; do
  case "$lock" in locks/mimu_inputs.sha256|locks/rate_input.sha256) continue;; esac
  sha256sum --quiet -c "$lock"
done
"$PYTHON_BIN" -B -c 'import replay; replay.locks(); print("SHA-256 source and study locks verified")'
for script in crosscheck independent measurement_checks verify_summary; do
  "$PYTHON_BIN" -B "$script.py"
done
"$PYTHON_BIN" -B -m pytest -q -s --import-mode=importlib -p no:cacheprovider upgrade/test_science.py
for script in mimu board_axes rate_power verify_upgrade verify_paper; do
  "$PYTHON_BIN" -B "$script.py"
done
if [[ "${1:-}" == "--full" ]]; then "$PYTHON_BIN" -B replay_simulation.py; fi
sha256sum --quiet -c evidence.sha256
echo "PASS offline verification, evidence unchanged."
