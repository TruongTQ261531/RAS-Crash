# RAS-Crash 2.0 • 2026-12-16

**NO-GO for downstream work.** The implementation branch preserves the original crash-confirmation task. [Recovery decision, evidence and prior-art assessment](docs/research/recovery_v3/README.md) · [Runbook](docs/research/recovery_v3/RUN.md) · [Next actions](RAS_CRASH_2_NEXT_ACTIONS.md).

| Stage | Execution | Acceptance | Evidence | Next action |
|---|---|---|---|---|
| CODEX-01 | COMPLETED | FAIL | [254-event pilot](docs/research/CODEX_01_SENSOR_VISION_20261216/README.md) | Historical development only |
| 01.1 | COMPLETED | HOLD | [Split](docs/research/recovery_v3/split.json), [audit](docs/research/recovery_v3/audit.json) | Resolve group provenance |
| 01.2–01.4 | COMPLETED | FAIL | [Primary](docs/research/recovery_v3/results96.json), [three-seed challenge](docs/research/recovery_v3/challenge.json), [sensitivity](docs/research/recovery_v3/diagnostics.json) | Stop escalation. CNN 94 TP and 73 FP, adding temporal DINO 94 and 72, required ≤65 FP |
| 02 novelty | NOT_STARTED | BLOCKED | Reused CHAT-02–05, no accepted method | Do not claim novelty ≥6.5 |
| 03 generalization | NOT_STARTED | HOLD | Proxy groups and oracle endpoint | Do not claim ≥7 |
| 04 confirmation | NOT_STARTED | BLOCKED | No frozen final model | Keep holdouts sealed |
| 05 independent prototype | COMPLETED | HOLD | [Measured CPU reference](docs/research/recovery_v3/ENGINEERING.md), [CI](https://github.com/TruongTQ261531/RAS-Crash/actions/runs/49701784611/job/153100639055) | Preserve timing evidence. No final engineering ≥8 claim |
| 05 final integration | NOT_STARTED | BLOCKED | No scientific pass | No deployment |
| 06 evidence review | COMPLETED | FAIL | Internal review in decision | Independent CHAT-06 pending |

Frozen 1.x and main unchanged. No final test, manuscript or journal evaluation. No work scheduled after this checkpoint.
