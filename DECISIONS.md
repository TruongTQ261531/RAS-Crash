# Decisions

| Date | Decision | Basis |
| --- | --- | --- |
| 2026-12-08 | Use hosted CPU execution and lightweight public-repository CI. | The current engineering workload requires Python and NumPy only. |
| 2026-12-08 | Apply the strict reusable-data policy and exclude VZCrash and SimRa. | V3 requires ungated data licensed for commercial reuse, modification and redistribution. |
| 2026-12-08 | Use generic named streams with per-stream int64 nanosecond timestamps and per-value masks. | Independent acquisition clocks and partial observations can be preserved without choosing a dataset or model. |
| 2026-12-08 | Use source-generated fixtures strictly for technical validation. | Original synthetic signals support repeatable tests of pipeline behavior. |
