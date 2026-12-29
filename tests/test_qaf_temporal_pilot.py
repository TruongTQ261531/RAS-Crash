"""Public synthetic contracts. No checkpoints, pack, split files or research runner."""
from types import SimpleNamespace
from unittest.mock import Mock
import numpy as np
import pytest

from scripts import run_qaf_temporal_pilot as p


class Camera:
    def project(self, frames):
        return frames[:, :, :64].copy()

    def transform(self, frames, dropout=False):
        return frames.reshape(len(frames), -1), frames[:, 0, 0]


class Model:
    camera = Camera()
    router = p.v.Router(.1, (.2, .2), .5)
    ti = 1.
    hist = SimpleNamespace(decision_function=lambda x: np.zeros(len(x)))

    def features(self, batch):
        z, q = self.camera.transform(batch.frames)
        core = np.zeros((len(z), 130))
        core[:, 64:128] = self.camera.project(batch.frames).mean(axis=1)
        core[:, -2] = q
        core[:, -1] = .65
        return batch.x, z, q, None, core


@pytest.fixture
def setup():
    y = np.arange(8) % 2
    f = np.zeros((len(y), 4, 64))
    f[:, :, 0] = np.arange(4) + 1.
    f[:2, 0, 0] = .25
    quality = np.ones((len(y), 4, 3))
    quality[2] = 0
    batch = p.v22.Batch(np.zeros((len(y), 80, 8)), f, quality)
    heads = dict.fromkeys(p.ARMS, (SimpleNamespace(decision_function=lambda x: x[:, 64]), 1.))
    projection = SimpleNamespace(transform=lambda z: z[:, :64] + .01)
    thresholds = {p.v.M1: .55, p.MEAN: .6, p.END: .9, p.SEQ: .8}
    return Model(), batch, y, heads, projection, thresholds


def test_reversal_and_width(setup):
    pilot, batch, _, heads, pca, limits = setup
    feat = p.features(pilot, batch)
    a, b = [p.visual_inputs(pilot.camera, pca, feat, rev) for rev in (False, True)]
    original, reversed_ = [p.predictions(heads, m, feat, limits) for m in (a, b)]
    for k in p.ARMS:
        for design in (a, b):
            assert design[k].shape == (8, 130)
            np.testing.assert_array_equal(design[k][:, -2:], feat.core[:, -2:])
            np.testing.assert_array_equal(design[k][:, :64], feat.core[:, :64])
    for k in (p.MEAN, p.END):
        assert np.max(np.abs(original[k][0] - reversed_[k][0])) <= 1e-12
    np.testing.assert_array_equal(b[p.END][:, 64:128], batch.frames[:, 3])
    assert not np.array_equal(original[p.SEQ][0], reversed_[p.SEQ][0])


def test_shuffle_reroutes_bundles_and_keeps_limits(setup, monkeypatch):
    pilot, batch, y, heads, pca, limits = setup
    saved = limits.copy()
    for attr in ("calibrate", "routed_threshold"):
        monkeypatch.setattr(p.ev, attr, Mock(side_effect=AssertionError("Refit")))
    orig = p.features(pilot, batch)
    for seed in p.SEEDS:
        pred, changed = p.shuffled(pilot, pca, heads, batch, y, seed, limits)
        idx = p.ev.shuffle(y, True, seed)
        np.testing.assert_array_equal(changed.batch.frames, batch.frames[idx])
        np.testing.assert_array_equal(changed.batch.quality, batch.quality[idx])
        np.testing.assert_array_equal(changed.core[:, -2], orig.core[idx, -2])
        np.testing.assert_array_equal(changed.state, orig.state[idx])
        assert np.any(changed.state != orig.state) and limits == saved
        for k, (prob, alarm) in pred.items():
            np.testing.assert_array_equal(alarm, prob > np.where(changed.state == 2, limits[k], limits[p.v.M1]))


def test_pca_clean_training_rows_only():
    clean = np.random.default_rng(42).normal(size=(90, 4, 64))
    train = SimpleNamespace(name="train", vision={"clean": clean, "blur": clean + 100})
    model = p.fit_projection(Model(), train)
    assert model.n_components_ == 64 and model.n_samples_ == 90
    np.testing.assert_allclose(model.mean_, clean.reshape(90, -1).mean(0))
    for part in ("tune", "cal", "test"):
        with pytest.raises(ValueError, match="clean train"):
            p.fit_projection(Model(), SimpleNamespace(name=part))


def test_camera_absence_never_flips(setup):
    pilot, b, y, heads, pca, limits = setup
    out = p.v22.Batch(b.x, np.zeros_like(b.frames), np.zeros_like(b.quality), True)
    feat = p.features(pilot, out)
    feat.pi[:] = np.linspace(.1, .9, len(y))
    for reverse in (False, True):
        inputs = p.visual_inputs(pilot.camera, pca, feat, reverse)
        pred = p.predictions(heads, inputs, feat, limits)
        for k in p.ARMS:
            assert not inputs[k][:, 64:128].any()
            np.testing.assert_array_equal(pred[k][1], feat.pi > limits[p.v.M1])


