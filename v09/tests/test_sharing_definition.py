"""The estimators against the specification, worked out by hand."""

from __future__ import annotations

import unittest
from fractions import Fraction
from unittest import mock

import numpy as np

from sharing_common import F, common_atoms, fixture, frozen_example

from counting import checks, weighted

from sharing import common, first, learn, second

SOURCES3 = ("s0", "s1", "s2")


def degrees(world, estimator, ways="both") -> dict:
    return dict(learn.learn(world, estimator, ways).degrees)


def near(value: float) -> Fraction:
    """A fraction as a degree: rounded to 1e-9."""
    return Fraction(round(value * 10 ** 9), 10 ** 9)


def one_step(world, estimator) -> dict:
    """The degrees after one step from the start, both ways. The anchor of a world without a rule check is 1/2 after
    one step too, so the limit does not change it."""
    with mock.patch.object(common, "MAX_STEPS", 1):
        return degrees(world, estimator)


class Tables(unittest.TestCase):
    """Section 4: (q, m = 20, h) -> P, left out, k, v."""

    ROWS = ((F(3, 4), 13, 0.508, False, F(13, 22), F(1)), (F(3, 4), 16, 0.079, False, F(8, 11), F(5, 8)),
            (F(3, 4), 18, 0.0067, True, F(9, 11), F(10, 27)), (F(3, 4), 20, 0.00008, True, F(10, 11), F(1, 6)),
            (F(9, 10), 18, 0.275, False, F(9, 11), F(1)), (F(9, 10), 20, 0.0189, False, F(10, 11), F(41, 90)))

    def test_agreement_expected(self):
        self.assertEqual(first.expected_agreement(F(3, 4), F(3, 4)), F(5, 8))
        self.assertEqual(first.expected_agreement(F(9, 10), F(9, 10)), F(41, 50))

    def test_filter_and_weight(self):
        for q, h, p, out, k, v in self.ROWS:
            a = first.expected_agreement(q, q)
            with self.subTest(q=q, h=h):
                tail = first.tail(20, h, a)
                self.assertEqual(Fraction(*second.tail_counts(20, h, a)), tail)
                self.assertAlmostEqual(float(tail), p, delta=0.0005 if p > 0.001 else 0.000005)
                self.assertEqual((first.left_out_of(20, h, a), second.left_out_of(20, h, a)), (out, out))
                self.assertEqual(F(h, 22), k)
                self.assertEqual((first.weight_s16(a, 20, h), second.weight_s16(a, 20, h)), (v, v))
                self.assertAlmostEqual(first.weight_s17(float(q), float(q), 20, h), float(v), places=14)

    def test_tail_by_definition(self):
        a = F(5, 8)
        self.assertEqual(first.tail(1, 1, a), a)
        self.assertEqual(first.tail(1, 0, a), 1)
        self.assertEqual(first.tail(2, 1, a), 1 - (1 - a) ** 2)
        self.assertEqual(first.tail(6, 6, a), a ** 6)
        self.assertAlmostEqual(float(first.tail(6, 6, a)), 0.0596, places=4)
        for m in (1, 2, 7, 40):
            for h in range(m + 1):
                self.assertEqual(Fraction(*second.tail_counts(m, h, F(41, 50))), first.tail(m, h, F(41, 50)))

    def test_common_cutoff(self):
        """With 40 common atoms S-15C leaves a pair out from 33 agreements on, with 20 from 18 on."""
        for m, border in ((40, 33), (20, 18)):
            for way in (first.left_out_of, second.left_out_of):
                self.assertEqual([way(m, h, F(5, 8)) for h in (border - 1, border)], [False, True])

    def test_exactly_one_per_cent(self):
        step = F(1, 10 ** 15)
        for way in (first.left_out_of, second.left_out_of):
            for m, a in ((1, F(1, 100)), (2, F(1, 10))):  # P = a ** m = 1/100
                self.assertFalse(way(m, m, a))
                self.assertTrue(way(m, m, a - step))
                self.assertFalse(way(m, m, a + step))

    def test_no_weight_below_the_odds(self):
        """A few agreements are no sign of copying: with a = 5/8 and m = 1, 2, 3 the weight is never below 1."""
        for m in (1, 2, 3):
            for h in range(1, m + 1):
                self.assertEqual(first.weight_s16(F(5, 8), m, h), 1)
        self.assertEqual(first.weight_s17(0.75, 0.75, 1, 1), 1.0)
        self.assertLess(first.weight_s16(F(5, 8), 40, 40), 1)


