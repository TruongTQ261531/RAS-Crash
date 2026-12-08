import unittest

import numpy as np

from ras_crash.evaluation import (
    SplitWindow, audit_split_leakage, evaluate_binary, evaluate_selective,
    group_bootstrap_ci, worst_group_fpr,
)


class EvaluationTests(unittest.TestCase):
    def test_confusion_counts_masking_support_and_threshold_ties(self):
        result = evaluate_binary(
            [1, 0, 1, 0, 1], [0.5, 0.1, 0.2, 0.7, np.nan], threshold=0.5,
            valid=[True, True, True, True, False],
        )
        self.assertEqual((result.true_positive, result.false_positive,
                          result.true_negative, result.false_negative), (1, 1, 1, 1))
        self.assertEqual((result.positive_support, result.negative_support), (2, 2))
        self.assertEqual((result.coverage, result.precision, result.recall, result.f1),
                         (0.8, 0.5, 0.5, 0.5))

    def test_empty_evaluation_has_zero_coverage_and_undefined_ratios(self):
        result = evaluate_binary([0], [np.nan], threshold=1, valid=[False])
        self.assertEqual(result.coverage, 0.0)
        self.assertEqual((result.precision, result.recall, result.f1), (None, None, None))

    def test_invalid_evaluation_inputs_fail(self):
        for labels, scores, threshold, valid in [
            ([2], [0.1], 0, None), ([0], [np.nan], 0, None),
            ([0], [0.1], "0.1", None), ([0], [0.1], np.inf, None),
            ([0], [0.1], 0, [1]), ([0], [0.1, 0.2], 0, None),
        ]:
            with self.assertRaises(ValueError):
                evaluate_binary(labels, scores, threshold=threshold, valid=valid)

    def test_split_audit_detects_group_duplicate_content_and_temporal_overlap(self):
        digest = "a" * 64
        windows = [
            SplitWindow("w1", "train", "trip-1", 0, 20, (("device", "d1"),), digest),
            SplitWindow("w2", "test", "trip-1", 12, 22, (("device", "d1"),)),
            SplitWindow("w3", "test", "trip-2", 20, 30, (), digest),
            SplitWindow("w1", "validation", "trip-3", 20, 30),
        ]
        findings = audit_split_leakage(windows)
        self.assertEqual({finding.kind for finding in findings},
                         {"sample_id", "content_sha256", "group:device", "temporal_overlap"})
        self.assertEqual(audit_split_leakage(reversed(windows)), findings)
        overlap = next(finding for finding in findings if finding.kind == "temporal_overlap")
        self.assertEqual((overlap.sample_ids, overlap.splits), (("w1", "w2"), ("test", "train")))

    def test_touching_boundaries_separate_timelines_and_same_split_are_allowed(self):
        windows = [
            SplitWindow("a", "train", "trip-1", np.int64(0), np.int64(10)),
            SplitWindow("b", "train", "trip-1", 7, 10),
            SplitWindow("c", "test", "trip-1", 10, 12),
            SplitWindow("d", "test", "trip-2", 0, 7),
        ]
        self.assertEqual(audit_split_leakage(windows), ())

    def test_invalid_split_metadata_fails(self):
        with self.assertRaises(ValueError):
            SplitWindow("a", "test", "trip", 0, 0)
        with self.assertRaises(ValueError):
            SplitWindow("a", "test", "trip", 0, 1, content_sha256="arbitrary")
        with self.assertRaises(ValueError):
            SplitWindow("a", "test", "trip", 0, 1, (("session", "a"), ("session", "b")))
        with self.assertRaises(ValueError):
            SplitWindow("a", "test", "trip", 0, 1, ("xy",))


