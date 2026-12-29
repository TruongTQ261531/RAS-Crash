#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p audit/pages
for f in manuscript/main supplement/supplement audit/EQ3_SENSITIVITY; do
 pdftoppm -scale-to 1300 -png "$f.pdf" "audit/pages/$(basename "$f")"
done
