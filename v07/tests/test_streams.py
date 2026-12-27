"""S2 3.1 and 3.2 (S1 3.1, 3.2): streams, uniform integers, shuffling, canonical representation; and the statistics
helpers the other tests rely on."""

from __future__ import annotations

import hashlib
import itertools
import unittest

from worldgen import serialize as ser
from worldgen import streams as st

from tests import stats
from tests.helpers import tape_for_permutation

REJECTED = 2**64 - 1  # not below floor(2^64/1000)*1000


class S3_1_Representation(unittest.TestCase):
    def test_atom_coordinate_and_reliability_text(self):
        self.assertEqual(ser.atom_str(ser.AtomId(ser.RELATION, 0, (0, 1))), "r0(e00,e01)")
        self.assertEqual(ser.atom_str(ser.AtomId(ser.CLASS, 0, (0,))), "c0(e00)")
        self.assertEqual([ser.coordinate_str(q) for q in (-10, -8, -6, -1, 0, 1, 7, 10)],
                         ["-2.50", "-2.00", "-1.50", "-0.25", "0.00", "0.25", "1.75", "2.50"])
        self.assertEqual(ser.thousandths_str(775), "0.775")
        self.assertEqual(ser.thousandths_str(580), "0.580")
        for v in range(0, 1001):
            self.assertEqual(ser.parse_thousandths(ser.thousandths_str(v)), v)

    def test_tables_are_tab_separated_utf8_with_one_final_lf_per_row(self):
        self.assertEqual(ser.table([("a", "b"), ("c", "d")]), b"a\tb\nc\td\n")
        self.assertEqual(ser.table([]), b"")

    def test_true_atom_order_is_classes_then_predicate_then_arguments(self):
        atoms = [ser.AtomId(ser.RELATION, 0, (0, 1)), ser.AtomId(ser.CLASS, 1, (0,)), ser.AtomId(ser.CLASS, 0, (15,))]
        self.assertEqual(sorted(atoms), [atoms[2], atoms[1], atoms[0]])


