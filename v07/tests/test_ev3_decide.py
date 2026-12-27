"""`verdict.decide` (task test 3): the complete table, which replaces a simulation (N4 of the design).

Every cell uses lists written for it with `with_t`, whose t statistic is the number given. At df = 994 the one-sided
p of t = 3 is below 0.01, of t = 2 between 0.01 and 0.05, of t = 1 above 0.05."""

from __future__ import annotations

import unittest
from fractions import Fraction

from evaluation import verdict
from tests.test_ev3_common import crit, with_t

N = 995
PASS, FAIL = 3, 1  # t of C2 and C4
LOW, MID, HIGH = 3, 2, 1  # t of K

TABLE = (  # t of C2, t of C4, t of K  ->  main claim, K supported, K's level
    ((PASS, PASS, LOW), (True, True, 0.05)),
    ((PASS, PASS, MID), (True, True, 0.05)),
    ((PASS, PASS, HIGH), (True, False, 0.05)),
    ((PASS, FAIL, LOW), (False, True, 0.01)),
    ((PASS, FAIL, MID), (False, False, 0.01)),
    ((PASS, FAIL, HIGH), (False, False, 0.01)),
    ((FAIL, PASS, LOW), (False, True, 0.01)),
    ((FAIL, PASS, MID), (False, False, 0.01)),
    ((FAIL, PASS, HIGH), (False, False, 0.01)),
    ((FAIL, FAIL, LOW), (False, True, 0.01)),
    ((FAIL, FAIL, MID), (False, False, 0.01)),
    ((FAIL, FAIL, HIGH), (False, False, 0.01)),
)


def decide(t2, t4, tk):
    return verdict.decide(with_t(t2, N, 0), with_t(t4, N, 1), with_t(tk, N, 2))


class Table(unittest.TestCase):
    def test_the_lists_have_the_stated_p_values(self):
        found = decide(PASS, FAIL, MID)
        self.assertLess(found.c2.p, 0.01)
        self.assertGreater(found.c4.p, 0.05)
        self.assertTrue(0.01 < found.k.p < 0.05, found.k.p)

    def test_every_combination(self):
        self.assertEqual(len({cell for cell, _ in TABLE}), 2 * 2 * 3)
        for (t2, t4, tk), (main, k_supported, level) in TABLE:
            with self.subTest(c2=t2, c4=t4, k=tk):
                found = decide(t2, t4, tk)
                self.assertEqual((found.main, found.k_supported, found.k_alpha), (main, k_supported, level))
                self.assertEqual((found.c2.passed, found.c4.passed), (t2 == PASS, t4 == PASS))
                self.assertEqual((found.c2.alpha, found.c4.alpha, found.k.alpha), (0.04, 0.04, level))
                self.assertEqual((found.c2.t, found.c4.t, found.k.t), (t2, t4, tk))
                for outcome in (found.c2, found.c4, found.k):
                    self.assertTrue(0.0 < outcome.p < 0.5)

    def test_the_main_level_is_004(self):
        """t between the values of 0.04 and 0.05 fails as C2 and as C4."""
        between = (crit(0.04, N - 1) + crit(0.05, N - 1)) / 2
        for cell in ((between, PASS, LOW), (PASS, between, LOW)):
            self.assertFalse(decide(*cell).main)
        self.assertTrue(decide(crit(0.04, N - 1), crit(0.04, N - 1), LOW).main)

    def test_the_k_levels_at_the_boundary(self):
        for main, alpha in ((PASS, 0.05), (FAIL, 0.01)):
            c = crit(alpha, N - 1)
            self.assertTrue(decide(main, main, c).k_supported)
            self.assertFalse(decide(main, main, c - Fraction(1, 10 ** 20)).k_supported)

    def test_the_lists_belong_to_the_same_pairs(self):
        for lengths in ((N, N, N - 1), (N, N - 1, N), (N - 1, N, N)):
            with self.subTest(lengths=lengths), self.assertRaises(ValueError):
                verdict.decide(*(with_t(3, n) for n in lengths))


if __name__ == "__main__":
    unittest.main()
