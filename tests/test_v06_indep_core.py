"""F1 to F5, F7 and F8 (PREREG_v0.6 section 6.1): the independent implementations of `audit.v06.indep` against hand-worked
oracles on a tiny world (see tests/test_v06_indep_common.py), and against the production functions they verify."""

import math
import unittest
from fractions import Fraction as Fr

from audit.indep.h_closure import brute_force_closure
from audit.v06 import estimate as PROD_EST
from audit.v06.groups import assign_groups
from audit.v06.indep import auc as IA
from audit.v06.indep import closure as IC
from audit.v06.indep import folds as IF
from audit.v06.indep import groups as IG
from audit.v06.indep import mirror as IM
from audit.v06.indep import s12 as IS
from audit.v06.indep import scores as ISC
from audit.v06.indep import selection as ISEL
from audit.v06.indep import universe as IU
from audit.v06.universe import evaluate_pass
from tests.test_v06_indep_common import (
    A1, A2, A3, A4, C0_E0, C0_E1, NEG, POS, R0_01, R0_10, R1_01, R1_10, RULES, SOURCES, VOCAB, class_units, tiny_inputs,
)


def key(channel, a) -> tuple:
    return (channel.name, a.pred, tuple(a.args))


VKEYS = IS.vocab_keys(VOCAB)


class ClosureTests(unittest.TestCase):
    def test_a_hand_derived_closure(self):
        seeds = {key(POS, R0_01), key(POS, C0_E0)}
        # Ra: POS r1(e0,e1); Rb: POS r1(e0,e1) and POS c0(e0) -> NEG r1(e0,e1). Nothing else.
        self.assertEqual(IC.closure(seeds, RULES, VKEYS), seeds | {key(POS, R1_01), key(NEG, R1_01)})

    def test_a_seed_or_head_outside_the_vocabulary_is_dropped(self):
        outside = ("POS", "r9", ("e0", "e1"))
        self.assertEqual(IC.closure({outside}, RULES, VKEYS), set())

    def test_it_agrees_with_the_v03_brute_force_closure(self):
        seeds = {key(POS, R0_01), key(POS, R0_10), key(POS, C0_E0), key(POS, C0_E1)}
        mine = IC.closure(seeds, RULES, VKEYS)
        theirs = brute_force_closure(seeds, RULES, VOCAB, ("e0", "e1"))
        self.assertEqual(mine, theirs)
        self.assertEqual(len(mine), 4 + 2 + 2)  # two POS r1, two NEG r1 on top of the four seeds

    def test_ground_instances_of_the_closure(self):
        cl = IC.closure({key(POS, R0_01), key(POS, C0_E0)}, RULES, VKEYS)
        inst = IC.ground_instances(cl, RULES, VKEYS)
        self.assertEqual(sorted(inst), sorted([
            (key(POS, R1_01), (key(POS, R0_01),)),
            (key(NEG, R1_01), (key(POS, R1_01), key(POS, C0_E0))),
        ]))


