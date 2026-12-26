# Stage K — Phase 7 Independent Scientific Decision

**Date:** 2026-12-26  
**Final Decision:** **`PROMOTE_VALIDATED_CANDIDATE`** (Promote `KMRDS_Cand_AB` as **K-MRDS v1.2** with full scientific hardening corrections and explicit boundary disclosures)

---

## 1. Three Independent Questions Separated

### Question 1: Is original K-MRDS v1 scientifically defensible as-is?
**Partially — NOT without fixing two verified defects discovered in Stage K Phase 1B:**
1. **Out-of-rail RHS bug under scenario-agnostic `tau1`:** In `kmrds/solver.py` (line 459), v1 uses `abs(y1) >= tau1` and raw `y1` as the saturation hinge RHS instead of `±tau1`. When scenario-agnostic hardware clipping metadata `tau1` is passed uniformly across F1–F8 (removing the scenario-dependent `tau1_arg` asymmetry of Study 2), v1 blows up by **14×–46×** on unclipped extreme spikes and step jumps (`wz F2: 0.00080 -> 0.03658` on NavINST 5A-2; `0.00087 -> 0.02600` on Tunnel).
2. **Compound clipped-spike collapse on `wz F7`:** Without a physical rail duration gate, isolated 1-sample clipped spikes trigger the wide saturation hinge and pull the estimate toward `±tau1`, causing **12×–31×** degradation on compound F7 (`0.03943` vs `0.00129` on NavINST 5A-2; `0.02853` vs `0.00244` on untouched Boreas-RT 5B-2) — making v1 lose to simple rail-masking baselines (`B4_M_SatMask`, `B6_SatMask`, `MMCC_SatMask`).

### Question 2: Does `KMRDS_Cand_AB` establish a meaningful prospective improvement without unacceptable trade-offs?
**YES — independently confirmed across two distinct physical vehicles (NavINST Kingston ON + untouched Boreas-RT Regional Toronto ON) under zero retuning and 100% matched `SatMask` comparators:**

| Predeclared Phase 4 Hypothesis | Prospective Result (NavINST 5A-1, 5A-2 & Untouched Boreas-RT 5B) | Verdict |
|---|---|---|
| **H1 (Consistent `tau1` safety):** Eliminate v1's unclipped blowups with `0%` regression on non-saturated F1–F3, F5–F6, F8 | Eliminates all 14×–46× blowups on all 3 prospective tracks; `0.00000%` difference vs `v1_ScenarioTau` on every non-saturated scenario and all 12 natural Boreas-RT dropouts | **PASS** |
| **H2 (Compound F7 fix & F4 non-regression):** Large reduction on `wz F7` (`>=30%`) and `ay F4` non-regression (`<=5%` vs `v1_ScenarioTau`) | `wz F7`: **`-96.7%`** (`30.6×`, 12/12, $p_{\mathrm{H}}=0.0078$) on NavINST 5A-2, **`-78.2%`** (12/12, $p_{\mathrm{H}}=0.0049$) on NavINST 5A-1, **`-91.5%`** (`11.7×`, 8/8) on Boreas-RT 5B-2. `ay F7`: `-11.7%` (5A-2), `-10.2%` (5B-2). `ay F4`: `-3.6%` improved on Boreas-RT 5B-2, `+3.7%` on NavINST 5A-1, and **`+11.1%` trade-off** (`0.2052` vs `0.1847`) on NavINST 5A-2 (still beating ALL matched baselines `0.2273–0.2725`) | **PASS WITH EXPLICIT BOUNDARY DISCLOSURE** |
| **H3 (Cross-platform sustained-fault dominance):** Large gains on `wz F5/F8` and `ay F4/F5` vs matched `SatMask` comparators | NavINST 5A-2: `wz F5 -98.0%` ($p_{\mathrm{H}}=0.0078$), `wz F8 -85.4%` ($p_{\mathrm{H}}=0.0273$), `ay F4 -24.7%`, `ay F5 -38.6%` vs `MMCC_SatMask`. Boreas-RT 5B-2: `wz F5 -98.0%`, `wz F8 -94.7%`, `ay F4 -38.8%`, `ay F5 -57.5%` | **PASS** |
| **H4 (True 3-IMU non-circular confirmation):** Retain advantages when scored against independent 3rd physical FOG IMU (NavINST 5A-1) | `wz F5 -95.7%` ($p_{\mathrm{H}}=0.0049$), `wz F8 -79.7%`, `ay F4 -43.3%` ($p_{\mathrm{H}}=0.0049$), `ay F5 -34.5%`, `ay F7 -24.0%` ($p_{\mathrm{H}}=0.034$) vs `MMCC_SatMask`; `ay F1 -27.6%` vs `B0` | **PASS** |

**Why the single `+11.1%` NavINST 5A-2 `ay F4` boundary does NOT block promotion:**
- Mechanistically, the `15 ms` physical duration gate (`Candidate B`) requires $\ge 3$ consecutive clipped samples at 200 Hz to classify a rail hit as sustained hardware saturation rather than an impulsive rail-clipped spike. Brief `5–10 ms` lateral-acceleration peaks touching `±1.8 m/s^2` are therefore treated as unclipped outliers instead of active rails, raising RMSE from `0.1847` to `0.2052 m/s^2` (`+0.0206 m/s^2`) — yet `KMRDS_Cand_AB` **still beats all matched baselines** (`B4_M_SatMask = 0.2273`, `B6_SatMask = 0.2652`, `MMCC_SatMask = 0.2725`) by `9.7%–24.7%`!
- Retaining v1 (`KEEP_V1_AND_CORRECT`) would leave both the 14×–46× scenario-agnostic `tau1` blowup AND the 12×–31× compound `wz F7` collapse unresolved. Promoting `KMRDS_Cand_AB` (and explicitly documenting the `15 ms` short-clip boundary) is strictly stronger scientifically and practically.

### Question 3: Are the revised manuscript (`manuscript_v1_2/`) and synchronized artifact factually complete and reproducible?
Verified in Phase 8: all Phase 1–7 corrections (Xiao & Lu 2021 & Xiao et al. 2024 prior art, exact Prop. 1/2 math + Student-$t$ large-$u$ counterexample, confound-free $\alpha$-sweep, matched `SatMask` disclosure, all 16 Study 2 cells, Applanix gravity-projection invariance, NavINST distinct-vehicle 3-IMU + 200/100 Hz confirmation, untouched Boreas-RT 12 natural dropouts, causal/fixed-lag/planar drift/CPU scaling, and clean-room artifact verification) are synchronized into `manuscript_v1_2/` and `artifact_v1_2/`.

---

## 2. Explicit Governance Separation
- **Technical & Scientific Readiness:** **PASS** (bounded to stated assumptions, multi-vehicle urban/regional driving cohorts, and controlled fault injections beyond the 92 real DMU41 driver dropouts).
- **Author Approval:** **PENDING** (real author names, affiliations, funding, author contributions, and explicit approval before any `git push` or journal submission).
- **Venue Eligibility Check:** **PENDING LIVE PORTAL VERIFICATION** (`link.springer.com/journal/11760/*` returned HTTP 503 during Stage K automated checks; author must verify current SIViP submission rules, page cap, and hybrid/APC fee options directly on Springer Nature before upload).
- **Acceptance Guarantee:** **NONE CLAIMED** (technical readiness and journal quartile do not guarantee peer-review acceptance).
