# P02 — Targeted prior-art review, 2026-12-08
Status CONDITIONAL GO for a narrowed candidate; not systematic-review completion or confirmed novelty. Search: web queries for vehicular crash multimodal SSL, sensor corruption/missing modalities, normal-only calibration, smartphone road anomaly cross-domain. Publisher abstracts/landing pages reviewed; no exhaustive database export or full-text verification of every paper.
## Prior-art matrix
| Source | Existing contribution | Implication |
|---|---|---|
| https://doi.org/10.1109/TITS.2021.3114816 (online 2021; issue 2022) | IMU/GPS contrastive SSL, augmentation, crash and severity | Reject generic multimodal SSL novelty |
| https://huggingface.co/datasets/vzc-research-chapter/VZCrash ; https://arxiv.org/abs/2606.06074 | Large ego crash telemetry benchmark | Related work only; no dependence on firmware fields |
| https://doi.org/10.1145/3746027.3754766 (2025) | Missing-modality industrial anomaly benchmark | Missing modalities alone not novel |
| https://www.mdpi.com/1424-8220/26/8/2419 (2026) | Detect and Repair self-supervised wearable sensing | Generic masking/fusion not novel |
| https://arxiv.org/abs/2610.29621 (2026 preprint) | Reliability weighted probabilistic fusion | Generic reliability weighting not novel |
| https://proceedings.mlr.press/v329/xu26a.html (2026) | Conformal time-series anomaly thresholds | Calibration alone not novel |
| https://pmc.ncbi.nlm.nih.gov/articles/PMC13611024/ (2026) | Causal sensor anomaly detection, support gating, normal calibration, leakage controls | Closest methodological warning; verify full-text before freeze |
| https://doi.org/10.1109/ACCESS.2025.3586812 | Smartphone IMU road anomaly CNN | Road anomaly fusion/classification not novel |
| https://doi.org/10.1109/access.2026.3712035 | Dual-filter IMU fusion, leakage-safe imbalance handling, cross-vehicle validation | Group splits and fusion not standalone novelty |
| https://doi.org/10.1038/s41597-026-07072-y | RoadSens-4M road anomaly dataset/classification | Candidate evaluation domain; not crash |
## Candidate ranking (qualitative, not acceptance probability)
A: naturalistic crash vs near-crash under sensor quality degradation. Best original-task fidelity; blocked on 100-Car rights and data contract, limited positives.
B: normal-only sensor-quality-conditioned road-impact anomaly detection with cross-source transfer, structured corruption and explicit abstention. Preferred fallback to validate; STRIDE and RoadSens candidates; not equivalent to crash detection. No verified novelty yet.
C: controlled crash pulse observability under saturation and missingness using NHTSA. Separate measurement study, no real-road recall/FPR; file rights and literature unresolved.
## Candidate B method and falsification
Separate observed missingness, saturation (which can be a real impact cue), and residual anomaly evidence. Compare per-channel standardized residuals, ordinary fusion, corruption-trained fusion, quality-conditioned calibration alone, and combined quality-conditioned scoring plus selective abstention. No oracle corruption severity at inference; use only observed quality diagnostics and available masks. No labels for fitting normal-only detector/threshold; predeclare normal-label provenance and calibration groups. Do not claim conformal coverage under arbitrary shift or dependence.
RQ1: does conditioning improve false positive rate stability at matched development operating point under held-out structured corruption? RQ2: does it improve event AP/recall without hiding missed events by abstention? RQ3: does it transfer to independently collected road-impact datasets?
Primary candidate endpoint: worst predeclared corruption-group FPR at fixed normal-calibration threshold, with anomaly recall and coverage constraints; report AP, unconditional recall, risk-coverage, clean performance, paired group-bootstrap CIs. Treat abstentions as non-detections for unconditional recall, separately report coverage. Predeclare meaningful margins on development evidence before held-out evaluation. Group split by source session/vehicle as available BEFORE windowing/corruption; same event and variants never cross partitions; no test tuning. Avoid row-level pseudo-replication. Cross-source labels must align; do not combine dataset-specific class labels. If insufficient independent groups or clean normal labels, NO-GO for corresponding claim.
Baselines: peak/jerk, robust statistical score, Isolation Forest, AE/TCN-AE, unweighted fusion, modality dropout, calibration-only, supervised reference separately. CPU-first.
Contribution claim conditional on evidence: characterize when observable sensor damage vs physical impact changes normal-only alarm calibration and whether selective scoring improves worst-group performance without sacrificing unconditional detection. This is a testable application-specific hypothesis, not a demonstrated new algorithm.
## Scope boundaries
No real crash recall from road bumps; no phone deployment or SOS claims; no real-time claim from post-event windows; no synthetic software tests as research results. P03 remains blocked pending rights, normal labels, independent groups, targeted full-text overlap review and resource feasibility. No surveys or human intervention.
