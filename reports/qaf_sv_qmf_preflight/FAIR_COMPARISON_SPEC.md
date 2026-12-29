# QMF-adapted fair comparison | Awaiting explicit human GO

Only synthetic CPU preflight is authorized. No five-fold fitting, pack access,
held-out test access, TMC, router changes, paper changes or submission.
M1_IMU_HistGB remains the default. Run the fixture checks from the repository
with `python3 scripts/run_qmf_preflight.py` using CPU PyTorch and pytest.

## Selection boundary

For each locked outer fold, split train by scene cluster into inner-train
and inner-validation **before** constructing any 3N copies. Keep every copy
of each event and its cluster on one side. Record group disjointness, IDs,
seeds and ordering for each inner fold. Fit IMU StandardScaler and visual
PCA anew on clean inner-train only. Transform held-out rows without fitting.
Use identical Mode B frames, corruption draws, row ordering, weights and
selection budgets for direct comparisons. Select only on inner-validation.
Freeze the inner split manifest, selection criterion, tie rule and final
refit schedule before human approval. Final preprocessing may use clean
outer train only. Never select on tune or cal.

QMF-adapted is an independent adaptation of Zhang et al. (ICML 2023).
Each raw-logit head uses 64 inputs (standardized IMU statistics or Mean64),
32 ReLU units and two outputs. Fuse with differentiable, unnormalized
0.1 logsumexp weights. Pass camera zeros through the visual head unchanged.
Use Adam at 0.001, seed 42, 10 epochs, batches of 256, one CPU thread.
Sum three cross-entropies and 0.1 times the two mean ranking hinges.
Reset histories per fit. Compare prior mean CE by augmented train ID,
once per seen lower-to-higher pair separated by more than 1e-12, margin
0.05, zero for no pairs. Update detached CE afterwards only in training.

## Calibration and reporting

Lock cal_clean and cal_shifted separately at nominal 2% FPR. For n negatives
require n > 0, k = ceil((n+1) × 0.98), m = max(0,n−k). For each unrouted
QMF-adapted, M1_aug and B1_aug score independently, alarm strictly above
the kth ascending negative score (+infinity if k > n). Never tune on realized FPR.

For routed M6 preserve exact M1 scores and thresholds on states 0/1.
Count their negative alarms f and reserve r = m−f for state 2. Stop if r < 0.
For s negative state-2 rows use +infinity if r = 0 or s = 0,
−infinity if r ≥ s > 0, otherwise the (s−r)th ascending negative score.
Use strict exceedance. Verify fixed-branch decisions and total FP ≤ m per fold.

Report Recall, AP and realized FPR by fold, scenario and calibration regime
at the same nominal rate. Archived T1 M1_aug, B1_aug and M6 are point
references only unless reselected under this identical inner protocol.
Reused tune remains exploratory even after separate calibration. Independent
claims require untouched cluster-disjoint evaluation and separate authorization.
