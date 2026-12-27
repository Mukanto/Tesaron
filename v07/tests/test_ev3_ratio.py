"""`verdict.ratio_bound` (task test 4)."""

from __future__ import annotations

import math
import random
import unittest
from fractions import Fraction

from evaluation import verdict
from tests.test_ev3_common import crit, test_table, with_t

N = 995
HALF = Fraction(1, 2)
NONE = "not available"


def noisy(centre: Fraction, amplitude: Fraction, n: int, seed: int) -> list:
    rng = random.Random(seed)
    return [centre + amplitude * Fraction(rng.randint(-1000, 1000), 1000) for _ in range(n)]


def scan(x: list, y: list, alpha: float) -> list:
    """Every grid step in [-10, 10] at which the test passes, from integer sums (not through `verdict.test`)."""
    n, steps = len(x), verdict.STEPS
    common = math.lcm(*(v.denominator for v in x + y))
    a = [int(v * common) for v in x]
    b = [int(v * common) for v in y]
    sa, sb = sum(a), sum(b)
    saa, sbb, sab = sum(i * i for i in a), sum(i * i for i in b), sum(i * j for i, j in zip(a, b))
    c = crit(alpha, n - 1)
    p2, q2 = c.numerator ** 2, c.denominator ** 2
    out = []
    for k in range(-10 * steps, 10 * steps + 1):
        s1 = steps * sa - k * sb
        if s1 <= 0:
            continue
        spread = n * (steps * steps * saa - 2 * steps * k * sab + k * k * sbb) - s1 * s1
        if spread and (n - 1) * s1 * s1 * q2 >= p2 * spread:
            out.append(k)
    return out


class Guard(unittest.TestCase):
    def assert_none(self, x, y, reason, alpha=0.04):
        found = verdict.ratio_bound(x, y, alpha)
        self.assertEqual((found.status, found.value, found.reason), (NONE, None, reason))

    def test_the_task_example(self):
        """X = -0.06 and Y = -0.10 in all pairs."""
        self.assert_none([Fraction(-6, 100)] * N, [Fraction(-10, 100)] * N, "bound_y_constant")

    def test_a_negative_y_with_spread(self):
        x = noisy(Fraction(-6, 100), Fraction(1, 100), N, 1)
        y = noisy(Fraction(-10, 100), Fraction(1, 100), N, 2)
        self.assert_none(x, y, "bound_y_not_significant")

    def test_a_positive_y_that_is_not_significant(self):
        y = [v / 100 for v in with_t(1, N, 1)]
        self.assert_none(noisy(Fraction(1), Fraction(1, 10), N, 3), y, "bound_y_not_significant")

    def test_a_constant_positive_y(self):
        self.assert_none(noisy(Fraction(1), Fraction(1, 10), N, 3), [Fraction(1, 5)] * N, "bound_y_constant")

    def test_y_exactly_at_the_critical_value(self):
        c = crit(0.04, N - 1)
        x = noisy(Fraction(1), Fraction(1, 10), N, 4)
        self.assertTrue(verdict.test(with_t(c, N), 0.04).passed)
        self.assert_none(x, with_t(c, N), "bound_y_at_threshold")
        above = verdict.ratio_bound(x, with_t(c + Fraction(1, 10 ** 12), N), 0.04)
        self.assertNotEqual(above.status, NONE)

    def test_a_constant_difference_opens_a_hole(self):
        """n = 990, y alternately 0.11 and 0.09, x = y/2 + 0.01: the test fails at 1/2 alone and passes above it."""
        y = [Fraction(9, 100) if i % 2 else Fraction(11, 100) for i in range(990)]
        x = [v / 2 + Fraction(1, 100) for v in y]
        self.assertTrue(verdict.test(y, 0.04).passed)
        for theta, passes in ((Fraction(4999, 10000), True), (HALF, False), (Fraction(5001, 10000), True),
                              (Fraction(59, 100), True), (Fraction(6, 10), False)):
            with self.subTest(theta=theta):
                self.assertEqual(verdict.test([a - theta * b for a, b in zip(x, y)], 0.04).passed, passes)
        self.assert_none(x, y, "bound_constant_difference")

    def test_every_constant_difference_is_refused(self):
        y = [v / 100 for v in with_t(50, N, 1)]
        for theta, shift in ((1, 0), (HALF, 0), (-3, 1), (0, Fraction(1, 3))):
            with self.subTest(theta=theta, shift=shift):
                self.assert_none([theta * v + shift for v in y], y, "bound_constant_difference")
        nearly = [v / 2 for v in y]
        nearly[7] += Fraction(1, 10 ** 30)
        self.assertNotEqual(verdict.ratio_bound(nearly, y, 0.04).status, NONE)
        integers = [int(100 * v) for v in y]  # ints give an exact theta too
        self.assert_none([3 * v for v in integers], integers, "bound_constant_difference")

    def test_the_lists_belong_to_the_same_pairs(self):
        with self.assertRaises(ValueError):
            verdict.ratio_bound(with_t(3, N), with_t(3, N - 1), 0.04)


