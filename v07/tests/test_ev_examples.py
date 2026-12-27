"""The worked examples of S2 8.1 to 8.3, the logical fixtures of S2 9.4 and hand-computed absolute values (task tests
2, 3 and 4). Every expected value is written by hand; where a number is not printed in S2 the comment says so."""

from __future__ import annotations

import itertools
import unittest
from fractions import Fraction as F

from worldgen import adapter
from worldgen import serialize as ser

from evaluation import degrees, forms, ranking, scoring
from evaluation.degrees import NORMAL_RULES
from tests.test_ev_common import fixture, key, statements

TRUE, FALSE = True, False
THIRD, TWO_THIRDS = 1 / 3, 2 / 3


def rules(*texts) -> tuple:
    return adapter.rules_of(tuple(ser.parse_rule(t) for t in texts))


def or_and_d(table: dict) -> dict:
    return {k: v for k, v in table.items() if k[0] != "OC"}


class Case(unittest.TestCase):
    def check_degrees(self, world, arm, expected: dict, methods=degrees.METHODS):
        for method in methods:
            with self.subTest(arm=arm, method=method):
                self.assertEqual(degrees.exact_degrees(world, arm, method), expected)
                self.assertEqual(degrees.degrees(world, arm, method), {s: float(d) for s, d in expected.items()})

    def check_scores(self, world, vector: dict, expected: dict):
        """Both ways give exactly the hand-written scores of OR and D."""
        expected = statements(expected)
        general = scoring.general(world, vector)
        self.assertEqual(or_and_d(general), expected)
        fast = scoring.fast(world, vector)
        self.assertEqual(fast, expected)
        return fast


class S2_8_1_Recognition(Case):
    def world_a(self):
        return fixture([("a", "+0", "t"), ("b", "+1", "t"), ("c", "+2", "u")], [("c1", "t")])

    def world_b(self):
        return fixture([("a", "+0", "v"), ("b", "-1", "v"), ("c", "-0", "w"), ("a", "+1", "w")],
                       [("c0", "v"), ("c0", "w")])

    def test_8_1_degrees(self):
        self.check_degrees(self.world_a(), "rules", {"a": F(1, 3), "b": F(1, 3), "c": F(2, 3)})
        # "all four reports would be implicated if the A estimator were applied here"
        self.check_degrees(self.world_b(), "rules", {"a": F(1, 4), "b": F(1, 3), "c": F(1, 3)})

    def test_8_1_world_b(self):
        world = self.world_b()
        vector = {"a": THIRD, "b": THIRD, "c": TWO_THIRDS}
        scores = self.check_scores(world, vector, {  # by hand from the degrees of A; class facts score 1
            ("OR", "+0", "v"): THIRD, ("OR", "-1", "v"): THIRD, ("OR", "-0", "w"): TWO_THIRDS,
            ("OR", "+1", "w"): THIRD, ("D", "+1", "v"): THIRD, ("D", "-1", "w"): TWO_THIRDS})
        labels = statements({  # all four reported atoms are true
            ("OR", "+0", "v"): TRUE, ("OR", "-1", "v"): FALSE, ("OR", "-0", "w"): FALSE, ("OR", "+1", "w"): TRUE,
            ("D", "+1", "v"): TRUE, ("D", "-1", "w"): FALSE})
        sides = ranking.split(scores, labels)
        self.assertEqual(ranking.auc([s for _, s in sides["OR"][0]], [s for _, s in sides["OR"][1]]), F(1, 4))
        self.assertEqual(ranking.auc([s for _, s in sides["D"][0]], [s for _, s in sides["D"][1]]), 0)
        self.assertEqual(ranking.M(scores, labels), F(1, 8))

        accuracies = {"a": 1, "b": 0, "c": 0}
        learned = degrees.degrees(self.world_a(), "rules")
        pair = lambda s, t: ranking.G({s: learned[s], t: learned[t]}, {s: accuracies[s], t: accuracies[t]})
        self.assertEqual((pair("a", "b"), pair("a", "c"), pair("b", "c")), (0, -1, 0))
        self.assertEqual(ranking.G(learned, accuracies), F(-1, 3))

        # not printed in S2: the reassignments of (1/3, 1/3, 2/3) to a, b, c, computed by hand
        got = ranking.delta(forms.build(world), labels, vector)
        self.assertEqual((got["mean_or"], got["mean_d"], got["mean_m"], got["Delta"]),
                         (F(1, 2), F(1, 2), F(1, 2), F(-3, 8)))