class SelectiveEvaluationTests(unittest.TestCase):
    def test_unconditional_metrics_account_for_abstentions(self):
        result = evaluate_selective(
            [1, 1, 0, 0], [True, False, True, False], accepted=[True, False, True, False],
        )
        self.assertEqual(result.coverage, 0.5)
        self.assertEqual((result.positive_coverage, result.negative_coverage), (0.5, 0.5))
        self.assertEqual(result.conditional.recall, 1.0)
        self.assertEqual(result.unconditional_recall, 0.5)
        self.assertEqual(result.conditional_fpr, 1.0)
        self.assertEqual(result.unconditional_fpr, 0.5)
        self.assertEqual(result.selective_risk, 0.5)
        with self.assertRaises(ValueError):
            evaluate_selective([0], [True], accepted=[False])

    def test_abstention_and_no_class_support(self):
        result = evaluate_selective([1], [False], accepted=[False])
        self.assertEqual(result.unconditional_recall, 0)
        self.assertEqual(result.coverage, 0)
        self.assertIsNone(result.unconditional_fpr)
        self.assertEqual(result.positive_coverage, 0)
        self.assertIsNone(result.negative_coverage)
        self.assertIsNone(result.selective_risk)

    def test_worst_group_checks_support_and_preserves_coverage(self):
        result = worst_group_fpr(
            [0, 0, 0, 0, 0, 1], [True, False, True, True, True, False],
            accepted=[True, False, True, True, True, False],
            groups=["a", "a", "b", "b", "rare", "no_negatives"], minimum_negatives=2,
        )
        self.assertEqual((result.group, result.fpr), ("b", 1.0))
        groups = dict(result.per_group)
        self.assertEqual(groups["a"].coverage, 0.5)
        self.assertEqual(groups["rare"].total_negative, 1)
        self.assertIsNone(groups["no_negatives"].unconditional_fpr)
        self.assertIsNone(worst_group_fpr(
            [1], [False], accepted=[True], groups=["a"],
        ).group)


class BootstrapTests(unittest.TestCase):
    def test_bootstrap_draws_whole_groups_and_keeps_pairs_aligned(self):
        groups = ["s1", "s2", "s1"]
        a = np.array([1.0, 8.0, 4.0])
        b = np.array([0.0, 0.0, 1.0])

        def difference(rows):
            selected = list(rows)
            self.assertEqual(selected.count(0), selected.count(2))
            self.assertEqual(selected.count(0) + selected.count(1), 2)
            return (a[rows] - b[rows]).mean()

        kwargs = {"seed": 9, "resamples": 300, "confidence": 0.90}
        result = group_bootstrap_ci(groups, difference, **kwargs)
        self.assertEqual(result, group_bootstrap_ci(groups, difference, **kwargs))
        self.assertEqual((result.estimate, result.lower, result.upper), (4, 2, 8))
        self.assertEqual((result.group_count, result.usable_resamples, result.discarded_resamples),
                         (2, 300, 0))

    def test_undefined_resamples_are_reported(self):
        kwargs = {"seed": 11, "resamples": 100, "confidence": 0.90}
        result = group_bootstrap_ci(["a", "b"], lambda rows: 0.5 if 0 in rows else None, **kwargs)
        self.assertEqual(result.lower, 0.5)
        self.assertGreater(result.discarded_resamples, 0)
        self.assertEqual(result.discarded_resamples + result.usable_resamples, 100)
        result = group_bootstrap_ci(["a", "b"], lambda rows: None, **kwargs)
        self.assertEqual((result.estimate, result.lower, result.upper), (None, None, None))
        self.assertEqual(result.discarded_resamples, 100)

    def test_bootstrap_requires_independent_groups_and_valid_statistics(self):
        kwargs = {"seed": 1, "resamples": 10, "confidence": 0.95}
        with self.assertRaises(ValueError):
            group_bootstrap_ci(["a", "a"], lambda rows: 0.5, **kwargs)
        with self.assertRaises(ValueError):
            group_bootstrap_ci(["a", "b"], lambda rows: np.inf, **kwargs)
