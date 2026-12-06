"""A11, A20, A21, A23, A25 (PREREG_v0.6 sections 3.1, 3.2, 4): eligibility, component AUCs, fold and world values, the mirror
identity and the outcome with its precedence, on hand-built folds."""

import math
import unittest
from fractions import Fraction as Fr
from unittest import mock

from audit.v06.confirm import eligibility as E
from audit.v06.confirm import mirror as M
from audit.v06.confirm import values as V
from audit.v06.confirm import verdict as VD
from audit.v06.confirm.h1 import H1Result, statistic
from tests.test_v06_confirm_common import build_fold, build_world

HALF, THREE_Q, QUARTER = Fr(1, 2), Fr(3, 4), Fr(1, 4)


class ComponentAucTests(unittest.TestCase):
    def test_ties_across_and_within_classes_by_hand(self):
        # OC: correct 0.9, 0.8; wrong 0.5, 0.8 -> wins 0.9>0.5, 0.9>0.8, 0.8>0.5 = 3, tie 0.8 = 0.8 once -> (6 + 1) / 8 = 7/8
        # OR: correct 0.7; wrong 0.7, 0.3 -> win 1, tie 1 -> (2 + 1) / 4 = 3/4
        # D : correct 0.2, 0.6; wrong 0.9 -> no win, no tie -> 0
        scores = {"a": 0.9, "b": 0.8, "c": 0.5, "d": 0.8, "e": 0.7, "f": 0.7, "g": 0.3, "h": 0.2, "i": 0.6, "j": 0.9}
        groups = {"a": "OC", "b": "OC", "c": "OC", "d": "OC", "e": "OR", "f": "OR", "g": "OR", "h": "D", "i": "D", "j": "D"}
        labels = {"a": True, "b": True, "c": False, "d": False, "e": True, "f": False, "g": False, "h": True, "i": True, "j": False}
        comps = V.component_aucs(scores, groups, labels)
        self.assertEqual(comps, {"OC": Fr(7, 8), "OR": Fr(3, 4), "D": Fr(0)})
        self.assertEqual(V.fold_macro(comps), Fr(13, 24))  # (7/8 + 3/4 + 0) / 3 = (13/8) / 3

    def test_an_all_tied_component_is_one_half(self):
        comps = V.component_aucs({"a": 0.4, "b": 0.4}, {"a": "OC", "b": "OC"}, {"a": True, "b": False})
        self.assertEqual(comps["OC"], HALF)

    def test_an_empty_side_is_undefined_and_never_one_half(self):
        scores = {"a": 0.9, "b": 0.8, "c": 0.5, "d": 0.2}
        groups = {"a": "OC", "b": "OC", "c": "OR", "d": "OR"}
        labels = {"a": True, "b": True, "c": True, "d": False}
        comps = V.component_aucs(scores, groups, labels)
        self.assertIsNone(comps["OC"])  # no wrong claim
        self.assertIsNone(comps["D"])  # no claim at all
        self.assertEqual(comps["OR"], Fr(1))
        self.assertIsNone(V.fold_macro(comps))  # weights never renormalized

    def test_the_world_value_is_the_exact_mean_of_four_folds(self):
        # (13/24 + 1/2 + 1/3 + 1) / 4 = (13 + 12 + 8 + 24) / 24 / 4 = 57/96 = 19/32
        self.assertEqual(V.world_value([Fr(13, 24), HALF, Fr(1, 3), Fr(1)]), Fr(19, 32))
        self.assertIsInstance(V.world_value([HALF] * 4), Fr)

    def test_the_world_value_refuses_a_missing_or_surplus_fold(self):
        for bad in ([HALF] * 3, [HALF] * 5, [HALF, HALF, HALF, None]):
            with self.assertRaises(ValueError):
                V.world_value(bad)

    def test_world_components_are_per_component_means_over_the_folds(self):
        folds = [{"OC": Fr(1), "OR": HALF, "D": Fr(0)}, {"OC": Fr(1, 2), "OR": HALF, "D": Fr(1, 4)},
                 {"OC": Fr(1, 2), "OR": Fr(1), "D": Fr(0)}, {"OC": Fr(0), "OR": HALF, "D": Fr(1, 4)}]
        self.assertEqual(V.world_components(folds), {"OC": HALF, "OR": Fr(5, 8), "D": Fr(1, 8)})
        folds[2]["D"] = None
        self.assertIsNone(V.world_components(folds)["D"])


