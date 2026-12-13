"""Check published aggregate invariants without any dataset or extra dependency."""
import csv
import unittest
from pathlib import Path


def read(name):
    with (Path(__file__).resolve().parents[1] / "docs/research" / name).open() as f:
        return list(csv.DictReader(f))


class EvidenceTests(unittest.TestCase):
    def test_availability_and_discordance(self):
        rows = read("r2a_outcomes.csv")
        self.assertEqual(len(rows), (1 + 3*3*9)*3*2*2)
        reference = {}
        for r in rows:
            q = 2000 // int(r["hz"])
            start = (int(r["k"]) + int(r["rule"] != "peak"))*q
            end = 50 + 2*int(r["deadline_ms"])
            # Enumerate source ticks directly, independently of filtering.
            counts = [0]*q
            for i in range(max(start, 50), end+1):
                counts[i % q] += 1
            n = sum(v > 0 for v in counts)
            self.assertEqual((min(counts), max(counts), n),
                             tuple(int(r[k]) for k in ("min_n", "max_n", "available")))
            if not n:
                self.assertEqual(r["hit_avg"], "")
                self.assertEqual(r["normal"], "")
                continue
            key = (r["rule"], r["deadline_ms"])
            mean = float(r["hit_avg"])
            if r["order"] == "native":
                reference[key] = mean
            self.assertAlmostEqual(mean, reference[key]*n/q - float(r["lost"])
                                   + float(r["gained"]), delta=1e-5)
            self.assertTrue(0 <= float(r["hit_all"]) <= mean <= float(r["hit_any"]) <= 180)
            if r["alarm_min"]:
                self.assertTrue(float(r["first_min"]) <= float(r["alarm_min"]) <=
                                float(r["alarm_median"]) <= float(r["deadline_ms"]))

    def test_post_filter_clipping_identity(self):
        rows = read("r2a_outcomes.csv")
        # A rail above a fixed peak threshold cannot change first crossing.
        for r in rows:
            if r["rule"] != "peak" or r["mode"] != "fixed" or r["order"] != "after":
                continue
            if float(r["rail_g"])*9.80665 < float(r["threshold"]):
                self.assertIn(r["hit_avg"], ("", "0"))
                continue
            base = next(s for s in rows if s["order"] == "open" and all(
                r[k] == s[k] for k in ("hz", "k", "rule", "mode", "deadline_ms")))
            for field in ("hit_avg", "hit_all", "early", "alarm_median", "normal", "obstacle"):
                self.assertEqual(r[field], base[field])
