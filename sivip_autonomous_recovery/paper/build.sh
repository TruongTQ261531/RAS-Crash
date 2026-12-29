#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export SOURCE_DATE_EPOCH=1770000000 FORCE_SOURCE_DATE=1
for name in article supplement; do
  pdflatex -interaction=nonstopmode -halt-on-error "$name.tex" > "$name.compile.log"
  if [[ "$name" = article ]]; then bibtex article >> "$name.compile.log"; fi
  for round in 1 2; do
    pdflatex -interaction=nonstopmode -halt-on-error "$name.tex" >> "$name.compile.log"
  done
  pdfinfo "$name.pdf" | grep Pages
  if grep -E '(^!|Overfull|undefined|Missing character|Rerun to get cross-references right)' "$name.log"; then exit 1; fi
  pdftotext "$name.pdf" - | awk '/\?\?/{bad=1} END {exit bad}'
  echo "$name clean final pass"
done
test "$(grep -c '^\\bibitem' article.bbl)" -eq "$(grep -c '^@' sources.bib)"
