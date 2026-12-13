# Dataset license register — 2026-12-13

**No real-world crash release is ELIGIBLE.** P02.8 establishes a new scoped simulation-only eligibility entry below; all prior audited releases retain their status. [P01.3](P01_3_FINAL_OPEN_DATA_FEASIBILITY_20261211.md) closes the bounded official-source follow-up with an empirical NO-GO. The [P01.2 feasibility report](P01_2_FEASIBILITY_20261208.md) retains the verified version-level licensing evidence and supersedes the older priority-release findings in the [P01.0 audit](P01_0_OPEN_DATA_AUDIT_20261208.md). Rights, privacy and scientific fit require separate evidence.

| Release | License/access evidence | Overall status |
| --- | --- | --- |
| STRIDE v4 | Versioned DOI confirms CC BY 4.0. The descriptor documents joinable time fields and locates IMU, GPS and device metadata together in the release hierarchy. Archive 48420502 has no verified privacy-screened sensor-only release. The publisher-linked code tree contains no separate data files. [P01.3 file-scope evidence](P01_3_FINAL_OPEN_DATA_FEASIBILITY_20261211.md#exact-sensor-only-scope-for-stride-and-roadsens) | HOLD |
| RoadSens-4M v3 | Versioned DOI confirms CC BY 4.0 at the Figshare deposit scope. Figure 9 places combined GIS/weather CSVs in the isolated normal branch. The linked code has no separately released sensor-only files. Exact isolated columns, session lineage and privacy remain unresolved. Separately hosted raw files and videos lack verified rights coverage. [P01.3 file-scope evidence](P01_3_FINAL_OPEN_DATA_FEASIBILITY_20261211.md#exact-sensor-only-scope-for-stride-and-roadsens) | HOLD |
| 100-Car NDS | VTTI DOI metadata verified. Dataverse landing and metadata endpoints returned HTTP 503. No version, license or file list in the DOI registry. | HOLD |
| NHTSA vehicle crash tests | Public catalog and VEHDB API 1.0.0 verified. Public-copying terms and mixed NHTSA/contractor provenance require file-specific commercial modification and redistribution evidence. | HOLD |
| DriverSVT v1 | Official CC BY 4.0. Privacy and columns pending. | HOLD |
| Smartphone IMU Road Accident | Secondary CC0/simulation lead. Official rights unverified. | HOLD |
| D11 — Puebla road-event publisher supplements | DOI 10.3390/app151810203 and DOI 10.3390/vehicles8010004 describe a shared four-trip lineage. The 2025 author-request path is excluded. The 2026 supplement is declared public. Both supplement HEAD checks returned 403. The named JSON package, data-specific commercial reuse/modification/redistribution grant, privacy and third-party rights remain unverified. [P01.3 publisher evidence](P01_3_FINAL_OPEN_DATA_FEASIBILITY_20261211.md#d11--publisher-supplements-for-puebla-road-events) | HOLD |
| D12 — Road Pavement Health Monitoring v1 | https://data.mendeley.com/datasets/4hmyws7cbc/1 official CC BY 4.0; GPS, driver not informed, label images; exact privacy-screened subset pending | HOLD |
| DaRUS motorcycle simulation v1.0 (new R1) | Official DOI https://doi.org/10.18419/DARUS-3301 opens dataset CC BY 4.0, simulation, individual Public files Curbstone_5_Out.tab and ISO13232-1_Out.tab through ISO13232-5_Out.tab. Creator attribution/DOI/version/license/change indication required; non-human virtual signals, no simulator assets. Runtime transfer untested; API unavailable in current environment. | **ELIGIBLE (only six named public tab file records; simulation-only; ISO holdout locked)**. Curbstone development smoke only. All other records including merged train/test and code HOLD until file-specific check. [P02.8](P02_8_ORIGINAL_TOPIC_RECOVERY_20261213.md) |
| Experimental Sensor Data from Vehicles v3 | https://data.mendeley.com/datasets/x7n6jnjh36/3 official CC BY 4.0, 17.5h vehicle dynamics; exact files/privacy pending, no crash labels | HOLD |
| Dynovia Crash Open; TUMTraf-A | Non-commercial terms per release descriptions | REJECT |
| VZCrash | Official NC and gated. | REJECT |
| SimRa | V3 NC exclusion. | REJECT |
| OpenLKA full release | Email/agreement. | REJECT |
| CADP | Research/NC restrictions. | REJECT |

HOLD and REJECT releases are excluded from download, processing, training and derived artifacts. Record exact official file scope, access, license and attribution terms, and privacy/third-party evidence before changing eligibility.
