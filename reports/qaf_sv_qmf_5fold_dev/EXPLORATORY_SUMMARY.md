# QMF-adapted | Mode B exploratory tune

STOP_DO_NOT_INVEST

Option A uses one configuration without selection or early stopping. This decision concerns further investment only. It establishes no winner. Existing tune bias persists. Historical T1 means used different selection protocols and support no paired intervals.

Five-fold arithmetic means at nominal 2% FPR. The FP budget applies only on cal. All ten calibration checks passed.

|Scenario|Calibration|Recall|AP|Realized FPR|
|---|---|---:|---:|---:|
|clean|cal_clean|66.7164%|91.6074%|0.6551%|
|clean|cal_shifted|62.6866%|91.6074%|0.5395%|
|dark|cal_clean|65.8209%|91.1397%|0.8863%|
|dark|cal_shifted|62.0896%|91.1397%|0.6166%|
|occlusion|cal_clean|62.6866%|91.0662%|0.7322%|
|occlusion|cal_shifted|59.4030%|91.0662%|0.5395%|
|blur|cal_clean|65.2239%|91.2928%|0.7322%|
|blur|cal_shifted|61.6418%|91.2928%|0.6166%|
|cam_dropout|cal_clean|67.1642%|90.8709%|1.3487%|
|cam_dropout|cal_shifted|63.4328%|90.8709%|0.8863%|
|imu_degraded|cal_clean|66.1194%|89.9698%|0.9249%|
|imu_degraded|cal_shifted|64.0299%|89.9698%|0.7707%|

Primary slice under degraded IMU and shifted calibration

|Comparison|Calibration|Recall|AP|Realized FPR|
|---|---|---:|---:|---:|
|QMF-adapted|cal_shifted|64.0299%|89.9698%|0.7707%|
|M1_aug (T1)|cal_shifted|71.4925%|91.7963%|1.0019%|
|B1_aug (T1)|cal_shifted|68.6567%|93.3014%|0.9634%|
|M6 (T1)|cal_shifted|70.1493%|93.2040%|0.8478%|
|Fold 0|cal_shifted|64.9254%|85.7505%|1.9268%|
|Fold 1-4|cal_shifted|63.8060%|91.0247%|0.4817%|
|Within-class shuffle, seed mean|cal_shifted|62.9353%|91.3612%|0.7450%|

Recall ≥ historical M1_aug False. FPR ≤ 2.50% True. Excess FPR -0.2312 pp ≤ +0.25 pp criterion passed = True.

Folds 1–4 share the 574-event cluster. The five folds are dependent. Shuffling used within-class derangements at seeds 42/43/44 and unchanged fold thresholds. See the CSVs for individual folds and full precision.

M1_IMU_HistGB remains default. Test, TMC, router edits, paper and push remain on HOLD.
