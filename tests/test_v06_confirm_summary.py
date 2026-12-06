"""U4 (PREREG_v0.6 section 4, "Summary statistics"): mean, SD, median and inclusive Tukey hinges of world-level values at N = 0, 1, 2,
3, 4, 5 and 30, with oracles worked out by hand and a second formulation of the hinges from the library median."""

import math
import random
import statistics
import unittest
from fractions import Fraction as Fr

from audit.v06.confirm.summary import median, summarize


class SummaryTests(unittest.TestCase):
    def test_zero_values_nothing_is_computable(self):
        s = summarize([])
        self.assertEqual((s.n, s.mean, s.variance, s.sd, s.median, s.q1, s.q3, s.computable), (0, None, None, None, None, None, None, False))

    def test_one_value_the_hinges_equal_it_and_the_sd_is_undefined(self):
        s = summarize([Fr(3, 5)])
        self.assertEqual((s.n, s.mean, s.median, s.q1, s.q3), (1, Fr(3, 5), Fr(3, 5), Fr(3, 5), Fr(3, 5)))
        self.assertIsNone(s.sd)
        self.assertIsNone(s.variance)
        self.assertTrue(s.computable)

    def test_two_values_by_hand(self):
        # 1/2 and 3/4: mean 5/8, median 5/8, halves {1/2} and {3/4}; variance = 2 (1/8)^2 / (2 - 1) = 1/32
        s = summarize([Fr(3, 4), Fr(1, 2)])
        self.assertEqual((s.mean, s.median, s.q1, s.q3, s.variance), (Fr(5, 8), Fr(5, 8), Fr(1, 2), Fr(3, 4), Fr(1, 32)))
        self.assertAlmostEqual(s.sd, math.sqrt(1 / 32), places=15)

    def test_the_sd_has_denominator_n_minus_one(self):
        s = summarize([0, 1])  # variance (2 * (1/2)^2) / 1 = 1/2, not 1/4
        self.assertEqual(s.variance, Fr(1, 2))
        self.assertAlmostEqual(s.sd, math.sqrt(0.5), places=15)
        self.assertEqual(summarize([Fr(2, 5)] * 7).sd, 0.0)

    def test_three_values_the_central_value_belongs_to_both_halves(self):
        # 1/10, 2/10, 9/10: lower half {1/10, 2/10} -> 3/20, upper half {2/10, 9/10} -> 11/20
        s = summarize([Fr(9, 10), Fr(1, 10), Fr(2, 10)])
        self.assertEqual((s.median, s.q1, s.q3), (Fr(1, 5), Fr(3, 20), Fr(11, 20)))

    def test_four_values_two_equal_halves(self):
        s = summarize([4, 1, 3, 2])  # halves {1, 2} and {3, 4}
        self.assertEqual((s.mean, s.median, s.q1, s.q3), (Fr(5, 2), Fr(5, 2), Fr(3, 2), Fr(7, 2)))

    def test_five_values(self):
        s = summarize([50, 10, 30, 20, 40])  # halves {10, 20, 30} and {30, 40, 50}
        self.assertEqual((s.median, s.q1, s.q3), (30, 20, 40))

    def test_thirty_values_q1_is_the_eighth_and_q3_the_twenty_third(self):
        xs = [k * k for k in range(1, 31)]
        random.Random(7).shuffle(xs)  # the input order does not matter
        s = summarize(xs)
        self.assertEqual(s.n, 30)
        self.assertEqual(s.q1, 8 * 8)  # x_(8)
        self.assertEqual(s.q3, 23 * 23)  # x_(23)
        self.assertEqual(s.median, Fr(15 * 15 + 16 * 16, 2))  # mean of the 15th and 16th
        self.assertEqual(s.mean, Fr(9455, 30))  # sum of squares 1..30 = 30 * 31 * 61 / 6 = 9455
        mean = Fr(9455, 30)
        self.assertEqual(s.variance, sum((Fr(k * k) - mean) ** 2 for k in range(1, 31)) / 29)

    def test_a_second_formulation_of_the_hinges_for_every_n_up_to_forty(self):
        for n in range(1, 41):
            rng = random.Random(n)
            xs = sorted(Fr(rng.randint(0, 1000), 7) for _ in range(n))
            s = summarize(list(reversed(xs)))
            if n % 2:  # odd: the central value belongs to both halves
                lower, upper = xs[: (n + 1) // 2], xs[(n - 1) // 2:]
            else:
                lower, upper = xs[: n // 2], xs[n // 2:]
            self.assertEqual((s.q1, s.q3, s.median), (statistics.median(lower), statistics.median(upper), statistics.median(xs)), n)
            self.assertEqual(median(xs), statistics.median(xs))

    def test_exact_arithmetic_and_inputs(self):
        s = summarize([Fr(1, 3), Fr(1, 3), Fr(2, 3)])
        self.assertEqual(s.mean, Fr(4, 9))
        self.assertIsInstance(s.mean, Fr)
        self.assertEqual(summarize([1, 2, 3]).mean, 2)


if __name__ == "__main__":
    unittest.main()
