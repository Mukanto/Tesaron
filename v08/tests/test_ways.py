"""Both ways against each other, the refusals of the second way of S-13, and invariances."""

from __future__ import annotations

import unittest
from fractions import Fraction

from tests.common import E0, E1, E2, SLOW, adapted, shuffled, slow, system_input, world

from counting import checks, plain, weighted
from counting.learn import CLOSE, learn

F = Fraction
TRIPLE = [(0, "+r2", E0, E1), (1, "+r3", E0, E1), (2, "-r4", E0, E1)]

# hand-made worlds: {name: (world, the condition of the second way of S-13 that fails, or None)}
WORLDS = {
    "no report": (world(), None),
    "no check": (world([(0, "+r2", E0, E1), (1, "+r3", E1, E2), (2, "+r0", E0, E2)], [("c0", E1)]), None),
    "one triple": (world(TRIPLE), None),
    "three reports of one atom": (world([(0, "+r2", E0, E1), (1, "+r2", E0, E1), (2, "-r2", E0, E1)]),
                                  "several checks"),
    "three equal reports of one atom": (world([(s, "+r2", E0, E1) for s in range(3)]), "several checks"),
    "four equal reports of one atom": (world([(s, "+r2", E0, E1) for s in range(4)]), "several checks"),
    "a class fact in two checks": (world([(0, "+r0", E0, E1), (1, "+r1", E0, E1), (2, "+r0", E0, E2),
                                          (3, "-r1", E0, E2)], [("c0", E0)]), None),
    "a report in two triples": (world([*TRIPLE, (3, "+r4", E0, E1)]), "several checks"),
    "a pair and two triples": (world([(0, "+r2", E0, E1), (1, "-r2", E0, E1), (2, "+r3", E0, E1),
                                      (3, "+r4", E0, E1)]), "several checks"),
    "both classes, both reports": (world([(0, "+r0", E0, E1), (1, "+r1", E0, E1)], [("c0", E0), ("c1", E0)]),
                                   "several checks"),
    "one source twice in a triple that holds": (world([(0, "+r2", E0, E1), (0, "+r3", E0, E1), (1, "-r4", E0, E1)]),
                                                "two reports of one source"),
    "one source twice in a triple that is violated": (
        world([(0, "+r2", E0, E1), (0, "+r3", E0, E1), (1, "+r4", E0, E1)]), "two reports of one source"),
    "one source twice in a pair": (world([(0, "+r2", E0, E1), (0, "+r2", E0, E1)]), "two reports of one source"),
    "an implicated report in no check": (world([(0, "+r0", E0, E1), (1, "+r2", E1, E2)], [("c0", E0), ("c1", E0)]),
                                         "implicated report"),
}
# S-14 ends at its step limit on these: with two memberships in such checks the derivative of the update at q = 1/2 is
# 1, and q goes there more slowly than geometrically (still moving by 1e-12 or more after 3,000,000 steps)
NO_STOP = ("three reports of one atom", "three equal reports of one atom", "one source twice in a pair")


class HandMade(unittest.TestCase):
    def test_checks_and_s14_agree(self):
        for name, (made, _) in WORLDS.items():
            with self.subTest(name):
                self.assertTrue(checks.same_checks(checks.by_truth_table(made), checks.by_scan(made)))
                if name in NO_STOP:  # 50,000 steps: its own test
                    continue
                first, steps, at_limit = weighted.by_formula(made)
                second, other_steps, other_at_limit = weighted.by_patterns(made)
                self.assertFalse(at_limit or other_at_limit)
                self.assertLessEqual(abs(steps - other_steps), 1)  # the rounding at the threshold
                self.assertEqual(set(first), set(second))
                self.assertTrue(all(abs(first[s] - second[s]) <= CLOSE for s in first))
                self.assertEqual(dict(learn(made, "s14", "both").values), first)

    def test_worlds_that_end_at_the_limit(self):
        for name in NO_STOP:
            with self.subTest(name):
                made = WORLDS[name][0]
                first, second = weighted.by_formula(made), weighted.by_patterns(made)
                self.assertEqual((first.steps, first.at_limit), (50_000, True))
                self.assertEqual((second.steps, second.at_limit), (50_000, True))
                self.assertEqual(set(first.degrees), set(second.degrees))
                self.assertTrue(all(abs(first.degrees[s] - second.degrees[s]) <= CLOSE for s in first.degrees))

    def test_s13(self):
        for name, (made, failing) in WORLDS.items():
            with self.subTest(name):
                first = plain.from_checks(made)
                if failing is None:
                    self.assertEqual(plain.from_s12(made), first)
                    self.assertEqual(dict(learn(made, "s13", "both").values), first)
                    continue
                with self.assertRaisesRegex(plain.NotApplicable, failing):
                    plain.from_s12(made)
                for ways in ("fast", "both"):
                    with self.assertRaises(plain.NotApplicable):
                        learn(made, "s13", ways)
                self.assertEqual(dict(learn(made, "s13", "first").values), first)

    def test_s12_agrees(self):
        for name, (made, _) in WORLDS.items():
            with self.subTest(name):
                self.assertEqual(learn(made, "s12", "both").values, learn(made, "s12", "first").values)

    def test_without_any_check(self):
        for name in ("no report", "no check"):
            made = WORLDS[name][0]
            half = {s: F(1, 2) for s in made.sources}
            self.assertEqual(plain.from_checks(made), half)
            self.assertEqual(weighted.by_formula(made).degrees, half)
            self.assertEqual(weighted.by_patterns(made).degrees, half)


