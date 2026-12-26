# K-MRDS Research Artifact — SIViP (Springer Nature)

**Title:** *Kinematic-Coupled Maximum-Correntropy Multi-Rate Smoothing for Automotive Dual-IMU Signal Restoration and Two-Sensor Fault Isolation*

## 1. Quick Single-Command Verification (Offline, ~10 s, CPU-only)

Requirements: Python 3.10+ with `numpy`, `scipy`, `pandas`, `matplotlib`.

```bash
python3 reproduce.py
```

This verifies:
1. All 6 prospective SHA-256 protocol/code locks (`sivip_discovery_20261223/stage_f/PROTOCOL_SHA256.txt`).
2. All 8 unit, Proposition 1 theoretical, 3D lever-arm kinematic, dual-scale self-healing, and independent dense-matrix solver equivalence tests (`sivip_discovery_20261223/kmrds/test_kmrds.py`).
3. Exact numerical agreement between the frozen Stage G confirmatory CSV/JSON outputs (Studies 0–5) and `sivip_discovery_20261223/manuscript/main.tex`.
4. Vector PDF regeneration of Figures 1–4 (`fig1_proposition1.pdf` through `fig4_ablation_and_stress.pdf`) directly from frozen CSVs and trace snapshots (`traces_for_figures.npz`).

## 2. Optional Full From-Scratch Re-Execution (Public Dataset Re-Download)

Raw third-party sensor payloads are intentionally excluded from this portable archive to keep the package compact and license-clean. To re-download the exact locked subsets (~1.32 GB total) from public endpoints and rerun every locked evaluation from raw CSVs:

```bash
# 1. Verify Stage F SHA-256 lock first
sha256sum -c sivip_discovery_20261223/stage_f/PROTOCOL_SHA256.txt

# 2. Download locked Boreas-RT Tunnel/Freeway + Boreas-2021 + KITTI Raw OXTS subsets
python3 sivip_discovery_20261223/stage_g/download_locked_and_external.py

# 3. Execute Studies 0 & 1 (Blind Sync + 33 Real Hardware DMU41 Dropouts)
python3 sivip_discovery_20261223/stage_g/run_confirmatory_eval.py

# 4. Execute Studies 2, 3, and 4 (40 Locked Tunnel Windows, 8 Baselines, 9 Ablations, Stress Sweeps)
python3 sivip_discovery_20261223/stage_g/run_studies_2_to_5.py

# 5. Execute Study 5 (Boreas-2021 + KITTI Transfer) and extract waveform traces
python3 sivip_discovery_20261223/stage_g/run_study5_and_traces.py

# 6. Regenerate figures and compile manuscript
python3 sivip_discovery_20261223/stage_g/generate_figures.py
```

## 3. Dataset Licenses & Attribution

- **Boreas Road Trip (Boreas-RT)** & **Boreas (2021)**: University of Toronto ASRL (`s3://boreas`), licensed under **CC BY 4.0**.
  - Lisus et al. (2026), arXiv:2602.16870; Burnett et al. (2023), IJRR 42(1–2), 33–42.
- **KITTI Raw Dataset (OXTS)**: Karlsruhe Institute of Technology & Toyota Technological Institute at Chicago, licensed under **CC BY-NC-SA 3.0**.
  - Geiger et al. (2013), IJRR 32(11), 1231–1237.

## 4. Directory Contents

- `reproduce.py`: Single-command clean-room verifier.
- `sivip_discovery_20261223/kmrds/`: Standalone K-MRDS solver, 8 matched baselines, data I/O, and unit/numerical tests.
- `sivip_discovery_20261223/stage_f/`: Calibration (`Skyway`) verification receipts, frozen protocol JSON/summary, and prospective SHA-256 lock.
- `sivip_discovery_20261223/stage_g/`: Locked confirmatory evaluation scripts, full CSV/JSON outputs, mathematical formulation, and vector PDF figures.
- `sivip_discovery_20261223/stage_h/`: Independent adversarial review report, claim provenance map, threats to validity, and evidence gate JSON.
- `sivip_discovery_20261223/manuscript/`: Official Springer Nature `sn-jnl` two-column LaTeX source (`main.tex`, `references.bib`, `sn-jnl.cls`, `sn-mathphys-num.bst`), vector figures, and compiled 10-page `main.pdf`.
