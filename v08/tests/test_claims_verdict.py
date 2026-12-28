"""The verdict: every combination of the four tests, the levels, the boundary, zero variance and too few pairs."""

from __future__ import annotations

import itertools
import unittest
from fractions import Fraction

from claims import verdict

from evaluation import critical

F = Fraction
N = 990  # df = 989
NAMES = ("c2", "c4", "d2", "d4")


def with_t(t: float, n: int = N) -> list:
    """n values whose t statistic is t: a mean and +-1 around it (sample variance n / (n - 1))."""
    mean = F(round(t / (n - 1) ** 0.5 * 10 ** 12), 10 ** 12)
    return [mean + (1 if i % 2 else -1) for i in range(n)]


def at_critical(alpha: float, less: Fraction = F(0)) -> list:
    """990 values whose t statistic is exactly the critical value minus `less`: the squared deviations of the pairs
    +-31 and +-32 sum to 990 * 989, so the sample variance is 990 and t equals the mean."""
    mean = critical.critical_value(alpha, N - 1) - less
    deviations = [31] * 275 + [32] * 220
    return [mean + d for d in deviations] + [mean - d for d in deviations]


def decide(t2=10.0, t4=10.0, u2=10.0, u4=10.0):
    return verdict.decide(with_t(t2), with_t(t4), with_t(u2), with_t(u4))


class Combinations(unittest.TestCase):
    def test_all_sixteen(self):
        for passed in itertools.product((True, False), repeat=4):
            found = decide(*(10.0 if p else -10.0 for p in passed))
            with self.subTest(passed):
                self.assertEqual(tuple(getattr(found, name).passed for name in NAMES), passed)
                self.assertEqual(found.main, passed[0] and passed[1])
                self.assertEqual(found.second, passed[2] and passed[3])
                self.assertEqual(found.second_alpha, 0.05 if found.main else 0.01)

    def test_the_second_claim_never_changes_the_main_claim(self):
        for t2, t4 in ((10.0, 10.0), (10.0, -10.0), (1.7, 2.0)):
            found = [decide(t2, t4, u, u) for u in (-10.0, 0.0, 10.0)]
            self.assertEqual(len({(d.main, d.c2.passed, d.c4.passed, d.c2.alpha) for d in found}), 1)


class Levels(unittest.TestCase):
    def test_the_main_claim_is_tested_at_004(self):
        self.assertTrue(decide(2.0, 2.0).main)  # above 1.753
        self.assertFalse(decide(1.7, 2.0).main)  # between 1.646 and 1.753
        self.assertFalse(decide(2.0, 1.7).main)
        found = decide(2.0, 2.0)
        self.assertEqual((found.c2.alpha, found.c4.alpha), (0.04, 0.04))

    def test_second_at_005_after_the_main_claim(self):
        found = decide(2.0, 2.0, 1.7, 1.7)
        self.assertEqual((found.main, found.second, found.second_alpha), (True, True, 0.05))
        self.assertEqual((found.d2.alpha, found.d4.alpha), (0.05, 0.05))
        self.assertFalse(decide(2.0, 2.0, 1.6, 1.7).second)

    def test_second_at_001_when_the_main_claim_fails(self):
        for u2, u4, holds in ((2.0, 2.0, False), (2.5, 2.0, False), (2.0, 2.5, False), (2.5, 2.5, True)):
            found = decide(-10.0, 10.0, u2, u4)
            with self.subTest(u2=u2, u4=u4):
                self.assertEqual((found.main, found.second_alpha, found.d2.alpha, found.d4.alpha),
                                 (False, 0.01, 0.01, 0.01))
                self.assertEqual((found.d2.passed, found.d4.passed, found.second), (u2 > 2.4, u4 > 2.4, holds))


class Boundary(unittest.TestCase):
    TINY = F(1, 10 ** 30)

    def test_t_exactly_at_the_critical_value(self):
        for main, level in ((0.04, 0.05), (0.04, 0.01)):
            exact = at_critical(main) if level == 0.05 else with_t(-10.0)
            found = verdict.decide(exact, at_critical(main), at_critical(level), at_critical(level))
            self.assertEqual((found.c4.passed, found.d2.passed, found.d4.passed, found.second), (True,) * 4)
            self.assertEqual(found.second_alpha, level)
        below = at_critical(0.04, self.TINY)
        found = verdict.decide(below, at_critical(0.04), with_t(10.0), with_t(10.0))
        self.assertEqual((found.c2.passed, found.c4.passed, found.main), (False, True, False))
        found = verdict.decide(at_critical(0.04), at_critical(0.04), at_critical(0.05, self.TINY), at_critical(0.05))
        self.assertEqual((found.d2.passed, found.d4.passed, found.second), (False, True, False))

    def test_zero_variance_never_passes(self):
        constant = [F(1, 3)] * N
        for name in NAMES:
            lists = {other: with_t(10.0) for other in NAMES}
            lists[name] = constant
            found = verdict.decide(**lists)
            with self.subTest(name):
                self.assertFalse(getattr(found, name).passed)
                self.assertEqual(sum(getattr(found, other).passed for other in NAMES), 3)

    def test_too_few_or_too_many_pairs(self):
        for n in (0, 1, 5, 989, 1001):
            with self.subTest(n=n), self.assertRaises(verdict.NoVerdict):
                verdict.decide(*[with_t(10.0, n) if n > 1 else [F(1)] * n] * 4)
        for n in (990, 1000):
            self.assertTrue(verdict.decide(*[with_t(10.0, n)] * 4).main)


class Refused(unittest.TestCase):
    def test_lengths_types_and_repr(self):
        with self.assertRaisesRegex(ValueError, "lengths"):
            verdict.decide(with_t(1.0), with_t(1.0), with_t(1.0), with_t(1.0)[1:])
        with self.assertRaises(TypeError) as caught:
            verdict.decide([0.125] * N, *[with_t(1.0)] * 3)
        self.assertNotIn("0.125", str(caught.exception))
        self.assertEqual(repr(decide()), "Decision()")
