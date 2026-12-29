#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export SOURCE_DATE_EPOCH=1770000000 FORCE_SOURCE_DATE=1
for f in main supplement; do
 ( if [[ "$f" == main ]]; then cd manuscript; else cd supplement; fi
  rm -f "$f".{aux,bbl,blg,out}
  pdflatex -halt-on-error -interaction=nonstopmode "$f.tex" >"$f.compile.log"
  if [[ "$f" == main ]]; then bibtex main >>"$f.compile.log"; fi
  for i in 1 2; do pdflatex -halt-on-error -interaction=nonstopmode "$f.tex" >>"$f.compile.log"; done
  pdfinfo "$f.pdf"|grep Pages
  grep -E 'Overfull|undefined|Rerun to get|Missing character' "$f.log"|| true
 )
done
