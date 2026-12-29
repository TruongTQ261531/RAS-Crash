# BLOCKED_FOLD0_RECONSTRUCTION

The read-only source preparation passed. All 91 protected files match their original SHA-256 hashes. Zero held-out split keys and zero held-out inferences. The original BLOCKED_DEV_INPUT record remains separate.

The Mean64 replay matched 990 fields in 30 matched and 48 within-class T1 records exactly, with 60 calibration checks. The first attempt fitted two fold 0 heads. It stopped before fitting fold 1 when the temperature mask selected 1,737 rows instead of 1,739. The original per-event predictions and fitted heads existed only in memory.

## Temperature membership verification

A difference of −3.33e−16 placed the clean OOD order statistic and its duplicated IMU-degraded observation below the archived cutoff. The revised code recovers the equality of that unique order statistic and its duplicate strictly for temperature membership. It leaves thresholds, model inputs and inference routing untouched. The archived counts and winning Mean64 AP were reproduced exactly for all five mixed tune sets. Nine synthetic tests passed. See temperature_reconciliation.json.

## Decision

No pilot gates can be assessed. Completing the pilot would require rebuilding the same two fold 0 heads once and verifying every retained fold 0 diagnostic before proceeding. That would mean twelve calls to fit for ten distinct heads, pending authorization. No inference about temporal dynamics or superiority follows. M1 remains the default. No test, v3.2, Q5, submission or push.
