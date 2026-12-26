#!/bin/sh
set -eu
cd "$(dirname "$0")"
export SOURCE_DATE_EPOCH=1798243200
latexmk -pdf -halt-on-error -interaction=nonstopmode main.tex
