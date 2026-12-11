import unittest

import numpy as np

from ras_crash.development import DevelopmentWindow, GroupSupport, summarize_development_axis
from ras_crash.evaluation import SplitWindow
from ras_crash.sensors import SensorStream


def event(name, label, values, *, split="diagnostic", vehicle="v1", unit="m/s^2", digest=None):
    group = (("vehicle", vehicle),) if vehicle is not None else ()
    window = SplitWindow(name, split, name, 0, 20, group, digest)
    stream = None if values is None else SensorStream(
        range(len(values)), np.asarray(values, dtype=float)[:, None], ("x",), (unit,),
    )
    return DevelopmentWindow(name, label, window, stream)


def summarize(events, rails=(-4, 3), peak_threshold=None):
    return summarize_development_axis(
        events, axis="x", development_splits=("fit", "calibration", "diagnostic"),
        cluster_namespace="vehicle", rails=rails, peak_threshold=peak_threshold,
    )


class DevelopmentEvidenceTests(unittest.TestCase):
    def test_event_weighted_exposure_and_denominators(self):
        data = [
            event("one", "impact", [0, -4, 3]),
            event("two", "impact", [-6, None, 3]),
            event("three", "impact", [4, 2, 2, 2, 2], vehicle=None),
            event("four", "impact", [None], vehicle="v2"),
            event("five", "impact", None, vehicle="v3"),
            event("six", "impact", [2, 5], vehicle="v1"),
            event("normal", "normal", [0, 1], split="fit", vehicle="v4"),
        ]
        report = summarize(data)
        impact, normal = report.strata
        self.assertEqual((impact.event_count, impact.observed_events), (6, 4))
        self.assertEqual((impact.absent_stream_events, impact.observed_samples, impact.masked_samples),
                         (1, 12, 2))
        self.assertEqual((impact.observed_minimum, impact.observed_maximum), (-6, 5))
        self.assertEqual(impact.median_event_absolute_peak, 4.5)
        self.assertAlmostEqual(impact.p95_event_absolute_peak, 5.85)
        self.assertEqual((impact.events_at_a_rail, impact.events_outside_rails), (2, 3))
        self.assertEqual((impact.observed_clusters, impact.clusters_outside_rails), (1, 1))
        self.assertEqual(impact.group_support["vehicle"], GroupSupport(3, 1))
        self.assertEqual(impact.group_support["route"], GroupSupport(0, 6))
        self.assertEqual((normal.split, normal.events_outside_rails), ("fit", 0))
        self.assertEqual(report.unit, "m/s^2")

    def test_clipping_exposure_and_peak_alarm_loss_are_distinct(self):
        rows = [
            event("positive", "impact", [5, 6], vehicle="v1"),
            event("negative", "impact", [-6, -5], vehicle="v2"),
            event("tie", "impact", [0, 4], vehicle="v1"),
            event("masked", "impact", [None], vehicle="v3"),
        ]
        symmetric = summarize(rows, rails=(-4, 4), peak_threshold=4).strata[0]
        self.assertEqual(symmetric.events_outside_rails, 2)
        self.assertEqual((symmetric.peak_alarm_events, symmetric.peak_alarms_lost_after_clipping),
                         (3, 0))
        asymmetric = summarize(rows, peak_threshold=4).strata[0]
        self.assertEqual((asymmetric.peak_alarms_lost_after_clipping,
                          asymmetric.clusters_with_lost_peak_alarms), (2, 1))
        with self.assertRaisesRegex(ValueError, "peak threshold"):
            summarize(rows, rails=None, peak_threshold=4)

    def test_missing_support_and_unset_rails_are_distinct(self):
        report = summarize([event("one", "normal", None)], rails=None)
        entry = report.strata[0]
        self.assertIsNone(report.unit)
        self.assertIsNone(entry.median_event_absolute_peak)
        self.assertIsNone(entry.events_outside_rails)
        self.assertEqual(entry.observed_events, 0)
        self.assertEqual(entry.absent_stream_events, 1)

    def test_cross_split_findings_are_aggregated(self):
        digest = "a" * 64
        report = summarize([
            event("one", "normal", [0], split="fit", digest=digest),
            event("two", "normal", [0], split="calibration", digest=digest),
            event("three", "normal", [1], split="calibration"),
            event("four", "normal", [2], split="calibration", digest="b" * 64),
            event("five", "normal", [2], split="calibration", digest="b" * 64),
        ])
        self.assertEqual(report.cross_split_findings, {"content_sha256": 1, "group:vehicle": 1})
        self.assertEqual(report.duplicate_content_digests, 2)
        self.assertEqual(report.windows_without_content_digest, 1)
        self.assertNotIn("v1", repr(report))

    def test_invalid_development_input_is_rejected(self):
        original = event("one", "normal", [1])
        cases = [
            ([original, original], None, "duplicate canonical"),
            ([event("one", "normal", [0], split="test")], None, "outside"),
            ([original, event("two", "normal", [1], unit="g")], None, "consistent channel units"),
            ([original], (2, 1), "ordered finite"),
            ([], None, "evidence requires windows"),
        ]
        for rows, rails, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                summarize(rows, rails=rails)
