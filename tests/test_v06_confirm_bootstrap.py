"""A24 (PREREG_v0.6 section 3.4, 7; A.8 T1 and T4): the world-level bootstrap. The index array is the single call of the
specification; the order statistics are checked on hand-built replicate lists (no interpolation)."""

import unittest
from fractions import Fraction as Fr

import numpy as np

from audit.v06.confirm import bootstrap as B

# tabulated from the specified call (NumPy 2.4.1): Generator(PCG64(seed)).integers(0, N, size=(10000, N))
ROWS_2451656541_N5 = {0: [1, 2, 4, 1, 4], 1: [2, 4, 2, 4, 3], 9999: [4, 1, 1, 0, 0]}
SUM_2451656541_N5 = 100174
FIRST_7_N30 = [28, 18, 20, 26, 17, 23, 25, 6]  # seed 7, row 0, first eight entries
SUM_7_N30 = 4355323


class IndexArrayTests(unittest.TestCase):
    def test_the_array_is_exactly_one_call_of_the_generator(self):
        a = B.resamples(2451656541, 5)
        self.assertEqual(a.shape, (10000, 5))
        for row, expected in ROWS_2451656541_N5.items():
            self.assertEqual(a[row].tolist(), expected)
        self.assertEqual(int(a.sum()), SUM_2451656541_N5)
        np.testing.assert_array_equal(a, np.random.Generator(np.random.PCG64(2451656541)).integers(0, 5, size=(10000, 5)))
        b = B.resamples(7, 30)
        self.assertEqual(b[0].tolist()[:8], FIRST_7_N30)
        self.assertEqual(int(b.sum()), SUM_7_N30)
        self.assertTrue(0 <= int(b.min()) and int(b.max()) < 30)

    def test_the_same_seed_gives_the_same_array(self):
        np.testing.assert_array_equal(B.resamples(123, 4), B.resamples(123, 4))
        self.assertFalse(np.array_equal(B.resamples(123, 4), B.resamples(124, 4)))


class OrderStatisticTests(unittest.TestCase):
    def test_ranks_are_1_based_without_interpolation(self):
        reps = [Fr(k, 10000) for k in range(1, 10001)]
        shuffled = list(reps[5000:]) + list(reps[:5000])
        self.assertEqual(B.lower_from_replicates(shuffled), Fr(500, 10000))
        self.assertEqual(B.interval_from_replicates(shuffled), (Fr(250, 10000), Fr(9750, 10000)))

    def test_the_neighbours_do_not_leak_into_the_bound(self):
        # rank 500 (1-based) is index 499 of the sorted list; neither rank 499 nor rank 501 and no average of them is used
        reps = [Fr(1, 10)] * 499 + [Fr(2, 10)] + [Fr(3, 10)] * 9500
        self.assertEqual(B.lower_from_replicates(reps), Fr(2, 10))  # not 3/20, 1/4 or 3/10
        reps = [Fr(1, 10)] * 498 + [Fr(2, 10)] + [Fr(3, 10)] * 9501
        self.assertEqual(B.lower_from_replicates(reps), Fr(3, 10))  # rank 499 is 2/10, rank 500 is 3/10
        reps = [Fr(1, 10)] * 500 + [Fr(2, 10)] * 9500
        self.assertEqual(B.lower_from_replicates(reps), Fr(1, 10))
        reps = [Fr(1, 10)] * 249 + [Fr(2, 10)] + [Fr(3, 10)] * 9499 + [Fr(4, 10)] * 251  # ranks 250 and 9750
        self.assertEqual(sorted(reps)[9748], Fr(3, 10))  # rank 9749 is still 3/10, rank 9750 is the first 4/10
        self.assertEqual(B.interval_from_replicates(reps), (Fr(2, 10), Fr(4, 10)))

    def test_exactly_ten_thousand_replicates_are_required(self):
        with self.assertRaises(ValueError):
            B.lower_from_replicates([Fr(1)] * 9999)
        with self.assertRaises(ValueError):
            B.interval_from_replicates([Fr(1)] * 10001)


class ReplicateTests(unittest.TestCase):
    def index(self):
        # 3000 rows [0, 0], 4000 rows [0, 1], 3000 rows [1, 1]
        return np.array([[0, 0]] * 3000 + [[0, 1]] * 4000 + [[1, 1]] * 3000)

    def test_replicate_means_are_exact_and_the_bounds_follow(self):
        values = [Fr(1, 10), Fr(3, 10)]
        reps = B.replicates(values, self.index())
        self.assertEqual(set(reps), {Fr(1, 10), Fr(1, 5), Fr(3, 10)})
        self.assertEqual(reps.count(Fr(1, 5)), 4000)
        self.assertEqual(B.lower_bound(values, self.index()), Fr(1, 10))  # 500th of 3000 equal smallest
        self.assertEqual(B.interval(values, self.index()), (Fr(1, 10), Fr(3, 10)))  # 250th smallest, 9750th = in the last 3000

    def test_paired_arms_carry_the_same_rows(self):
        a = [Fr(5, 7), Fr(1, 3), Fr(9, 10)]
        b = [Fr(1, 2), Fr(2, 5), Fr(7, 10)]
        index = np.array([[0, 1, 2], [2, 2, 1], [1, 0, 0]] * 3333 + [[0, 0, 0]])
        ra, rb = B.replicates(a, index), B.replicates(b, index)
        rd = B.replicates([x - y for x, y in zip(a, b)], index)
        self.assertEqual(rd, [x - y for x, y in zip(ra, rb)])

    def test_zero_variance_gives_the_common_value(self):
        index = B.resamples(99, 6)
        values = [Fr(3, 5)] * 6
        self.assertEqual(B.lower_bound(values, index), Fr(3, 5))
        self.assertEqual(B.interval(values, index), (Fr(3, 5), Fr(3, 5)))

    def test_against_a_direct_computation_on_a_seeded_array(self):
        values = [Fr(k, 37) for k in (20, 22, 19, 25, 23)]
        a = np.random.Generator(np.random.PCG64(2451656541)).integers(0, 5, size=(10000, 5))
        direct = sorted(sum(values[j] for j in row) / 5 for row in a.tolist())
        idx = B.resamples(2451656541, 5)
        self.assertEqual(B.lower_bound(values, idx), direct[499])
        self.assertEqual(B.interval(values, idx), (direct[249], direct[9749]))
        self.assertTrue(direct[0] <= direct[499] <= direct[9749] <= direct[-1])

    def test_a_wrong_shape_is_refused(self):
        with self.assertRaises(ValueError):
            B.replicates([Fr(1, 2)] * 3, np.zeros((10000, 4), dtype=int))
        with self.assertRaises(ValueError):
            B.replicates([Fr(1, 2)] * 3, np.zeros((9999, 3), dtype=int))


if __name__ == "__main__":
    unittest.main()
