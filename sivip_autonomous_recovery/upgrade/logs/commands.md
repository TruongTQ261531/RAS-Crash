# Execution receipt

All runs used one BLAS thread and Python 3.12.14. The clean verification environment was installed separately from requirements.txt. File names below are relative to this log directory. Exit codes are process outcomes, independent of scientific decisions.

| Output | Executed command | Exit |
|---|---|---|
| install.log | uv pip install against /workspace/scratch/igclean with requirements.txt | 0 |
| raw.log | PYTHON_BIN=/workspace/scratch/igclean/bin/python3 bash verify_raw.sh /workspace/scratch /workspace/scratch/mimu | 0 |
| mc.log | /workspace/scratch/igclean/bin/python3 -B replay_simulation.py | 0 |
| power_raw.log | /workspace/scratch/igclean/bin/python3 -B rate_power.py /workspace/scratch/autocacheB after verifying the input hashes | 0 |
| no_deps.log | PYTHON_BIN=/usr/bin/python3 bash verify_offline.sh on an intentionally incomplete interpreter | 1 as expected |
| clean_copy.log | env -i with PATH starting in /workspace/scratch/igclean/bin and separate HOME, then bash verify_offline.sh in a disposable copy | 0 |

The full source replay and rate-cache verification ran separately. The optional third argument on the wrapper was added afterward to combine them. The clean-copy check predates final packaging. The distribution is checked again on extraction with a separate log to avoid a self-referential manifest. The LaTeX build logs retain all compilation passes. Unresolved references on an initial pass must be checked against the final pass.