class S12Tests(unittest.TestCase):
    def check(self, reports, expected_d, implicated, m, conflicts):
        est = IS.estimate(reports, class_units(), RULES, VOCAB, SOURCES)
        self.assertEqual({s: row["d_s"] for s, row in est["sources"].items()}, expected_d)
        self.assertEqual(est["implicated"], implicated)
        self.assertEqual(est["M"], m)
        self.assertEqual(est["n_conflict_atoms"], conflicts)
        return est

    def test_no_implicated_report_when_two_reports_support_the_conflict(self):
        # worked by hand: conflict {r1(e0,e1)}; removing any one of a1, a2, a3 leaves it (a1 and a3 both give POS r1(e0,e1))
        est = self.check([A1, A2, A3], {"s0": Fr(2, 3), "s1": Fr(3, 4)}, [], {"s0": 1, "s1": 2}, 1)
        self.assertEqual(est["sources"]["s1"], {"n_s": 2, "c_s": 0, "d_s": Fr(3, 4)})

    def test_a_sole_supplier_of_the_conflict_is_implicated(self):
        est = self.check([A1, A2], {"s0": Fr(1, 3), "s1": Fr(2, 3)}, ["a1"], {"s0": 1, "s1": 1}, 1)
        self.assertEqual(est["sources"]["s0"], {"n_s": 1, "c_s": 1, "d_s": Fr(1, 3)})

    def test_a_fact_supplied_twice_is_never_implicated_and_not_in_M(self):
        self.check([A1, A2, A4], {"s0": Fr(2, 3), "s1": Fr(3, 4)}, [], {"s0": 0, "s1": 1}, 1)

    def test_class_facts_count_only_from_the_threshold_on(self):
        # c0(e1) has mu+ 0.3 < 0.7: no class fact, so Rb never fires for e1
        supply = IS.evidence([A1], class_units())
        self.assertEqual(supply[key(POS, C0_E0)], 1)
        self.assertNotIn(key(POS, C0_E1), supply)
        low = class_units(mu_e0=0.69)
        self.assertNotIn(key(POS, C0_E0), IS.evidence([A1], low))
        self.assertIn(key(POS, C0_E0), IS.evidence([A1], class_units(mu_e0=0.7)))  # equality counts

    def test_it_agrees_with_the_production_estimator_on_the_hand_examples(self):
        for reports in ([A1, A2, A3], [A1, A2], [A1, A2, A4]):
            mine = IS.estimate(reports, class_units(), RULES, VOCAB, SOURCES)
            support, record = PROD_EST.learn_support(reports, class_units(), RULES, VOCAB, SOURCES)
            self.assertEqual({s: r["d_s"] for s, r in mine["sources"].items()}, {s: v["d_s"] for s, v in record["sources"].items()})
            self.assertEqual(mine["implicated"], sorted(record["implicated_row_ids"]))
            self.assertEqual({s: float(r["d_s"]) for s, r in mine["sources"].items()}, support)


class ScoreTests(unittest.TestCase):
    SUPPORT = {"s0": 0.5, "s1": 0.8}

    def scores(self, reports):
        return ISC.claim_scores(ISC.initial_degrees(class_units(), reports, self.SUPPORT, VKEYS), RULES, VKEYS)

    def test_a_worked_example_by_hand(self):
        # initial: r0(e0,e1) .5, r0(e1,e0) .8, r1(e0,e1) .8, c0(e0) .9, c0(e1) .3
        # derived: r1(e1,e0) = .8 (Ra); NEG r1(e0,e1) = min(.8, .9) = .8; NEG r1(e1,e0) = min(.8, .3) = .3 (Rb)
        expected = {key(POS, R0_01): 0.5, key(POS, R0_10): 0.8, key(POS, R1_01): 0.8, key(POS, R1_10): 0.8,
                    key(NEG, R1_01): 0.8, key(NEG, R1_10): 0.3, key(POS, C0_E0): 0.9, key(POS, C0_E1): 0.3}
        self.assertEqual(self.scores([A1, A2, A3]), expected)

    def test_a_derived_claim_takes_the_best_way_and_each_way_the_weakest_premise(self):
        # without a3, POS r1(e0,e1) comes only from a1 at .5, and NEG r1(e0,e1) = min(.5, .9) = .5
        s = self.scores([A1, A2])
        self.assertEqual((s[key(POS, R1_01)], s[key(NEG, R1_01)]), (0.5, 0.5))
        # with a3 at .8 the best way wins
        self.assertEqual(self.scores([A1, A2, A3])[key(POS, R1_01)], 0.8)

    def test_a_larger_degree_of_two_reporters_is_taken(self):
        # a1 (s0 .5) and a4 (s1 .8) report the same fact: its degree is .8
        self.assertEqual(self.scores([A1, A4])[key(POS, R0_01)], 0.8)

    def test_a_not_computed_unit_gives_no_initial_fact(self):
        from tesaron.enums import ComputationalStatus

        units = class_units(status=ComputationalStatus.NOT_COMPUTED)
        init = ISC.initial_degrees(units, [A1], self.SUPPORT, VKEYS)
        self.assertEqual(init, {key(POS, R0_01): 0.5})

    def test_it_agrees_with_the_production_scorer(self):
        sup = {"s0": 0.5, "s1": 0.8}
        prod = evaluate_pass(class_units(), [A1, A2, A3], {"L": sup}, RULES, VOCAB)["L"]
        mine = self.scores([A1, A2, A3])
        self.assertEqual({IU.key_of_claim(c): v for c, v in prod.items()}, mine)

    def test_compare_pass_flags_a_wrong_score_a_changed_claim_set_and_a_zero_score(self):
        sup = {"s0": 0.5, "s1": 0.8}
        prod = evaluate_pass(class_units(), [A1, A2, A3], {"L": sup, "E": {"s0": 0.6, "s1": 0.6}}, RULES, VOCAB)
        arms = {"L": sup, "E": {"s0": 0.6, "s1": 0.6}}
        self.assertEqual(IU.compare_pass(class_units(), [A1, A2, A3], arms, prod, RULES, VOCAB), [])
        bad = {arm: dict(sc) for arm, sc in prod.items()}
        some = next(iter(bad["L"]))
        bad["L"][some] = bad["L"][some] * 0.99
        self.assertTrue(any("score(s) differ" in p for p in IU.compare_pass(class_units(), [A1, A2, A3], arms, bad, RULES, VOCAB)))
        dropped = {arm: dict(sc) for arm, sc in prod.items()}
        del dropped["E"][some]
        self.assertTrue(IU.compare_pass(class_units(), [A1, A2, A3], arms, dropped, RULES, VOCAB))
        # test (1) of R1-5: an arm with a zero degree gives a smaller universe than the others
        zero_arms = {"L": sup, "E": {"s0": 0.0, "s1": 0.0}}
        problems = IU.compare_pass(class_units(), [A1, A2, A3], zero_arms, prod, RULES, VOCAB)
        self.assertTrue(any("test (1)" in p for p in problems))


