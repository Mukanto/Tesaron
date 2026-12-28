"""The hand example of the specification and other values worked out by hand."""

from __future__ import annotations

import unittest
from fractions import Fraction
from unittest import mock

import numpy as np

from tests.common import E0, E1, E2, world

from counting import checks, plain, weighted
from counting.learn import learn

F = Fraction

EXAMPLE = world([(0, "+r2", E0, E1), (1, "+r3", E0, E1), (2, "+r4", E0, E1),  # A: violated
                 (0, "+r0", E0, E1), (1, "-r1", E0, E1),  # B, with c1(e0): holds
                 (0, "+r2", E1, E0), (2, "+r2", E1, E0),  # C, the same atom: holds
                 (1, "+r3", E1, E2)],  # no check
                [("c1", E0)])
S = EXAMPLE.sources
NAMES = (*S, checks.CLASS_FACTS)


def by_name(values: dict, others) -> dict:
    """Values of the first three sources, `others` for the rest."""
    return {**{s: others for s in S}, **{S[i]: v for i, v in values.items()}}


def formula_q(made, steps: int) -> dict:
    q = {name: 0.75 for name in (*made.sources, checks.CLASS_FACTS)}
    found = checks.by_truth_table(made)
    for _ in range(steps):
        q = weighted.formula_step(found, q)
    return q


def pattern_q(made, steps: int) -> dict:
    names = (*made.sources, checks.CLASS_FACTS)
    a = weighted.arrays(checks.by_scan(made), names)
    q = np.full(len(names), 0.75)
    for _ in range(steps):
        q = weighted.pattern_step(a, q)
    return dict(zip(names, q.tolist()))


class Example(unittest.TestCase):
    def test_checks(self):
        for way in (checks.by_truth_table, checks.by_scan):
            with self.subTest(way.__name__):
                found = {(tuple((m.owner, m.value) for m in c.members), c.kind, c.holds) for c in way(EXAMPLE)}
                self.assertEqual(len(way(EXAMPLE)), 3)
                self.assertEqual(found, {
                    (((S[0], 1), (S[1], 1), (S[2], 1)), "three_reports", False),
                    (((checks.CLASS_FACTS, 1), (S[0], 1), (S[1], 0)), "with_class_fact", True),
                    (((S[0], 1), (S[2], 1)), "pair", True)})

    def test_s13(self):
        expected = by_name({0: F(3, 5), 1: F(1, 2), 2: F(1, 2)}, F(1, 2))
        self.assertEqual(plain.from_checks(EXAMPLE), expected)
        self.assertEqual(plain.from_s12(EXAMPLE), expected)

    def test_s12(self):
        expected = by_name({0: F(3, 5), 1: F(3, 5), 2: F(1, 2)}, F(1, 2))
        for ways in ("first", "fast", "both"):
            with self.subTest(ways):
                self.assertEqual(dict(learn(EXAMPLE, "s12", ways).values), expected)

    def test_s14_first_step(self):
        expected = {**by_name({0: F(709, 1050), 1: F(13, 21), 2: F(89, 140)}, F(1, 2)), checks.CLASS_FACTS: F(11, 18)}
        for way in (formula_q, pattern_q):
            q = way(EXAMPLE, 1)
            self.assertEqual(set(q), set(NAMES))
            for name, value in expected.items():
                with self.subTest(way.__name__, name=name):
                    self.assertAlmostEqual(q[name], float(value), places=15)

    def test_s14_limit(self):
        half = {s: F(1, 2) for s in S}
        for way in (weighted.by_formula, weighted.by_patterns):
            with self.subTest(way.__name__):
                self.assertEqual(way(EXAMPLE), (half, 99, False))
        for way in (formula_q, pattern_q):
            self.assertTrue(all(abs(v - 0.5) < 1e-11 for v in way(EXAMPLE, 99).values()), way.__name__)


