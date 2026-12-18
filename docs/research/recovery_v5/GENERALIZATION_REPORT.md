# Generalization limits

The 960 development trials come from 240 unseen seed groups. Results are conditional on four scenario templates and one renderer. In domain A and B respectively, 120 and 120 groups have contacts, 94 and 97 also have noncontacts. All 276 noncontacts satisfy the recorded hard-braking criterion, 147 traverse a hump. The four families cover closing, lead braking, lateral crossing and offset avoidance. Family 3 has only 5 and 8 negatives. No inference about real crash prevalence, injury, mobile hardware or driver transfer.

[Audit](validity.json) shows why the challenge is weak. Minimum horizontal peak among contacts is 9.216 m/s² and maximum without contact is 8.488. Median contact peak changes from 138.02 to 83.73 between solvers. Discrete impact resolution and a smooth noncontact controller create a shortcut. The geometry index is associated with 240, 237, 158 and 49 contacts in four sets of 240. A forbidden index/family/hump classifier reaches AP .9845. Actual models never receive those fields. Initial pixels already reach AP .8066 vs prevalence .7125, while the first 200 ms of inertial data reach .7150. Scene priors may still drive image predictions. Of 32 contacts in the last 100 ms, RF catches 22, OACC 7 and M2 local 23. The other 652 yield 600, 537 and 581. Right censoring alone cannot explain failure.

## Distribution shift

| Clean development TP | A / 345 | B / 339 |
|---|---:|---:|
| Original sensor RF | 332 | 290 |
| M1 | 309 | 235 |
| M2 local | 300 | 304 |
| M5 sensor union plus local | 343 | 334 |

No false positives in these rows. Worst clean family recalls are .753 (RF, B0), .554 (M1, B2), .705 (local, A2) and .959 (M5 rescue, B2). [M5 metrics](m5_metrics.csv) encode A as 2, B as 3 followed by family. Worst across predeclared sensor stresses is 103/115 on A3 at 50 Hz. [Family transfer](TRANSFER.csv) removes one maneuver at a time from training AND calibration. Across all held families RF falls to 606, RF plus local reaches 645, sensor union 646 and union plus local 651. All have zero FP. The last difference is +0.73 pp [0.15, 1.40] by the [paired diagnostic](transfer_effects.csv). A family held out of fitting is still part of this adaptive development process.

## Stress, guard and fallback

[Offline stresses](ROBUSTNESS_RESULTS.csv) use 960 windows per condition with guards passing all 960. A full guard pass does not imply image utility. M1 confirms 544 on clean inputs but only 121 after 50 Hz downsampling with offline interpolation, 168 after ±2g clipping, 499 after midpoint interpolation, 504 after timing jitter, 543 after basis change and 570 with noise. Blur, dimming, JPEG, central occlusion, half-rate hold, hidden 100 ms lag and combined blur/noise yield 521, 252, 526, 219, 94, 164 and 547 respectively. All denominators include all 684 contacts and 276 negatives. Confirmed FP remain zero. The file counts retained provisional alerts without confirmation. No inference of expected field frequency.

The strict runtime separately rejects invalid sensor clocks or missing channels, and retains 622 provisional sensor alerts when images are unavailable. See [policy sweeps](bench_amd.json) for all 8,640 degraded calls. No recovered or deferred event counts as confirmed. An undisclosed offset passes timestamp checks. This is a major robustness limitation.

D7 changes only simulated longitudinal mounting. Every event hits the tray stop, including every noncontact. This extreme configuration is a sensitivity probe, with no natural frequency interpretation. The rigid and tray sets cannot be pooled. M5 on D7 exposes 82 false alerts after rotation in the learned union. Its no-veto correction cannot remove them. See [tray stress](tray_m5.csv). M6 addresses this diagnostically by knowing each stress at calibration time. This assumption is unavailable for uncontrolled inputs.
