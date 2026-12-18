#!/usr/bin/env bash
set -euo pipefail
unset MOUNT
cp DATA_PROVENANCE.json reference.json
cp model.b64 reference.b64
python split.py
python simulate.py
python audit.py
cmp DATA_PROVENANCE.json reference.json
python features.py
python slider.py
for panel in . tray; do
  mkdir -p "$panel"
  (
    cd "$panel"
    root=.
    if [[ "$panel" == tray ]]; then
      export MOUNT=tray
      root=..
      for n in TRAINA CALA DEVELOPMENTA DEVELOPMENTB; do
        ln -sf "../$n.npy" "../$n.npz" .
      done
    fi
    python "$root/learn5.py"
    python "$root/pilot5.py"
    python "$root/evaluate5.py"
    python "$root/rescue.py"
    python "$root/robustfit.py"
    python "$root/rescue.py" --robust
    python "$root/matched.py"
  )
done
cp tray/m4.csv tray_m4.csv
cp tray/m5.csv tray_m5.csv
cp tray/matched_metrics.csv tray_matched_metrics.csv
cp tray/matched_pairs.csv tray_matched_pairs.csv
cmp model.b64 reference.b64
python validity.py
python transfer.py
python stress5.py
python replication.py
python -B bench.py --smoke
python -B bench.py
