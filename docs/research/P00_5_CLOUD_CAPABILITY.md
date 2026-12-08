# P00.5 Cloud capability

Measured in the authorized hosted workspace on 2026-12-08. The baseline GitHub repository was public, with branch `main` at `92c907a2512b322b0b9362fb6186bda72897ec02`.

| Capability | Observed evidence |
| --- | --- |
| Python and CPU | CPython 3.12.16 on Linux x86-64. The process could see nine logical CPUs and reported an AMD EPYC 9V74 processor. Throughput and dedicated core allocation were unmeasured. |
| RAM | `/proc/meminfo` reported 10,206,448 KiB total, about 9.7 GiB. The test child used 38,528 KiB peak RSS, about 37.6 MiB. |
| Storage | The ext4 workspace reported about 19.5 GiB total, with about 18.4 GiB available after setup. |
| Network and installation | PyPI returned HTTP 200. Successfully cloned the public GitHub repository, downloaded NumPy 2.3.5 and setuptools 84.2.1 into a fresh virtual environment, and built and installed `ras-crash` 0.1.0 from source. |
| GPU | Common NVIDIA, AMD and render device nodes were absent. NVIDIA and AMD management commands were unavailable. The test and CI configurations use CPUs. |
| Runtime limits | Process CPU time and address-space rlimits reported unlimited. Container CPU/memory quotas and the hosted session's maximum lifetime were unavailable. The GitHub Actions job configures a five-minute timeout. |
| Persistence | A workspace probe file retained the same SHA-256 across separate command invocations. Persistence across cloud sessions was unverified. GitHub commits provide durable checkpoints. |
| GitHub permissions | Repository metadata reported pull and push access for the connected integration. A fast-forward update through the integration succeeded, and an independent Git fetch verified the published SHA and tree. The shell's GitHub CLI was unauthenticated. |

The installed package passed **22 unit tests** in 0.018 s of test runner time and 0.157 s of process wall time. Two independent synthetic smoke commands produced byte-identical JSON in 0.276 s combined. These measurements describe a single sandbox run, including subprocess startup in the wall measurements.

| Synthetic smoke manifest field | SHA-256 |
| --- | --- |
| Input | `39611af9ac30af07c8b991d96d164cd69d8d3f7adb935b5dbb4379fdfecbd76c` |
| Output | `2fffa33007fc0ac9c9b5fab46e63b087aebd87ab6a2ee288eff4366e42247e2c` |
| Config | `b63630f6761e46f2d1effde2d137f370abc536fbe2be9c878461793066ab7557` |

The workload fits the observed cloud CPU environment. CI uses the standard `ubuntu-24.04` runner and performs a package install, unit suite and two-process smoke check. Standard hosted runners are free for public repositories. [GitHub billing documentation](https://docs.github.com/en/actions/concepts/billing-and-usage) · [Repository workflow runs](https://github.com/TruongTQ261531/RAS-Crash/actions)

The first GitHub Actions run completed successfully on commit `11e4f3b1b3b22ef0068d76ad3d033f5d91d0922c`. GitHub recorded 10 seconds from job start to completion. Package installation, the unit suite and reproducibility checks all passed. [Verified GitHub Actions job](https://github.com/TruongTQ261531/RAS-Crash/actions/runs/48012629944/job/147294001025)
