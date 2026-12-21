# Master execution status

## SynSHRP2 / QAF-SV / PAA

The [v3.1 evaluation](reports/qaf_sv_v3_1/README.md) is locked on `test`. [T1](reports/qaf_sv_t1_aug_diag/T1_DIAGNOSTIC_SUMMARY.md) is complete on `tune` (Branch A). Both paired recall intervals against augmentation-matched controls include zero. Reuse of M6 selection data limits T1 to exploratory diagnosis.

[T4b](reports/paa_manuscript_t4b/T4B_RECONCILIATION_AUDIT.md) unblocked Table 6 after re-verifying the current unit suite (8/8). The original T1 run lacks a historical test log. M1_IMU_HistGB remains the default. Q5 = AWAITING_REAL_JPEGS. T5 = HOLD.

T3b covers public evidence checks and manuscript preparation. Submission and new experiments remain outside scope.

## VZCrash / IJVD

| Workstream | Status | Evidence or dependency |
| --- | --- | --- |
| S1 VZCrash | Complete; exploratory fusion benefit | [S1 specification](docs/research/S1_VZCRASH_PILOT.md), [authorized read](https://github.com/TruongTQ261531/RAS-Crash/actions/runs/49303737500). No test access. |
| S2 VZCrash | Complete; full official train/validation | [S1 results and S2 decision](docs/research/S1_VZCRASH_RESULTS.md). Test subsequently evaluated once under frozen protocol. |
| S2-F | Complete, experiments closed | [Final results](docs/research/S2_FINAL_RESULTS.md) |

S2 complete: 137954 train, 27175 validation; clean fusion AP 0.973176, augmented fusion mean stress AP 0.968517. [Aggregate](docs/research/s2_vzcrash_aggregate.json). [Frozen final protocol](docs/research/s2_final_freeze.json). Final test complete. No SOTA claim.


S3: working manuscript drafted from frozen S2-F evidence, aggregate checks passed; venue and targeted novelty review recorded. [Draft](docs/research/S3_MANUSCRIPT_DRAFT.md) | [Review](docs/research/S3_SCIENTIFIC_REVIEW.md). No new test access.

S3 consolidated scientific review and manuscript revision complete. [Revised manuscript](docs/research/S3_MANUSCRIPT_DRAFT.md) | [S3 final review](docs/research/S3_FINAL_REVIEW.md) | [all final metrics](docs/research/S3_final_metrics.csv). IJASTECH removed as default due to explicit AI drafting prohibition; IJVD Q3 preferred candidate, subject to author review. S4 only; no further experiments.

## Historical feasibility and earlier protocols

| Workstream | Status | Evidence or dependency |
| --- | --- | --- |
| P00.5 Cloud feasibility | Complete for CPU engineering | [Cloud capability](docs/research/P00_5_CLOUD_CAPABILITY.md) |
| P01.1 Repository bootstrap | Complete | Existing scaffolding, policy and CI |
| P01.0 Open Dataset & License Audit | Targeted audit complete | [Historical audit](docs/research/P01_0_OPEN_DATA_AUDIT_20261208.md) and [current register](docs/research/DATASET_LICENSE_REGISTER.md) |
| P01.2 Open-data feasibility | Priority metadata check complete | Both versioned Figshare licenses verified. Four priority releases remain HOLD. [Feasibility report](docs/research/P01_2_FEASIBILITY_20261208.md) |
| P01.2 Independent engineering and verification | Complete | 40 cloud unit tests passed, including five development evidence checks. Independent smoke manifests matched. [Verification](docs/research/P01_2_DEVELOPMENT_EVIDENCE_20261211.md#independent-engineering-and-verification) |
| P01.2 Bounded empirical inspection | Blocked | Zero eligible inputs. Label provenance, independent group support, amplitudes, clipping and transfer remain unmeasured. [Eight evidence requirements](docs/research/P01_2_DEVELOPMENT_EVIDENCE_20261211.md#eight-evidence-requirements) |
| P01.3 Final open-data feasibility | Complete. Empirical NO-GO | Zero eligible releases after the bounded official-source review. Empirical work closed for the audited releases. [Decision and evidence](docs/research/P01_3_FINAL_OPEN_DATA_FEASIBILITY_20261211.md) |
| P02 Novelty & Research Gap | Targeted review complete, validation open | [Prior-art review](docs/research/P02_NOVELTY_REVIEW_20261208.md) |
| P02.5 Focused validation | Focused round complete. Historical CONDITIONAL GO for B′; superseded by P02.7 HOLD | [Focused review](docs/research/P02_5_FOCUSED_NOVELTY_VALIDATION_20261208.md) and [verified RC-WMRAD comparison](docs/research/P01_2_DEVELOPMENT_EVIDENCE_20261211.md#closest-prior-art-follow-up). Broader novelty remains open. |
| P02.6 Scientific feasibility | Focused round complete; B′ conditional; empirical NO-GO today | [Decision and analytical checks](docs/research/P02_6_SCIENTIFIC_FEASIBILITY_DECISION_20261211.md) |
| P02.7 Post-NO-GO contribution reassessment | Complete; B′ method claim weakened, alternative scope not adopted | [Analytical falsification and scope candidates](docs/research/P02_7_POST_NOGO_REASSESSMENT_20261213.md). Finite mathematical checks, not empirical data. |
| P02.8 Original topic recovery | Complete targeted round; conditional GO simulation-only R1; original real crash NO-GO | [Recovery report](docs/research/P02_8_ORIGINAL_TOPIC_RECOVERY_20261213.md). DaRUS scoped public file metadata, analytical checks; no payload or training. |
| P02.9 Scope recovery | Targeted round complete; R2a conditional development-only audit; R1 NO-GO, R2b HOLD, R3 reserve | [Decision and timing check](docs/research/P02_9_SCOPE_RECOVERY_20261213.md) |
| P03 protocol | Blocked. Conditional draft only | Exact eligible release, development feasibility, remaining novelty validation and scope decision. [P03 handoff](docs/research/P01_3_P03_HANDOFF_20261211.md) |
| Empirical crash evaluation | Blocked | No eligible naturalistic crash release |
| D11 metadata follow-up | Complete. HOLD | One acquisition lineage. Both supplement endpoints returned HTTP 403 to HEAD. File-specific grant, package and privacy remain unverified. [D11 evidence](docs/research/P01_3_FINAL_OPEN_DATA_FEASIBILITY_20261211.md#d11--publisher-supplements-for-puebla-road-events) |
| P01.4-R | Full R1 NO-GO. Simulation development inspected | [Evidence](docs/research/P01_4_R.md). Independent groups, frame and velocity history unresolved. ISO and test locked. |
| R2a | DEV experiment complete. Conditional replication only | [Phase evidence](docs/research/R2A.md). R2b training and P03 blocked. |
| P02.10 | Aggregate audit complete; conditional independent-evidence gate | [Audit, baseline challenge, prior art and scope](docs/research/P02_10_EMPIRICAL_NOVELTY_20261213.md). 1416 rows, 6539 checks, no failures; no independent replication or training. |
| P01.5-R | Independent replication NO-GO. R2a descriptive only | [Official evidence](docs/research/P01_5_R.md). Scooter v1.1 HOLD. No timed collision reference or verified independent calibration. No baseline comparison or R2b training. |
| P02.11 Scope reset | Complete. R2-F GO for bounded protocol implementation/freeze; R3 numerical feasibility smoke executed (81 integrations); physical validity unresolved | [Scope and evidence](docs/research/P02_11_SCOPE_RESET_20261213.md). External replication/R1/R2b NO-GO unchanged. No ISO access in this round. |
| P03-F limited within-release confirmation | Closed, inconclusive. 0/3 reversals, 22/25 excluded | [Results and frozen receipt](docs/research/P03_F_RESULTS.md). ISO consumed once, testData sealed. |
| R3 physical feasibility | Numerical pass, physical NO-GO | [Reference assessment](docs/research/P03_F_RESULTS.md). No validated long trajectories, SSL or manuscript submission. |
| Academic Q3-first reset (2026-12-14) | Historical planning decision | [Current plan](docs/research/ACADEMIC_Q3_PLAN.md). VZCrash candidate, DaRUS immediate fallback. No new data or model results. |
