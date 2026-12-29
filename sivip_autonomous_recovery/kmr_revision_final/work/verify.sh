#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
bin=$(command -v "${PYTHON_BIN:-python3}")
root=$PWD
(cd .. && sha256sum --quiet -c evidence.sha256)
(cd ../kmr_core && sha256sum --quiet -c evidence.sha256)
sha256sum --quiet -c evidence.sha256
for f in extended selector alignment measured score direct revision_lock downstream; do sha256sum --quiet -c "$f.sha256"; done
echo 'PASS parent, KMR and protocol manifests'
"$bin" -B -m pytest -p no:cacheprovider -q -s test_kmr.py test_acquisition.py test_revision.py
"$bin" -B audit_revision.py
"$bin" -B validate.py
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -R . "$tmp/kmr_core"
cd "$tmp/kmr_core"
rm -f paper/*.aux paper/*.log paper/*.blg paper/*.out paper/*.bbl paper/{article,supplement,trace_duality,selective}.pdf
"$bin" -B summarize.py
"$bin" -B displays.py
"$bin" -B analysis_tables.py
bash paper/build.sh
for f in decision.json *.csv paper/*.tex paper/*.pdf paper/article.bbl; do
    cmp "$root/$f" "$f"
done
echo 'PASS summary, tables, figures, manuscript and supplement byte comparison'
pdftotext -layout paper/article.pdf "$tmp/article.txt"
grep -q '360/432' "$tmp/article.txt"
grep -q 'constant spin about x' "$tmp/article.txt"
pdftotext -f 4 -l 4 paper/supplement.pdf "$tmp/s4.txt"
grep -q '^S4' "$tmp/s4.txt"
test "$(pdfinfo paper/article.pdf | awk '/^Pages:/ {print $2}')" = 10
test "$(pdfinfo paper/supplement.pdf | awk '/^Pages:/ {print $2}')" = 4
echo 'PASS B3, spin axis, S4, 10+4 pages'
"$bin" -B report_audit.py
