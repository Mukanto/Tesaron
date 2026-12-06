"""A8, A12 to A19 (PREREG_v0.6 section 3.1): the arms of an evaluation pass, relation units, the common universe and the groups, on
the tiny hand-worked world of tests/test_v06_indep_common.py and on the fold split of a real development vocabulary."""

import statistics
import unittest
from fractions import Fraction as Fr

import numpy as np

from audit.v06.confirm import arms as ARMS
from audit.v06.estimate import equal_c, learn_support
from audit.v06.folds import fold_reports_balanced, split_relation_atoms_balanced
from audit.v06.groups import assign_groups
from audit.v06.units import relation_units
from audit.v06.universe import InvariantViolation, common_universe, evaluate_pass
from tests.test_v06_common import dev_worlds
from tests.test_v06_indep_common import A1, A2, A3, A4, C0_E0, C0_E1, NEG, POS, R0_01, R0_10, R1_01, R1_10, RULES, SOURCES, VOCAB, class_units


class EqualArmTests(unittest.TestCase):
    def test_the_median_of_eight_values_is_the_mean_of_the_two_middle_values(self):
        values = [0.9, 0.1, 0.5, 0.3, 0.8, 0.2, 0.4, 0.6]  # sorted: .1 .2 .3 .4 .5 .6 .8 .9 -> (.4 + .5) / 2
        support = {f"s{k}": v for k, v in enumerate(values)}
        self.assertEqual(equal_c(support), (0.4 + 0.5) / 2)
        self.assertEqual(equal_c(support), statistics.median(values))
        self.assertEqual(sorted(values)[3:5], [0.4, 0.5])

    def test_the_median_is_neither_the_minimum_nor_the_maximum(self):
        support = {f"s{k}": v for k, v in enumerate([0.2, 0.2, 0.2, 0.4, 0.6, 0.9, 0.9, 0.9])}
        self.assertEqual(equal_c(support), 0.5)
        self.assertTrue(min(support.values()) < equal_c(support) < max(support.values()))


class FoldArmsTests(unittest.TestCase):
    def arms(self, **kw):
        return ARMS.build_fold_arms([A1, A2], [A3], class_units(), RULES, VOCAB, SOURCES, **kw)

    def test_the_learned_arm_is_the_s12_estimate_of_the_training_reports(self):
        # by hand (see test_v06_indep_core): training reports a1 (s0), a2 (s1): a1 implicated, d_s0 = 1/3, d_s1 = 2/3
        arms = self.arms()
        self.assertEqual(arms.supports["L"], {"s0": float(Fr(1, 3)), "s1": float(Fr(2, 3))})
        self.assertEqual(arms.record_L["sources"]["s0"], {"n_s": 1, "c_s": 1, "d_s": Fr(1, 3)})
        self.assertEqual(arms.record_L["implicated_row_ids"], ("a1",))

    def test_the_equal_arm_gives_every_source_the_median_of_the_learned_degrees(self):
        arms = self.arms()
        c = (float(Fr(1, 3)) + float(Fr(2, 3))) / 2  # median of two values = their mean
        self.assertEqual(arms.c, c)
        self.assertEqual(arms.supports["E"], {"s0": c, "s1": c})
        self.assertTrue(arms.c > 0)

    def test_the_in_sample_arm_uses_the_evaluation_fold_only(self):
        # evaluation reports [a3]: r1(e0,e1) with the class fact c0(e0) gives the conflict, a3 is its sole supplier -> implicated,
        # d_s1 = (1 - 1 + 1) / 3 = 1/3; s0 has no report: d_s0 = 1/2
        arms = self.arms()
        self.assertEqual(arms.supports["IN"], {"s0": 0.5, "s1": float(Fr(1, 3))})
        self.assertEqual(arms.record_IN["sources"]["s0"], {"n_s": 0, "c_s": 0, "d_s": Fr(1, 2)})
        self.assertEqual(arms.record_IN["implicated_row_ids"], ("a3",))
        direct, _ = learn_support([A3], class_units(), RULES, VOCAB, SOURCES)
        self.assertEqual(arms.supports["IN"], direct)

    def test_the_true_arm_is_present_only_when_a_support_is_given(self):
        self.assertEqual(sorted(self.arms().supports), ["E", "IN", "L"])
        arms = self.arms(true_support={"s0": 0.6, "s1": 0.9})
        self.assertEqual(sorted(arms.supports), ["E", "IN", "L", "TRUE"])
        self.assertEqual(arms.supports["TRUE"], {"s0": 0.6, "s1": 0.9})

    def test_the_learned_estimates_are_kept_in_source_order_for_the_later_sensitivity_arms(self):
        arms = self.arms()
        self.assertEqual(arms.estimates, (float(Fr(1, 3)), float(Fr(2, 3))))
        self.assertNotIn("E_min", arms.supports)
        self.assertNotIn("E_max", arms.supports)

    def test_every_degree_is_strictly_positive(self):
        arms = self.arms(true_support={"s0": 0.6, "s1": 0.9})
        for arm, sup in arms.supports.items():
            self.assertTrue(all(0.0 < v <= 1.0 for v in sup.values()), arm)

    def test_the_arms_score_the_same_universe(self):
        arms = self.arms(true_support={"s0": 0.6, "s1": 0.9})
        scores = evaluate_pass(class_units(), [A3], arms.supports, RULES, VOCAB)
        self.assertEqual(len({frozenset(sc) for sc in scores.values()}), 1)