class S3_2_Streams(unittest.TestCase):
    def test_stream_input_bytes(self):
        data = st.stream_input("WORLD-SPEC-2", 5, "diagnostic", "x/pair/reliability-values")
        self.assertEqual(data, b"WORLD-SPEC-2\x00" + (5).to_bytes(16, "big") + b"\x00diagnostic\x00x/pair/reliability-values")

    def test_draws_are_big_endian_words_of_shake256(self):
        stream = st.Streams("WORLD-SPEC-2", 5, "diagnostic", "x/").stream("pair/reliability-values")
        expected = hashlib.shake_256(
            st.stream_input("WORLD-SPEC-2", 5, "diagnostic", "x/pair/reliability-values")).digest(32)
        got = [stream.uniform_below(2**64) for _ in range(4)]
        self.assertEqual(got, [int.from_bytes(expected[8 * i:8 * i + 8], "big") for i in range(4)])

    def test_long_reads_keep_the_prefix(self):
        streams = st.Streams("WORLD-SPEC-1", 1, "diagnostic", "x/")
        long_stream = streams.stream("a")
        got = [long_stream.uniform_below(1000) for _ in range(3000)]
        raw = hashlib.shake_256(st.stream_input("WORLD-SPEC-1", 1, "diagnostic", "x/a")).digest(8 * 3000)
        words = [int.from_bytes(raw[8 * i:8 * i + 8], "big") for i in range(3000)]
        self.assertEqual(got, [w % 1000 for w in words])

    def test_cursors_are_independent(self):
        streams = st.Streams("WORLD-SPEC-2", 7, "diagnostic", "x/")
        a, b = streams.stream("a"), streams.stream("b")
        first = [a.uniform_below(1000) for _ in range(5)]
        _ = [b.uniform_below(1000) for _ in range(5)]
        second = [a.uniform_below(1000) for _ in range(5)]
        fresh = streams.stream("a")
        self.assertEqual(first + second, [fresh.uniform_below(1000) for _ in range(10)])

    def test_labels_namespaces_prefixes_and_seeds_separate_streams(self):
        def head(label, seed, namespace, prefix):
            stream = st.Streams(label, seed, namespace, prefix).stream("a")
            return tuple(stream.uniform_below(2**64) for _ in range(2))

        base = ("WORLD-SPEC-2", 1, "diagnostic", "x/")
        variants = [base, ("WORLD-SPEC-1", 1, "diagnostic", "x/"), ("WORLD-SPEC-2", 2, "diagnostic", "x/"),
                    ("WORLD-SPEC-2", 1, "gate", "x/"), ("WORLD-SPEC-2", 1, "diagnostic", "y/")]
        self.assertEqual(len({head(*v) for v in variants}), len(variants))

    def test_seed_range(self):
        for seed in (-1, 2**128):
            with self.assertRaises(ValueError):
                st.Streams("WORLD-SPEC-2", seed, "diagnostic")
        with self.assertRaises(ValueError):
            st.Streams("WORLD-SPEC-2", 0, "somewhere")

    def test_rejection_is_bounded_by_64_words_and_fatal(self):
        limit = (2**64 // 1000) * 1000
        passing = st.Stream(st.Tape([limit] * 63 + [1234]), 9, "s")
        self.assertEqual(passing.uniform_below(1000), 234)
        failing = st.Stream(st.Tape([5] + [REJECTED] * 64 + [1]), 9, "s")
        self.assertEqual(failing.uniform_below(1000), 5)
        with self.assertRaises(st.DrawFailure) as caught:
            failing.uniform_below(1000)
        self.assertEqual((caught.exception.seed, caught.exception.stream_name, caught.exception.draw_index), (9, "s", 1))
        self.assertEqual(failing.position, 8 * 65)

    def test_shuffle_runs_from_the_last_index_down(self):
        stream = st.Stream(st.Tape([0, 0, 0]), 1, "s")
        self.assertEqual(stream.shuffle([0, 1, 2, 3]), [1, 2, 3, 0])
        self.assertEqual(stream.draws, 3)
        for target in itertools.permutations(range(5)):
            self.assertEqual(tuple(st.Stream(tape_for_permutation(target), 1, "s").shuffle(range(5))), target)

    def test_restricted_streams_and_the_log(self):
        log = []
        streams = st.Streams("WORLD-SPEC-2", 1, "diagnostic", "x/", log=log)
        limited = streams.restricted(["A/structure/row-order"])
        limited.stream("A/structure/row-order")
        with self.assertRaises(st.ForbiddenStream):
            limited.stream("A/truth/classes")
        self.assertEqual(log, ["x/A/structure/row-order"])


class StatisticsHelpers(unittest.TestCase):
    def test_fisher_against_brute_force(self):
        from math import comb
        for table in ((3, 1, 1, 3), (8, 2, 1, 5), (0, 5, 5, 0), (7, 9, 4, 12), (20, 0, 3, 4)):
            a, b, c, d = table
            row1, col1, n = a + b, a + c, a + b + c + d
            pmf = {k: comb(row1, k) * comb(n - row1, col1 - k) / comb(n, col1)
                   for k in range(max(0, row1 + col1 - n), min(row1, col1) + 1)}
            expected = min(1.0, sum(v for v in pmf.values() if v <= pmf[a] * (1 + 1e-7)))
            self.assertAlmostEqual(stats.fisher_two_sided(*table), expected, places=10)

    def test_holm(self):
        self.assertEqual(stats.holm_rejections([0.5, 0.0001, 0.004, 0.9], 0.01), [1])
        self.assertEqual(stats.holm_rejections([0.5, 0.0001, 0.003, 0.9], 0.01), [1, 2])
        self.assertEqual(stats.holm_rejections([0.5, 0.9], 0.01), [])

    def test_assignment_test_sees_a_fixed_assignment(self):
        _, p = stats.assignment_test([list(range(8))] * 64, replicates=199)
        self.assertEqual(p, 1 / 200)

    def test_pearson(self):
        statistic, df, p = stats.pearson_independence([[30, 10], [10, 30]])
        self.assertEqual((statistic, df), (20.0, 1))
        self.assertAlmostEqual(p, 7.744216431044e-06, places=15)
        self.assertEqual(stats.pearson_independence([[0, 0], [5, 5], [5, 5]])[:2], (0.0, 1))
        self.assertAlmostEqual(stats.pearson_independence([[20, 10], [15, 15], [10, 20]])[2], 0.0356739933, places=9)


if __name__ == "__main__":
    unittest.main()
