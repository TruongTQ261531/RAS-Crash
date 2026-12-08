import unittest

import numpy as np

from ras_crash.calibration import fit_quantile_calibration
from ras_crash.evaluation import evaluate_selective


class CalibrationTests(unittest.TestCase):
    def test_fitted_normal_thresholds_and_unknown_groups(self):
        model = fit_quantile_calibration(
            [0.1, 0.4, 0.9, 1.0, 4.0, 900.0, 5.0], quantile=0.5, minimum_count=2,
            quality_groups=["clean", "clean", "clean", "sparse", "sparse", "sparse", "rare"],
            available=[True, True, True, True, True, False, True],
        )
        self.assertEqual(model.thresholds, {"clean": 0.4, "sparse": 4.0})
        self.assertEqual(model.normal_counts, {"clean": 3, "rare": 1, "sparse": 2})
        self.assertEqual(model.total_available_normals, 6)
        decided = model.decide(
            [0.39, 0.4, 3.5, 4.0, 10.0, 10.0, np.nan],
            quality_groups=["clean", "clean", "sparse", "sparse", "rare", "new", "clean"],
        )
        np.testing.assert_array_equal(decided.alarms, [0, 1, 0, 1, 0, 0, 0])
        np.testing.assert_array_equal(decided.accepted, [1, 1, 1, 1, 0, 0, 0])
        result = evaluate_selective([0, 1, 0, 1, 1, 0, 1], decided.alarms, accepted=decided.accepted)
        self.assertEqual(result.conditional.recall, 1)
        self.assertEqual(result.unconditional_recall, 0.5)

    def test_pooled_support_and_explicit_mask(self):
        model = fit_quantile_calibration([1, 2, 3, np.nan], quantile=0.75, minimum_count=3)
        self.assertEqual(model.pooled_threshold, 3.0)
        np.testing.assert_array_equal(model.decide([2, 3, 4], available=[True, True, False]).alarms,
                                      [False, True, False])
        sparse = fit_quantile_calibration([np.nan, 1], quantile=0.75, minimum_count=2)
        self.assertIsNone(sparse.pooled_threshold)
        self.assertFalse(sparse.decide([100]).accepted[0])

    def test_calibration_rejects_invalid_scores_groups_and_quantiles(self):
        for scores, quantile, groups in [
            ([1.0, np.inf], 0.5, None),
            ([1.0], 1, None),
            ([1.0], 0.5, ["clean", "extra"]),
            ([1.0, 2.0], 0.5, ["clean", 1]),
        ]:
            with self.assertRaises(ValueError):
                fit_quantile_calibration(scores, quantile=quantile, minimum_count=1,
                                         quality_groups=groups)
        pooled = fit_quantile_calibration([1], quantile=0.5, minimum_count=1)
        with self.assertRaises(ValueError):
            pooled.decide([1], quality_groups=["unexpected"])
