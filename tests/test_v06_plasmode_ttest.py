"""Student t, the one-sided t test and the Wilson bound without scipy: table values and closed forms."""

import math
import unittest

import numpy as np

from audit.v06.ttest import Z95, t_cdf, t_crit_95, t_stat, t_test_one_sided, wilson_lcb, wilson_ucb


class TCdfTests(unittest.TestCase):
    def test_closed_forms(self):
        self.assertAlmostEqual(t_cdf(1.0, 1), 0.75, places=12)  # Cauchy
        for x in (0.3, 1.0, 2.5, -1.7):
            self.assertAlmostEqual(t_cdf(x, 2), 0.5 + x / (2 * math.sqrt(2 + x * x)), places=12)
        self.assertEqual(t_cdf(0.0, 7), 0.5)

    def test_symmetry_and_monotonicity(self):
        for df in (1, 5, 29, 299):
            for x in (0.1, 1.0, 3.0):
                self.assertAlmostEqual(t_cdf(x, df) + t_cdf(-x, df), 1.0, places=12)
            xs = [-4 + 0.5 * k for k in range(17)]
            vals = [t_cdf(x, df) for x in xs]
            self.assertEqual(vals, sorted(vals))

    def test_large_df_approaches_the_normal(self):
        self.assertAlmostEqual(t_cdf(1.6448536269514722, 10 ** 7), 0.95, places=5)

    def test_invalid_df(self):
        with self.assertRaises(ValueError):
            t_cdf(1.0, 0)


class CriticalValueTests(unittest.TestCase):
    TABLE = {1: 6.313752, 2: 2.919986, 5: 2.015048, 29: 1.699127, 99: 1.660391, 299: 1.649966}

    def test_table_values_to_1e_5(self):
        for df, v in self.TABLE.items():
            self.assertAlmostEqual(t_crit_95(df), v, delta=1e-5, msg=str(df))

    def test_the_critical_value_inverts_the_cdf(self):
        for df in (3, 17, 120):
            self.assertAlmostEqual(t_cdf(t_crit_95(df), df), 0.95, places=12)

    def test_bad_df(self):
        for bad in (0, -1, 2.5, True):
            with self.assertRaises(ValueError):
                t_crit_95(bad)


class OneSidedTTestTests(unittest.TestCase):
    def test_rejects_iff_t_exceeds_the_critical_value(self):
        x = np.array([0.1, 0.3, 0.2, 0.4, 0.25, 0.35])  # mean 0.2667, sd 0.1033, t = 6.32 > t_{0.95,5} = 2.015
        self.assertTrue(t_test_one_sided(x, 0.0))
        self.assertFalse(t_test_one_sided(x, 0.3))
        t, df = t_stat(x, 0.0)
        self.assertEqual(df, 5)
        self.assertAlmostEqual(t, x.mean() / (x.std(ddof=1) / math.sqrt(6)), places=12)

    def test_the_boundary_value_is_not_rejected(self):
        n = 30
        base = np.linspace(-1, 1, n)
        base = (base - base.mean()) / base.std(ddof=1)
        crit = t_crit_95(n - 1)
        at = base * 1.0 + crit / math.sqrt(n)  # t exactly crit (up to rounding)
        self.assertTrue(t_test_one_sided(at + 1e-9, 0.0))
        self.assertFalse(t_test_one_sided(at - 1e-9, 0.0))

    def test_zero_spread_and_short_input(self):
        self.assertTrue(t_test_one_sided([0.2, 0.2, 0.2], 0.1))
        self.assertFalse(t_test_one_sided([0.2, 0.2, 0.2], 0.2))
        self.assertFalse(t_test_one_sided([0.2, 0.2, 0.2], 0.3))
        with self.assertRaises(ValueError):
            t_test_one_sided([0.2], 0.0)


class WilsonTests(unittest.TestCase):
    def test_the_decision_boundary_at_2000_experiments(self):
        self.assertAlmostEqual(wilson_lcb(1630, 2000), 0.80030, places=5)
        self.assertAlmostEqual(wilson_lcb(1629, 2000), 0.79978, places=5)
        self.assertGreaterEqual(wilson_lcb(1630, 2000), 0.80)
        self.assertLess(wilson_lcb(1629, 2000), 0.80)

    def test_z_value_and_extremes(self):
        self.assertEqual(Z95, 1.6448536269514722)
        self.assertEqual(wilson_lcb(0, 100), 0.0)
        self.assertLess(wilson_lcb(100, 100), 1.0)
        self.assertGreater(wilson_lcb(100, 100), 0.96)

    def test_monotone_in_k_and_bad_input(self):
        vals = [wilson_lcb(k, 50) for k in range(51)]
        self.assertEqual(vals, sorted(vals))
        for k, n in ((-1, 5), (6, 5), (1, 0)):
            with self.assertRaises(ValueError):
                wilson_lcb(k, n)


class WilsonUpperTests(unittest.TestCase):
    def test_the_k0_screen_boundary_at_2000_experiments(self):
        self.assertAlmostEqual(wilson_ucb(177, 2000), 0.09951, places=5)
        self.assertAlmostEqual(wilson_ucb(178, 2000), 0.10004, places=5)
        self.assertLessEqual(wilson_ucb(177, 2000), 0.10)
        self.assertGreater(wilson_ucb(178, 2000), 0.10)

    def test_extremes_monotonicity_and_the_mirror_of_the_lower_bound(self):
        self.assertEqual(wilson_ucb(100, 100), 1.0)
        self.assertGreater(wilson_ucb(0, 100), 0.0)
        vals = [wilson_ucb(k, 50) for k in range(51)]
        self.assertEqual(vals, sorted(vals))
        for k in (0, 7, 25, 50):
            self.assertAlmostEqual(wilson_ucb(k, 60), 1.0 - wilson_lcb(60 - k, 60), places=12)
        for k, n in ((-1, 5), (6, 5), (1, 0)):
            with self.assertRaises(ValueError):
                wilson_ucb(k, n)


if __name__ == "__main__":
    unittest.main()
