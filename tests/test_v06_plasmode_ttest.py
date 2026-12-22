"""Student t, the one-sided t test and the Wilson bound without scipy: table values and closed forms."""

import math
import unittest
from decimal import Decimal, localcontext
from unittest import mock

import numpy as np

from audit.v06 import ttest as T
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


def _atan(x: Decimal) -> Decimal:
    """atan by halving the argument and the Gregory series, at the precision of the context."""
    halvings = 0
    while abs(x) > Decimal("0.1"):
        x = x / (1 + (1 + x * x).sqrt())
        halvings += 1
    power, total, n = x, x, 1
    while True:
        power *= -x * x
        n += 2
        if total + power / n == total:
            return total * 2 ** halvings
        total += power / n


def reference_cdf(t: float, df: int) -> Decimal:
    """P(T <= t) with 60 digits, by another method than the beta function: for df = 2 the closed form; for an odd df the finite trigonometric series,
    with theta = atan(t / sqrt(df)): P = 1/2 + (theta + sin(theta) (cos + 2/3 cos^3 + ... + (2 4 ... (df-3))/(3 5 ... (df-2)) cos^(df-2))) / pi."""
    with localcontext() as context:
        context.prec = 60
        x, nu = Decimal(t), Decimal(df)  # the exact value of the double
        if df == 2:
            return Decimal("0.5") + x / (2 * (2 + x * x).sqrt())
        pi = 16 * _atan(Decimal(1) / 5) - 4 * _atan(Decimal(1) / 239)
        cos2 = nu / (nu + x * x)
        sin, term, series = x / (nu + x * x).sqrt(), cos2.sqrt(), Decimal(0)
        for k in range(1, (df - 1) // 2 + 1):
            series += term
            term *= cos2 * (2 * k) / (2 * k + 1)
        return Decimal("0.5") + (_atan(x / nu.sqrt()) + sin * series) / pi


class NearZeroTests(unittest.TestCase):
    """The repair round after K4 (PREREG section 9): p of df = 29 is within 1e-14 of a reference computed with 60 digits, also very near t = 0."""

    GRID = (1e-12, 1e-10, 1e-8, 8.975289637024528e-06, 1e-5, 1e-4, 3e-4, 1e-3, 1e-2, 0.1, 0.5, 0.999, 1.0, 1.001, 1.699, 2.0, 3.0, 6.0)
    TOLERANCE = Decimal("1e-14")

    def close(self, t, df):
        error = abs(Decimal(t_cdf(t, df)) - reference_cdf(t, df))
        self.assertLessEqual(error, self.TOLERANCE, f"t = {t!r}, df = {df}, error {error:.3E}")

    def test_the_reference_is_the_student_distribution(self):
        self.assertAlmostEqual(float(reference_cdf(1.0, 1)), 0.75, places=15)
        self.assertAlmostEqual(float(reference_cdf(1.6991270265334948, 29)), 0.95, places=13)
        self.assertAlmostEqual(float(reference_cdf(-2.045230, 29)), 0.025, places=6)

    def test_df_29_on_the_grid_both_signs(self):
        for t in self.GRID:
            self.close(t, 29)
            self.close(-t, 29)

    def test_symmetry(self):
        for df in (1, 2, 29):
            for t in self.GRID:
                self.assertAlmostEqual(t_cdf(t, df) + t_cdf(-t, df), 1.0, delta=1e-15, msg=f"{t} {df}")

    def test_the_critical_value_does_not_change_by_a_bit(self):
        t_crit_95.cache_clear()
        self.assertEqual(t_crit_95(29).hex(), "0x1.b2f9fd22b609ap+0")

    def test_df_1_and_2_near_one(self):
        for df in (1, 2):
            for t in (0.999, 1.0, 1.001, 1e-8):
                self.close(t, df)
                self.close(-t, df)

    def test_which_form_is_used(self):
        """|t| <= 1 with t*t <= df: I_y(1/2, df/2) with y = t*t/(df + t*t), computed as written; every other t: the form of the upper tail, as before."""
        cases = {(1e-8, 29): (0.5, 14.5, 1e-8 * 1e-8 / (29 + 1e-8 * 1e-8)), (-1.0, 29): (0.5, 14.5, 1.0 / 30.0),
                (1.001, 29): (14.5, 0.5, 29 / (29 + 1.001 * 1.001)),
                 (0.8, 0.25): (0.125, 0.5, 0.25 / (0.25 + 0.8 * 0.8)), (0.5, 0.25): (0.5, 0.125, 0.5 * 0.5 / (0.25 + 0.5 * 0.5))}
        for (t, df), arguments in cases.items():
            with mock.patch.object(T, "_betai", wraps=T._betai) as beta:
                t_cdf(t, df)
            self.assertEqual(beta.call_args.args, arguments, (t, df))


if __name__ == "__main__":
    unittest.main()
