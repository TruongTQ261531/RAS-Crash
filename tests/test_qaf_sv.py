"""Contract checks only. No training, private data or network."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from qaf_sv.data import check_splits, load_pack
from qaf_sv.eval import calibrate, shuffle
from qaf_sv.fusion import fuse, trigger, triggered
from qaf_sv.vision_models import aggregate, quality_scorer


class QAFTests(unittest.TestCase):
    def test_leakage(self):
        check_splits(["1"], ["2"], ["3"])
        for groups in [([1], ["1"], [3]), ([1], [2], [1]), ([1], [2], [2]),
                       ([1], [2], [3], [3]), ([1, 1], [2], [3])]:
            with self.assertRaisesRegex(ValueError, "leakage"):
                check_splits(*groups)

    def test_no_features(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "data_features"
            for exists in (False, True):
                if exists:
                    root.mkdir()
                with self.assertRaisesRegex(FileNotFoundError, "data_features"):
                    load_pack(root)

    def test_fallback(self):
        p = np.linspace(0, 1, 101)
        np.testing.assert_array_equal(fuse(p, 1-p, 0), p)
        np.testing.assert_array_equal(fuse(p, np.nan, 0), p)
        self.assertAlmostEqual(fuse(.2, .8, .5, (.6, 0, 0, 0)), .29)

    def test_trigger(self):
        p = np.arange(100) / 100
        threshold = trigger(np.ones(100), p)
        self.assertEqual(sum(p >= threshold), 99)

        def predict(idx):
            np.testing.assert_array_equal(idx, np.arange(1, 100))
            return np.ones(99), np.zeros(99)

        np.testing.assert_array_equal(triggered(p, threshold, predict, (.7, 0, 1, 1)), p)

    def test_temporal_and_quality(self):
        frames = np.array([[[3], [6], [0]]])
        np.testing.assert_array_equal(aggregate(frames), [[3, 6, -3]])
        score = quality_scorer(np.array([[[0]*3], [[1]*3]]))
        self.assertAlmostEqual(score(np.full((1, 3, 3), .5))[0], .5)
        self.assertEqual(score(frames, dropout=True)[0], 0)

    def test_calibration(self):
        self.assertEqual(calibrate([0]*99 + [1], np.arange(100) / 100)[.01], .98)
        self.assertTrue(np.isinf(calibrate([0], [.3])[.05]))

    def test_shuffle(self):
        y = np.repeat([0, 1], 10)
        for seed in (42, 43, 44):
            for within in (False, True):
                idx = shuffle(y, within, seed)
                self.assertFalse(np.any(idx == np.arange(len(y))))
                np.testing.assert_array_equal(np.sort(idx), np.arange(len(y)))
                if within:
                    np.testing.assert_array_equal(y[idx], y)

    def test_notebook_frame_policy(self):
        # Execute just the pure Gate 0 function without importing Colab or fetching data.
        import ast
        import json
        from types import SimpleNamespace
        from unittest.mock import MagicMock, patch

        path = Path(__file__).resolve().parents[1] / "notebooks/01_colab_extract_features.ipynb"
        cells = json.loads(path.read_text())["cells"]
        tree = next(ast.parse("".join(c["source"])) for c in cells
                    if "".join(c["source"]).startswith("def gate("))
        tree.body = tree.body[:1]
        scope = dict(DOI="fixture", SEED=42, pd=MagicMock())
        exec(compile(tree, str(path), "exec"), scope)
        groups = {"Crash": list(range(20)), "Near-Crash": list(range(20, 40))}
        labels = SimpleNamespace(index=list(map(str, range(40))))
        labels.groupby = lambda _: [(key, SimpleNamespace(index=list(map(str, ids))))
                                    for key, ids in groups.items()]
        with TemporaryDirectory() as tmp, patch("builtins.print"):
            root = Path(tmp)
            for eid in labels.index:
                (root / eid).mkdir()
                (root / eid / "Reaction.jpg").touch()
                if int(eid) < 38:
                    (root / eid / "Impact.jpg").touch()
            before = scope["gate"](labels, root)
            self.assertNotIn("Impact.jpg", before["frames"])
            (root / "38" / "Impact.jpg").touch()
            after = scope["gate"](labels, root)
            self.assertEqual(after["rates"]["Impact.jpg"]["Near-Crash"], .95)
            self.assertEqual(after["frames"], ["Prior.jpg", "Start.jpg", "Impact.jpg", "End.jpg"])

    def test_dataverse_download_terms(self):
        """Exercise the actual Colab download gate without contacting VTTI."""
        import ast
        import json
        from unittest.mock import Mock

        root = Path(__file__).resolve().parents[1]
        receipt = root / "docs/research/CODEX_01_SENSOR_VISION_20261216/receipt.json"
        release = json.loads(receipt.read_text())
        notebook = root / "notebooks/01_colab_extract_features.ipynb"
        cells = json.loads(notebook.read_text())["cells"]
        tree = next(ast.parse("".join(c["source"])) for c in cells
                    if "def download():" in "".join(c["source"]))
        tree.body = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == "download"]
        response = Mock(status_code=200)
        scope = dict(metadata_get=Mock(return_value=response), API="", DOI=release["doi"],
                     json=json, PARTS=[f"Generated_Keyframes.zip.{i:03}" for i in range(1, 8)])
        exec(compile(tree, str(notebook), "exec"), scope)
        # A restricted first file is a sentinel immediately downstream of the license check.
        version = dict(versionNumber=3, versionMinorNumber=0,
                       files=[dict(dataFile=release["release_manifest"][0], restricted=True)])
        response.json.return_value = {"data": version}
        for terms, message in [(release["terms"], "restricted file"),
                               ("CC BY 4.0", "restricted file"),
                               ("CC BY-NC 4.0", "Review dataset terms"),
                               ("", "Review dataset terms")]:
            with self.subTest(terms=terms), self.assertRaisesRegex(ValueError, message):
                version["termsOfUse"] = terms
                scope["download"]()

    def test_colab_imu_window(self):
        import json
        from importlib.util import find_spec
        from qaf_sv.data import CHANNELS

        if not all(find_spec(m) for m in ("pandas", "pyarrow")):
            self.skipTest("Install the qaf extra for the Colab parquet test")
        import pandas as pd

        path = Path(__file__).resolve().parents[1] / "notebooks/01_colab_extract_features.ipynb"
        cell = next("".join(c["source"]) for c in json.loads(path.read_text())["cells"]
                    if "".join(c["source"]).startswith("grid = np.arange"))
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            row = dict.fromkeys(CHANNELS, 1.)
            row["TimeStamp"] = 0
            (out / "a.json").write_text(json.dumps([dict(row, Speed=None), dict(row, Speed=None, Ped_BS=0),
                                                    dict(row, TimeStamp=6000)]))
            (out / "b.json").write_text(json.dumps([row, dict(row, TimeStamp=100, Speed=None)]))
            (out / "empty.json").write_text("[]")
            (out / "late.json").write_text(json.dumps([dict(row, TimeStamp=6000)]))
            candidates = pd.DataFrame({"Event_type": ["Crash", "Near-Crash", "Crash", "Near-Crash"]},
                                      index=["a", "b", "empty", "late"])
            scope = dict(np=np, pd=pd, json=json, CHANNELS=CHANNELS, signals=out, OUT=out,
                         meta=candidates, report={},
                         report_path=out / "schema_report.json")
            exec(compile(cell, str(path), "exec"), scope)
            table = pd.read_parquet(out / "synshrp2_imu_series.parquet")
            np.testing.assert_array_equal(table.Speed, np.repeat([0, 1], 80))
            np.testing.assert_array_equal(table.Event_ID, np.repeat(["a", "b"], 80))
            self.assertEqual(scope["x"].shape, (2, 80, 8))
            report = json.loads(scope["report_path"].read_text())
            self.assertEqual(report["imu_zero_filled_events_by_channel"]["Speed"], 1)
            self.assertEqual(report["imu_duplicate_rows_merged"], {"a": 1})
            self.assertEqual(set(report["imu_excluded"]), {"empty", "late"})
            self.assertEqual(list(scope["meta"].index), ["a", "b"])
            np.testing.assert_array_equal(table.Ped_BS, np.repeat([0, 1], 80))
            with self.assertRaisesRegex(ValueError, "Event_ID=c.*Speed"):
                scope["window"]([dict(row, Speed=np.inf)], "c", {})
            with self.assertRaisesRegex(ValueError, "Event_ID=d.*no IMU"):
                scope["window"]([{"TimeStamp": 0}], "d", {})

    def test_oversize_requires_exact_file_digest(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "synshrp2_features_pack.zip"
            with path.open("wb") as f:
                f.truncate(100_000_000)
            with self.assertRaisesRegex(ValueError, "100 MB"):
                load_pack(tmp)
            with self.assertRaisesRegex(ValueError, "SHA256"):
                load_pack(tmp, oversize_sha256="0" * 64)

    def test_bootstrap_matches_resampled_sklearn_with_ties(self):
        from importlib.util import find_spec
        from qaf_sv.eval import bootstrap_counts, bootstrap_metrics, metrics

        if not find_spec("sklearn"):
            self.skipTest("Requires qaf extra")
        y = np.array([0, 0, 0, 1, 1])
        p = np.array([.2, .2, .6, .6, .9])
        thresholds = {.01: .6, .02: .2}
        counts = bootstrap_counts(y, seed=42, repeats=20)
        for scores in (p, np.ones_like(p)):
            estimates = bootstrap_metrics(y, scores, thresholds, counts)
            for j, row in enumerate(counts):
                idx = np.repeat(np.arange(len(y)), row)
                self.assertEqual(y[idx].sum(), 2)
                expected = metrics(y[idx], scores[idx], thresholds)
                for metric, value in expected.items():
                    self.assertAlmostEqual(estimates[metric][j], value)


from importlib.util import find_spec


@unittest.skipUnless(find_spec("scipy"), "Requires qaf extra")
class GateA(unittest.TestCase):
    def test_scene_partitions(self):
        if not Path("data_features/v22/split.npz").exists():
            self.skipTest("Private input required. Run preflight first.")
        from qaf_sv.preflight import CACHE, NAMES, load, verify
        y, _, _ = load()
        with np.load(CACHE/"split.npz") as split:
            for f in range(5):
                verify([split[f"{f}_{k}"] for k in NAMES], y, split["groups"])

    def test_exposure_not_sharpness(self):
        from qaf_sv.fusion import is_fallback, fallback_thresholds
        cuts = fallback_thresholds(np.ones((8, 2, 3)))
        quality = np.array([[[0, 1, 1]], [[100, .1, .1]], [[0, .1, 1]], [[0, 1, .1]]])
        np.testing.assert_array_equal(is_fallback(quality, cuts), [False, True, False, False])
        quality[:, :, 0] = 1000
        np.testing.assert_array_equal(is_fallback(quality, cuts), [False, True, False, False])

    def test_nonnegative_coefficients(self):
        from qaf_sv.fusion import gate_bounds, mix_logits
        self.assertEqual(gate_bounds("M5_QAF_SV_v2"), [(-10, 10), (0, 20), (0, 20)])
        self.assertEqual(gate_bounds("M5_no_qI")[2], (0, 0))
        self.assertEqual(gate_bounds("M5_no_qV")[1], (0, 0))
        for beta in [(0, -1, 1), (0, 1, -1)]:
            with self.assertRaises(ValueError):
                mix_logits(1, 1, 1, 1, beta)

    def test_strict_alarm(self):
        from qaf_sv.eval import alarms
        self.assertFalse(alarms(np.full(3, .6), np.arange(3), .6, .6).any())
        self.assertFalse(alarms(np.array([.6]), None, .6, .6).any())

    def test_imu_equivalence_nonempty(self):
        from qaf_sv.fusion import route
        from qaf_sv.eval import alarms
        pi = np.array([.2, .4, .5, .8])
        for fallback, expected in [([1, 1, 1, 1], [0, 1, 1, 1]), ([0, 1, 0, 1], [0, 1, 2, 1])]:
            p, s = route(pi, 1-pi, pi, pi, np.array(fallback, bool), .4, (0, 1, 1))
            np.testing.assert_array_equal(s, expected)
            self.assertGreater((s == 1).sum(), 0)
            mask = s != 2
            m1, m5 = pi > .4, alarms(p, s, .4, .1)
            self.assertTrue(np.array_equal(m5[mask], m1[mask]))
            _, disabled = route(pi, 1-pi, pi, pi*0, np.array(fallback, bool), .4, (0, 1, 1), True)
            np.testing.assert_array_equal(disabled, [0, 2, 2, 2])

    def test_discrete_budget(self):
        from qaf_sv.eval import alarms, budget, calibrate, routed_threshold
        y = np.zeros(389)
        pi = np.arange(389)/389
        self.assertEqual(budget(389, .02), 6)
        for a, tau in calibrate(y, pi).items():
            for state in (np.arange(389)%3, np.ones(389), np.full(389, 2)):
                p = np.where(state == 2, 1-pi, pi)
                t = routed_threshold(y, p, state, tau, a)
                count = alarms(p, state, tau, t).sum()
                self.assertLessEqual(count, budget(389, a))
                if a == .02:
                    self.assertEqual(count, 6)
        state = np.ones(389)
        state[-1] = 2
        self.assertEqual(routed_threshold(y, pi, state, calibrate(y, pi)[.02], .02), -np.inf)

    def test_prior_start_indices(self):
        from qaf_sv.data import select_frames
        a = np.arange(24).reshape(2, 4, 3)
        np.testing.assert_array_equal(select_frames(a, "prior_start_ablation"), a[:, [0, 1]])
        np.testing.assert_array_equal(select_frames(a, "post_event_verification"), a)
