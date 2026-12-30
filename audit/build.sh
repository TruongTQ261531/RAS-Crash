#!/bin/bash
set -eu
export SOURCE_DATE_EPOCH=1767225600
for dir in manuscript supplement;do
  (cd "$dir"
   f=main
   if [ "$dir" = supplement ];then f=supplement;fi
   pdflatex -halt-on-error -interaction=nonstopmode "$f.tex" >/dev/null
   if [ "$f" = main ];then bibtex main >/dev/null;fi
   for pass in 1 2 3; do pdflatex -halt-on-error -interaction=nonstopmode "$f.tex" >/dev/null;done
   pdfinfo "$f.pdf" |grep Pages
  )
done