class RelationUnitTests(unittest.TestCase):
    def test_a_two_reporter_atom_takes_the_larger_degree(self):
        units = relation_units([A1, A4], {"s0": 0.5, "s1": 0.8}, VOCAB)
        self.assertEqual(units[R0_01].mu_pos.value, 0.8)
        self.assertEqual(units[R0_01].mu_neg.value, 0.0)
        self.assertEqual(units[R0_01].provenance, ("a1", "a4"))
        swapped = relation_units([A1, A4], {"s0": 0.9, "s1": 0.8}, VOCAB)
        self.assertEqual(swapped[R0_01].mu_pos.value, 0.9)

    def test_the_two_polarities_are_independent_channels(self):
        neg = A1.__class__("a9", "s1", R0_01, NEG)
        unit = relation_units([A1, neg], {"s0": 0.5, "s1": 0.8}, VOCAB)[R0_01]
        self.assertEqual((unit.mu_pos.value, unit.mu_neg.value), (0.5, 0.8))

    def test_an_atom_without_a_report_has_no_unit(self):
        self.assertEqual(sorted(relation_units([A2], {"s0": 0.5, "s1": 0.8}, VOCAB)), [R0_10])


class UniverseTests(unittest.TestCase):
    def test_a_zero_or_out_of_range_degree_is_refused_before_scoring(self):
        for bad in (0.0, -0.1, 1.5, float("nan")):
            with self.assertRaises(ValueError):
                evaluate_pass(class_units(), [A1], {"L": {"s0": bad, "s1": 0.8}}, RULES, VOCAB)

    def test_differing_claim_sets_are_an_invariant_violation(self):
        with self.assertRaises(InvariantViolation):
            common_universe({"L": {"x": 0.5}, "E": {"x": 0.5, "y": 0.5}})
        with self.assertRaises(InvariantViolation):
            common_universe({"L": {"x": 0.0}})

    def test_the_groups_are_exclusive_and_do_not_change_with_the_degrees(self):
        low = evaluate_pass(class_units(), [A1, A2, A3], {"L": {"s0": 0.2, "s1": 0.3}}, RULES, VOCAB)["L"]
        high = evaluate_pass(class_units(), [A1, A2, A3], {"L": {"s0": 0.9, "s1": 0.95}}, RULES, VOCAB)["L"]
        self.assertEqual(set(low), set(high))
        g_low = assign_groups(frozenset(low), class_units(), [A1, A2, A3])
        g_high = assign_groups(frozenset(high), class_units(), [A1, A2, A3])
        self.assertEqual(g_low, g_high)
        self.assertEqual(sorted({g for g in g_low.values()}), ["D", "OC", "OR"])
        self.assertEqual(set(g_low), set(low))
        by_group = {g: {c for c, v in g_low.items() if v == g} for g in ("OC", "OR", "D")}
        self.assertEqual(by_group["OC"], {(POS, C0_E0), (POS, C0_E1)})
        self.assertEqual(by_group["OR"], {(POS, R0_01), (POS, R0_10), (POS, R1_01)})
        self.assertEqual(by_group["D"], {(POS, R1_10), (NEG, R1_01), (NEG, R1_10)})


class FoldSplitTests(unittest.TestCase):
    def test_the_split_of_a_real_vocabulary(self):
        i, _, _, _, inputs = dev_worlds(1, 1.0)[0]
        seed = 720000 + i
        assign = split_relation_atoms_balanced(inputs.vocab, seed, 4)
        atoms = sorted(a for a in inputs.vocab if not a.pred.startswith("c"))
        self.assertEqual(set(assign), set(atoms))
        sizes = [list(assign.values()).count(f) for f in range(4)]
        self.assertLessEqual(max(sizes) - min(sizes), 1)
        self.assertEqual(sum(sizes), len(atoms))
        perm = np.random.Generator(np.random.PCG64(seed)).permutation(len(atoms))  # exactly this call
        self.assertEqual(assign, {atoms[int(perm[j])]: j % 4 for j in range(len(atoms))})

    def test_the_assignment_does_not_depend_on_the_reports_and_keeps_an_atom_together(self):
        i, _, _, _, inputs = dev_worlds(1, 1.0)[0]
        a = split_relation_atoms_balanced(inputs.vocab, 720000 + i, 4)
        b = split_relation_atoms_balanced(inputs.vocab, 720000 + i, 4)
        self.assertEqual(a, b)
        parts = fold_reports_balanced(inputs.reports, a, 4)
        self.assertEqual(sum(len(p) for p in parts), len(inputs.reports))
        owner = {}
        for f, part in enumerate(parts):
            for r in part:
                self.assertEqual(owner.setdefault(r.atom, f), f)  # all reports of an atom, any polarity and source, in one fold
        self.assertNotEqual(a, split_relation_atoms_balanced(inputs.vocab, 720001 + i, 4))


if __name__ == "__main__":
    unittest.main()
