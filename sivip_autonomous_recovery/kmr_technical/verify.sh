#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
base=$PWD
if [[ -e SHA256SUMS ]]; then sha256sum --quiet -c SHA256SUMS; fi
sha256sum -c records/{rate,simulation,guard}.sha256
tmp=$(mktemp -d "$base/.verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 MPLCONFIGDIR="$tmp/.mpl"
cp -r src records manuscript supplement results *.md build.sh "$tmp/"
cd "$tmp"
python -B src/report.py >generated.log
python -B src/figures.py
for f in results/{fresh_summary,fresh_slices,stress_slices,paired,guard_summary,record_intervals,rate_summary,paired_rates,objective_only}.csv results/diagnostic_decision.json manuscript/{branches,prospective,records,rescue}.tex; do
 cmp "$f" "$base/$f"
done
echo "Four new TeX tables and numerical summaries match byte for byte."
python -B -m pytest -q -p no:cacheprovider src
bash build.sh
for f in manuscript/main supplement/supplement; do
 if grep -E 'Overfull|undefined|Rerun to get|Missing character' "$f.log"; then exit 1; fi
 pages=$(pdfinfo "$f.pdf" | awk '/^Pages:/ {print $2}')
 if [[ "$f" == manuscript/main ]]; then test "$pages" = 10; else test "$pages" = 4; fi
done
for f in manuscript/{main,stress_branch}.pdf supplement/supplement.pdf results/degradation.pdf; do
 cmp "$f" "$base/$f"
 echo "$f byte-identical"
done
echo "Stored-output verification passed"
