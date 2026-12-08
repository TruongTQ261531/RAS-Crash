"""Original synthetic fixtures for software testing only."""

import numpy as np

from .sensors import AXES, SensorRecording, SensorStream

FIXTURE_ID = "ras-crash-original-synthetic-v1"
EVIDENCE_SCOPE = "synthetic_software_test_only"


def synthetic_recording() -> SensorRecording:
    """Make a deterministic three-stream fixture with separate acquisition rates."""
    unit_phase = np.arange(128, dtype=np.float64) / 128
    pulse = np.maximum(0.0, 1.0 - 10 * np.abs(unit_phase - 0.5))
    timestamps = np.arange(128, dtype=np.int64) * 10_000_000
    accel = np.column_stack((
        2 * np.sin(2 * np.pi * unit_phase) + 12 * pulse,
        np.cos(2 * np.pi * unit_phase),
        9.8 + 0.5 * np.sin(4 * np.pi * unit_phase),
    ))
    accel[3:6, 1] = np.nan
    gyro = np.column_stack((
        np.sin(4 * np.pi * unit_phase),
        0.4 * np.cos(2 * np.pi * unit_phase),
        0.25 * pulse,
    ))
    # Mathematical coordinate offsets, without device records or a road trajectory.
    gps = np.column_stack((unit_phase[::16] / 10, -unit_phase[::16] / 10))
    return SensorRecording({
        "accelerometer": SensorStream(timestamps, accel, AXES, ("m/s^2",) * 3),
        "gyroscope": SensorStream(timestamps[1::2], gyro[1::2], AXES, ("rad/s",) * 3),
        "gps": SensorStream(timestamps[::16], gps, ("latitude", "longitude"), ("deg", "deg")),
    })