class Bound(unittest.TestCase):
    def test_the_printed_bound_is_the_largest_passing_step(self):
        y = noisy(HALF, Fraction(1, 5), N, 5)
        x = [a * Fraction(7, 10) + b for a, b in zip(y, noisy(Fraction(0), Fraction(1, 5), N, 6))]
        found = verdict.ratio_bound(x, y, 0.04)
        self.assertEqual(found.status, "value")
        step = Fraction(1, verdict.STEPS)
        for theta, passes in ((found.value, True), (found.value + step, False), (found.value - step, True)):
            self.assertEqual(verdict.test([a - theta * b for a, b in zip(x, y)], 0.04).passed, passes)

    def test_outside_the_range(self):
        y = noisy(HALF, Fraction(1, 5), N, 7)
        noise = noisy(Fraction(0), Fraction(1, 100), N, 8)
        for factor, status in ((20, "above 10"), (-20, "below -10"), (11, "above 10"), (-11, "below -10")):
            with self.subTest(factor=factor):
                found = verdict.ratio_bound([factor * a + b for a, b in zip(y, noise)], y, 0.04)
                self.assertEqual((found.status, found.value), (status, None))

    def test_the_ends_of_the_range(self):
        """A bound of exactly 10 (or -10) is inside; one grid step further is outside."""
        step = Fraction(1, verdict.STEPS)
        y = noisy(HALF, Fraction(1, 5), N, 9)
        c = crit(0.04, N - 1)
        for end, expected in ((Fraction(10), ("value", Fraction(10))), (Fraction(10) + step, ("above 10", None)),
                              (Fraction(-10), ("value", Fraction(-10))), (Fraction(-10) - step, ("below -10", None))):
            with self.subTest(end=end):
                x = [end * a + b for a, b in zip(y, with_t(c, N))]  # at theta = end the difference has t = crit
                found = verdict.ratio_bound(x, y, 0.04)
                self.assertEqual((found.status, found.value), expected)

    def test_agreement_with_the_test_at_one_half_on_2000_cases(self):
        rng = random.Random(10)
        printed = passing = 0
        with test_table(range(2, 12), (0.04,)):
            for _ in range(2000):
                n = rng.randint(3, 12)
                y = [Fraction(rng.randint(-2, 30), 100) for _ in range(n)]
                ratio = Fraction(rng.randint(-20, 120), 100)
                x = [ratio * v + Fraction(rng.randint(-4, 6), 100) for v in y]
                found = verdict.ratio_bound(x, y, 0.04)
                if found.status == NONE:
                    continue
                printed += 1
                at_half = verdict.test([a - HALF * b for a, b in zip(x, y)], 0.04).passed
                passing += at_half
                above = found.status == "above 10" or (found.status == "value" and found.value >= HALF)
                self.assertEqual(at_half, above, (x, y, found))
        self.assertGreater(printed, 1000)
        self.assertTrue(200 < passing < printed - 200, (passing, printed))

    def test_against_a_scan_of_the_whole_grid(self):
        """The passing steps are all steps up to the bound and no other."""
        with test_table((4, 7), (0.04,)):
            cases = (
                ([Fraction(v, 100) for v in (7, 3, 9, 6, 8)], [Fraction(v, 100) for v in (10, 8, 15, 9, 13)]),
                ([Fraction(v, 100) for v in (-3, 2, -8, 0, 1)], [Fraction(v, 100) for v in (20, 26, 19, 30, 22)]),
                ([Fraction(v, 7) for v in (9, 4, 11, 8, 2, 6, 5, 7)],
                 [Fraction(v, 9) for v in (5, 6, 4, 7, 5, 6, 5, 4)]),
                ([Fraction(v, 100) for v in (50, -40, 90, 10, 30)], [Fraction(v, 100) for v in (6, 5, 7, 6, 5)]),
            )
            for number, (x, y) in enumerate(cases):
                with self.subTest(case=number):
                    found = verdict.ratio_bound(x, y, 0.04)
                    self.assertEqual(found.status, "value")
                    top = int(found.value * verdict.STEPS)
                    self.assertEqual(scan(x, y, 0.04), list(range(-10 * verdict.STEPS, top + 1)))


if __name__ == "__main__":
    unittest.main()
