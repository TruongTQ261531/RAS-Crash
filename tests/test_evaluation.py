import unittest

import numpy as np

from ras_crash.evaluation import SplitWindow, audit_split_leakage, evaluate_binary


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
