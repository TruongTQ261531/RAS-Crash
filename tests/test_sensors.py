import unittest

import numpy as np

from ras_crash.sensors import AXES, SensorRecording, SensorStream, sampling_summary


class SensorTests(unittest.TestCase):
    def test_mask_canonicalizes_missing_values_and_copies_inputs(self):
        values = np.array([[0.0, 10.0], [np.inf, 2.0]])
        valid = np.array([[True, False], [False, True]])
        stream = SensorStream([4, 6], values, ("u", "v"), ("1", "1"), valid)
        values[0, 0] = 5.0
        valid[0, 0] = False
        np.testing.assert_array_equal(stream.values, [[0.0, np.nan], [np.nan, 2.0]])
        np.testing.assert_array_equal(stream.valid, [[True, False], [False, True]])
        self.assertFalse(stream.values.flags.writeable)

    def test_implicit_nan_and_invalid_inputs(self):
        self.assertFalse(SensorStream([0], [[np.nan]], ("x",), ("1",)).valid[0, 0])
        for timestamps, values, channels, units, valid in [
            ([0], [[np.inf]], ("x",), ("1",), None),
            ([0], [[np.nan]], ("x",), ("1",), [[True]]),
            ([0], [[0]], ("x",), ("1",), [[1]]),
            ([0], [[0]], ("x", "x"), ("1", "1"), None),
            ([0], [0], ("x",), ("1",), None),
            ([0], [[1j]], ("x",), ("1",), None),
        ]:
            with self.subTest(values=values, channels=channels, valid=valid):
                with self.assertRaises(ValueError):
                    SensorStream(timestamps, values, channels, units, valid)

    def test_imu_units_and_axis_order(self):
        for name, unit in [("accelerometer", "m/s^2"), ("gyroscope", "rad/s")]:
            SensorRecording({name: SensorStream([0], [[0, 1, 2]], AXES, (unit,) * 3)})
            for axes, units in [(AXES, ("deg/s",) * 3), (AXES[::-1], (unit,) * 3)]:
                with self.assertRaises(ValueError):
                    SensorRecording({name: SensorStream([0], [[0, 1, 2]], axes, units)})

    def test_asynchronous_gps_and_custom_context(self):
        gps = SensorStream([0, 1_000], [[180, 12, np.nan], [0, -90, 4]],
                           ("longitude", "latitude", "altitude"), ("deg", "deg", "m"))
        context = SensorStream([10], [[3]], ("speed",), ("m/s",))
        self.assertEqual(set(SensorRecording({"gps": gps, "context": context}).streams),
                         {"gps", "context"})
        for gps in [
            SensorStream([0], [[91, 0]], ("latitude", "longitude"), ("deg", "deg")),
            SensorStream([0], [[0]], ("latitude",), ("deg",)),
            SensorStream([0], [[0, 0]], ("latitude", "longitude"), ("rad", "rad")),
        ]:
            with self.assertRaises(ValueError):
                SensorRecording({"gps": gps})

    def test_sampling_keeps_integer_precision_and_reports_jitter(self):
        base = 1_750_000_000_000_000_000
        stats = sampling_summary([base, base + 10, base + 20, base + 40])
        self.assertEqual((stats.sample_count, stats.duration_ns), (4, 40))
        self.assertEqual(stats.nominal_rate_hz, 100_000_000)
        self.assertEqual(stats.max_relative_jitter, 1.0)
        self.assertIsNone(sampling_summary([base]).nominal_rate_hz)

    def test_invalid_timestamps(self):
        for timestamps in ([], [5, 5], [2, 1], [1.0], [2**63], [-2**63, 0]):
            with self.subTest(timestamps=timestamps):
                with self.assertRaises(ValueError):
                    sampling_summary(timestamps)