class S2_8_2_Contribution(Case):
    DEGREES = {"a": THIRD, "b": THIRD, "c": TWO_THIRDS, "d": TWO_THIRDS}
    LABELS = {  # r2, r3, r4 are (1, 0, 1) on p and (0, 0, 0) on q
        ("OR", "+2", "p"): TRUE, ("OR", "-3", "p"): TRUE, ("OR", "-4", "p"): FALSE, ("OR", "+2", "q"): FALSE,
        ("OR", "-3", "q"): TRUE, ("OR", "-4", "q"): TRUE, ("D", "+4", "p"): TRUE, ("D", "+4", "q"): FALSE}

    def world_a(self):
        return fixture([("a", "+0", "t"), ("b", "+1", "t"), ("c", "+2", "u"), ("d", "+2", "v")], [("c1", "t")])

    def world_b(self):
        return fixture([("a", "+2", "p"), ("b", "-3", "p"), ("c", "-4", "p"), ("c", "+2", "q"), ("d", "-3", "q"),
                        ("a", "-4", "q")])

    def test_8_2_degrees(self):
        self.check_degrees(self.world_a(), "rules", {"a": F(1, 3), "b": F(1, 3), "c": F(2, 3), "d": F(2, 3)})
        # "all six reports are singly supplied and each would change its corresponding conflict"
        self.check_degrees(self.world_b(), "rules", {"a": F(1, 4), "b": F(1, 3), "c": F(1, 4), "d": F(1, 3)})

    def test_8_2_example(self):
        world = self.world_b()
        scores = self.check_scores(world, self.DEGREES, {
            ("OR", "+2", "p"): THIRD, ("OR", "-3", "p"): THIRD, ("OR", "-3", "q"): TWO_THIRDS,
            ("OR", "-4", "q"): THIRD, ("OR", "-4", "p"): TWO_THIRDS, ("OR", "+2", "q"): TWO_THIRDS,
            ("D", "+4", "p"): THIRD, ("D", "+4", "q"): TWO_THIRDS})
        labels = statements(self.LABELS)
        closed = forms.build(world)
        got = ranking.delta(closed, labels, self.DEGREES)
        self.assertEqual((got["auc_or"], got["auc_d"], got["M"]), (F(1, 8), 0, F(1, 16)))
        self.assertEqual((got["mean_or"], got["mean_d"], got["mean_m"]), (F(1, 2), F(1, 2), F(1, 2)))
        self.assertEqual(got["Delta"], F(-7, 16))
        self.assertEqual((got["delta_or"], got["delta_d"]), (F(-3, 8), F(-1, 2)))
        self.assertEqual(ranking.M(scores, labels), F(1, 16))

    def test_8_2_reassignments_through_the_general_scorer(self):
        world, labels = self.world_b(), statements(self.LABELS)
        sums = {"OR": F(0), "D": F(0)}
        orders = list(itertools.permutations(self.DEGREES.values()))
        for values in orders:
            sides = ranking.split(scoring.general(world, dict(zip(self.DEGREES, values))), labels)
            for component, (correct, wrong) in sides.items():
                sums[component] += ranking.auc([s for _, s in correct], [s for _, s in wrong])
        self.assertEqual(len(orders), 24)
        self.assertEqual(sums, {"OR": 12, "D": 12})

    def test_8_2_interchanged_degrees(self):
        """High and low exchanged: the D ordering reverses and the OR comparisons improve (7/8 by hand)."""
        interchanged = {"a": TWO_THIRDS, "b": TWO_THIRDS, "c": THIRD, "d": THIRD}
        got = ranking.delta(forms.build(self.world_b()), statements(self.LABELS), interchanged)
        self.assertEqual((got["auc_or"], got["auc_d"], got["Delta"]), (F(7, 8), 1, F(7, 16)))


