#!/bin/bash
set -eu
cd "$(dirname "$0")"
for name in article supplement; do
 pdflatex -interaction=nonstopmode -halt-on-error "$name.tex" > "$name.compile.log"
 if test "$name" = article;then bibtex article >> "$name.compile.log";fi
 for i in 1 2;do pdflatex -interaction=nonstopmode -halt-on-error "$name.tex" >> "$name.compile.log";done
 pdfinfo "$name.pdf"|grep Pages
done