class OneStep(unittest.TestCase):
    """Section 4: s0 and s1 agree on six common atoms, s0, s1, s2 stand in one rule check that holds, q = 3/4."""

    def setUp(self):
        rows = common_atoms("s0", "s1", 6, 6, start=40) + [("s0", "+2", 0), ("s1", "+3", 0), ("s2", "-4", 0)]
        self.world = fixture(rows)
        self.found = checks.by_truth_table(self.world)
        self.start = {name: 0.75 for name in (*SOURCES3, checks.CLASS_FACTS)}

    def weights(self, v):
        return [v if len(check.members) == 2 and check.holds else 1.0 for check in self.found]

    def test_hand_values(self):
        self.assertEqual(sorted((c.kind, c.holds) for c in self.found), [("pair", True)] * 6 + [("three_reports", True)])
        a = first.expected_agreement(F(3, 4), F(3, 4))
        self.assertEqual(first.weight_s16(a, 6, 6), F(5, 9))
        self.assertAlmostEqual(first.weight_s17(0.75, 0.75, 6, 6), 5 / 9, places=14)
        self.assertAlmostEqual(float(first.tail(6, 6, a)), 0.0596, places=4)
        self.assertFalse(first.left_out_of(6, 6, a))
        for v, s0 in ((1.0, F(217, 270)), (float(F(5, 9)), F(29, 38))):
            new = first.weighted_step(self.found, self.weights(v), self.start)
            self.assertAlmostEqual(new["s0"], float(s0), places=14)
            self.assertAlmostEqual(new["s1"], float(s0), places=14)
            self.assertAlmostEqual(new["s2"], 11 / 18, places=14)
        rules = [c for c in self.found if len(c.members) == 3]
        self.assertAlmostEqual(first.weighted_step(rules, [1.0], self.start)["s0"], 11 / 18, places=14)

    def test_hand_values_second_way(self):
        names = (*SOURCES3, checks.CLASS_FACTS)
        arrays = second._Arrays(self.found, names)
        for v, s0 in ((1.0, F(217, 270)), (float(F(5, 9)), F(29, 38))):
            new = arrays.step(np.full(4, 0.75), np.array(self.weights(v)))
            self.assertAlmostEqual(new[0], float(s0), places=14)
            self.assertAlmostEqual(new[1], float(s0), places=14)
            self.assertAlmostEqual(new[2], 11 / 18, places=14)
            self.assertAlmostEqual(new[3], 0.5, places=14)

    def test_weights_one_give_s14_bit_for_bit(self):
        for world in (self.world, frozen_example()):
            found = checks.by_truth_table(world)
            q = {name: 0.75 for name in (*world.sources, checks.CLASS_FACTS)}
            for _ in range(5):
                new = first.weighted_step(found, [1.0] * len(found), q)
                self.assertEqual(new, weighted.formula_step(found, q))
                q = new


class Disagreement(unittest.TestCase):
    """Only same-atom checks, so q^R = 1/2 and a = 1/2. s0, s1: m = 6, h = 5, k = 5/8, v = 3/5. From q = 3/4 an
    agreement gives w = 1/10, a disagreement w = 1/2."""

    def setUp(self):
        self.world = fixture(common_atoms("s0", "s1", 6, 5))

    def test_s16_disagreements_count_fully(self):
        # (5 * 3/5 * 9/10 + 1 * 1/2 + 1) / (5 * 3/5 + 1 + 2) = (42/10) / 6 = 7/10
        self.assertEqual(one_step(self.world, "s16"), {"s0": F(7, 10), "s1": F(7, 10)})

    def test_s16_weight(self):
        self.assertEqual(learn.learn(self.world, "s16", "both").pairs[0].weight, F(3, 5))

    def test_s17_first_step_has_a_five_eighths(self):
        # a = 5/8 from the start, not from the anchor: v = (5/8 * 3/8) / (3/8 * 5/8) = 1
        # (5 * 9/10 + 1/2 + 1) / (6 + 2) = 3/4
        self.assertEqual(one_step(self.world, "s17"), {"s0": F(3, 4), "s1": F(3, 4)})