class S2_8_3_RuleContribution(Case):
    WITHOUT = {"a": TWO_THIRDS, "b": TWO_THIRDS, "c": THIRD, "d": THIRD}
    WITH = {"a": THIRD, "b": THIRD, "c": THIRD, "d": THIRD}

    def world_a(self):
        return fixture([("a", "+0", "t"), ("b", "+1", "t"), ("c", "+2", "u"), ("d", "-2", "u")], [("c1", "t")])

    def world_b(self):
        return fixture([("a", "+0", "v"), ("c", "-1", "v"), ("d", "-0", "w"), ("b", "+1", "w")],
                       [("c0", "v"), ("c0", "w")])

    def test_8_3_degrees(self):
        self.check_degrees(self.world_a(), "no_rules", {"a": F(2, 3), "b": F(2, 3), "c": F(1, 3), "d": F(1, 3)})
        self.check_degrees(self.world_a(), "rules", {"a": F(1, 3), "b": F(1, 3), "c": F(1, 3), "d": F(1, 3)})
        # the class facts are what adds the conflict: without them the rules arm equals the rule-free arm
        self.check_degrees(self.world_a(), "no_class", {"a": F(2, 3), "b": F(2, 3), "c": F(1, 3), "d": F(1, 3)})
        self.check_degrees(self.world_b(), "rules", {"a": F(1, 3), "b": F(1, 3), "c": F(1, 3), "d": F(1, 3)})

    def test_8_3_recognition(self):
        accuracies = {"a": 1, "b": 1, "c": 0, "d": 0}
        without = degrees.degrees(self.world_a(), "no_rules")
        with_rules = degrees.degrees(self.world_a(), "rules")
        self.assertEqual(ranking.G(without, accuracies), F(4, 6))
        self.assertEqual(ranking.G(with_rules, accuracies), 0)
        self.assertEqual(ranking.G(with_rules, accuracies) - ranking.G(without, accuracies), F(-2, 3))

    def test_8_3_world_b(self):
        """Scores and AUCs are not printed in S2; by hand: OR and D are mixed, as the text says."""
        world = self.world_b()
        labels = statements({("OR", "+0", "v"): TRUE, ("OR", "-1", "v"): FALSE, ("OR", "-0", "w"): FALSE,
                             ("OR", "+1", "w"): TRUE, ("D", "+1", "v"): TRUE, ("D", "-1", "w"): FALSE})
        for vector, value in ((self.WITHOUT, F(1)), (self.WITH, F(1, 2))):
            v = [vector[s] for s in "abcd"]
            scores = self.check_scores(world, vector, {
                ("OR", "+0", "v"): v[0], ("OR", "-1", "v"): v[2], ("OR", "-0", "w"): v[3],
                ("OR", "+1", "w"): v[1], ("D", "+1", "v"): v[0], ("D", "-1", "w"): v[3]})
            self.assertEqual(ranking.M(scores, labels), value)


