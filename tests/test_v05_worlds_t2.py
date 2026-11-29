"""v0.5: world parameters (S-13), bands, T-2 and its aggregate (PLAN section 5). Hand-built inputs only; no world truth."""

import random
import unittest
from fractions import Fraction as F

from audit.v03.worlds import v03_world_params
from audit.v05 import t2
from audit.v05.worlds import v05_world_params


class WorldParamsTests(unittest.TestCase):
    def test_m1_equals_v03(self):
        for seed in (930000, 930001, 900001):
            self.assertEqual(v05_world_params(seed, 1), v03_world_params(seed))

    def test_m3_scales_the_two_q_values_only(self):
        p3, p1 = v05_world_params(930000, 3), v03_world_params(930000)
        self.assertEqual(p3.q_true, 0.1875 * 3)
        self.assertEqual(p3.q_false, 0.0075 * 3)
        for name in ("n_sources", "source_reliabilities", "overlap_fraction", "prototype_radius", "n_entities"):
            self.assertEqual(getattr(p3, name), getattr(p1, name))
        self.assertEqual(p3.n_sources, 8)
        self.assertEqual(p3.overlap_fraction, 0.8)
        self.assertEqual(p3.prototype_radius, 3.0)


class BandTests(unittest.TestCase):
    def test_midrank_with_ties(self):
        degs = [1, 1, 1, 2, 3, 3]
        self.assertEqual(t2.midrank_u(degs), [F(3, 12), F(3, 12), F(3, 12), F(7, 12), F(10, 12), F(10, 12)])
        self.assertEqual(t2.bands_of(degs), [0, 0, 0, 1, 2, 2])

    def test_band_boundaries_are_inclusive_at_the_lower_edge(self):
        self.assertEqual(t2.midrank_u([1, 1, 2]), [F(1, 3), F(1, 3), F(5, 6)])
        self.assertEqual(t2.bands_of([1, 1, 2]), [1, 1, 2])  # u = 1/3 is band 1
        self.assertEqual(t2.midrank_u([0, 1, 1]), [F(1, 6), F(2, 3), F(2, 3)])
        self.assertEqual(t2.bands_of([0, 1, 1]), [0, 2, 2])  # u = 2/3 is band 2

    def test_order_of_the_input_does_not_matter(self):
        a = [0.9, 0.5, 0.7, 0.5, 0.95, 0.7]
        perm = [3, 0, 5, 1, 4, 2]
        self.assertEqual([t2.bands_of(a)[i] for i in perm], t2.bands_of([a[i] for i in perm]))

    def test_invariant_under_a_strictly_increasing_transform(self):
        rng = random.Random(900001)
        for _ in range(30):
            degs = [rng.choice([0.5, 0.55, 0.6, 0.7, 0.8, 0.9, 0.95]) for _ in range(rng.randint(5, 80))]
            expected = t2.bands_of(degs)
            for f in (lambda x: x ** 3 + 5, lambda x: 100 * x - 7, lambda x: 2.0 ** x):
                self.assertEqual(t2.bands_of([f(x) for x in degs]), expected)

    def test_definedness_boundary_19_versus_20(self):
        self.assertFalse(t2.is_defined((19, 20, 20)))
        self.assertFalse(t2.is_defined((20, 19, 20)))
        self.assertFalse(t2.is_defined((20, 20, 19)))
        self.assertTrue(t2.is_defined((20, 20, 20)))
        w60 = t2.world_bands([i / 100 for i in range(60)])
        self.assertEqual(w60["band_sizes"], (20, 20, 20))
        self.assertTrue(w60["defined"])
        w59 = t2.world_bands([i / 100 for i in range(59)])
        self.assertEqual(w59["band_sizes"], (20, 19, 20))
        self.assertFalse(w59["defined"])

    def test_the_truth_free_functions_take_only_degrees(self):
        import inspect
        self.assertEqual(list(inspect.signature(t2.bands_of).parameters), ["degrees"])
        self.assertEqual(list(inspect.signature(t2.world_bands).parameters), ["degrees"])
        self.assertEqual(list(inspect.signature(t2.is_defined).parameters), ["sizes"])


