"""A40 to A44, A46 (PREREG_v0.6 section 6.1): the glue that runs F1 to F5 and F7 against production records. The baseline is one real
development world's truth-free record (no label anywhere); every control is also shown to fail when the production side is
tampered with, so that a pass is not an artefact of the comparison being blind."""

import copy
import math
import unittest
from dataclasses import replace
from fractions import Fraction as Fr
from unittest import mock

from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import mirror as MIRROR
from audit.v06.confirm import primary as PRIMARY
from audit.v06.confirm.h1 import H1Result, h1_test
from audit.v06.confirm.pipeline import FoldRecord
from audit.v06.ttest import t_crit_95
from tests.test_v06_confirm_common import build_world, claim_key
from tests.test_v06_indep_common import real_record

THREE_Q = Fr(3, 4)


class RealWorldBaselineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.i, cls.record = real_record()
        cls.one = replace(cls.record, folds=cls.record.folds[:1])  # one fold keeps the brute-force tampering tests fast

    def test_every_truth_free_control_passes_on_the_real_world(self):
        results = FID.run_f1_f4(self.record)
        self.assertEqual([r.code for r in results], ["F1", "F2", "F3", "F4"])
        self.assertTrue(all(r.ok for r in results), [(r.code, r.detail) for r in results])

    def test_the_world_has_four_folds_four_core_arms_and_a_common_universe(self):
        self.assertEqual(len(self.record.folds), 4)
        for fr in self.record.folds:
            self.assertEqual(sorted(fr.scores), ["E", "IN", "L"])
            self.assertEqual({frozenset(sc) for sc in fr.scores.values()}, {frozenset(fr.universe)})
            self.assertEqual(set(fr.groups), set(fr.universe))
            self.assertTrue(all(v > 0 for sc in fr.scores.values() for v in sc.values()))

    def test_f1_fails_for_a_changed_assignment_and_for_a_changed_partition(self):
        bad = dict(self.record.assignment)
        a1, a2 = [a for a in bad if bad[a] == 0][0], [a for a in bad if bad[a] == 1][0]
        bad[a1], bad[a2] = 1, 0
        self.assertTrue(FID.f1(replace(self.record, assignment=bad)))
        swapped = (self.record.folds[1], self.record.folds[0], *self.record.folds[2:])
        self.assertTrue(FID.f1(replace(self.record, folds=swapped)))
        self.assertEqual(FID.f1(self.record), [])

    def test_f1_fails_for_the_leak_of_the_evaluated_fold_into_the_training_set(self):
        # the reviewers' leak (2026-12-23): trained on all reports, a pass learns from the reports it is evaluated on. F2 to F4 take the
        # training reports from the record, so only F1 can see it, and it stops the world's controls there
        fr = self.record.folds[2]
        leak = replace(fr, train_reports=tuple(self.record.inputs.reports))
        record = replace(self.record, folds=(*self.record.folds[:2], leak, self.record.folds[3]))
        self.assertEqual(FID.f1(record), ["fold 2: the training reports are not exactly those of the other folds"])
        results = FID.run_f1_f4(record)
        self.assertEqual([(r.code, r.ok, r.fold) for r in results], [("F1", False, 2)])

    def tampered(self, mutate):
        fr = self.one.folds[0]
        arms = replace(fr.arms, record_L=copy.deepcopy(fr.arms.record_L), record_IN=copy.deepcopy(fr.arms.record_IN))
        mutate(arms)
        return replace(self.one, folds=(replace(fr, arms=arms),))

    def test_f2_fails_for_a_changed_count_degree_or_implicated_row(self):
        self.assertEqual(FID.f2(self.one), [])
        source = sorted(self.one.folds[0].arms.record_L["sources"])[0]
        bump = lambda a: a.record_L["sources"][source].update(c_s=a.record_L["sources"][source]["c_s"] + 1)
        self.assertTrue(FID.f2(self.tampered(bump)))
        change_d = lambda a: a.record_L["sources"][source].update(d_s=Fr(1, 7))
        self.assertTrue(FID.f2(self.tampered(change_d)))
        drop_row = lambda a: a.record_L.update(implicated_row_ids=a.record_L["implicated_row_ids"][1:])
        self.assertTrue(FID.f2(self.tampered(drop_row)))
        in_sample = lambda a: a.record_IN["sources"][source].update(n_s=a.record_IN["sources"][source]["n_s"] + 1)
        self.assertTrue(FID.f2(self.tampered(in_sample)))

    def test_f2_fails_for_a_changed_opportunity_count(self):
        with mock.patch.object(FID.PAIRS, "source_counts", lambda reports, sources: [0] * len(sources)):
            self.assertTrue(any("M_s" in p for p in FID.f2(self.one)))

    def test_f3_fails_for_a_changed_score_or_claim_and_f4_for_a_changed_group(self):
        self.assertEqual(FID.f3_f4(self.one), ([], []))
        fr = self.one.folds[0]
        victim = fr.universe[3]
        scores = {arm: dict(sc) for arm, sc in fr.scores.items()}
        scores["E"][victim] = scores["E"][victim] * 0.5
        p3, p4 = FID.f3_f4(replace(self.one, folds=(replace(fr, scores=scores),)))
        self.assertTrue(p3)
        self.assertEqual(p4, [])
        missing = {arm: {c: v for c, v in sc.items() if c != victim} for arm, sc in fr.scores.items()}
        self.assertTrue(FID.f3_f4(replace(self.one, folds=(replace(fr, scores=missing),)))[0])
        groups = dict(fr.groups)
        other = {"OC": "OR", "OR": "D", "D": "OC"}
        groups[victim] = other[groups[victim]]
        p3, p4 = FID.f3_f4(replace(self.one, folds=(replace(fr, groups=groups),)))
        self.assertEqual(p3, [])
        self.assertTrue(p4)

    def test_f3_fails_for_a_changed_support_of_an_arm(self):
        fr = self.one.folds[0]
        supports = {arm: dict(sup) for arm, sup in fr.arms.supports.items()}
        s = sorted(supports["L"])[0]
        supports["L"][s] = supports["L"][s] / 2
        arms = replace(fr.arms, supports=supports)
        self.assertTrue(FID.f3_f4(replace(self.one, folds=(replace(fr, arms=arms),)))[0])


