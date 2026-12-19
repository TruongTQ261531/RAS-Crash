# QAF-SV Lite on SynSHRP2 v3

**Exploratory result: Gate 2 failed.** Keep the IMU HistGB as the reference. The clean mean AP gain of 0.000875 is small, changes sign across splits and has a paired 95% interval containing zero on each split. The evidence does not support a consistent benefit from matching camera features to IMU events.

| Scenario | M1 HistGB | M2 CNN | M3 Vision | M4 Naive | M5 QAF-SV | M5 − M1 (AP points × 100) |
|---|---:|---:|---:|---:|---:|---:|
| Clean | .9233 | .8303 | .5700 | .8920 | .9242 | +0.088 |
| Dark | .9233 | .8303 | .4480 | .9004 | .9233 | 0 |
| Occlusion | .9233 | .8303 | .2662 | .9055 | .9235 | +0.017 |
| Blur | .9233 | .8303 | .5430 | .8878 | .9091 | −1.420 |
| Camera dropout | .9233 | .8303 | .2051 | .9233 | .9233 | 0 |
| Degraded IMU | .7701 | .6745 | .5700 | .7771 | .7882 | +1.804 |

Values are arithmetic means of test AP on three overlapping splits. The split results are dependent. They cannot be treated as three independent replications.

![Average precision](AP.png)

## Decisions against the plan

- Gate 0 passed on the supplied schema report. Prior, Start, Impact and End were included. Impact was present in 100% of crashes and 99.981% of near-crashes. Reaction was excluded (40.97% vs 99.09%). Presence rates alone cannot rule out image content or annotation shortcuts.
- Gate 1 failed the packaging target only. The 115,437,356-byte input exceeds the strict limit of 100,000,000 bytes. The explicit digest in the run command permits analysis of this particular archive. The normal loader still rejects oversized input. The four SHA-256 manifest checks, label and event alignment, time grid, dimensions, and finiteness checks passed. The manifest verifies internal consistency, not the origin of the data. No raw images were retrieved for this analysis.
- Clean: M5 has the highest mean AP, but it beats M1 on just one split. M5 minus M1 in seed order was −.00563, +.00949 and −.00124. See [paired intervals](paired.csv).
- Camera robustness failed. Blur loss exceeded the .005 allowance on all three splits. Occlusion also breached this limit for seed 42. Dropout returned the exact IMU probabilities. Different clean calibration thresholds can still give different alert rates at dropout.
- The [shuffle control](shuffle.csv) failed. Only 1/9 global and 0/9 within-class comparisons had a strictly positive lower bound for matched minus shuffled AP. Within-class shuffling preserves label information and tests event-specific correspondence. These are diagnostic comparisons, without correction for multiplicity.
- The largest mean gain was under degraded IMU. Only one split had a positive lower bound, so this is exploratory. At the nominal 2% FPR threshold M5 achieved 82.09% recall and 1.93% FPR on clean data. Under degraded IMU the same thresholds yielded 79.44% recall and **11.51% FPR**. Calibration on clean examples cannot guarantee false-alarm control under this shift.
- Gate 3 artifacts are present. This does not reverse either failed gate. See [metrics](metrics.csv), [means](means.csv), [intervals](intervals.csv), [latency](latency.csv) and checksummed plots. The evidence manifest covers generated tables, plots and audit metadata.

## Protocol and limitations

Shi, Liang, Boyu Jiang, Zhenyuan Yuan, Feng Guo and Miguel Perez (2025), [SynSHRP2 v3](https://doi.org/10.15787/VTT1/FOZRSM), VTTI, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The Colab workflow selects events and converts sensor data and synthetic images to derived features. Only aggregate results are reported here. See the [plan](../../docs/codex_q3_lite_sensor_vision_plan.md), [Colab notebook](../../notebooks/01_colab_extract_features.ipynb) and [input audit](audit.json).

- 6,528 events (1,340 Crash and 5,188 Near-Crash). The report lists 21 events with repeated timestamps. Individual channels were sometimes absent, including brake state in 517 events and lane channels in 399. Zero filling can encode missingness. The input covers −2 to +6 seconds (exclusive upper bound) and uses endpoint imagery. This is retrospective classification of selected events. It cannot establish early prediction, road exposure false-alarm rates or performance from live cameras.
- Seeds 42, 43 and 44 give stratified Event_ID splits of 4,569 train, 489 tuning, 490 independent calibration and 980 test (201 positive). No shared ID or identical full pHash sequence across partitions. Driver identity, shared source footage and approximate duplicates remain unresolved. Previous SynSHRP2 development work in this repository limits claims of independent confirmation.
- Train-only channel and pooled-embedding scalers, plus 5th/95th quality percentiles from clean training frames. M1 uses HistGB. M2 and M3 use AdamW (learning rate .001, weight decay .01, batch 128, maximum 20 and 10 epochs respectively), retaining minimum tuning BCE. M4 averages M1 and M3 equally. M5 uses M1 and M3, with a 99% tuning recall trigger and a gate fitted by log loss on equally weighted clean, dark, occluded and blurred tuning inputs. Model choices and thresholds were frozen before test scoring.
- No test-time fitting. Corruptions use seed 42. Dropout uses zero embeddings for the standalone camera comparison and bypasses vision in M5. IMU degradation uses per-event, per-channel white noise at 10 dB then clips acceleration at ±2 g. The clean negative calibration order statistic is locked per model and seed at 1%, 2% and 5%, with strict exceedance. 1,000 stratified event bootstrap draws per split are paired across models and shuffles. Intervals condition on trained models and thresholds.
- Latency measures one event at a time on CPU (AMD EPYC 7763, one computation thread), after 10 warm-ups, 100 timed events per model per split. Includes preprocessing of cached features, excludes image extraction, file I/O and hardware capture. Clean M5 uses the camera classifier on 51.36% of events. Model-level timings are machine dependent.

## Reproduction

From the repository root with Python 3.12, install the qaf extra using the CPU PyTorch wheel. Put the original ZIP in the ignored data_features directory. Use a separate output directory to avoid overwriting the timing evidence.

```sh
python -m pip install '.[qaf]'
python -m qaf_sv.experiment --out /tmp/qaf-repeat --oversize-sha256 10a2904000f4348a665a6ede1aa05caf1bedfb9594b311f86846104261ecb929
(cd reports/qaf_sv_lite && sha256sum -c evidence.sha256)
```

Two runs on the same host produced identical bytes for all eight non-timing CSV files. Mean M5 latency was 1.61 and 1.56 ms/event respectively. The figures and latency table here are from the second run.
