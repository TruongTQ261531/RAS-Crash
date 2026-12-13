"""Synthetic vectors and public metadata only. Never request sensor data."""
import hashlib
import importlib.util
import unittest
from unittest.mock import patch

import numpy as np

READY = all(importlib.util.find_spec(m) for m in ('scipy', 'pandas'))
if READY:
    from scripts import p03f as f


@unittest.skipUnless(READY, 'P03-F research dependencies required')
class FrozenTests(unittest.TestCase):
    def test_scope(self):
        with patch.object(f, 'urlopen') as request:
            self.assertEqual(len(f.inventory()), 25)
            for forbidden in (172636, 172600, 172628):
                with self.assertRaises(ValueError):
                    f.fetch((forbidden, None))
            request.assert_not_called()
        c = f.C
        self.assertEqual([c[k] for k in ('source_hz','output_hz','stride','taps','window',
                         'cutoff','rail','margin','crop','deadlines','tolerance_s','interior_phases')],
                         [2000,200,10,41,'hamming',.075,2*9.80665,1.1,[50,101],[50,12],
                          1e-6,list(range(1,10))])
        self.assertEqual(c['thresholds'], dict(jerk=[1514.3658,2004.5934],
                         paired_peak=[10.262004,14.803685], shared=[2011.3226]*2))

    def test_fir_and_alignment(self):
        x = np.zeros(151)
        x[45] = 1000
        a, b = f.scores(x)
        for p in range(10):
            self.assertEqual(a[p][0].tolist(), list(range(50+p,151,10)))
            for side, z in [(a, np.convolve(np.clip(x,-19.6133,19.6133), f.TAPS)),
                            (b, np.clip(np.convolve(x,f.TAPS),-19.6133,19.6133))]:
                expected = z[40+p:151:10]
                np.testing.assert_allclose(side[p][1], abs(np.diff(expected))*200, atol=1e-10)
                np.testing.assert_allclose(side[p][2], abs(expected[1:]), atol=1e-10)
        self.assertFalse(np.allclose(a[5][2], b[5][2]))
        y = x.copy()
        y[99:] = 80
        for u,v in zip(f.scores(y), (a,b)):
            for (t,j,_),(_,old,_) in zip(u,v):
                np.testing.assert_array_equal(j[t<99], old[t<99])
        np.testing.assert_allclose(f.interior(list(f.scores(np.r_[np.ones(17),x],17))),
                                   f.interior([a,b]), atol=1e-10)

    def test_primary(self):
        self.assertEqual(f.primary(np.array([1.1,0]),np.array([1.,0]))['before'], 0)
        self.assertEqual(f.primary(np.zeros(9),np.zeros(9))['spread'], 0)
        self.assertEqual(f.primary(np.array([1,0]),np.array([0,2]))['both'], 1)
        a = [(None, np.r_[100, np.ones(8),100], None)]*10
        np.testing.assert_array_equal(f.interior([a,a]), np.ones((2,9)))

    def test_latch(self):
        for v, expected in [([1,1,1],'early'),([0,1,0],'hit'),([0,0,1],'late'),
                            ([0,np.nan,0],'unavailable'),([0,0,0],'miss')]:
            self.assertEqual(f.latch(np.array([49,74,75]),np.array(v),1,12), expected)
        rows = list(f.alarms(1,list(f.scores(np.zeros(151)))))
        self.assertEqual(len(rows), 6)
        self.assertTrue(all(r['before_miss']==r['phases'] for r in rows))

    def test_duplicates(self):
        x = np.arange(151.)
        y = np.arange(152.)+20
        z = np.arange(155.)+40
        cases = {9:(x,0), 5:(np.r_[1,x],1), 6:(y,0), 7:(z,2)}
        rows = {i:{} for i in cases}
        result = f.select(cases, ({f.normalized(y)}, {f.normalized(z[2:153])}, set()), rows)
        self.assertEqual(list(result), [5])
        self.assertEqual(rows[9]['iso_crop'], 5)
        self.assertEqual(f.normalized([-0.]), f.normalized([0]))

    def test_integrity_schema_and_transition(self):
        def check(times, labels):
            data = ('Time\tMotoBody_linaccX\tCrashLabelML\n'+''.join(
                f'{t}\t-1\t{y}\n' for t,y in zip(times,labels))).encode()
            spec = dict(original_bytes=len(data),md5=hashlib.md5(data.replace(b'\t',b',')).hexdigest())
            return f.inspect(data,spec,{})
        t = np.arange(151)*.0005
        y = np.r_[np.zeros(50),np.ones(101)]
        self.assertEqual(check(t,y)[1],0)
        for times, labels in [(t*2,y),(t,y[::-1]),(t,np.roll(y,1)),(t[:-1],y[:-1])]:
            with self.assertRaises(ValueError):
                check(times,labels)
        with self.assertRaisesRegex(ValueError,'MD5'):
            f.inspect(b'bad',dict(original_bytes=3,md5=''),{})