class Generated(unittest.TestCase):
    def test_both_ways_on_generated_worlds(self):
        """10 worlds; 200 with V08_SLOW=1 (about 90 s)."""
        for index in range(200 if SLOW else 10):
            with self.subTest(index):
                made = adapted(index)
                first, second = checks.by_truth_table(made), checks.by_scan(made)
                self.assertTrue(checks.same_checks(first, second), "checks")
                formula, steps, at_limit = weighted.by_formula(made)
                patterns, other_steps, other_at_limit = weighted.by_patterns(made)
                self.assertFalse(at_limit or other_at_limit, "at the limit")
                self.assertTrue(abs(steps - other_steps) <= 1, "steps of s14")
                self.assertTrue(set(formula) == set(patterns)
                                and all(abs(formula[s] - patterns[s]) <= CLOSE for s in formula), "degrees of s14")
                self.assertTrue(plain.from_checks(made) == plain.from_s12(made), "degrees of s13")

    @slow
    def test_s12_both_ways_on_generated_worlds(self):
        """About 45 s for a world, 3 worlds: the general way runs twice."""
        for index in (0, 1, 2):
            with self.subTest(index):
                made = adapted(index)
                self.assertTrue(learn(made, "s12", "first").values == learn(made, "s12", "both").values, "s12")


class Invariance(unittest.TestCase):
    def check(self, made, names_and_ways):
        for seed in (5, 6):
            other, names = shuffled(made, seed)
            for way in (checks.by_truth_table, checks.by_scan):
                renamed = sorted((tuple(sorted((m.report, names.get(m.owner, m.owner), m.value) for m in c.members)),
                                  c.holds) for c in way(made))
                self.assertTrue(renamed == [(c.members, c.holds) for c in way(other)], f"checks, {way.__name__}")
            for estimator, ways in names_and_ways:
                with self.subTest(seed=seed, estimator=estimator, ways=ways):
                    values = learn(made, estimator, ways).values
                    self.assertTrue({names[s]: v for s, v in values.items()} == dict(learn(other, estimator,
                                                                                           ways).values),
                                    "degrees")

    def test_order_of_reports_and_source_names_hand_made(self):
        self.check(WORLDS["one triple"][0], [(e, w) for e in ("s12", "s13", "s14") for w in ("first", "fast")])
        self.check(WORLDS["a pair and two triples"][0], [("s12", "first"), ("s14", "first"), ("s14", "fast")])

    def test_order_of_reports_and_source_names_generated(self):
        self.check(adapted(11), [("s12", "fast"), ("s13", "first"), ("s13", "fast"), ("s14", "first"),
                                 ("s14", "fast")])

    def test_complement_of_the_classes(self):
        rows = [(0, "+r0", E0, E1), (1, "+r1", E0, E1), (2, "+r0", E0, E2), (3, "-r1", E0, E2), (4, "-r0", E0, E1)]
        swapped = [(s, ("-" if code[0] == "+" else "+") + code[1:] if code.endswith("r0") else code, x, y)
                   for s, code, x, y in rows]
        first, second = world(rows, [("c0", E0)]), world(swapped, [("c1", E0)])
        for way in (checks.by_truth_table, checks.by_scan):
            self.assertEqual(sorted(c.holds for c in way(first)), sorted(c.holds for c in way(second)), way.__name__)
        for estimator in ("s12", "s14"):
            self.assertEqual(learn(first, estimator, "both").values, learn(second, estimator, "both").values)
        self.assertEqual(plain.from_checks(first), plain.from_checks(second))

    def test_the_system_input_and_its_adapted_form_give_the_same(self):
        given = system_input(11)
        made = adapted(11)
        for estimator in ("s12", "s13", "s14"):
            with self.subTest(estimator):
                self.assertTrue(learn(given, estimator, "fast").values == learn(made, estimator, "fast").values,
                                estimator)