class S2_9_4_LogicalFixtures(Case):
    """The seven fixtures through the general way (degrees by `estimate_support`, scores by the frozen scorer); the
    topicwise degrees must be the same."""

    def run_general(self, world, expected_degrees: dict, vector: dict, expected_scores: dict):
        """The degrees also the topicwise way, for the three learned arms."""
        self.assertEqual(degrees.exact_degrees(world, "rules", "general"), expected_degrees)
        for arm in degrees.LEARNED_ARMS:
            with self.subTest(arm=arm):
                self.assertEqual(degrees.exact_degrees(world, arm, "topicwise"),
                                 degrees.exact_degrees(world, arm, "general"))
        self.assertEqual(or_and_d(scoring.general(world, vector)), statements(expected_scores))

    def test_a_reported_sign_with_an_independent_derived_proof(self):
        world = fixture([("a", "+0", "t"), ("b", "+1", "t"), ("c", "-1", "t")],
                        rules=rules("POS r1(X,Y) <- POS r0(X,Y)"))
        self.run_general(world, {"a": F(2, 3), "b": F(2, 3), "c": F(1, 3)}, {"a": 0.9, "b": 0.5, "c": 0.7},
                         {("OR", "+0", "t"): 0.9, ("OR", "+1", "t"): 0.9, ("OR", "-1", "t"): 0.7})

    def test_a_signed_fact_with_two_initial_suppliers(self):
        world = fixture([("a", "+0", "u"), ("b", "+0", "u"), ("c", "-0", "u")])
        self.run_general(world, {"a": F(2, 3), "b": F(2, 3), "c": F(1, 3)}, {"a": 0.5, "b": 0.9, "c": 0.7},
                         {("OR", "+0", "u"): 0.9, ("OR", "-0", "u"): 0.7})

    def test_a_conflict_that_survives_removal_by_a_second_derivation(self):
        world = fixture([("a", "+0", "t"), ("b", "+1", "t"), ("c", "-2", "t")],
                        rules=rules("POS r2(X,Y) <- POS r0(X,Y)", "POS r2(X,Y) <- POS r1(X,Y)"))
        self.run_general(world, {"a": F(2, 3), "b": F(2, 3), "c": F(1, 3)}, {"a": 0.5, "b": 0.9, "c": 0.7},
                         {("OR", "+0", "t"): 0.5, ("OR", "+1", "t"): 0.9, ("OR", "-2", "t"): 0.7,
                          ("D", "+2", "t"): 0.9})

    def test_two_conflicts_dependent_on_the_same_report(self):
        world = fixture([("a", "+0", "t"), ("b", "-1", "t"), ("c", "-2", "t")],
                        rules=rules("POS r1(X,Y) <- POS r0(X,Y)", "POS r2(X,Y) <- POS r0(X,Y)"))
        self.run_general(world, {"a": F(1, 3), "b": F(1, 3), "c": F(1, 3)}, {"a": 0.9, "b": 0.5, "c": 0.7},
                         {("OR", "+0", "t"): 0.9, ("OR", "-1", "t"): 0.5, ("OR", "-2", "t"): 0.7,
                          ("D", "+1", "t"): 0.9, ("D", "+2", "t"): 0.9})

    def test_a_cyclic_rule_set_has_a_least_closure(self):
        cyclic = rules("POS r1(X,Y) <- POS r0(X,Y)", "POS r0(X,Y) <- POS r1(X,Y)")
        world = fixture([("a", "+0", "t"), ("b", "-1", "t")], rules=cyclic)
        self.run_general(world, {"a": F(1, 3), "b": F(1, 3)}, {"a": 0.8, "b": 0.6},
                         {("OR", "+0", "t"): 0.8, ("OR", "-1", "t"): 0.6, ("D", "+1", "t"): 0.8})
        with self.assertRaises(forms.NotOneStage):
            forms.build(world)

    def test_a_negative_premise_needs_the_negative_fact(self):
        negative = rules("POS r1(X,Y) <- NEG r0(X,Y)")
        world = fixture([("a", "+0", "t"), ("b", "-1", "t")], rules=negative)  # only the POS counterpart
        self.run_general(world, {"a": F(2, 3), "b": F(2, 3)}, {"a": 0.8, "b": 0.6},
                         {("OR", "+0", "t"): 0.8, ("OR", "-1", "t"): 0.6})
        world = fixture([("a", "-0", "t"), ("b", "-1", "t")], rules=negative)
        self.run_general(world, {"a": F(1, 3), "b": F(1, 3)}, {"a": 0.8, "b": 0.6},
                         {("OR", "-0", "t"): 0.8, ("OR", "-1", "t"): 0.6, ("D", "+1", "t"): 0.8})

    def test_max_min_of_two_competing_proofs(self):
        world = fixture([("a", "+0", "t"), ("b", "+1", "t"), ("c", "+3", "t"), ("d", "+4", "t")],
                        rules=rules("POS r2(X,Y) <- POS r0(X,Y), POS r1(X,Y)",
                                    "POS r2(X,Y) <- POS r3(X,Y), POS r4(X,Y)"))
        vector = {"a": 0.9, "b": 0.4, "c": 0.7, "d": 0.6}
        self.run_general(world, {s: F(2, 3) for s in "abcd"}, vector,
                         {("OR", "+0", "t"): 0.9, ("OR", "+1", "t"): 0.4, ("OR", "+3", "t"): 0.7,
                          ("OR", "+4", "t"): 0.6, ("D", "+2", "t"): 0.6})
        closed = forms.build(world)
        self.assertEqual(forms.evaluate(closed, vector)[key("D", "+2", "t")], 0.6)
        position = {s: i for i, s in enumerate("abcd")}
        self.assertIsNone(forms.shape(closed.statements[key("D", "+2", "t")], position))  # outside the 233


