"""
Shared Boreas-RT & External Dataset I/O, SHA-256 Verified Downloading, and Frozen K-MRDS Configs.
"""
import os
import json
import hashlib
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Tuple, Any
import numpy as np
import pandas as pd

from kmrds.solver import KMRDSConfig

BOREAS_S3_URL = "https://boreas.s3.amazonaws.com"
BOREAS_RT_REQUIRED_FILES = [
    "imu/dmu_imu.csv",
    "imu/aeva_imu.csv",
    "applanix/gps_post_process.csv",
    "calib/T_applanix_dmu.txt",
    "calib/T_applanix_lidar.txt",
    "calib/T_aeva_lidar.txt",
    "calib/T_imu_aeva.txt",
]

# Frozen scale-calibrated K-MRDS configurations (locked in Stage F from Dev + Cal Skyway ONLY;
# zero Locked Test Tunnel/Freeway or External Boreas-2021/KITTI files touched prior to freeze).
FROZEN_AEVA_LAG_S = -0.011  # Dev DMU-vs-Aeva cross-correlation mean (-10.0, -13.0, -10.0 ms); Cal Skyway verified (-11.8 ms)

FROZEN_GYRO_CFG = KMRDSConfig(
    sig1_nom=0.002,
    sig2_nom=0.0035,
    q_d2_obs=0.8,
    q_d2_gap=20.0,
    q_b=2.0e5,
    c_mcc=2.5,
    nu_student=2.5,
    k_huber=1.345,
    n_iter=15,
    tol=1e-6,
    is_accel=False,
    vib_lp_hz=12.0,
    jump_lp_hz=6.0,
    jump_span_samples=12,
    jump_asymmetry_ratio=1.6,
    kernel="correntropy",
)

FROZEN_ACCEL_CFG = KMRDSConfig(
    sig1_nom=0.06,
    sig2_nom=0.35,
    q_d2_obs=0.05,
    q_d2_gap=3.0,
    q_b=2.0e5,
    c_mcc=2.5,
    nu_student=2.5,
    k_huber=1.345,
    n_iter=15,
    tol=1e-6,
    is_accel=True,
    vib_lp_hz=12.0,
    jump_lp_hz=6.0,
    jump_span_samples=12,
    jump_asymmetry_ratio=1.6,
    kernel="correntropy",
)


