# Author review before submission

The package is for private review. Leave the manuscript on submission hold until the responsible authors resolve the following items.

## Access and journal rules

- [ ] **REQUIRES_HUMAN_VERIFICATION**. Recheck the [SIViP journal page](https://link.springer.com/journal/11760) and [instructions](https://link.springer.com/journal/11760/submission-guidelines). Both returned HTTP 503 here, including a retry of the guidelines. Verify current review anonymity, article type, page treatment, template version, required statements and supplement handling. Ten pages plus S1–S4 are the requested production targets. No quartile or acceptance claim is certified.
- [ ] **REQUIRES_HUMAN_LICENSE_CONFIRMATION**. Confirm terms for the ten [MIMU4444 recordings](https://github.com/hcarlsso/Self-Calibration-Inertial-Sensor-Arrays-BCD.jl/tree/2f2a8b179882f05b2343e1be6e861af50d583b3d/experimental_data/calibration) with the rights holder or authoritative documentation. The repository MIT text addresses software. Keep HDF and board signals outside the artifact. Check exact hardware and OpenShoe/Osmium attribution before adding a commercial model name.
- [ ] Check author-approved credit for [MAGF-ID v1](https://doi.org/10.6084/m9.figshare.26927089.v1) under CC BY 4.0. Confirm the DOT density unit from primary instrument documentation before using it quantitatively. Neither dataset web metadata nor the simulations establish field alignment within 2 degrees.

## Texts requiring review

**REQUIRES_HUMAN_VERIFICATION** applies to every row marked FULL_TEXT_PAYWALLED_HUMAN_CHECK in REF_VERIFICATION.csv. The flag covers unavailable texts even when a paywall could not be distinguished from another access restriction. A title match certifies no substantive claim. In the active article the remaining keys are as follows.

| Key | Check against the complete paper |
|---|---|
| yangchen | 10.1109/JSEN.2021.3054381 is by Yang, Chen, Chen and Dang. Verify whether the requested “Chen 2021” denotes a different work. Do not silently substitute this entry for a Chen-first citation. |
| chang, lu | 10.1088/1361-6501/adc9cf and 10.1088/1361-6501/ae131d. Check geometry and known-channel assumptions. |
| nie | 10.1016/j.measurement.2025.119426. Confirm the vibration comparison and journal issue year 2026. |
| de, distill | 10.1109/JSEN.2025.3536806 and 10.1109/LSP.2026.3674623. Check treatment of fault isolation and transfer before making technical distinctions. |
| carl | 10.1109/JSEN.2021.3050010. Verify constraints and whether labeled positions or priors remove any discrete ambiguity. Repository code and the separate uncertainty article are distinct evidence. |
| pan | 10.1109/TIT.2017.2776217. Confirm model assumptions in the published shuffled-regression result. |
| hoff | 10.1215/S0012-7094-53-02004-3. Check the exact theorem citation. The article supplies the projection derivation. |

- [ ] Check publisher versions against available manuscripts. In particular verify the TIM article identifier proposed for SMIMU. Crossref confirmed volume 75, pages 1–11, DOI 10.1109/TIM.2026.3676210. The suggested 8506611 was not inserted without confirmation. Check authors' accents and pagination in proofs. Earlier bibliography numbering has changed. Use keys and DOIs.
- [ ] Review unresolved arXiv title lookups (including HTTP 429). The named version-specific checks are recorded separately. Do not assert priority across all registration methods.
- [ ] Independently review the C1 clock exception, TT4/TT5 exclusions, original pooled rate reversal, post hoc consensus rule and objective-only agreement, mounting assumptions, and the retrospective nature of both diagnostics. Controlled relabelings share streams.

## Declarations and distribution

- [ ] Complete every [AUTHOR_CONFIRM] field. Supply author names, affiliations, corresponding contact and contributions when permitted. Confirm funding, competing interests, ethics and consent applicability with the authors' institutions.
- [ ] Review AI disclosure for the entire project, including the named tool, actual scope of drafting, numerical work and human oversight. AI cannot hold authorship. Verify all equations, references and figures. Code generates each plot from geometry or saved data.
- [ ] Decide on an anonymized permissible code archive, DOI, license and data access statement. The full review bundle contains file inventories, earlier working material and private path names. Do not publish it wholesale. Remove private provenance and metadata from any public derivative. Rebuild and recheck after author edits.