class AbsoluteValues(Case):
    def test_eight_sources_four_right_and_four_wrong(self):
        vector = {f"s{i}": 0.9 - 0.05 * i for i in range(8)}
        accuracies = {f"s{i}": int(i < 4) for i in reversed(range(8))}  # another insertion order: matched by name
        self.assertEqual(ranking.G(vector, accuracies), F(4, 7))
        self.assertEqual(ranking.G({s: -d for s, d in vector.items()}, accuracies), F(-4, 7))
        with self.assertRaises(ValueError):
            ranking.G(vector, {**accuracies, "s8": 0})
        with self.assertRaises(TypeError):
            ranking.G(vector, {s: float(a) for s, a in accuracies.items()})

    def small_set(self):
        world = fixture([("a", "+0", "t"), ("b", "+0", "t"), ("c", "+0", "u"), ("a", "+0", "v")],
                        rules=rules("POS r1(X,Y) <- POS r0(X,Y)"))
        labels = statements({("OR", "+0", "t"): TRUE, ("OR", "+0", "u"): TRUE, ("OR", "+0", "v"): FALSE,
                             ("D", "+1", "t"): TRUE, ("D", "+1", "u"): FALSE, ("D", "+1", "v"): FALSE})
        return world, labels, {"a": 0.8, "b": 0.6, "c": 0.4}

    def test_small_labelled_set(self):
        """OR: correct {max(a, b), c}, wrong {a}; D: correct {max(a, b)}, wrong {c, a}; six reassignments by hand."""
        world, labels, vector = self.small_set()
        self.check_scores(world, vector, {
            ("OR", "+0", "t"): 0.8, ("OR", "+0", "u"): 0.4, ("OR", "+0", "v"): 0.8,
            ("D", "+1", "t"): 0.8, ("D", "+1", "u"): 0.4, ("D", "+1", "v"): 0.8})
        got = ranking.delta(forms.build(world), labels, vector)
        self.assertEqual((got["auc_or"], got["auc_d"], got["M"]), (F(1, 4), F(3, 4), F(1, 2)))
        self.assertEqual((got["mean_or"], got["mean_d"], got["mean_m"]), (F(5, 8), F(17, 24), F(2, 3)))
        self.assertEqual((got["delta_or"], got["delta_d"], got["Delta"]), (F(-3, 8), F(1, 24), F(-1, 6)))

    def test_larger_of_two_against_one(self):
        """Correct score max(d1, d2), wrong score d3: permutation mean 2/3 for distinct degrees, 1/2 when all equal."""
        rows = [("a", "+0", "t"), ("b", "+0", "t"), ("c", "+0", "v")]
        labels = statements({("OR", "+0", "t"): TRUE, ("OR", "+0", "v"): FALSE,
                             ("D", "+1", "t"): TRUE, ("D", "+1", "v"): FALSE})
        for sources, method in (("abc", "direct"), ("abcdefgh", "table")):
            closed = forms.build(fixture(rows, rules=rules("POS r1(X,Y) <- POS r0(X,Y)"), sources=tuple(sources)))
            distinct = {s: 0.2 + 0.05 * i for i, s in enumerate(sources)}
            got = ranking.permutation_mean(closed, labels, distinct)
            self.assertEqual((got["M"], got["method"]), (F(2, 3), method))
            got = ranking.permutation_mean(closed, labels, {s: 0.5 for s in sources})
            self.assertEqual((got["M"], got["method"]), (F(1, 2), "direct"))


