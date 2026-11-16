#!/usr/bin/env python3
"""Tests of bench/plato75/scoring.py: the SGM formula, PLATO's flags and penalties, the qualification rule, and the
reproduction of the PLATO page's published ratios from its own table (the page text archived in
results/plato75/source/). usage: python3 test_scoring.py"""
import math, os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scoring as S

PAGE = os.path.expanduser("~/cuSKY/results/plato75/source/sparse_sdp_2026-11-14.txt")


class TestSGM(unittest.TestCase):
    def test_constant(self):
        self.assertAlmostEqual(S.sgm([5.0, 5.0, 5.0]), 5.0, places=12)

    def test_formula(self):
        ts = [1.0, 10.0, 100.0]
        want = math.exp((math.log(11) + math.log(20) + math.log(110)) / 3) - 10
        self.assertAlmostEqual(S.sgm(ts), want, places=12)

    def test_shift_zero_is_geometric_mean(self):
        self.assertAlmostEqual(S.sgm([2.0, 8.0], shift=0.0), 4.0, places=12)

    def test_zero_time(self):
        self.assertAlmostEqual(S.sgm([0.0, 0.0]), 0.0, places=12)

    def test_monotone(self):
        self.assertLess(S.sgm([1, 2, 3]), S.sgm([1, 2, 4]))

    def test_invalid(self):
        for bad in ([], [-1.0], [float("nan")], [float("inf")]):
            with self.assertRaises(ValueError): S.sgm(bad)


class TestFlags(unittest.TestCase):
    def test_flags(self):
        self.assertEqual(S.plato_flag(1e-9), "")
        self.assertEqual(S.plato_flag(1e-4), "")
        self.assertEqual(S.plato_flag(1.1e-4), "a")
        self.assertEqual(S.plato_flag(1e-2), "a")
        self.assertEqual(S.plato_flag(1.1e-2), "f")
        self.assertEqual(S.plato_flag(None), "f")
        self.assertEqual(S.plato_flag(1e-9, failed=True), "f")
        self.assertEqual(S.plato_flag(1e-9, timed_out=True), "t")
        self.assertEqual(S.plato_flag(1e-9, memory=True), "m")

    def test_times(self):
        self.assertEqual(S.plato_time(12.0, ""), 12.0)
        self.assertEqual(S.plato_time(12.0, "a"), 12.0)
        self.assertEqual(S.plato_time(12.0, "f"), 10800.0)
        self.assertEqual(S.plato_time(12.0, "m"), 10800.0)
        self.assertEqual(S.plato_time(3600.0, "t"), 10800.0)
        self.assertEqual(S.plato_time(3600.0, "t", timeout_penalty=3600.0), 3600.0)

    def test_qualified(self):
        self.assertTrue(S.qualified(1e-9, 1e-8, True))
        self.assertTrue(S.qualified(1e-8, 1e-8, True))
        self.assertFalse(S.qualified(1.01e-8, 1e-8, True))
        self.assertFalse(S.qualified(1e-12, 1e-8, False))
        self.assertFalse(S.qualified(None, 1e-8, True))
        self.assertEqual(S.qualified_time(5.0, False), 10800.0)


class TestProfile(unittest.TestCase):
    def test_profile(self):
        p = S.performance_profile({"a": [1.0, 4.0, None], "b": [2.0, 2.0, 3.0]}, [1.0, 2.0, 10.0])
        # best per instance: 1, 2, 3; a's ratios 1, 2, inf; b's ratios 2, 1, 1
        self.assertEqual(p["a"], [1 / 3, 2 / 3, 2 / 3])
        self.assertEqual(p["b"], [2 / 3, 1.0, 1.0])


@unittest.skipUnless(os.path.exists(PAGE), "the archived PLATO page is not available")
class TestPlatoReproduction(unittest.TestCase):
    """The page's published CPU-group ratios from its own (rounded) table with the rules of scoring.py: within 2 %."""
    def test_cpu_group(self):
        L = open(PAGE, errors="replace").read().splitlines()
        s0 = next(i for i, l in enumerate(L) if l.startswith("problem") and "BRISK" in l)
        rows = []
        for l in L[s0 + 2:]:
            if l.startswith("="): break
            rows.append(l.split()[1:])
        codes = ["BRISK", "COPT", "CSDP", "MOSEK", "SDPA", "SDPT3", "SeDuMi"]
        pub = {"BRISK": 1, "COPT": 1.89, "CSDP": 11.4, "MOSEK": 6.55, "SDPA": 14.6, "SDPT3": 11.0, "SeDuMi": 53.9}
        def t(s):
            m = re.match(r"^(\d+(?:\.\d+)?)(a?)$", s)
            return S.plato_time(float(m.group(1)), m.group(2)) if m else S.plato_time(0.0, s if s in ("m", "t") else "f")
        g = {c: S.sgm([t(r[k]) for r in rows]) for k, c in enumerate(codes)}
        rat = S.ratios(g)
        for c in codes:
            self.assertLess(abs(rat[c] - pub[c]) / pub[c], 0.02, f"{c}: {rat[c]:.3f} vs published {pub[c]}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
