"""Deliberately broken evaluation code (task test 6), made by patching inside the tests only.

For every variant the named test is first run unchanged (it must pass) and then with the patch: it must FAIL by an
assertion, not stop with another error."""

from __future__ import annotations

import itertools
import math
import unittest
from collections import Counter
from dataclasses import replace
from fractions import Fraction
from unittest import mock

import numpy as np

from evaluation import degrees, forms, ranking, scoring
from tests import helpers

E = "tests.test_ev_examples."
B81 = E + "S2_8_1_Recognition.test_8_1_world_b"
D81 = E + "S2_8_1_Recognition.test_8_1_degrees"
X82 = E + "S2_8_2_Contribution.test_8_2_example"
WEAK = E + "WeakScores.test_weak_scores_are_compared_by_their_values"
WEAK_TABLE = E + "WeakScores.test_weak_scores_in_the_table"
G47 = E + "AbsoluteValues.test_eight_sources_four_right_and_four_wrong"
SMALL = E + "AbsoluteValues.test_small_labelled_set"
D82 = E + "S2_8_2_Contribution.test_8_2_degrees"
SUPPLIERS = E + "S2_9_4_LogicalFixtures.test_a_signed_fact_with_two_initial_suppliers"
ARRANGEMENTS = E + "Arrangements.test_degrees_by_arrangement"

ORIGINAL_SPLIT, ORIGINAL_BUILD = ranking.split, forms.build
ORIGINAL_MEMBERSHIPS, ORIGINAL_ESTIMATE = forms.class_memberships, degrees.estimate_support


# ------------------------------------------------------------------------------------------------ the variants
def ties_get_full_credit(wins, ties, n_correct, n_wrong):
    return Fraction(wins + ties, n_correct * n_wrong)


def or_and_d_pooled(scores, labels):
    sides = ORIGINAL_SPLIT(scores, labels)
    both = (sides["OR"][0] + sides["D"][0], sides["OR"][1] + sides["D"][1])
    return {"OR": both, "D": both}


def weak_statements_dropped(world):
    built = ORIGINAL_BUILD(world)
    kept = {k: proofs for k, proofs in built.statements.items()
            if not all(any(forms.is_weak(v) for v in values) for _, values in proofs)}
    return replace(built, statements=kept)


def weak_memberships_equal(adapted):
    return {claim: 0.005 if forms.is_weak(v) else v for claim, v in ORIGINAL_MEMBERSHIPS(adapted).items()}


def weak_values_equal_in_the_table(proofs):
    return 0.005


def strong_and_weak_exchanged(adapted):
    memberships = ORIGINAL_MEMBERSHIPS(adapted)
    other = {"c0": "c1", "c1": "c0"}
    return {(channel, atom): memberships.get((channel, replace(atom, pred=other[atom.pred])), value)
            for (channel, atom), value in memberships.items()}


def identity_left_out(n):
    return np.array(list(itertools.permutations(range(n)))[1:], dtype=np.int8)


def product_for_max_min(values):
    return math.prod(values)


def divided_by_56(n):
    return n * (n - 1)


def difference_scaled(value, mean):
    return 2 * (value - mean)


def blind_to(predicate):
    def estimate(reports, units, rules, vocab, sources):
        return ORIGINAL_ESTIMATE(reports, units, tuple(r for r in rules if r.head.pred != predicate), vocab, sources)

    return estimate


def blind_to_e(reports, units, rules, vocab, sources):
    inferences = {r.atom.args for r in reports if r.atom.pred == "r3"}
    seen = tuple(r for r in reports if r.atom.pred != "r2" or r.atom.args in inferences)
    return ORIGINAL_ESTIMATE(seen, units, rules, vocab, sources)


def right_order_wrong_values(degree):
    return float(degree) / 2


def matched_by_position(degree_map, accuracies):
    return list(zip(degree_map.values(), accuracies.values()))


def rules_off_in_b(adapted):
    return ()


def pieces_not_linked(parent, first, second):
    pass


def one_supplier_per_fact(reports, class_facts):
    return Counter(dict.fromkeys([*((r.polarity, r.atom) for r in reports), *class_facts], 1))


VARIANTS = (
    (1, "ties get full credit", ranking, "combine", ties_get_full_credit, (B81,)),
    (2, "OR and D pooled", ranking, "split", or_and_d_pooled, (X82,)),
    (3, "weak statements dropped", forms, "build", weak_statements_dropped, (WEAK,)),
    (4, "weak statements equal (scores)", forms, "class_memberships", weak_memberships_equal, (WEAK,)),
    (4, "weak statements equal (table)", forms, "weak_value", weak_values_equal_in_the_table, (WEAK_TABLE,)),
    (5, "strong and weak exchanged", forms, "class_memberships", strong_and_weak_exchanged, (WEAK,)),
    (6, "identity assignment left out", ranking, "assignments", identity_left_out, (X82,)),
    (7, "product in place of max-min", forms, "conjunction", product_for_max_min, (X82,)),
    (8, "G divided by 56", ranking, "_number_of_pairs", divided_by_56, (G47,)),
    (9, "AUC difference scaled", ranking, "_difference", difference_scaled, (SMALL,)),
    (10, "estimator blind to R", degrees, "estimate_support", blind_to("r4"), (ARRANGEMENTS,)),
    (11, "estimator blind to C", degrees, "estimate_support", blind_to("r1"), (ARRANGEMENTS,)),
    (12, "estimator blind to E", degrees, "estimate_support", blind_to_e, (ARRANGEMENTS,)),
    (13, "right order, wrong values", degrees, "system_number", right_order_wrong_values, (D81,)),
    (14, "degrees matched by position", ranking, "_paired", matched_by_position, (G47,)),
    (15, "rules off in B", scoring, "_theory", rules_off_in_b, (B81,)),
    (16, "links between pieces skipped", degrees, "_link", pieces_not_linked, (D82,)),
    (17, "two suppliers not counted", degrees, "_supply", one_supplier_per_fact, (SUPPLIERS,)),
)


def run(test_id: str) -> unittest.TestResult:
    """The named test with the sample sizes of the normal suite (also when the full set is running)."""
    result = unittest.TestResult()
    with mock.patch.object(helpers, "FULL", False):
        unittest.defaultTestLoader.loadTestsFromName(test_id).run(result)
    return result


class BrokenEvaluation(unittest.TestCase):
    def test_every_broken_variant_is_caught_by_its_named_test(self):
        self.assertEqual(sorted({v[0] for v in VARIANTS}), list(range(1, 18)))
        passing = set()
        for number, name, module, attribute, replacement, tests in VARIANTS:
            for test_id in tests:
                with self.subTest(variant=number, name=name, test=test_id):
                    if test_id not in passing:
                        clean = run(test_id)
                        self.assertEqual((clean.testsRun, clean.failures, clean.errors), (1, [], []))
                        passing.add(test_id)
                    with mock.patch.object(module, attribute, replacement):
                        broken = run(test_id)
                    self.assertEqual(broken.testsRun, 1)
                    self.assertEqual([e[1][-800:] for e in broken.errors], [], "the variant crashed the test")
                    self.assertTrue(broken.failures, f"variant {number} ({name}) was not caught")


if __name__ == "__main__":
    unittest.main()