class GroupTests(unittest.TestCase):
    def test_the_groups_by_hand(self):
        universe = {key(POS, R0_01), key(POS, R0_10), key(POS, R1_01), key(POS, R1_10), key(NEG, R1_01), key(NEG, R1_10),
                    key(POS, C0_E0), key(POS, C0_E1)}
        groups = IG.assign(universe, class_units(), [A1, A2, A3])
        self.assertEqual({k for k, g in groups.items() if g == "OC"}, {key(POS, C0_E0), key(POS, C0_E1)})
        self.assertEqual({k for k, g in groups.items() if g == "OR"}, {key(POS, R0_01), key(POS, R0_10), key(POS, R1_01)})
        self.assertEqual({k for k, g in groups.items() if g == "D"}, {key(POS, R1_10), key(NEG, R1_01), key(NEG, R1_10)})

    def test_a_negative_class_claim_and_an_opposite_polarity_report_are_d(self):
        # a report with NEG polarity on r0(e0,e1) makes (NEG, r0(e0,e1)) OR but never (POS, r0(e0,e1))
        neg_report = A1.__class__("a9", "s0", R0_01, NEG)
        groups = IG.assign({key(POS, R0_01), key(NEG, R0_01), key(NEG, C0_E0)}, class_units(), [neg_report])
        self.assertEqual(groups, {key(POS, R0_01): "D", key(NEG, R0_01): "OR", key(NEG, C0_E0): "D"})

    def test_a_class_atom_without_an_observed_unit_is_d(self):
        from tesaron.enums import ComputationalStatus

        units = class_units(status=ComputationalStatus.NOT_COMPUTED)
        self.assertEqual(IG.assign({key(POS, C0_E0)}, units, []), {key(POS, C0_E0): "D"})

    def test_every_claim_belongs_to_exactly_one_group(self):
        for fact in ({key(POS, C0_E0)}, {key(NEG, R1_10)}, {key(POS, R0_01)}):
            (f,) = fact
            self.assertEqual(len(IG.memberships(f, class_units(), [A1])), 1)

    def test_it_agrees_with_the_production_groups_and_flags_a_difference(self):
        prod_scores = evaluate_pass(class_units(), [A1, A2, A3], {"L": {"s0": 0.5, "s1": 0.8}}, RULES, VOCAB)["L"]
        prod_groups = assign_groups(frozenset(prod_scores), class_units(), [A1, A2, A3])
        universe = {IU.key_of_claim(c) for c in prod_scores}
        self.assertEqual(IG.compare_pass({"L": universe, "E": universe}, prod_groups, class_units(), [A1, A2, A3]), [])
        wrong = dict(prod_groups)
        victim = next(c for c, g in wrong.items() if g == "D")
        wrong[victim] = "OR"
        self.assertTrue(IG.compare_pass({"L": universe}, wrong, class_units(), [A1, A2, A3]))


