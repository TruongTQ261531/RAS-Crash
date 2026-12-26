# Stage H — Threats to Validity (`THREATS_TO_VALIDITY.md`)

1. **External Hardware Validity (Single Real Dual-IMU Vehicle Platform & Single Locked Boreas-RT Route)**:
   - After transparently excluding the sole Boreas-RT `Freeway` sequence (`boreas-2025-07-18-16-24`, whose `imu/aeva_imu.csv` on S3 is a 23-byte header-only empty file), all 10 eligible locked real dual-IMU test sequences come from the GNSS-denied `Tunnel` route recorded on a single instrumented vehicle rig (UTIAS Boreas-RT). While Dev (`Regional`, `Suburbs`, `Industrial`) and Calibration (`Skyway`) span 4 additional distinct geographic routes on the same platform, real multi-vehicle dual-IMU hardware validation remains future work.
   - Cross-platform external transfer (`Boreas-2021` Glen Shields, 200 Hz/100 Hz; `KITTI Raw OXTS` Karlsruhe, 100 Hz/50 Hz) uses real vehicle 6-axis trajectories but simulates the secondary roof-mounted MEMS sensor using physically calibrated noise, lever arm, bias drift, and vibration parameters (`SEMI_SYNTHETIC_CROSS_PLATFORM_TRANSFER`).

2. **Controlled Fault Injection vs. Natural Hardware Faults**:
   - Real hardware DMU41 driver dropouts (~290 ms, `N=33` locked / `N=109` total across Dev+Cal+Test) are 100% authentic hardware failures evaluated against an independent 200 Hz Applanix RTK-INS reference.
   - Sustained faults (`F2–F8`: impulsive spikes, rail saturation, step bias jumps, compound faults, frozen sensor) are synthetically injected onto clean real vehicle IMU waveforms because naturally occurring labeled step-bias jumps and saturation episodes with simultaneous independent ground truth are not available in Boreas-RT.

3. **Information-Theoretic Boundary ($M=2$ Common-Mode Faults)**:
   - As verified empirically in Study 4 (`S5`, RMSE `0.08185 rad/s` matching theory `0.08216 rad/s`), when $M=2$ IMUs experience an identical sustained fault simultaneously (e.g., common-mode power-rail or vehicle-wide EMI step), inter-sensor parity vanishes and no two-IMU estimator can isolate the fault without a third independent modality ($M \ge 3$ or visual/GNSS/wheel odometry).

4. **Low-SNR Frozen Accelerometer & Rail-Clipped-Spike Interactions**:
   - On straight, low-excitation `Tunnel` segments (`Study 2 ay F8_DMU_Frozen`), lateral acceleration swings can be comparable to the MEMS road-vibration noise band (`std < 1.5 * sig_diff`), causing variance-collapse frozen-sensor detection to miss (`FI F1 = 0.040`, RMSE `0.470 vs 0.449` Gaussian).
   - On gentle city trajectories with minimal true saturation (`Study 5 KITTI F7_Compound`), impulsive spikes that clip directly onto the datasheet saturation rail can be partially misattributed by the one-sided rail likelihood (`wz 0.0404 vs 0.0147` Student-$t$). Combining an impulse pre-filter for isolated 1-sample rail hits before activating rail likelihood is a clean future refinement (not retroactively tuned into the frozen Stage F solver).

5. **Inter-IMU Clock Offset Stability**:
   - K-MRDS assumes a calibrated constant inter-IMU hardware lag (`-11.0 ms` frozen from Dev DMU-vs-Aeva cross-correlation). Blind Study 0 auditing discovered one `Tunnel` sequence (`boreas-2024-12-04-15-10`) where DMU41's NTP clock shifted by `+13 ms` relative to Applanix (`lag_aeva_to_dmu = +4.5 ms`), though Study 4 (`S1`) showed graceful degradation up to `20 ms` (`wz F5`: `0.00117 -> 0.00174 rad/s`). Unbounded clock drift (>25 ms) would require periodic online cross-correlation lag re-estimation.

6. **Offline Fixed-Lag Windowing vs. Zero-Latency Causal Control**:
   - K-MRDS operates as a zero-phase fixed-lag smoother on 5 s windows (`220.5 ms` CPU runtime = `22.7×` faster than real time). While directly suitable for offline perception, mapping, post-event crash/trajectory reconstruction, and buffered health monitoring, safety-critical sub-10 ms feedback control loops would require a causal sliding-window reformulation.
