#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash build.sh >audit/build.log
cat audit/build.log
tmp=$(mktemp -d "$PWD/.compile.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
cp -r manuscript supplement build.sh "$tmp/"
cd "$tmp"
sed -i 's/^\\blindedtrue/\\blindedfalse/' manuscript/author_config.tex
bash build.sh >../audit/unblinded_build.log
pdftotext manuscript/main.pdf - | grep -i 'pending confirmation' |head
cp manuscript/main.log ../audit/unblinded.log