class FoldTests(unittest.TestCase):
    # six relation atoms sorted: r0(e0,e1) r0(e1,e0) r1(e0,e1) r1(e1,e0) r2(e0,e1) r2(e1,e0); PCG64(5).permutation(6) =
    # [1, 4, 2, 3, 5, 0] (tabulated), so position j holds atom perm[j] with fold j mod 4:
    # atom1 -> 0, atom4 -> 1, atom2 -> 2, atom3 -> 3, atom5 -> 0, atom0 -> 1
    EXPECTED = {("r0", ("e0", "e1")): 1, ("r0", ("e1", "e0")): 0, ("r1", ("e0", "e1")): 2, ("r1", ("e1", "e0")): 3,
                ("r2", ("e0", "e1")): 1, ("r2", ("e1", "e0")): 0}

    def test_the_assignment_by_hand_from_the_tabulated_permutation(self):
        self.assertEqual(IF.assignment(VOCAB, 5, 4), self.EXPECTED)
        self.assertEqual(IF.balance_problems(self.EXPECTED, 4), [])  # sizes 2, 2, 1, 1

    def test_class_atoms_are_excluded_and_the_vocabulary_order_does_not_matter(self):
        self.assertEqual(len(IF.assignment(VOCAB, 5, 4)), 6)
        self.assertEqual(IF.assignment(sorted(VOCAB, reverse=True), 5, 4), self.EXPECTED)

    def test_the_comparison_with_the_production_split(self):
        from audit.v06.folds import fold_reports_balanced, split_relation_atoms_balanced

        reports = [A1, A2, A3, A4]
        assign = split_relation_atoms_balanced(VOCAB, 5, 4)
        parts = fold_reports_balanced(reports, assign, 4)
        trains = [tuple(r for r in reports if assign[r.atom] != f) for f in range(4)]
        self.assertEqual(IF.compare(assign, parts, trains, VOCAB, reports, 5, 4), [])
        # a1 and a4 report the same atom: they land in the same fold, whatever their source
        self.assertEqual([sorted(r.row_id for r in p) for p in parts], [["a2"], ["a1", "a4"], ["a3"], []])
        bad = dict(assign)
        bad[R1_10] = 0
        self.assertTrue(IF.compare(bad, parts, trains, VOCAB, reports, 5, 4))
        self.assertTrue(IF.compare(assign, (parts[1], parts[0], parts[2], parts[3]), trains, VOCAB, reports, 5, 4))

    def test_a_training_set_that_is_not_the_complement_of_the_fold_is_reported_with_its_fold(self):
        # 2026-12-23: the reviewers' leak puts the evaluated fold into the training set; a missing, doubled or foreign report is caught too
        from audit.v06.folds import fold_reports_balanced, split_relation_atoms_balanced

        reports = [A1, A2, A3, A4]
        assign = split_relation_atoms_balanced(VOCAB, 5, 4)
        parts = fold_reports_balanced(reports, assign, 4)  # fold 0: a2; fold 1: a1 and a4; fold 2: a3; fold 3: none
        trains = [tuple(r for r in reports if assign[r.atom] != f) for f in range(4)]
        self.assertEqual([[r.row_id for r in t] for t in trains], [["a1", "a3", "a4"], ["a2", "a3"], ["a1", "a2", "a4"], ["a1", "a2", "a3", "a4"]])
        order_free = [tuple(reversed(t)) for t in trains]
        self.assertEqual(IF.compare(assign, parts, order_free, VOCAB, reports, 5, 4), [])
        cases = {"the leak: the evaluated reports too": (1, tuple(reports)), "a report missing": (2, trains[2][1:]),
                 "a report twice": (3, trains[3] + (A1,)), "the evaluated instead of the others": (0, parts[0])}
        for name, (fold, wrong) in cases.items():
            bad = list(trains)
            bad[fold] = wrong
            got = IF.compare(assign, parts, bad, VOCAB, reports, 5, 4)
            self.assertEqual(got, [f"fold {fold}: the training reports are not exactly those of the other folds"], name)
        self.assertTrue(IF.compare(assign, parts, trains[:3], VOCAB, reports, 5, 4), "a pass without a training set")

    def test_imbalance_is_reported(self):
        self.assertTrue(IF.balance_problems({("r0", ("a", "b")): 0, ("r0", ("b", "a")): 0, ("r1", ("a", "b")): 0}, 4))


