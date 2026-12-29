# Route inventory and feasibility

The [UTIAS DRE metadata](https://github.com/utiasASRL/dre/blob/c588e2b2e86ecc168e22a2f9cf34ed9e8ea7dacd/dre/radar_datasets/boreas.py) contains 70 entries across ten labels in BOREAS_RT_SEQUENCE_GROUPS. Intersecting with the nine trajectory names in [DATA_RT_REFERENCE](https://github.com/utiasASRL/pyboreas/blob/3bfb93f06acfec148de1bc24a103818aa86a718b/DATA_RT_REFERENCE.md) leaves **60 distinct sequence IDs**. The extra UTIAS label accounts for ten excluded entries. No original Boreas IDs were added, including Glen Shields traversals. The count is a metadata reconciliation, not proof of bucket population. The [metadata splits](https://github.com/utiasASRL/pyboreas/blob/3bfb93f06acfec148de1bc24a103818aa86a718b/pyboreas/data/metadata_splits.py) and RT benchmark lists corroborate 42 unique IDs and their route labels. Keep north/south and east/west traversals together.

SEQUENCE_INVENTORY.csv enumerates the 60 documented candidates. OBJECT_INVENTORY.csv is a request checklist of 300 expected keys and 60 camera prefixes. None was verified by listing. NA means unavailable, never zero. No camera filenames, timestamps or sizes have been synthesized. A complete inventory requires paginating unsigned ListObjectsV2 on the root then per allowlisted prefix, recording key, size, LastModified, ETag/version, URL and integer camera filename timestamp for every PNG. Compare missing and additional prefixes to provider metadata. A multipart ETag is not a content digest. Do not retrieve any held-out payload.

## Provisional allocation for feasibility only

|Role|Whole routes and sequence counts|Sequences|Routes|Distinct recording dates|
|---|---|---:|---:|---:|
|Development|Suburbs 10, Regional 6, Industrial 5|21|3|8|
|Calibration|Skyway 5, Tunnel 10|15|2|1|
|Held out, sealed|Farm 10, Forest 4, Freeway 3, Urban 7|24|4|3|

The grouping also keeps recording dates disjoint. The development fixture is the earliest development ID absent from both official RT benchmark lists, boreas-2024-12-03-13-13 (Regional). It is selected by metadata alone. No split file was instantiated. Audit common road sections, adjacent trips, sensor installation changes, weather, day and platform before use. Calendar and route are confounded. Unioning routes that share recording days gives four connected components across all roles (one development, one calibration, two held out). Further overlap may reduce independence. This is a stress check, not an assertion of four independent observations.

## Hard limit

At most nine nominal route groups exist. S0b required 20 development, 19 calibration and 35 independent confirmation units. Even the complete nominal inventory cannot satisfy those requirements. For a 95% split-conformal group maximum with two calibration routes, ceil(0.95 × 3) = 3 exceeds two, giving an unbounded threshold. Even all nine routes in calibration would require rank ten. Under ideal independent sampling, four successes out of four held-out groups would yield only 0.05^(1/4) ≈ 0.473 as the one-sided exact 95% lower limit. This is hypothetical, not a result. Replicating masks or pooling nearby frames cannot cure this.

Actual usable pairs, complete synthetic gaps, natural outages, independent support and yield per route are unknown. A later intake must count continuous eligible spans and nonoverlapping windows after native gap, alignment and context exclusions, retaining visual failures in the risk denominator. The 60 MB fixture cannot certify cohort-wide yield. An expanded independent route source or an explicitly revised descriptive-only study is needed. S0b thresholds remain unchanged.
