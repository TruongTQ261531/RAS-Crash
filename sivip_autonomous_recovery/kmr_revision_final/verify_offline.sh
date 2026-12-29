#!/usr/bin/env bash
# Rebuild only in a scratch directory, from the authenticated stored outputs.
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH="$PWD/.deps"
export SOURCE_DATE_EPOCH=1770000000 FORCE_SOURCE_DATE=1
sha256sum -c --quiet manifests/OUTPUT_SHA256.txt
sha256sum -c manifests/diagnostic_lock.sha256
echo "Stored payload checksums OK"
base=$PWD
tmp=$(mktemp -d "$base/.verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
export MPLCONFIGDIR="$tmp/.mpl"
python - "$tmp" <<'PY'
from pathlib import Path
import sys,shutil
dest=Path(sys.argv[1])
for line in Path('manifests/OUTPUT_SHA256.txt').read_text().splitlines():
    p=Path(line.split('  ',1)[1])
    assert not p.is_absolute() and '..' not in p.parts
    (dest/p).parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(p,dest/p)
PY
cd "$tmp"
python -B audit/bounds.py >/dev/null
cmp audit/EQ3_SENSITIVITY_TABLE.csv "$base/audit/EQ3_SENSITIVITY_TABLE.csv"
for pass in 1 2; do
  python -B audit/audit_all_tables_and_math.py >/dev/null
  cmp audit/tables_assert_receipt.json "$base/audit/tables_assert_receipt.json"
  for f in manuscript/*.tex supplement/*.tex; do cmp "$f" "$base/$f"; done
  echo "Regeneration $pass matches stored TeX byte for byte"
done
python -B audit/figures.py
bash build.sh
python -B -m pytest -q -p no:cacheprovider
for f in manuscript/*.pdf supplement/supplement.pdf audit/EQ3_SENSITIVITY.pdf; do
 if cmp -s "$f" "$base/$f"; then echo "Byte match $f"
 else echo "PDF bytes differ $f (check toolchain and fonts)" >&2
      for path in "$f" "$base/$f"; do pdftotext -layout "$path" -|sha256sum; done
      exit 1
 fi
done
echo "Offline check passed"
