"""The checks of hand-made worlds, both ways."""

from __future__ import annotations

import unittest

from tests.common import E0, E1, E2, NORMAL, class_report, world

from counting import checks
from counting.learn import learn

from worldgen import adapter, spec2
from worldgen import serialize as ser

WAYS = (checks.by_truth_table, checks.by_scan)


def outcomes(made) -> list:
    """[(kind, holds)] of the first way, after both ways gave the same checks."""
    first, second = checks.by_truth_table(made), checks.by_scan(made)
    if not checks.same_checks(first, second):
        raise AssertionError("the two ways of the checks differ")
    return sorted((c.kind, c.holds) for c in first)


def rules_from(texts) -> tuple:
    return adapter.rules_of(tuple(ser.parse_rule(t) for t in texts))


class Checks(unittest.TestCase):
    def test_pair(self):
        self.assertEqual(outcomes(world([(0, "+r2", E0, E1), (1, "+r2", E0, E1)])), [("pair", True)])
        self.assertEqual(outcomes(world([(0, "+r2", E0, E1), (1, "-r2", E0, E1)])), [("pair", False)])
        self.assertEqual(outcomes(world([(0, "+r2", E0, E1), (1, "+r2", E1, E0)])), [])

    def test_three_reports(self):
        for values, holds in (("+++", False), ("++-", True), ("+-+", True), ("-++", True), ("+--", False),
                              ("-+-", False), ("--+", False), ("---", True)):
            rows = [(s, f"{values[s]}r{2 + s}", E0, E1) for s in range(3)]
            with self.subTest(values):
                self.assertEqual(outcomes(world(rows)), [("three_reports", holds)])

    def test_class_fact(self):
        for name, first, second, holds in (("c0", "+", "+", True), ("c0", "+", "-", False), ("c1", "+", "-", True),
                                           ("c1", "-", "+", True), ("c1", "-", "-", False)):
            made = world([(0, f"{first}r0", E0, E1), (1, f"{second}r1", E0, E1)], [(name, E0)])
            with self.subTest(name + first + second):
                self.assertEqual(outcomes(made), [("with_class_fact", holds)])

    def test_the_class_fact_is_that_of_the_first_entity(self):
        rows = [(0, "+r0", E0, E1), (1, "+r1", E0, E1)]
        self.assertEqual(outcomes(world(rows, [("c0", E1)])), [])
        self.assertEqual(outcomes(world(rows)), [])

    def test_one_class_fact_in_two_checks(self):
        rows = [(0, "+r0", E0, E1), (1, "+r1", E0, E1), (2, "+r0", E0, E2), (3, "-r1", E0, E2)]
        self.assertEqual(outcomes(world(rows, [("c0", E0)])), [("with_class_fact", False), ("with_class_fact", True)])

    def test_every_selection_is_a_check(self):
        rows = [(0, "+r2", E0, E1), (1, "-r2", E0, E1), (2, "+r3", E0, E1), (3, "+r4", E0, E1), (4, "-r4", E0, E1)]
        self.assertEqual(outcomes(world(rows)), [("pair", False), ("pair", False), ("three_reports", False),
                                                 ("three_reports", False), ("three_reports", True),
                                                 ("three_reports", True)])

    def test_no_constraint_with_x_equal_y(self):
        self.assertEqual(outcomes(world([(s, f"+r{2 + s}", E0, E0) for s in range(3)])), [])
        self.assertEqual(outcomes(world([(0, "+r2", E0, E0), (1, "+r2", E0, E0)])), [("pair", True)])

    def test_admission_threshold(self):
        rows = [(0, "+r0", E0, E1), (1, "+r1", E0, E1)]
        self.assertEqual(outcomes(world(rows, [("c0", E0, 0.7)])), [("with_class_fact", True)])
        self.assertEqual(outcomes(world(rows, [("c0", E0, 0.6999)])), [])

    def test_a_report_on_a_class_atom_is_refused(self):
        made = class_report(world([(0, "+r2", E0, E1)]))
        for way in WAYS:
            with self.subTest(way.__name__), self.assertRaises(ValueError):
                way(made)


class Rules(unittest.TestCase):
    ROWS = [(0, "+r2", E0, E1)]

    def refused(self, way, made):
        with self.assertRaises(checks.RuleSetError):
            way(made)

    def test_the_normal_rules_give_two_constraints(self):
        pair = ("X", "Y")
        self.assertEqual(
            {(tuple((slot.pred, slot.args) for slot in c.slots), c.parity) for c in checks.xor_constraints(NORMAL)},
            {(((checks.CLASS, ("X",)), ("r0", pair), ("r1", pair)), 0),
             ((("r2", pair), ("r3", pair), ("r4", pair)), 0)})
        self.assertEqual(outcomes(world(self.ROWS, rules=tuple(reversed(NORMAL)))), [])

    def test_changed_rule_sets_are_refused(self):
        texts = list(spec2.RULE_TEXT)

        def changed(n: int, text: str) -> list:
            return [*texts[:n], text, *texts[n + 1:]]

        variants = {
            "a rule missing": texts[:-1],
            "a head polarity changed": changed(4, "POS r4(X,Y) <- NEG r2(X,Y), NEG r3(X,Y)"),
            "a rule replaced by a copy": changed(5, texts[4]),
            "a rule twice": [*texts, texts[4]],
            "one body literal": [*texts, "POS r5(X,Y) <- POS r4(X,Y)"],
            "three body literals": [*texts, "POS r5(X,Y) <- POS r2(X,Y), POS r3(X,Y), POS r4(X,Y)"],
            "c0 for c1": changed(2, "NEG r1(X,Y) <- POS c0(X), POS r0(X,Y)"),
            "another head": changed(0, "POS r2(X,Y) <- POS c0(X), POS r0(X,Y)"),
            "another variable": changed(0, "POS r1(X,Y) <- POS c0(Y), POS r0(X,Y)"),
            "one atom twice": [*texts, "POS r2(X,Y) <- POS r2(X,Y), POS r3(X,Y)"],
        }
        for name, variant in variants.items():
            made = world(self.ROWS, rules=rules_from(variant))
            for way in WAYS:
                with self.subTest(name, way=way.__name__):
                    self.refused(way, made)
            for estimator in ("s13", "s14"):
                for ways in ("first", "fast", "both"):
                    with self.subTest(name, estimator=estimator, ways=ways):
                        self.refused(lambda w: learn(w, estimator, ways), made)

    def test_another_exclusive_or_is_followed_by_the_first_way_and_refused_by_the_second(self):
        flipped = [t if "r4" not in t else ("POS" if t.startswith("NEG") else "NEG") + t[3:] for t in spec2.RULE_TEXT]
        rows = [(0, "+r2", E0, E1), (1, "-r3", E0, E1), (2, "+r4", E0, E1)]
        made = world(rows, rules=rules_from(flipped))
        self.assertEqual([c.holds for c in checks.by_truth_table(world(rows))], [True])
        self.assertEqual([c.holds for c in checks.by_truth_table(made)], [False])
        self.refused(checks.by_scan, made)
        self.refused(lambda w: learn(w, "s14", "both"), made)
        self.refused(lambda w: learn(w, "s13", "fast"), made)
