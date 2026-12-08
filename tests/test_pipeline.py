from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from ras_crash.experiment import (
    ExperimentConfig, Operation, apply_config, load_config, recording_sha256,
    reproduction_manifest,
)
from ras_crash.sensors import SensorRecording
from ras_crash.synthetic import EVIDENCE_SCOPE, FIXTURE_ID, synthetic_recording

ROOT = Path(__file__).resolve().parents[1]


class PipelineTests(unittest.TestCase):
    def test_technical_fixture_pipeline_and_manifest_are_repeatable(self):
        config = load_config(ROOT / "configs" / "synthetic_smoke.toml")
        original = synthetic_recording()

        def run():
            output = apply_config(original, config)
            manifest = reproduction_manifest(
                config, input_recording=original, output_recording=output,
                input_id=FIXTURE_ID, evidence_scope=EVIDENCE_SCOPE, revision="example",
            )
            return output, manifest

        output, manifest = run()
        self.assertEqual(manifest, run()[1])
        self.assertEqual(manifest["evidence_scope"], "synthetic_software_test_only")
        self.assertNotEqual(manifest["input_sha256"], manifest["output_sha256"])
        self.assertEqual(manifest["input_sha256"], recording_sha256(synthetic_recording()))
        self.assertEqual(manifest["output_sha256"], recording_sha256(output))
        self.assertEqual(len(manifest["config_sha256"]), 64)
        self.assertEqual(manifest["source"]["revision"], "example")

        self.assertFalse(output.streams["gps"].valid.any())
        self.assertEqual(np.count_nonzero(~output.streams["gyroscope"].valid.all(axis=1)), 8)
        accel = output.streams["accelerometer"]
        self.assertTrue((np.abs(accel.values[accel.valid[:, 0], 0]) <= 8).all())
        self.assertTrue((np.remainder(accel.values[accel.valid], 0.125) == 0).all())
        self.assertFalse(accel.valid[3:6, 1].any())
        for name, stream in output.streams.items():
            np.testing.assert_array_equal(stream.timestamps_ns, original.streams[name].timestamps_ns)

    def test_fingerprints_ignore_mapping_order_but_encode_mask(self):
        original = synthetic_recording()
        streams = dict(reversed(tuple(original.streams.items())))
        self.assertEqual(recording_sha256(original), recording_sha256(SensorRecording(streams)))
        old = streams["gyroscope"]
        valid = old.valid.copy()
        valid[0, 0] = False
        streams["gyroscope"] = old.with_observations(old.values, valid)
        self.assertNotEqual(recording_sha256(original), recording_sha256(SensorRecording(streams)))

    def test_config_order_and_seed_are_effective(self):
        clip = Operation("clip", "accelerometer", "clip", {"lower": -1, "upper": 1})
        noise = Operation("noise", "accelerometer", "gaussian_noise", {"std": 0.1})
        fixture = synthetic_recording()
        clip_then_noise = recording_sha256(apply_config(fixture, ExperimentConfig(1, (clip, noise))))
        noise_then_clip = recording_sha256(apply_config(fixture, ExperimentConfig(1, (noise, clip))))
        other_seed = recording_sha256(apply_config(fixture, ExperimentConfig(2, (clip, noise))))
        self.assertEqual(len({clip_then_noise, noise_then_clip, other_seed}), 3)

    def test_config_fails_on_unknown_duplicate_or_absent_stream(self):
        with self.assertRaises(ValueError):
            Operation("invalid", "gps", "unknown", {})
        with self.assertRaises(ValueError):
            Operation("wrong parameter", "gps", "modality_dropout", {"length": 4})
        op = Operation("off", "absent", "modality_dropout", {})
        with self.assertRaises(ValueError):
            ExperimentConfig(42, (op, op))
        with self.assertRaisesRegex(ValueError, "absent stream"):
            apply_config(synthetic_recording(), ExperimentConfig(42, (op,)))
        with TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.toml"
            path.write_text("seed = 1\nother = 2\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_config(path)