class F5F7Tests(unittest.TestCase):
    def worlds(self):
        aucs = [
            [(Fr(1), THREE_Q, THREE_Q)] * 4,
            [(Fr(1), THREE_Q, Fr(1))] * 2 + [(THREE_Q, THREE_Q, THREE_Q)] * 2,
            [(Fr(1, 2), THREE_Q, Fr(1))] * 4,
            [(THREE_Q, Fr(1, 4), Fr(1, 2)), (Fr(1), Fr(1, 2), Fr(1, 4)), (Fr(0), THREE_Q, Fr(1, 2)), (Fr(1, 2), Fr(1, 2), Fr(1, 2))],
        ]
        return [build_world(w, key=claim_key) for w in aucs]

    def production(self, worlds):
        prod = PRIMARY._production_values(worlds)
        return {**prod, "h1": h1_test(prod["values"], crit=t_crit_95(len(prod["values"]) - 1))}  # not the protocol's N = 30

    def test_f5_passes_on_hand_built_worlds_and_the_values_are_the_hand_values(self):
        worlds = self.worlds()
        prod = self.production(worlds)
        self.assertEqual(prod["values"][0], Fr(5, 6))
        self.assertEqual(prod["values"][2], THREE_Q)
        self.assertEqual(FID.f5(worlds, prod), [])

    def test_f5_fails_for_a_changed_component_macro_value_or_t(self):
        worlds = self.worlds()
        prod = self.production(worlds)
        bad = copy.deepcopy(prod)
        bad["components"][1][0]["OC"] = Fr(1, 3)
        self.assertTrue(FID.f5(worlds, bad))
        bad = copy.deepcopy(prod)
        bad["macros"][2][3] = Fr(9, 10)
        self.assertTrue(any("macro" in p for p in FID.f5(worlds, bad)))
        bad = copy.deepcopy(prod)
        bad["values"][3] = bad["values"][3] + Fr(1, 100)
        self.assertTrue(any("world value" in p for p in FID.f5(worlds, bad)))
        h = prod["h1"]
        for delta, flagged in ((5e-13, False), (5e-12, True)):  # t is compared to 1e-12
            moved = H1Result(h.n, h.df, h.mean, h.variance, h.t + delta, h.p, h.crit, h.reject, h.degenerate)
            self.assertEqual(bool(FID.f5(worlds, {**prod, "h1": moved})), flagged, delta)
        wrong_mean = H1Result(h.n, h.df, h.mean + Fr(1, 10 ** 9), h.variance, h.t, h.p, h.crit, h.reject, h.degenerate)
        self.assertTrue(FID.f5(worlds, {**prod, "h1": wrong_mean}))

    def test_f5_handles_a_degenerate_statistic(self):
        worlds = [build_world([(Fr(1), THREE_Q, THREE_Q)] * 4, key=claim_key) for _ in range(3)]
        prod = self.production(worlds)
        self.assertEqual((prod["h1"].t, prod["h1"].degenerate), (math.inf, True))
        self.assertEqual(FID.f5(worlds, prod), [])

    def test_f7_passes_and_fails(self):
        worlds = self.worlds()
        res = MIRROR.check(worlds)
        self.assertEqual(FID.f7(worlds, res), [])
        self.assertTrue(FID.f7(worlds, MIRROR.MirrorResult(MIRROR.FAIL, ("x",), res.rev_values)))
        self.assertTrue(FID.f7(worlds, MIRROR.MirrorResult(MIRROR.PASS, (), tuple(v + Fr(1, 1000) for v in res.rev_values))))
        self.assertEqual(FID.f7([], MIRROR.check([])), [])  # zero worlds: not evaluable, not a failure
        partial = MIRROR.check(worlds[:1], with_t=False)
        self.assertEqual(FID.f7(worlds[:1], partial, with_t=False), [])


if __name__ == "__main__":
    unittest.main()
