import unittest

import numpy as np

from ras_crash.degradations import block_missing, modality_dropout, random_missing, seeded_rng
from ras_crash.quality import diagnose_stream, modality_availability
from ras_crash.sensors import SensorRecording, SensorStream


class QualityTests(unittest.TestCase):
    def test_observed_rails_grid_and_missing_runs(self):
        stream = SensorStream(
            [0, 1, 2, 3, 4, 5, 25, 26, 27, 28],
            [[-4], [-4], [4], [np.nan], [np.nan], [4], [2.25], [2.25], [np.nan], [0]],
            ("x",), ("1",),
        )
        result = diagnose_stream(stream, rails={"x": (-4, 4)}, grid_steps={"x": 1})["x"]
        self.assertEqual((result.missing, result.missing_runs, result.longest_missing_run), (3, 2, 2))
        self.assertEqual((result.rail_hits, result.longest_rail_run), (4, 2))
        self.assertEqual((result.distinct_values, result.repeated_pairs), (4, 2))
        self.assertEqual(result.adjacent_observed_pairs, 4)
        self.assertAlmostEqual(result.on_grid_fraction, 5 / 7)
        self.assertAlmostEqual(result.rail_fraction, 4 / 7)
        self.assertAlmostEqual(result.missing_fraction, 3 / 10)
        self.assertAlmostEqual(result.repeated_fraction, 1 / 2)
        self.assertIsNone(diagnose_stream(stream)["x"].rail_hits)
        np.testing.assert_array_equal(stream.valid[:, 0], [1, 1, 1, 0, 0, 1, 1, 1, 0, 1])

    def test_dropout_and_absent_stream_have_unavailable_flags(self):
        stream = SensorStream([0, 1], [[0], [0]], ("x",), ("1",))
        dropped = modality_dropout(stream)
        recording = SensorRecording({"present": stream, "masked": dropped})
        mask = modality_availability(recording, ["masked", "present", "absent"])
        np.testing.assert_array_equal(mask, [False, True, False])
        diagnostic = diagnose_stream(dropped, rails={"x": (-1, 1)}, grid_steps={"x": 1})["x"]
        self.assertEqual(diagnostic.longest_missing_run, 2)
        self.assertIsNone(diagnostic.rail_fraction)
        self.assertIsNone(diagnostic.repeated_fraction)
        self.assertIsNone(diagnostic.on_grid_fraction)

    def test_diagnostics_operate_on_random_and_contiguous_masks(self):
        stream = SensorStream(list(range(40)), np.ones((40, 1)), ("x",), ("1",))
        sparse = random_missing(stream, probability=0.3, rng=seeded_rng(5, "test"))
        block = block_missing(stream, length=7, rng=seeded_rng(5, "test"))
        sparse_quality = diagnose_stream(sparse)["x"]
        block_quality = diagnose_stream(block)["x"]
        self.assertEqual(sparse_quality.missing, np.count_nonzero(~sparse.valid))
        self.assertGreater(sparse_quality.missing_runs, 1)
        self.assertEqual((block_quality.missing_runs, block_quality.longest_missing_run), (1, 7))

    def test_invalid_metadata_and_unresolvable_grid(self):
        stream = SensorStream([0], [[float(2**53)]], ("x",), ("1",))
        for rails, steps in [({"y": (0, 1)}, {}), ({"x": (2, 1)}, {}), ({}, {"x": 0})]:
            with self.assertRaises(ValueError):
                diagnose_stream(stream, rails=rails, grid_steps=steps)
        self.assertIsNone(diagnose_stream(stream, grid_steps={"x": 1})["x"].on_grid_fraction)
