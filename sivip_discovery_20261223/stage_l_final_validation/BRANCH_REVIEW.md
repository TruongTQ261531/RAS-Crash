# Remote branch review

Starting main 2834010a634927215c91c7e79248ecea2032dade. Keep the active tree unchanged outside Stage L and retain non-main tips in main ancestry before removing their branch names.

* sivip-discovery-20261223 at e0d4ad376d1e0c72685116f3765b2fd55c2c59d4 is already an ancestor. Its Stage J and earlier work remains available.
* env-setup/environment-json at e30c59fe07bb37616db51069b12998f2cbd45e86 adds a three-line environment definition installing torch and QAF dependencies. Current onboarding already covers it. Preserve its commit via a history-only merge.
* research/t1-paa-t4b at 83c21eaa6dbb3cb6949ae8b08f0039d97e02b720 has two unique commits, including T1 augmentation controls, PAA T4b manuscript, public fixture and evidence checks, and CI changes. These have archival value for the separate PAA research. A content merge would replace unrelated status, README and CI and add PAA artifacts outside Stage L. Preserve its commits via a history-only merge. Inspect the original tree with git show or git ls-tree using the hash above.

The history-only merge uses Git's ours strategy. A branch name may be removed only if its reviewed tip is reachable from the updated main and the remote has not moved.
