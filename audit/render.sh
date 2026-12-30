#!/bin/bash
set -euo pipefail
dest=${1:-audit/receipts/pages}
for pages in 10 8; do
  tag="$pages"_page
  mkdir -p "$dest/$tag"
  for doc in main supplement; do
    pdftoppm -png -r 150 "release_packages/$tag/$doc.pdf" "$dest/$tag/$doc"
  done
done
(cd "$dest"; sha256sum 10_page/*.png 8_page/*.png)
