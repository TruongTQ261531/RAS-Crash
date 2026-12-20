"""Gate A checks on public fixtures and, separately, the locked private inputs."""
import json
import unittest

import numpy as np

from qaf_sv import data, eval as ev, preflight_v3_1 as pf, v3_1 as v


def private_inputs():
    if not pf.ZIP.exists() and not pf.SPLIT.exists():
        raise unittest.SkipTest("Private SynSHRP2 pack and v3.1 split are absent")
    # Incomplete or corrupt local inputs must still fail the integration checks.
    return pf.load()


class PhaseOne(unittest.TestCase):
    def test_jitter_window(self):
        x = np.zeros((2, 80, 8))
        x[0, :, :3] = 3.
        x[1, :, :3] = np.arange(80)[:, None]
        np.testing.assert_array_equal(pf.jitter(x), [0, 0])
        q = pf.quality(x, (0., .2))
        np.testing.assert_array_equal(q, [1., 1.])
        x[:, 16:] = -100.
        np.testing.assert_array_equal(q, pf.quality(x, (0., .2)))
        x[:, 15] = 0.
        self.assertTrue(np.all(pf.jitter(x) > 0.))

    def test_quantile_guard(self):
        x = np.zeros((2, 80, 8))
        x[0, 5, 0] = .001
        q = pf.quality(x, (0., 0.))
        self.assertTrue(np.isfinite(q).all() and 0 < q[0] < q[1] == 1.)

    def test_public_augmentation_and_routes(self):
        # Distinct event and variant values make wrong slices visible on public CI.
        ids = np.arange(20)
        train, tune = ids[::2], ids[1::2]
        x = np.zeros((len(ids), 80, 8), dtype=np.float32)
        pack = {}
        for i, key in enumerate(data.VARIANTS):
            pack[key] = np.broadcast_to((100*i + ids)[:, None, None], (len(ids), 4, 576))
            pack[key + "_quality"] = np.full((len(ids), 4, 3), float(key != "dark"))
        pi = np.linspace(.1, 1., len(tune))
        for mode in data.MODES:
            plan, batches = v.augment(x, pack, train, mode, 0)
            np.testing.assert_array_equal(np.sort(np.r_[plan["blur"], plan["occlusion"]]), train)
            for (name, selected), batch in zip(plan.items(), batches, strict=True):
                self.assertFalse(np.intersect1d(selected, tune).size)
                key = "clean" if name == "imu_degraded" else name
                np.testing.assert_array_equal(batch.frames, data.select_frames(pack[key][selected], mode))
            router = v.Router(.3, (.1, .1), .2)
            for scenario in ev.SCENARIOS:
                batch = v.v22.batch(x, pack, tune, mode, scenario, 1000)
                states = router.states(pi, 1.-pi, batch.quality, batch.dropout)
                np.testing.assert_array_equal(states[v.M6], states[v.NO_QI])
                np.testing.assert_array_equal(states[v.M6], states[v.NO_AUG])
                if scenario in ("dark", "cam_dropout"):
                    self.assertTrue((states[v.M6][pi >= .3] == 1).all())

    def test_train_only_real_augmentation(self):
        _, x, pack = private_inputs()
        with np.load(pf.SPLIT) as split:
            for fold in range(5):
                tr = split[f"{fold}_train"]
                # Exact complement is reserved. No other partition's features are indexed.
                reserved = np.setdiff1d(np.arange(len(x)), tr)
                for mode in data.MODES:
                    plan, batches = v.augment(x, pack, tr, mode, fold)
                    np.testing.assert_array_equal(plan["clean"], tr)
                    np.testing.assert_array_equal(plan["imu_degraded"], tr)
                    np.testing.assert_array_equal(np.sort(np.r_[plan["blur"], plan["occlusion"]]), np.sort(tr))
                    for (name, ids), b in zip(plan.items(), batches):
                        self.assertFalse(np.intersect1d(ids, reserved).size)
                        key = name if name != "imu_degraded" else "clean"
                        np.testing.assert_array_equal(b.frames, data.select_frames(pack[key][ids], mode))
                        np.testing.assert_array_equal(b.quality, data.select_frames(pack[key+"_quality"][ids], mode))

    def test_boundary(self):
        router = v.Router(.4, (.1, .1), .2)
        pi = np.array([.2, .4])
        s = router.states(pi, pi, np.ones((2, 2, 3)))[v.M6]
        np.testing.assert_array_equal(s, [0, 2])
        self.assertFalse(ev.alarms(pi, s, .2, .4).any())

    def test_common_router_six_scenarios(self):
        _, x, pack = private_inputs()
        with np.load(pf.SPLIT) as split:
            ids = split["0_tune"]
        pi = np.linspace(.01, .99, len(ids))
        qv = np.linspace(.01, .99, len(ids))[::-1]
        for mode in data.MODES:
            clean = v.v22.batch(x, pack, ids, mode, "clean", 1000)
            router, info = v.lock_router(pi, qv, .3, (.001, .001), clean.quality)
            self.assertLessEqual(info["triggered_rate_fallback"], .02)
            for name in ev.SCENARIOS:
                b = v.v22.batch(x, pack, ids, mode, name, 1000)
                states = router.states(pi, qv, b.quality, b.dropout)
                self.assertTrue(np.array_equal(states[v.M6], states[v.NO_QI]))
                self.assertTrue(np.array_equal(states[v.M6], states[v.NO_AUG]))

    def test_exact_restoration(self):
        router = v.Router(.3, (.1, .1), .2)
        pi = np.array([.1, .3, .5, .7])
        for case in ("dropout", "dark", "ood"):
            quality = np.ones((4, 4, 3))
            qv = np.ones(4)
            if case == "dark":
                quality[1:, :, 1:] = 0.
            if case == "ood":
                qv[1:] = .1
            states = router.states(pi, qv, quality, case == "dropout")
            for name in (v.M6, v.NO_QI):
                s = states[name]
                self.assertGreater((s == 1).sum(), 0)
                self.assertTrue((s != 2).all())
                self.assertTrue(np.array_equal(ev.alarms(pi, s, .5, .05), pi > .5))
            if case == "ood":
                self.assertTrue((states[v.NO_OOD][1:] == 2).all())

    def test_budget_edges(self):
        y = np.zeros(389, dtype=int)
        pi = np.arange(389)/389
        state = np.ones(389, dtype=int)
        with self.assertRaises(ValueError):
            ev.routed_threshold(y, pi, state, 0., .02)
        for a, tau in ev.calibrate(y, pi).items():
            self.assertEqual(ev.routed_threshold(y, pi, state, tau, a), np.inf)
            self.assertEqual(ev.routed_threshold(y, pi, state, 1., a), np.inf)
            spent = state.copy()
            spent[0] = 2
            self.assertEqual(ev.routed_threshold(y, pi, spent, tau, a), np.inf)
            mixed = np.arange(389) % 3
            p = np.where(mixed == 2, .8, pi)
            t = ev.routed_threshold(y, p, mixed, tau, a)
            alarm = ev.alarms(p, mixed, tau, t)
            fixed = int(((mixed != 2) & (pi > tau)).sum())
            self.assertEqual(t, np.inf if fixed == ev.budget(389, a) else .8)
            self.assertFalse(alarm[mixed == 2].any())
            self.assertLessEqual(alarm.sum(), ev.budget(389, a))
            # Force positive remaining budget at every alpha. All branch 2 scores tie.
            mixed[-1] = 2
            p = np.where(mixed == 2, .8, pi)
            t = ev.routed_threshold(y, p, mixed, tau, a)
            self.assertEqual(t, .8)
            alarm = ev.alarms(p, mixed, tau, t)
            self.assertFalse(alarm[mixed == 2].any())
            self.assertLessEqual(alarm.sum(), ev.budget(389, a))

    def test_recursive_snapshot(self):
        phase2 = pf.ROOT / "phase2_audit.json"
        # Once GO_TEST is sealed, check the original Phase 1 state and subsequent
        # authorization from the authenticated reports, without accessing the marker.
        if phase2.exists():
            evidence = pf.ROOT / "evidence.sha256"
            self.assertEqual(pf.digest(evidence), "8b30829a60545807ebf0460366d7d92e41463fb7e7d006c40900ce46326628a5")
            hashes = {name: h for h, name in (line.split("  ") for line in evidence.read_text().splitlines())}
            for report in (pf.AUDIT, phase2):
                self.assertEqual(pf.digest(report), hashes[report.name])
        audit = json.loads(pf.AUDIT.read_text())
        self.assertEqual(audit["before"], audit["after"])
        self.assertEqual(audit["before"], pf.snapshot())
        self.assertFalse(audit["test_opened"])
        if not phase2.exists():
            self.assertFalse(pf.MARKER.exists())
            return
        final = json.loads(phase2.read_text())
        self.assertEqual(final["authorization"], "GO_TEST")
        self.assertTrue(final["test_opened"])
        self.assertEqual(final["inference_passes"], 1)
        self.assertEqual(final["before"], final["after"])