class WeakScores(Case):
    """Two weak statements with different memberships, one correct (0.004) and one wrong (0.006)."""

    ROWS = [("a", "+0", "t"), ("b", "+1", "t"), ("a", "+0", "v"), ("b", "+1", "v")]
    FACTS = [("c0", "t", 0.999), ("c1", "t", 0.004), ("c0", "v", 0.999), ("c1", "v", 0.006)]
    LABELS = {("OR", "+0", "t"): TRUE, ("OR", "+1", "t"): TRUE, ("OR", "+0", "v"): TRUE, ("OR", "+1", "v"): FALSE,
              ("D", "-1", "t"): TRUE, ("D", "-1", "v"): FALSE}

    def test_weak_scores_are_compared_by_their_values(self):
        world = fixture(self.ROWS, self.FACTS)
        vector = {"a": 0.8, "b": 0.6}
        scores = self.check_scores(world, vector, {
            ("OR", "+0", "t"): 0.8, ("OR", "+1", "t"): 0.8, ("OR", "+0", "v"): 0.8, ("OR", "+1", "v"): 0.8,
            ("D", "-1", "t"): 0.004, ("D", "-1", "v"): 0.006})
        labels = statements(self.LABELS)
        self.assertEqual(ranking.M(scores, labels), F(1, 4))  # AUC_OR 1/2, AUC_D 0
        got = ranking.delta(forms.build(world), labels, vector)
        self.assertEqual((got["mean_or"], got["mean_d"], got["delta_d"], got["Delta"]), (F(1, 3), 0, 0, F(1, 12)))

    def test_weak_scores_in_the_table(self):
        closed = forms.build(fixture(self.ROWS, self.FACTS, sources=tuple("abcdefgh")))
        vector = {s: 0.8 - 0.05 * i for i, s in enumerate("abcdefgh")}
        labels = statements(self.LABELS)
        got = ranking.permutation_mean(closed, labels, vector)
        self.assertEqual(got["method"], "table")
        self.assertEqual(got["D"], 0)
        self.assertEqual(got, {**ranking.permutation_mean_direct(closed, labels, vector), "method": "table"})


class Arrangements(Case):
    """One conflict in each arrangement: C (wrong class on t), R (p) and E (u); h is never challenged."""

    def world(self):
        return fixture([("a", "+0", "t"), ("b", "+1", "t"), ("c", "+2", "p"), ("d", "-3", "p"), ("e", "-4", "p"),
                        ("f", "+2", "u"), ("g", "-2", "u"), ("h", "+2", "v")], [("c1", "t")], rules=NORMAL_RULES)

    def test_degrees_by_arrangement(self):
        expected = {s: F(1, 3) for s in "abcdefg"}
        self.check_degrees(self.world(), "rules", {**expected, "h": F(2, 3)})


if __name__ == "__main__":
    unittest.main()