def test_shared_weights_and_pairing():
    parts = [(np.array([7, 7, 1, 2]), np.array([0, 0, 1, 1])),
             (np.array([9, 10, 7, 7]), np.array([1, 0, 0, 0]))]
    (a, b), info = p.global_weights(parts, repeats=100)
    assert info["unique_groups"] == 5 and a.shape == (101, 4)
    np.testing.assert_array_equal(a[:, 0], b[:, 2])
    np.testing.assert_array_equal(a[:, 1], b[:, 3])
    assert np.std(a[:, 0]) > 0
    for (_, y), w in zip(parts, [a, b]):
        for label in (0, 1):
            assert np.all(w[:, y == label].sum(1) > 0)


def test_per_fold_boundary_and_no_test_inference():
    audit = dict(accessed_split_keys=[], inference_batch_rows={})
    archive = Mock()
    archive.__getitem__ = Mock(return_value=np.arange(5))
    for f in range(5):
        keys = p.FoldKeys(archive, f, audit["accessed_split_keys"])
        for key in ["groups", *(f"{f}_{name}" for name in p.PARTS)]:
            keys[key]
        for key in ["test", "0_test.npy", *(f"{i}_test" for i in range(5)), f"{(f+1)%5}_train"]:
            with pytest.raises(PermissionError):
                keys[key]
    assert archive.__getitem__.call_count == 20
    bad = p.Part("test", None, None, None, None, {}, audit["inference_batch_rows"])
    with pytest.raises(ValueError, match="Forbidden"):
        bad.batch("clean", 42)
    p.access_check(audit)
    assert not audit["test_accessed"] and audit["test_inference_count"] == 0
    audit["inference_batch_rows"]["test"] = 1
    with pytest.raises(ValueError, match="Held-out"):
        p.access_check(audit)


def test_no_file_replacement_and_fail_fast(tmp_path, monkeypatch):
    monkeypatch.setattr(p, "OUT", tmp_path/"run")
    monkeypatch.setattr(p, "snapshot", lambda: {})
    monkeypatch.setattr(p, "preflight", Mock(side_effect=FileNotFoundError("missing split")))
    monkeypatch.setattr(p, "prepare", Mock(side_effect=AssertionError("must stop")))
    with pytest.raises(FileNotFoundError):
        p.main()
    audit = p.json.loads((p.OUT/"audit.json").read_text())
    assert audit["PILOT_VERDICT"] == "BLOCKED_DEV_INPUT" and audit["unchanged"]
    assert audit["test_inference_count"] == 0 and not audit["test_accessed"]
    with pytest.raises(FileExistsError):
        p.main()


def test_synthetic_aggregate_preserves_missing_class_na_and_gate(monkeypatch):
    weights = p.global_weights
    monkeypatch.setattr(p, "global_weights", lambda parts: weights(parts, repeats=12))
    outcomes = []
    for f in range(5):
        groups = np.arange(653) + 1000*(f+1)
        y = np.arange(653) % 2
        if f:
            groups[:574] = 1
        if f == 1:
            y[574:] = 1
        scores = {(s, condition): {k: (y.astype(float), y > 0) for k in p.ARMS}
                  for s in p.SCENARIOS for condition in ("matched", "reverse", *p.SEEDS)}
        errors = {(s, k): 0. for s in p.SCENARIOS for k in (p.MEAN, p.END)}
        outcomes.append(p.Outcome(y, groups, scores, errors))
    means = {(s, p.protocol(s), p.ALPHA, k): dict(scenario_protocol="True", recall=1., ap=1., fpr=0.)
             for k in (p.v.M6, p.t1.MA, p.t1.BA) for s in p.SCENARIOS}
    audit = dict(bootstrap={}, PILOT_VERDICT="STOP_KEEP_PR1")
    tables = p.aggregate(outcomes, means, audit)
    audit["gates"] = p.decide(tables)
    assert not audit["gates"]["order_sensitivity"] and not audit["gates"]["recall_gain"]
    assert "missing Near-Crash" in p.describe(tables, audit)
    assert len(tables["paired_deltas"]) == 90 and len(tables["shuffle_controls"]) == 450
    missing = [r for r in tables["megacluster_sensitivity"] if r["delta_recall"] == "NA"]
    assert {r["fold"] for r in missing} == {1, "pooled"}
    assert all(r["fold"] == "pooled" for r in tables["fold_metrics"] if r["source"] == "T1_point_only")


def test_temperature_anchor_only_no_evaluation_relaxation():
    n = 5
    q = np.array([np.nextafter(.5, 0), .8, .9, .7, .6])
    core = np.zeros((4*n, 130))
    core[:, -2] = np.concatenate([q, np.ones(n), np.ones(n), q])
    batch = p.v22.Batch(None, np.zeros((4*n, 4, 64)), np.ones((4*n, 4, 3)))
    pilot = SimpleNamespace(router=Model.router, config={"mixed_tune_fused": 4*n},
                            routing={"triggered_denominator": n, "fallback_count": 0})
    pi = np.ones(4*n)
    before = pilot.router.states(pi, core[:, -2], batch.quality)[p.v.M6]
    mixed = p.Features(core, None, pi, before.copy(), batch)
    mask, audit = p.temperature_membership(pilot, mixed, n)
    assert mask.all() and audit["membership_changes"] == 2
    np.testing.assert_array_equal(before, mixed.state)
    assert core[0, -2] < pilot.router.ood
    core[n+1, -2] = .5
    with pytest.raises(ValueError, match="Ambiguous"):
        p.temperature_membership(pilot, mixed, n)