class EligibilityTests(unittest.TestCase):
    def folds(self):
        groups, labels = [], []
        for f in range(4):
            g, lab = {}, {}
            for comp in ("OC", "OR", "D"):
                for k, label in enumerate((True, False, True)):
                    c = (f, comp, k)
                    g[c], lab[c] = comp, label
            groups.append(g)
            labels.append(lab)
        return groups, labels

    def test_a_world_with_both_classes_everywhere_is_eligible(self):
        ok, failures = E.world_eligible(*self.folds())
        self.assertTrue(ok)
        self.assertEqual(failures, [])

    def test_each_component_and_fold_can_fail_alone_for_each_missing_class(self):
        for f in range(4):
            for comp in ("OC", "OR", "D"):
                for flag in (True, False):  # every claim of that component-fold has this label: the other class is missing
                    groups, labels = self.folds()
                    for c in groups[f]:
                        if groups[f][c] == comp:
                            labels[f][c] = flag
                    ok, failures = E.world_eligible(groups, labels)
                    self.assertFalse(ok)
                    self.assertEqual(failures, [(f, comp)], (f, comp, flag))

    def test_an_empty_component_fails(self):
        groups, labels = self.folds()
        for c in [c for c, g in groups[2].items() if g == "OR"]:
            del groups[2][c]
        self.assertEqual(E.world_eligible(groups, labels), (False, [(2, "OR")]))

    def test_exactly_one_correct_and_one_wrong_claim_suffice(self):
        groups, labels = self.folds()
        for c in [c for c, g in groups[0].items() if g == "D"][2:]:
            del groups[0][c]
        self.assertEqual(len([g for g in groups[0].values() if g == "D"]), 2)
        self.assertTrue(E.world_eligible(groups, labels)[0])

    def test_several_failures_are_listed_in_fold_then_component_order(self):
        groups, labels = self.folds()
        for f, comp in ((3, "D"), (1, "OC"), (1, "D")):
            for c in groups[f]:
                if groups[f][c] == comp:
                    labels[f][c] = True
        self.assertEqual(E.world_eligible(groups, labels), (False, [(1, "OC"), (1, "D"), (3, "D")]))

    def test_missing_labels_and_mismatched_lists_are_refused(self):
        groups, labels = self.folds()
        del labels[0][next(iter(labels[0]))]
        with self.assertRaises(ValueError):
            E.world_eligible(groups, labels)
        groups, labels = self.folds()
        with self.assertRaises(ValueError):
            E.world_eligible(groups, labels[:3])