class SmallWorlds(unittest.TestCase):
    def close(self, made, steps: int, expected: dict):
        for way in (formula_q, pattern_q):
            q = way(made, steps)
            for position, value in expected.items():
                with self.subTest(way.__name__, steps=steps, position=position):
                    name = made.sources[position] if isinstance(position, int) else position
                    self.assertAlmostEqual(q[name], float(value), places=14)

    def test_pair_held(self):
        made = world([(0, "+r2", E0, E1), (1, "+r2", E0, E1)])
        # step 1: t = 1/2; P(wrong) = 1/4 * 1/2 / (5/4) = 1/10; q = (9/10 + 1) / 3 = 19/30; no class fact: 1/2
        self.close(made, 1, {0: F(19, 30), 1: F(19, 30), 2: F(1, 2), checks.CLASS_FACTS: F(1, 2)})
        # step 2: t = 4/15; P(wrong) = 11/30 * 11/15 / (1 + 16/225) = 121/482; q = (361/482 + 1) / 3 = 281/482
        self.close(made, 2, {0: F(281, 482), 1: F(281, 482)})
        self.assertEqual(plain.from_checks(made)[made.sources[0]], F(2, 3))

    def test_pair_violated(self):
        made = world([(0, "+r2", E0, E1), (1, "-r2", E0, E1)])
        # step 1: P(wrong) = 1/4 * 3/2 / (3/4) = 1/2; q = (1/2 + 1) / 3 = 1/2, and there it stays
        self.close(made, 1, {0: F(1, 2), 1: F(1, 2)})
        for way in (weighted.by_formula, weighted.by_patterns):
            self.assertEqual(way(made), ({s: F(1, 2) for s in made.sources}, 2, False), way.__name__)
        self.assertEqual(plain.from_checks(made)[made.sources[0]], F(1, 3))

    def test_two_reports_of_one_source(self):
        # a triple with two reports of the first source: it counts once for S-13, twice among the n of S-14
        for value, degree in (("-", F(2, 3)), ("+", F(1, 3))):
            made = world([(0, "+r2", E0, E1), (0, "+r3", E0, E1), (1, f"{value}r4", E0, E1)])
            self.assertEqual(plain.from_checks(made)[made.sources[0]], degree)
            with self.assertRaises(plain.NotApplicable):
                plain.from_s12(made)
        # holds, step 1: every member has P(wrong) = 1/4 * 3/4 / (9/8) = 1/6; q0 = (5/3 + 1) / 4, q1 = (5/6 + 1) / 3
        made = world([(0, "+r2", E0, E1), (0, "+r3", E0, E1), (1, "-r4", E0, E1)])
        self.close(made, 1, {0: F(2, 3), 1: F(11, 18)})


class Stop(unittest.TestCase):
    WORLD = world([(0, "+r2", E0, E1), (1, "-r3", E0, E1), (2, "+r4", E0, E1)])  # every degree goes to 1/2
    ABOVE = world([(s, "+r2", E0, E1) for s in range(4)])  # four equal reports: the limit is not 1/2
    WAYS = ((weighted.by_formula, formula_q), (weighted.by_patterns, pattern_q))

    def test_stop_and_rounding(self):
        for made in (self.WORLD, self.ABOVE):
            for way, q_after in self.WAYS:
                with self.subTest(way.__name__, reports=len(made.reports)):
                    degrees, steps, at_limit = way(made)
                    self.assertFalse(at_limit)

                    def change(n: int) -> float:
                        before, after = q_after(made, n - 1), q_after(made, n)
                        return max(abs(after[name] - before[name]) for name in after)

                    self.assertLess(change(steps), 1e-12)
                    self.assertGreaterEqual(change(steps - 1), 1e-12)
                    last = q_after(made, steps)
                    self.assertEqual(degrees, {s: F(round(last[s] * 10 ** 9), 10 ** 9) for s in made.sources})
        # something for the rounding to cut: a degree with more than six decimals
        self.assertTrue(any((v * 10 ** 6).denominator != 1 for v in weighted.by_formula(self.ABOVE).degrees.values()))


def rounded(q: dict, sources) -> dict:
    return {s: F(round(q[s] * 10 ** 9), 10 ** 9) for s in sources}


class Limit(unittest.TestCase):
    """The step limit is a part of the definition; here it is patched to a small number."""

    PAIR = world([(0, "+r2", E0, E1), (1, "+r2", E0, E1)])  # q of a member: 19/30, then 281/482
    WAYS = Stop.WAYS

    def test_the_limit_is_50000(self):
        self.assertEqual(weighted.MAX_STEPS, 50_000)

    def test_the_q_of_the_last_step_are_used(self):
        for limit, q in ((1, F(19, 30)), (2, F(281, 482))):
            expected = {s: F(1, 2) for s in self.PAIR.sources}
            for position in (0, 1):
                expected[self.PAIR.sources[position]] = F(round(q * 10 ** 9), 10 ** 9)
            for way, _ in self.WAYS:
                with self.subTest(way.__name__, limit=limit), mock.patch.object(weighted, "MAX_STEPS", limit):
                    self.assertEqual(way(self.PAIR), (expected, limit, True))

    def test_at_the_boundary(self):
        for made in (Stop.WORLD, Stop.ABOVE, self.PAIR):
            for way, q_after in self.WAYS:
                with self.subTest(way.__name__, reports=len(made.reports)):
                    free = way(made)
                    self.assertFalse(free.at_limit)
                    with mock.patch.object(weighted, "MAX_STEPS", free.steps):  # its last step meets the condition
                        self.assertEqual(way(made), free)
                    with mock.patch.object(weighted, "MAX_STEPS", free.steps - 1):
                        cut = way(made)
                    self.assertEqual((cut.steps, cut.at_limit), (free.steps - 1, True))
                    self.assertEqual(cut.degrees, rounded(q_after(made, free.steps - 1), made.sources))
