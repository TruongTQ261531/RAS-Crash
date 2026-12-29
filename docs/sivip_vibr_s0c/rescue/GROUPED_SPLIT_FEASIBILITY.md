# S0c | Revised scope before any preflight

The pinned [provider route table](https://github.com/utiasASRL/dre/blob/c588e2b2e86ecc168e22a2f9cf34ed9e8ea7dacd/dre/radar_datasets/boreas.py) filtered by the nine [RT guide routes](https://github.com/utiasASRL/pyboreas/blob/3bfb93f06acfec148de1bc24a103818aa86a718b/DATA_RT_REFERENCE.md) remains fixed. The extra UTIAS label and legacy Boreas remain excluded. Root listing found all 60. The compressed CSV contains one row per listed camera PNG, raw DMU file and required calibration file, with key, URL, bytes, object LastModified, ETag and camera timestamp where applicable. The 678,100 rows include 677,800 cameras, 60 raw DMU objects and 240 calibration objects. No split indices or held-out payloads were loaded.

|Role|Whole routes|Sequences|Dates|PNG keys|Intervals >150 ms|
|---|---|---:|---:|---:|---:|
|Development|Suburbs, Regional, Industrial|21|8|203941|5380|
|Calibration|Skyway, Tunnel|15|1|51112|523|
|Held out, sealed|Farm, Forest, Freeway, Urban|24|3|422747|3213|

Sequence IDs, route names and dates are disjoint across roles. Opposite directions remain together. Same-day links reduce the graph to four components (one development, one calibration, two held out). These are upper bounds on independent units. Shared road geometry, installation and weather can reduce support further. Route and season may be confounded. The 9116 long image intervals indicate discontinuity candidates only. No route-level usable count follows from key counts.

## Claim adjustment

Retain the allocations. Withdraw any distribution-free 95% guarantee on new routes, population inference and powered confirmation for this proposed scope. With two calibration routes the required split-conformal rank is ceil(0.95×3)=3 and the finite sample threshold would be infinite. Same-day dependence makes exchangeability even less defensible. Repeating masks does not raise this rank support. The S0b confirmatory plan is infeasible here and remains unchanged historically.

A future **descriptive, route-disjoint feasibility study** could freeze empirical tolerances on development, report both calibration routes separately and keep the final four routes sealed pending fresh authorization. No nominal coverage label for the empirical bands. If later authorized, report interval containment, widths, abstention and errors separately for each route. Average intervals by duration within bursts, bursts within traversal and traversals within route, then equal route weights. Give all route values, leave-one-route-out ranges and day-component sensitivity. Do not treat those ranges as confidence intervals. Freeze overlap checks, examine road aliases before release and quarantine links across roles. No reselection of favorable traversals. These adjustments remove the unsupported statistical claim only. Geometry and novelty gates still apply.