class MirrorTests(unittest.TestCase):
    def worlds(self):
        aucs = [
            [(Fr(1), THREE_Q, THREE_Q)] * 4,
            [(Fr(1), THREE_Q, Fr(1))] * 2 + [(THREE_Q, THREE_Q, THREE_Q)] * 2,
            [(HALF, THREE_Q, Fr(1))] * 4,
            [(THREE_Q, QUARTER, HALF), (Fr(1), HALF, QUARTER), (Fr(0), THREE_Q, HALF), (HALF, HALF, HALF)],
        ]
        return [build_world(w) for w in aucs]

    def test_the_identity_holds_per_component_fold_world_and_for_t(self):
        res = M.check(self.worlds())
        self.assertEqual((res.status, res.problems), (M.PASS, ()))
        # the reversed world values are 1 - value: world 0 = (1 + 3/4 + 3/4)/3 = 5/6 in every fold
        self.assertEqual(res.rev_values[0], Fr(1, 6))
        # world 2: (1/2 + 3/4 + 1) / 3 = 3/4 in every fold, reversed 1/4
        self.assertEqual(res.rev_values[2], Fr(1, 4))

    def test_the_reversed_auc_of_a_tied_example_is_one_minus_the_original(self):
        scores = {"a": 0.9, "b": 0.8, "c": 0.5, "d": 0.8}
        groups = {c: "OC" for c in scores}
        labels = {"a": True, "b": True, "c": False, "d": False}
        orig = V.component_aucs(scores, groups, labels)["OC"]
        rev = V.component_aucs(M.reverse_scores(scores), groups, labels)["OC"]
        self.assertEqual((orig, rev), (Fr(7, 8), Fr(1, 8)))

    def test_zero_variance_pairs_plus_infinity_with_minus_infinity_and_zero_with_zero(self):
        same_up = [build_world([(Fr(1), THREE_Q, THREE_Q)] * 4) for _ in range(3)]  # value 5/6 in every world
        res = M.check(same_up)
        self.assertEqual(res.status, M.PASS)
        self.assertEqual((statistic([Fr(5, 6)] * 3).t, statistic(list(res.rev_values)).t), (math.inf, -math.inf))
        flat = [build_world([(HALF, HALF, HALF)] * 4) for _ in range(3)]  # value exactly 1/2
        res = M.check(flat)
        self.assertEqual(res.status, M.PASS)
        self.assertEqual((statistic([HALF] * 3).t, statistic(list(res.rev_values)).t), (0.0, 0.0))

    def test_a_broken_identity_fails(self):
        with mock.patch.object(M, "reverse_scores", side_effect=lambda s: dict(s)):  # "reversal" that does nothing
            res = M.check(self.worlds())
        self.assertEqual(res.status, M.FAIL)
        self.assertTrue(any("reversed AUC is not 1 - AUC" in p for p in res.problems))

    def test_the_t_identity_breaks_independently_of_the_auc_identity(self):
        real = M.statistic

        def lying(values):
            from dataclasses import replace

            r = real(values)
            return replace(r, t=abs(r.t) + 1.0)

        with mock.patch.object(M, "statistic", side_effect=lying):
            res = M.check(self.worlds())
        self.assertEqual(res.status, M.FAIL)
        self.assertTrue(any("t statistic" in p for p in res.problems))

    def test_the_partial_sample_variant_checks_aucs_only(self):
        one = M.check([build_world([(Fr(1), THREE_Q, HALF)] * 4)], with_t=False)
        self.assertEqual((one.status, one.problems), (M.PASS, ()))
        self.assertEqual(one.rev_values, (1 - (Fr(1) + THREE_Q + HALF) / 3,))
        with mock.patch.object(M, "statistic", side_effect=AssertionError("no t-statistic in the partial sample")):
            self.assertEqual(M.check(self.worlds()[:2], with_t=False).status, M.PASS)

    def test_zero_worlds_are_not_evaluable_and_not_a_failure(self):
        res = M.check([], with_t=False)
        self.assertEqual((res.status, res.problems), (M.NOT_EVALUABLE, ()))
        self.assertEqual(M.check([]).status, M.NOT_EVALUABLE)

    def test_an_undefined_component_does_not_break_the_identity(self):
        scores = {"a": 0.9, "b": 0.8}
        folds = [(scores, {"a": "OC", "b": "OC"}, {"a": True, "b": True})] * 4  # no wrong claim: undefined everywhere
        res = M.check([folds])
        self.assertEqual(res.status, M.PASS)
        self.assertEqual(res.rev_values, ())


class VerdictTests(unittest.TestCase):
    def h1(self, reject, n=30):
        return H1Result(n, n - 1, Fr(3, 5), Fr(1, 100), 3.0 if reject else 0.5, 0.01, 1.699, reject, False)

    def test_each_outcome_is_reached_by_a_hand_built_input(self):
        self.assertEqual(VD.outcome([("F3", "attempt 4")], 12, 20, None), VD.INVALID)
        self.assertEqual(VD.outcome([], 29, 64, None), VD.NOT_ENOUGH)
        self.assertEqual(VD.outcome([], 0, 64, None), VD.NOT_ENOUGH)
        self.assertEqual(VD.outcome([], 30, 41, self.h1(True)), VD.SUPPORTED)
        self.assertEqual(VD.outcome([], 30, 64, self.h1(False)), VD.NOT_SUPPORTED)

    def test_the_precedence_is_invalid_then_not_enough_then_the_verdict(self):
        self.assertEqual(VD.outcome([("MIRROR", "selected worlds")], 30, 64, self.h1(True)), VD.INVALID)
        self.assertEqual(VD.outcome([("CHAIN_SALT_FILE", "chain")], 3, 10, None), VD.INVALID)  # invalid even before 64 attempts
        self.assertEqual(VD.outcome([("F8", "selection")], 29, 64, None), VD.INVALID)  # invalid beats not enough
        self.assertEqual(VD.outcome([], 29, 64, self.h1(True, 29)), VD.NOT_ENOUGH)  # no verdict from a partial sample

    def test_inputs_that_are_no_outcome_are_refused(self):
        with self.assertRaises(ValueError):
            VD.outcome([], 12, 40, None)  # attempts still open
        with self.assertRaises(ValueError):
            VD.outcome([], 30, 50, None)  # a statistic is missing
        with self.assertRaises(ValueError):
            VD.outcome([], 31, 64, self.h1(True))  # surplus eligible worlds


if __name__ == "__main__":
    unittest.main()
