"""`verdict.interval`."""

from __future__ import annotations

import math
import random
import unittest
from fractions import Fraction

from evaluation import verdict
from tests.test_ev3_common import crit, with_t

N = 995
UNIT = Fraction(1, 10 ** verdict.DIGITS)


class TwoSided(unittest.TestCase):
    def test_exact_case(self):
        """with_t has standard error 1: the interval is mean -+ t(0.025), rounded outward."""
        c = crit(0.025, N - 1)
        for mean in (Fraction(3), Fraction(0), Fraction(-7, 3)):
            with self.subTest(mean=mean):
                found = verdict.interval(with_t(mean, N))
                self.assertEqual((found.n, found.mean), (N, mean))
                self.assertEqual(found.lower, math.floor((mean - c) / UNIT) * UNIT)
                self.assertEqual(found.upper, math.ceil((mean + c) / UNIT) * UNIT)

    def test_rounded_outward_by_less_than_one_unit(self):
        rng = random.Random(3)
        c = crit(0.025, N - 1)
        for _ in range(100):
            values = [Fraction(rng.randint(-900, 1000), rng.randint(1, 997)) for _ in range(N)]
            found = verdict.interval(values)
            square = c * c * verdict.test(values, 0.05).variance / N
            for gap in (found.mean - found.lower, found.upper - found.mean):
                self.assertGreaterEqual(gap ** 2, square)
                self.assertLess((gap - UNIT) ** 2, square)

    def test_zero_variance(self):
        found = verdict.interval([Fraction(1, 4)] * N)
        self.assertEqual((found.lower, found.mean, found.upper), (Fraction(1, 4),) * 3)
        found = verdict.interval([Fraction(1, 3)] * N)
        self.assertEqual((found.lower, found.upper), (Fraction(333333, 10 ** 6), Fraction(333334, 10 ** 6)))

    def test_outside_the_table(self):
        with self.assertRaises(verdict.NoVerdict):
            verdict.interval(with_t(3, 100))


if __name__ == "__main__":
    unittest.main()
