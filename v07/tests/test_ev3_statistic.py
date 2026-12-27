"""`verdict.test` (task test 2)."""

from __future__ import annotations

import math
import random
import unittest
from decimal import Decimal
from fractions import Fraction

from evaluation import critical, verdict
from tests.test_ev3_common import crit, with_t

N = 995  # df = 994
TINY = Fraction(1, 10 ** 20)


class ExactDecision(unittest.TestCase):
    def test_t_equal_to_the_critical_value_passes(self):
        """with_t(c, n) has t = c exactly, so the comparison is an equality for every n of the table."""
        for n in (990, 995, 1000):
            for alpha in (0.01, 0.04, 0.05):
                with self.subTest(n=n, alpha=alpha):
                    c = crit(alpha, n - 1)
                    at = verdict.test(with_t(c, n), alpha)
                    self.assertEqual(at.n * at.mean ** 2, c ** 2 * at.variance)
                    self.assertTrue(at.passed)

    def test_just_below_and_just_above(self):
        c = crit(0.05, N - 1)
        self.assertFalse(verdict.test(with_t(c - TINY, N), 0.05).passed)
        self.assertTrue(verdict.test(with_t(c + TINY, N), 0.05).passed)

    def test_the_decision_does_not_use_p(self):
        """At the critical value and just below it t and p are the same floats; only the exact comparison differs."""
        c = crit(0.05, N - 1)
        at, below = (verdict.test(with_t(value, N), 0.05) for value in (c, c - TINY))
        self.assertEqual((at.t, at.p), (below.t, below.p))
        self.assertEqual((at.passed, below.passed), (True, False))

    def test_degrees_of_freedom_are_n_minus_one(self):
        """The value of df = n is smaller by about 1.5e-6 relative: just below the value of df = n - 1 must fail."""
        for n in (990, 995):
            c = crit(0.05, n - 1)
            self.assertFalse(verdict.test(with_t(c * (1 - Fraction(1, 10 ** 9)), n), 0.05).passed)

    def test_the_variance_is_the_sample_variance(self):
        values = with_t(3, N)
        found = verdict.test(values, 0.05)
        self.assertEqual((found.n, found.mean, found.variance), (N, 3, N))
        self.assertEqual(found.t, 3.0)
        c = crit(0.05, N - 1)
        self.assertFalse(verdict.test(with_t(c * (1 - Fraction(1, 10 ** 9)), N), 0.05).passed)

    def test_a_known_t(self):
        """995 values: 497 times m + 1, 497 times m - 1 and once m, so mean m, variance 1 and t = m sqrt(995)."""
        m = Fraction(1, 10)
        found = verdict.test([m + 1] * 497 + [m - 1] * 497 + [m], 0.05)
        self.assertEqual((found.mean, found.variance), (m, 1))
        self.assertEqual(found.t, math.sqrt(9.95))
        self.assertTrue(found.passed)

    def test_zero_variance_never_passes(self):
        for value in (Fraction(1), Fraction(1, 10 ** 9), Fraction(10 ** 9), Fraction(0), Fraction(-1)):
            for alpha in (0.01, 0.05):
                with self.subTest(value=value, alpha=alpha):
                    found = verdict.test([value] * N, alpha)
                    self.assertFalse(found.passed)
                    self.assertEqual((found.mean, found.variance), (value, 0))
                    self.assertTrue(math.isnan(found.t) and math.isnan(found.p))

    def test_a_negative_mean_never_passes(self):
        for t in (-1, -3, -50):
            found = verdict.test(with_t(t, N), 0.05)
            self.assertFalse(found.passed)
            self.assertEqual(found.t, float(t))
            self.assertGreater(found.p, 0.8)

    def test_one_sided_level(self):
        """t between the one-sided and the two-sided 5% values passes at 5%."""
        t = (crit(0.05, N - 1) + crit(0.025, N - 1)) / 2
        self.assertTrue(verdict.test(with_t(t, N), 0.05).passed)

    def test_order_of_the_values_does_not_matter(self):
        rng = random.Random(1)
        values = [Fraction(rng.randint(-50, 90), rng.randint(1, 40)) for _ in range(N)]
        shuffled = values[:]
        rng.shuffle(shuffled)
        self.assertEqual(verdict.test(values, 0.04), verdict.test(shuffled, 0.04))

    def test_a_positive_factor_changes_nothing(self):
        for t in (crit(0.04, N - 1), crit(0.04, N - 1) - TINY, Fraction(1)):
            values = with_t(t, N)
            base = verdict.test(values, 0.04)
            for factor in (Fraction(7), Fraction(1, 10 ** 30), Fraction(10 ** 30, 3)):
                with self.subTest(t=float(t), factor=factor):
                    scaled = verdict.test([factor * v for v in values], 0.04)
                    self.assertEqual((scaled.passed, scaled.t, scaled.p), (base.passed, base.t, base.p))

    def test_one_huge_denominator(self):
        values = with_t(3, N)
        values[5] += Fraction(1, 10 ** 2000 + 7)
        found = verdict.test(values, 0.01)
        self.assertEqual(found.mean, sum(values, Fraction(0)) / N)
        self.assertEqual(found.variance, sum(((v - found.mean) ** 2 for v in values), Fraction(0)) / (N - 1))
        self.assertTrue(found.passed)
        at = with_t(crit(0.01, N - 1), N)
        at[1] -= Fraction(1, 10 ** 2000)  # a background value: smaller mean, larger variance
        self.assertFalse(verdict.test(at, 0.01).passed)

    def test_extreme_t_does_not_crash(self):
        values = [Fraction(10 ** 200)] * N
        values[0] += 1
        found = verdict.test(values, 0.05)
        self.assertEqual((found.t, found.p, found.passed), (math.inf, 0.0, True))

    def test_the_tail_is_exact_for_large_t(self):
        for t in (Fraction(1, 2), Fraction(3), Fraction(7), Fraction(10)):
            with self.subTest(t=float(t)):
                found = verdict.test(with_t(t, N), 0.05)
                exact = critical.upper_tail(Decimal(t.numerator) / t.denominator, N - 1, 60)
                self.assertAlmostEqual(found.p / float(exact), 1.0, delta=1e-9)

    def test_outside_the_table(self):
        for n in (2, 30, 989, 1001):
            with self.subTest(n=n), self.assertRaises(verdict.NoVerdict):
                verdict.test(with_t(3, n), 0.05)
        for values in ([], [Fraction(1)]):
            with self.assertRaises(verdict.NoVerdict):
                verdict.test(values, 0.05)

    def test_only_exact_values(self):
        for bad in (0.5, True, "1"):
            with self.subTest(bad=bad), self.assertRaises(TypeError):
                verdict.test([Fraction(1)] * (N - 1) + [bad], 0.05)


class AgainstFloatingPoint(unittest.TestCase):
    def test_1000_random_lists(self):
        rng = random.Random(2)
        passed = compared = 0
        for _ in range(1000):
            n, alpha = rng.randint(990, 1000), rng.choice((0.01, 0.04, 0.05))
            shift = rng.uniform(-0.03, 0.13)
            integers = [round((rng.gauss(shift, 1.0)) * 2 ** 20) for _ in range(n)]
            floats = [i / 2 ** 20 for i in integers]
            mean = math.fsum(floats) / n
            sd = math.sqrt(math.fsum((x - mean) ** 2 for x in floats) / (n - 1))
            t, limit = mean / (sd / math.sqrt(n)), float(crit(alpha, n - 1))
            found = verdict.test([Fraction(i, 2 ** 20) for i in integers], alpha)
            self.assertAlmostEqual(found.t, t, delta=1e-9)
            if abs(t - limit) > 1e-9:
                compared += 1
                passed += found.passed
                self.assertEqual(found.passed, t >= limit)
        self.assertGreater(compared, 990)
        self.assertTrue(100 < passed < 900, passed)


if __name__ == "__main__":
    unittest.main()