class FrozenExample(unittest.TestCase):
    """The example of the v0.8 text with six common atoms of s0 and s2 added.

    Checks: A (s0, s1, s2; violated), B (class fact, s0, s1; holds) and seven same-atom checks of s0 and s2, all
    holding (C of the text and the six added). So m = h = 7.

    S-14R: A and B alone. The iteration goes from 3/4 to 1/2 for everyone (s0, s1 end 1e-12 above), so q^R = 1/2.
    a = 1/2, P = (1/2)^7 = 1/128 < 1/100: S-15 leaves the seven checks out and equals S-14R.
    S-15C: a = 5/8, P = (5/8)^7 = 0.037: it leaves nothing out.
    S-16: k = 7/9, v = [1] / [7/2] = 2/7. First step: A w = 5/14, B w = 1/6, an agreement w = 1/10.
        s0 = (9/14 + 5/6 + 7 * 2/7 * 9/10 + 1) / (1 + 1 + 2 + 2) = (449/105) / 6 = 449/630
        s1 = (9/14 + 5/6 + 1) / 4 = 13/21
        s2 = (9/14 + 2 * 9/10 + 1) / (1 + 2 + 2) = 241/350
    S-17, first step: a = 5/8, v = (5/8 * 2/9) / (3/8 * 7/9) = 10/21, seven of them weigh 10/3.
        s0 = (9/14 + 5/6 + 3 + 1) / (2 + 10/3 + 2) = (115/21) / (22/3) = 115/154
        s2 = (9/14 + 3 + 1) / (1 + 10/3 + 2) = 195/266
    """

    def setUp(self):
        self.world = frozen_example()

    def test_checks(self):
        found = checks.by_truth_table(self.world)
        self.assertEqual(sorted((c.kind, c.holds) for c in found),
                         [("pair", True)] * 7 + [("three_reports", False), ("with_class_fact", True)])

    def test_anchor(self):
        result = learn.learn(self.world, "s14r", "both")
        self.assertEqual(dict(result.degrees), {s: F(1, 2) for s in SOURCES3})
        tally, = result.pairs
        self.assertEqual((tally.sources, tally.m, tally.h, tally.left_out, tally.weight),
                         (("s0", "s2"), 7, 7, True, None))

    def test_s15(self):
        result = learn.learn(self.world, "s15", "both")
        self.assertTrue(result.pairs[0].left_out)
        self.assertEqual(dict(result.degrees), {s: F(1, 2) for s in SOURCES3})

    def test_s15c(self):
        result = learn.learn(self.world, "s15c", "both")
        self.assertFalse(result.pairs[0].left_out)
        self.assertEqual(dict(result.degrees), dict(weighted.by_formula(self.world).degrees))
        self.assertNotEqual(dict(result.degrees), {s: F(1, 2) for s in SOURCES3})

    def test_s16(self):
        self.assertEqual(learn.learn(self.world, "s16", "both").pairs[0].weight, F(2, 7))
        found = checks.by_truth_table(self.world)
        weights = [float(F(2, 7)) if len(c.members) == 2 else 1.0 for c in found]
        new = first.weighted_step(found, weights, {n: 0.75 for n in (*SOURCES3, checks.CLASS_FACTS)})
        for name, value in (("s0", F(449, 630)), ("s1", F(13, 21)), ("s2", F(241, 350)), ("class_facts", F(11, 18))):
            self.assertAlmostEqual(new[name], float(value), places=14, msg=name)

    def test_s17_first_step(self):
        with mock.patch.object(common, "MAX_STEPS", 1):
            result = learn.learn(self.world, "s17", "fast")  # the anchor plays no part in S-17
            recorded = learn.learn(self.world, "s17", "first")
        for found in (result, recorded):
            self.assertEqual((found.steps, found.at_limit), (1, True))
            self.assertEqual(dict(found.degrees), {"s0": near(115 / 154), "s1": near(13 / 21), "s2": near(195 / 266)})
            self.assertAlmostEqual(found.pairs[0].weight, 10 / 21, places=14)