class AucTests(unittest.TestCase):
    def test_ties_across_and_within_classes_by_integer_counts(self):
        # correct 0.9 0.8, wrong 0.5 0.8: wins 3, ties 1 over 4 pairs -> (2 * 3 + 1) / 8
        self.assertEqual(IA.pair_counts([0.9, 0.8], [0.5, 0.8]), (3, 1, 4))
        self.assertEqual(IA.auc([0.9, 0.8], [0.5, 0.8]), Fr(7, 8))
        self.assertEqual(IA.auc([0.4, 0.4], [0.4, 0.4]), Fr(1, 2))  # everything tied
        self.assertEqual(IA.auc([0.1], [0.9]), Fr(0))
        self.assertIsNone(IA.auc([], [0.9]))
        self.assertIsNone(IA.auc([0.9], []))

    def test_the_fold_macro_the_world_value_and_the_undefined_cases(self):
        comps = {"OC": Fr(7, 8), "OR": Fr(3, 4), "D": Fr(0)}
        self.assertEqual(IA.macro(comps), Fr(13, 24))
        self.assertIsNone(IA.macro({"OC": Fr(1), "OR": None, "D": Fr(1)}))
        self.assertEqual(IA.world_value([Fr(13, 24), Fr(1, 2), Fr(1, 3), Fr(1)]), Fr(19, 32))
        with self.assertRaises(ValueError):
            IA.world_value([Fr(1, 2)] * 3)

    def test_t_by_hand_and_the_degenerate_cases(self):
        r = IA.t_statistic([Fr(3, 5), Fr(3, 5), Fr(7, 10), Fr(7, 10)])  # t^2 = 27
        self.assertEqual((r["mean"], r["variance"], r["degenerate"]), (Fr(13, 20), Fr(1, 300), False))
        self.assertAlmostEqual(r["t"], math.sqrt(27.0), places=12)
        self.assertEqual(IA.t_statistic([Fr(9, 20)] * 5)["t"], -math.inf)
        self.assertEqual(IA.t_statistic([Fr(11, 20)] * 5)["t"], math.inf)
        self.assertEqual(IA.t_statistic([Fr(1, 2)] * 5)["t"], 0.0)
        with self.assertRaises(ValueError):
            IA.t_statistic([Fr(1, 2)])


class MirrorTests(unittest.TestCase):
    def test_the_identity_on_a_hand_built_world_pair(self):
        from tests.test_v06_confirm_common import build_world

        worlds = [build_world([(Fr(1), Fr(3, 4), Fr(3, 4))] * 4), build_world([(Fr(3, 4), Fr(1, 2), Fr(1, 4))] * 4)]
        self.assertEqual(IM.check_worlds(worlds), [])
        self.assertEqual(IM.check_worlds([]), [])  # zero worlds: nothing to check

    def test_a_reversal_that_does_nothing_is_reported(self):
        from unittest import mock

        from tests.test_v06_confirm_common import build_world

        worlds = [build_world([(Fr(1), Fr(3, 4), Fr(3, 4))] * 4), build_world([(Fr(3, 4), Fr(1, 2), Fr(1, 4))] * 4)]
        self.assertEqual(IM.reverse({"a": 0.25}), {"a": Fr(3, 4)})
        with mock.patch.object(IM, "reverse", lambda scores: dict(scores)):
            problems = IM.check_worlds(worlds)
        self.assertTrue(any("not 1 - AUC" in p for p in problems))
        self.assertTrue(any("t statistic" in p for p in problems) or len(problems) > 0)

    def test_the_zero_variance_pairs(self):
        from tests.test_v06_confirm_common import build_world

        up = [build_world([(Fr(1), Fr(3, 4), Fr(3, 4))] * 4)] * 3  # world value 5/6 three times: t = +inf, reversed -inf
        self.assertEqual(IM.check_worlds(up), [])
        flat = [build_world([(Fr(1, 2), Fr(1, 2), Fr(1, 2))] * 4)] * 3  # value 1/2: t = 0 and reversed 0
        self.assertEqual(IM.check_worlds(flat), [])
        self.assertEqual(IA.t_statistic([Fr(5, 6)] * 3)["t"], math.inf)
        self.assertEqual(IA.t_statistic([Fr(1, 6)] * 3)["t"], -math.inf)


