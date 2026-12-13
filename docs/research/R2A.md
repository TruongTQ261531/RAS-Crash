# R2a • Phase and collision observability • 2026-12-13

**CONDITIONAL GO for a fixed-corpus replication of the phase and clipping interaction. NO-GO for R2b training.** The same virtual collision can favor opposite sensor models depending on sampling phase, even at equal sample counts and a shared jerk threshold. Simple peak alarms remain strong. There is no evidence here of an SSL advantage, a new sampling principle, real phone performance or publication-ready novelty. R1 stays closed and P03 remains unfrozen.

## What survived a falsification check

At 200 Hz with a 41-tap FIR and ±2g, compare clipping immediately before versus after filtering. Across all ten phases, each model's own normal 95th percentile gave 137.8 alarmed normal windows on average out of 2,756. By 50 ms, jerk alarmed on 124.8 versus 105.6 contact clips on average out of 180. Both alarmed on 141 clips at least once, yet **90 versus 23** alarmed at every phase. An average or best-phase comparison hides that difference. At ±4g the corresponding all-phase counts were 147 versus 149, at ±8g and ±16g both were 154. The narrow-rail effect cannot be generalized to every range.

| 200 Hz, k=4, ±2g, local thresholds | Mean hits | All phases | Median alarm ms | Random / obstacle alarms |
|---|---:|---:|---:|---:|
| Jerk before | 124.8 | 90 | 23 | 17.1 / 1.3 |
| Jerk after | 105.6 | 23 | 23 | 16.1 / 0 |
| Matched peak before | 168.3 | 166 | 22.5 | 17.9 / 0.5 |
| Matched peak after | 163.5 | 159 | 23.5 | 15.6 / 0 |

Matched peak and jerk start on the second available acceleration sample. This setting happens to give neither rule pre-contact scoring opportunities. This crop alignment can inflate apparent success. The same data support calibration and evaluation of normal counts.

**Post-hoc check.** To remove unequal thresholds and output counts, use the open-range normal jerk threshold (2,011.32 m/s³) for both orders and the nine phases 1–9 with exactly ten jerk scores each, all at or after contact. Phase 0 has eleven. In 14/180 clips one phase alarmed only before-filter clipping and another only after-filter clipping. All 14 remained among 164 clips after excluding any shared exact pre-contact X value across contact clips. At the 90th and 99th percentiles the reversal counts were 8 and 1. With no threshold, discard the first and last scores per phase. In 23/180 clips (21/164 screened), one order's maximum interior absolute jerk exceeded the other's by over 10% in one phase and the reverse occurred in another. The 10% margin is exploratory.

This rejects an explanation based solely on startup, unequal opportunity counts or one globally superior observation order. Clipping changes the shape of the filtered pulse and finite differences depend on where samples land. These are established mechanisms. The empirical result is their size and direction on these signals. At the shared threshold, mean hits actually favor after-filter clipping (47.11 versus 105.11) while normal alarms differ sharply (17.78 versus 135.89). Ranking therefore depends on the calibration question. The shared-threshold check does not establish superiority at equal alarm burden.

## Timing versus alarms

Fixed native peak threshold, open range. Times relative to contact in ms. A dash denotes unavailable. Hit columns are phase means out of 180 clips. All-phase counts require success on each phase by 50 ms. Retention columns give median per-clip mean ratios at 50 ms.

| Hz / k | Startup / group delay | First post-contact output | Hits by 12 | Hits by 50 | All phases | Median alarm by 50 | Peak / jerk retention |
|---|---|---|---:|---:|---:|---:|---|
| 2000 native | 0 / 0 | 0 | 28 | 139 | 139 | 17 | 1 / 1 |
| 100 / 2 | 20 / 10 | 0–9.5 | 10.8 | 133.15 | 120 | 29.5 | .738 / .047 |
| 100 / 4 | 40 / 20 | 15–24.5 | — | 122.6 | 106 | 37.5 | .460 / .028 |
| 100 / 8 | 80 / 40 | — | — | — | — | — | — |
| 200 / 2 | 10 / 5 | 0–4.5 | 6.6 | 135.1 | 125 | 24 | .851 / .093 |
| 200 / 4 | 20 / 10 | 0–4.5 | 7.2 | 130.9 | 125 | 28 | .813 / .065 |
| 200 / 8 | 40 / 20 | 15–19.5 | — | 132.7 | 126 | 37 | .544 / .056 |
| 400 / 2 | 5 / 2.5 | 0–2 | 3.6 | 135.6 | 134 | 20.5 | .930 / .167 |
| 400 / 4 | 10 / 5 | 0–2 | 5.2 | 137 | 135 | 22.5 | .902 / .132 |
| 400 / 8 | 20 / 10 | 0–2 | 7.4 | 133.2 | 130 | 27 | .878 / .112 |

