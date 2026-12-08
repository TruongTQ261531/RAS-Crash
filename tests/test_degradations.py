import unittest

import numpy as np

from ras_crash.degradations import (
    block_missing, clip, gaussian_noise, modality_dropout, quantize, random_missing,
    seeded_rng,
)
from ras_crash.sensors import SensorStream


class DegradationTests(unittest.TestCase):
    def setUp(self):
        self.stream = SensorStream(
            [0, 10, 20], [[-3.5, 3.0], [0.5, np.nan], [2.5, -1.0]], ("x", "z"), ("1", "1"),
        )

    def test_axis_clipping_resolves_names_before_order(self):
        out = clip(self.stream, lower={"z": -2, "x": -2}, upper={"z": 1, "x": 2})
        np.testing.assert_array_equal(out.values, [[-2.0, 1.0], [0.5, np.nan], [2.0, -1.0]])
        self.assertEqual(self.stream.values[0, 0], -3.5)
        np.testing.assert_array_equal(out.valid, self.stream.valid)

    def test_quantization_grid_and_ties_to_even(self):
        out = quantize(self.stream, step={"x": 1.0, "z": 2.0})
        np.testing.assert_array_equal(out.values, [[-4.0, 4.0], [0.0, np.nan], [2.0, 0.0]])
        np.testing.assert_array_equal(out.valid, self.stream.valid)

    def test_gaussian_noise_matches_generator_and_keeps_zero_scale(self):
        rng = seeded_rng(16, "noise")
        expected = self.stream.values + rng.normal(scale=[0.3, 0], size=self.stream.values.shape)
        actual = gaussian_noise(self.stream, std={"z": 0, "x": 0.3},
                                rng=seeded_rng(16, "noise"))
        np.testing.assert_array_equal(actual.values, expected)
        np.testing.assert_array_equal(actual.valid, self.stream.valid)
        self.assertFalse(np.array_equal(
            seeded_rng(16, "noise").random(8), seeded_rng(16, "missing").random(8),
        ))

    def test_random_missing_is_deterministic_and_preserves_existing_mask(self):
        rng = seeded_rng(5, "missing")
        expected = self.stream.valid & (rng.random(self.stream.values.shape) >= 0.4)
        out = random_missing(self.stream, probability=0.4, rng=seeded_rng(5, "missing"))
        np.testing.assert_array_equal(out.valid, expected)
        np.testing.assert_array_equal(out.values[expected], self.stream.values[expected])
        self.assertTrue(np.isnan(out.values[~expected]).all())
        for probability, valid in [(0, self.stream.valid), (1, np.zeros_like(expected))]:
            out = random_missing(self.stream, probability=probability, rng=rng)
            np.testing.assert_array_equal(out.valid, valid)

    def test_block_missing_and_modality_dropout_preserve_shape_and_clock(self):
        start = int(seeded_rng(21, "block").integers(2))
        expected = self.stream.valid.copy()
        expected[start:start + 2] = False
        blocked = block_missing(self.stream, length=2, rng=seeded_rng(21, "block"))
        np.testing.assert_array_equal(blocked.valid, expected)
        np.testing.assert_array_equal(blocked.timestamps_ns, self.stream.timestamps_ns)
        dropped = modality_dropout(self.stream)
        self.assertEqual(dropped.values.shape, self.stream.values.shape)
        self.assertEqual(dropped.channels, self.stream.channels)
        self.assertFalse(dropped.valid.any())
        self.assertTrue(np.isnan(dropped.values).all())

    def test_operator_parameters_are_validated(self):
        rng = seeded_rng(0, "test")
        for operator, parameters in [
            (clip, {"lower": 2, "upper": 1}),
            (clip, {"lower": {"x": -2}, "upper": 3}),
            (gaussian_noise, {"std": -0.1, "rng": rng}),
            (quantize, {"step": 0}),
            (random_missing, {"probability": np.nan, "rng": rng}),
            (block_missing, {"length": 4, "rng": rng}),
        ]:
            with self.subTest(operator=operator.__name__, parameters=parameters):
                with self.assertRaises(ValueError):
                    operator(self.stream, **parameters)
        for invalid in (-1, 2**64, True, 1.0):
            with self.assertRaises(ValueError):
                seeded_rng(invalid, "test")