class ErrorAndHoldsTests(unittest.TestCase):
    def test_band_errors_are_exact_fractions(self):
        bands = [0] * 20 + [1] * 20 + [2] * 20
        flags = [True] * 18 + [False] * 2 + [True] * 17 + [False] * 3 + [True] * 17 + [False] * 3
        self.assertEqual(t2.band_errors(bands, flags), (F(1, 10), F(3, 20), F(3, 20)))

    def test_holds_with_equality_at_exactly_one_twentieth(self):
        self.assertTrue(t2.holds((F(1, 10), F(3, 20), F(1, 5))))  # e1 = e0 + 1/20, e2 = e1 + 1/20
        self.assertFalse(t2.holds((F(1, 10), F(3, 20) + F(1, 1000), F(1, 5))))
        self.assertFalse(t2.holds((F(1, 10), F(1, 10), F(3, 20) + F(1, 1000))))
        self.assertTrue(t2.holds((F(1, 2), F(1, 4), F(0))))  # decreasing error holds

    def test_world_outcome_from_flags(self):
        degs = [i / 100 for i in range(60)]
        bands = t2.bands_of(degs)
        ok = [True] * 60
        self.assertEqual(t2.world_outcome(degs, ok)["outcome"], t2.HOLDS)
        # band 0: 2 wrong (1/10); band 1: 3 wrong (3/20): equality holds; band 2: 4 wrong (1/5): equality holds
        flags = [True] * 60
        for band, n_wrong in ((0, 2), (1, 3), (2, 4)):
            idx = [i for i, b in enumerate(bands) if b == band][:n_wrong]
            for i in idx:
                flags[i] = False
        self.assertEqual(t2.world_outcome(degs, flags)["errors"], (F(1, 10), F(3, 20), F(1, 5)))
        self.assertEqual(t2.world_outcome(degs, flags)["outcome"], t2.HOLDS)
        flags[[i for i, b in enumerate(bands) if b == 2][5]] = False  # band 2 at 5/20: above e1 + 1/20
        self.assertEqual(t2.world_outcome(degs, flags)["outcome"], t2.FAILS)

    def test_undefined_world(self):
        out = t2.world_outcome([i / 100 for i in range(59)], [True] * 59)
        self.assertEqual(out["outcome"], t2.UNDEFINED)
        self.assertFalse(out["defined"])


class AggregateTests(unittest.TestCase):
    def test_wilson_thresholds(self):
        h, f = t2.HOLDS, t2.FAILS
        self.assertTrue(t2.aggregate([h] * 45 + [f] * 5)["holds"])
        self.assertFalse(t2.aggregate([h] * 44 + [f] * 6)["holds"])
        self.assertTrue(t2.aggregate([h] * 37 + [f] * 3)["holds"])
        self.assertFalse(t2.aggregate([h] * 36 + [f] * 4)["holds"])

    def test_counts_bound_and_undefined_as_fails(self):
        h, u = t2.HOLDS, t2.UNDEFINED
        agg = t2.aggregate([h] * 40 + [u] * 10)
        self.assertEqual((agg["n_worlds"], agg["n_defined"], agg["n_holds"], agg["n_fails"], agg["n_undefined"]),
                         (50, 40, 40, 0, 10))
        self.assertTrue(agg["holds"])
        self.assertFalse(agg["undefined_as_fails"]["holds"])  # 40 of 50 counted: the bound is below 0.80
        self.assertEqual(agg["undefined_as_fails"]["n"], 50)
        self.assertLess(agg["undefined_as_fails"]["wilson_lower"], agg["wilson_lower"])

    def test_no_defined_world_does_not_hold(self):
        self.assertFalse(t2.aggregate([t2.UNDEFINED] * 5)["holds"])
        self.assertFalse(t2.aggregate([])["holds"])

    def test_bad_outcome_is_refused(self):
        with self.assertRaises(ValueError):
            t2.aggregate(["HOLD"])


if __name__ == "__main__":
    unittest.main()