The [timing check](P02_9_timing_check.py) reproduced all nine output ranges above. At 100 Hz k=2 every phase has a peak opportunity by 12 ms but only one clip hits across all phases. Jerk has an opportunity in 15/20 phases. At 50 ms, the fixed peak loses 19.95 native hits and gains 14.1 on average. Early alarms fall from 22 to 6.6. Suppressing early triggers can create apparent gains. Native peak alarms on 138 normal, seven random and four obstacle windows versus zero in each at 100 Hz k=2. Native jerk alarms on 138, two and six respectively. Fixed after-filter ±2g and ±4g peak alarms are algebraically impossible below the 44.749 m/s² threshold. Raising that rail above threshold leaves crossings unchanged. Neither observation proves that all detectors fail. Only absence of measurements rules out signal-based decisions on those clocks.

## Reproduction and definitions

Source credit and changes follow [P01.4-R](P01_4_R.md). Rodegast, Maier, Kneifl and Fehr, [DaRUS v1.0](https://doi.org/10.18419/DARUS-3301), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Aggregates derived from signed MotoBody_linaccX in SI units. Reuse only the 15 [DEV](DARUS_3301_v1.csv) default TSV responses stored outside Git as numeric ID plus .tsv. [SHA-256](DARUS_3301_dev.csv) checked before parsing. ISO, testData and HOLD untouched.

```sh
python docs/research/P02_9_timing_check.py
OPENBLAS_NUM_THREADS=1 python scripts/r2a.py "$DEV_DIR" docs/research
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python scripts/run_synthetic_smoke.py
```

Base 8f0e201. Hosted Linux 6.18.64 x86_64, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, pandas 2.2.3. Two CPU runs of the [experiment](../../scripts/r2a.py) produced byte-identical CSVs. Wall 6.53 / 6.29 s, user plus system CPU 6.54 / 6.30 s, peak RSS 154260 / 147668 KiB (perf_counter and getrusage, imports and cached file reads included). 42 tests passed including aggregate checks. Two synthetic smoke outputs matched. No model or simulator run.

- Break stored time at deviations over 1 μs from 0.5 ms. Keep 180 supplied contact stretches. Tile each all-zero stretch from index zero with disjoint 151-sample windows, dropping incomplete tails. 106 training normals give 2,756 windows, ten random controls give 250, four obstacle files give 100. Counts concern windows, with no guarantee that each obstacle window contains an impact. No new labels or scenario IDs.
- Reset each window equally. Native identity or q = 2000/Hz, every phase 0 through q−1, Hamming FIR kq+1 taps at 0.75/q of source Nyquist. Require complete causal support. No padding credit or delay correction. Short filters have weak alias rejection. Rail 0 denotes open range. Symmetric clipping uses 9.80665 m/s² per g. Virtual order and bandwidth are assumptions.
- Peak uses absolute acceleration, jerk uses absolute backward difference times rate. Paired peak skips the first output to match jerk. First score at or above threshold latches. Fixed thresholds use the higher empirical 95th percentile of full native training-normal window maxima (jerk 120994.96 m/s³). Local thresholds repeat per rule and view pooling phases equally. No contact, time index, clean reference or privileged variable enters the detector. Contact index 50 is checked from existing labels for offline scoring only. Early alarms consume the opportunity. Normal alarms count any crossing from window start through the same deadline. A timely crossing may still reflect pre-contact filter history.
- [Outcomes](r2a_outcomes.csv) give phase availability and output counts per deadline, first eligible times, and actual hit times pooled over successful clip-phase pairs in ms. Retention divides post-contact maximum score by same-rule native maximum through the deadline, then takes the median across clips of available-phase means or minima. Unavailable phases earn no hits and preclude all-phase success. Entirely unavailable outcomes are blank. Phase minima/maxima are across whole-corpus counts. Lost/gained compare paired hit status on available phases only, divided by all phases. Fractional counts are uniform phase means. No phase copies count as independent evidence.
- [Order comparisons](r2a_order.csv) pair identical clips and phases. Reversal requires both discordance directions within one clip. [Matched sensitivity](r2a_matched.csv) uses the most frequent pre/post score-count pair per configuration through 50 ms, dropping clips with any early alarm in either model for threshold comparisons. Interior maxima use all clips. The prefix screen is a sensitivity check only. No independent group inference, continuous alarm rate or hardware claim.

**Next decision.** Replicate the order reversal and matched peak comparison on previously unseen, rights-cleared development trajectories with varied crop offsets and prehistory, documented sensor bandwidth and independent normal calibration. Require persistence under matched alarm budgets and a meaningful gain over matched peak before considering SSL. The present narrow result is exploratory and selected after a sweep. Keep ISO and testData sealed. R3 was optional and remains in reserve.