class SelectionTests(unittest.TestCase):
    """The boundary cases of Appendix A.9 for F8."""

    class A:
        def __init__(self, kind):
            self.generation_failed = kind == "G"
            self.valid = kind in "EI"
            ok = {"c1": "OC", "c2": "OC", "c3": "OR", "c4": "OR", "c5": "D", "c6": "D"}
            good = {"c1": True, "c2": False, "c3": True, "c4": False, "c5": True, "c6": False}
            bad = dict(good, c2=True)  # OC has no wrong claim in fold 0
            self.folds = [(ok, bad if kind == "I" and f == 0 else good) for f in range(4)] if self.valid else None

    def attempts(self, text):
        return [self.A(ch) for ch in text]

    def test_the_thirtieth_eligible_world_ends_the_run_exactly_there(self):
        # eligible at attempts 3, 7, ..., 19 (five) and 20..44 (twenty-five): the 30th eligible world is attempt 44, the last one made
        text = "GVIE" * 5 + "E" * 25
        res = ISEL.replay(self.attempts(text), 30, 64)
        self.assertEqual(len(res["selected"]), 30)
        self.assertEqual(res["selected"][-1], len(text) - 1)
        self.assertEqual(res["selected"][:6], [3, 7, 11, 15, 19, 20])
        self.assertEqual(res["status"][:4], ["generation_failed", "invalid", "ineligible", "eligible"])
        with self.assertRaises(ValueError):
            ISEL.replay(self.attempts(text + "E"), 30, 64)  # generation continued after the 30th eligible world

    def test_the_thirtieth_eligible_world_at_the_last_attempt(self):
        text = "I" * 34 + "E" * 30
        self.assertEqual(len(text), 64)
        res = ISEL.replay(self.attempts(text), 30, 64)
        self.assertEqual((len(res["selected"]), res["selected"][0], res["selected"][-1]), (30, 34, 63))

    def test_sixty_four_attempts_without_thirty_eligible_worlds(self):
        text = "E" * 29 + "I" * 35
        res = ISEL.replay(self.attempts(text), 30, 64)
        self.assertEqual(len(res["selected"]), 29)
        self.assertEqual(len(res["status"]), 64)
        with self.assertRaises(ValueError):
            ISEL.replay(self.attempts(text[:-1]), 30, 64)  # stopped at 63 with only 29 eligible: the run ended too early
        with self.assertRaises(ValueError):
            ISEL.replay(self.attempts(text + "E"), 30, 64)  # a 65th attempt

    def test_generation_failures_and_validity_rejections_count_against_the_maximum(self):
        text = "G" * 10 + "V" * 10 + "E" * 25 + "I" * 19  # 64 attempts, 25 eligible
        res = ISEL.replay(self.attempts(text), 30, 64)
        self.assertEqual(res["status"].count("generation_failed"), 10)
        self.assertEqual(res["status"].count("invalid"), 10)
        self.assertEqual(res["selected"], list(range(20, 45)))
        # the first 30 eligible in attempt order, never replacements
        text = "G" * 5 + "E" * 30
        self.assertEqual(ISEL.replay(self.attempts(text), 30, 64)["selected"], list(range(5, 35)))

    def test_eligibility_per_component_and_fold(self):
        good = self.A("E").folds
        self.assertEqual(ISEL.eligible(good), (True, []))
        self.assertEqual(ISEL.eligible(self.A("I").folds), (False, [(0, "OC")]))

    def test_the_comparison_flags_a_different_status_or_selection(self):
        text = "GIEEV" + "E" * 28
        atts = self.attempts(text)
        mine = ISEL.replay(atts, 30, 64)
        self.assertEqual(ISEL.compare(mine["status"], mine["selected"], atts, 30, 64), [])
        status = list(mine["status"])
        status[1] = "eligible"
        self.assertTrue(ISEL.compare(status, mine["selected"], atts, 30, 64))
        self.assertTrue(ISEL.compare(mine["status"], mine["selected"][1:], atts, 30, 64))


if __name__ == "__main__":
    unittest.main()
