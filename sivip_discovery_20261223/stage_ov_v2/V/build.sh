#!/bin/bash
set -eu
export SOURCE_DATE_EPOCH=1798322400
for name in main supplementary_material;do
 latexmk -pdf -halt-on-error -interaction=nonstopmode "$name.tex"
done