class Edges(unittest.TestCase):
    def test_no_common_atom(self):
        world = fixture([("s0", "+2", 0), ("s1", "+3", 0), ("s2", "+4", 0), ("s3", "+2", 1), ("s0", "-3", 1),
                         ("s1", "+4", 1)])
        expected = dict(weighted.by_formula(world).degrees)
        for estimator in learn.ESTIMATORS:
            result = learn.learn(world, estimator, "both")
            self.assertEqual(result.pairs, ())
            self.assertEqual(dict(result.degrees), expected, estimator)

    def test_one_common_atom(self):
        for h in (0, 1):
            world = fixture(common_atoms("s0", "s1", 1, h))
            for estimator in learn.ESTIMATORS:
                tally, = learn.learn(world, estimator, "both").pairs
                self.assertEqual((tally.m, tally.h), (1, h))
                self.assertEqual(tally.left_out, estimator == "s14r")
                expected = F(1) if h and estimator in ("s16", "s17") else None  # k = 1/3 is below a
                self.assertEqual(tally.weight, expected, estimator)

    def test_no_agreement(self):
        world = fixture(common_atoms("s0", "s1", 9, 0))
        for estimator in learn.ESTIMATORS:
            tally, = learn.learn(world, estimator, "both").pairs
            self.assertEqual((tally.h, tally.weight, tally.left_out), (0, None, estimator == "s14r"))
        self.assertEqual(degrees(world, "s17"), dict(weighted.by_formula(world).degrees))

    def test_all_agree_without_rules(self):
        world = fixture(common_atoms("s0", "s1", 9, 9))
        self.assertTrue(learn.learn(world, "s15", "both").pairs[0].left_out)  # (1/2)^9
        self.assertEqual(degrees(world, "s15"), {"s0": F(1, 2), "s1": F(1, 2)})
        self.assertEqual(learn.learn(world, "s16", "both").pairs[0].weight, F(2, 9))  # k = 9/11
        self.assertLess(degrees(world, "s16")["s0"], dict(weighted.by_formula(world).degrees)["s0"])

    def test_nothing_left_out_or_discounted_is_s14(self):
        world = fixture(common_atoms("s0", "s1", 3, 2) + [("s0", "+2", 30), ("s1", "+3", 30), ("s2", "-4", 30)])
        expected = dict(weighted.by_formula(world).degrees)
        for estimator in ("s15c", "s15", "s16", "s17"):
            result = learn.learn(world, estimator, "both")
            self.assertFalse(result.pairs[0].left_out)
            if estimator != "s15":
                self.assertEqual(dict(result.degrees), expected, estimator)

    def test_s15_takes_disagreements_too(self):
        """A pair left out takes all its same-atom checks with it: as if one of the two had not reported them."""
        rest = []  # many rule checks that hold, so that the degrees lie far from 1/2
        for topic in range(200, 230):
            rest += [("s0", "+2", topic), ("s1", "-3", topic), ("s2", "+4", topic)]
        world = fixture(common_atoms("s0", "s1", 40, 35) + rest)
        result = learn.learn(world, "s15c", "both")
        self.assertTrue(result.pairs[0].left_out)
        without = fixture([("s0", "+0", i) for i in range(40)] + rest)
        self.assertEqual(dict(result.degrees), dict(weighted.by_formula(without).degrees))
        self.assertGreater(result.degrees["s0"], F(9, 10))

    def test_step_limit(self):
        world = frozen_example()
        with mock.patch.object(common, "MAX_STEPS", 3):
            for estimator in learn.ESTIMATORS:
                for ways in ("first", "fast", "both"):
                    result = learn.learn(world, estimator, ways)
                    self.assertEqual((result.steps, result.at_limit), (3, True), estimator)

    def test_same_atom_check_inside_one_source(self):
        world = fixture([("s0", "+0", 0), ("s0", "-0", 0), ("s1", "+0", 0)])
        for estimator in learn.ESTIMATORS:
            for ways in ("first", "fast", "both"):
                with self.assertRaisesRegex(ValueError, "inside one source"):
                    learn.learn(world, estimator, ways)

    def test_unknown_names(self):
        for bad in (("s14", "both"), ("s15", "direct")):
            with self.assertRaises(ValueError):
                learn.learn(frozen_example(), *bad)


if __name__ == "__main__":
    unittest.main()
