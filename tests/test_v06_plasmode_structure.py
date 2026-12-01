"""The fixed real structure of a world (toy worlds with their own truth): the blame opportunity pool through the frozen estimator's
own supply count, the invariants c_s <= M_s and C <= M, eligibility, and the sealed columns that never reach a repr."""

import copy
import unittest
from unittest import mock

import numpy as np

from audit.v05.estimator import ALPHA_E, _evidence
from audit.v06.estimate import learn_support
from audit.v06.folds import split_relation_atoms_balanced
from audit.v06.plasmode import structure as ST
from audit.v06.plasmode.errors import PlasmodeError, WorldIneligible
from tests.test_v06_plasmode_common import LabelsOf, ToyWorld, eligible_seed, toy_struct, toy_world

SEED = eligible_seed()
STRUCT, TRUTH, INPUTS = toy_struct(SEED, split_seed=5)


class StructureTests(unittest.TestCase):
    def test_the_blame_pool_is_the_singly_supplied_training_reports_by_the_estimators_own_supply_count(self):
        assignment = split_relation_atoms_balanced(INPUTS.vocab, 5, 4)
        for f, fold in enumerate(STRUCT.folds):
            training = tuple(r for r in INPUTS.reports if assignment[r.atom] != f)
            supply, _ = _evidence(training, INPUTS.class_units, ALPHA_E)
            opp = [r for r in training if supply[(r.polarity, r.atom)] == 1]
            self.assertEqual(fold.opp_source.tolist(), [INPUTS.sources.index(r.source) for r in opp])  # by row id
            self.assertEqual(fold.M, len(opp))
            self.assertEqual(fold.M_s.tolist(), [sum(1 for r in opp if r.source == s) for s in INPUTS.sources])
            wrong = [not (TRUTH.truth(r.atom) if r.polarity.name == "POS" else not TRUTH.truth(r.atom)) for r in opp]
            self.assertEqual(fold.opp_wrong.tolist(), wrong)
            self.assertEqual(fold.W_s.tolist(), [sum(w for r, w in zip(opp, wrong) if r.source == s) for s in INPUTS.sources])
            _, rec = learn_support(training, INPUTS.class_units, INPUTS.rules, INPUTS.vocab, INPUTS.sources)
            self.assertEqual(fold.n_s.tolist(), [rec["sources"][s]["n_s"] for s in INPUTS.sources])
            self.assertEqual(fold.c_s.tolist(), [rec["sources"][s]["c_s"] for s in INPUTS.sources])

    def test_invariants(self):
        for fold in STRUCT.folds:
            self.assertTrue(np.all(fold.c_s <= fold.M_s))
            self.assertTrue(np.all(fold.M_s <= fold.n_s))
            self.assertTrue(np.all(fold.W_s <= fold.M_s))
            self.assertLessEqual(fold.C, fold.M)
            self.assertEqual(fold.opp_source.size, fold.opp_wrong.size)

    def test_components_partition_the_claims_and_labels_come_from_the_world(self):
        for fold in STRUCT.folds:
            rows = np.concatenate(fold.comp_rows)
            self.assertEqual(sorted(rows.tolist()), list(range(fold.compiled.n_claims)))
            for r, flags in zip(fold.comp_rows, fold.comp_correct):
                self.assertTrue(flags.any() and (~flags).any())  # eligible
                expect = [TRUTH.truth(fold.compiled.claims[k][1]) if fold.compiled.claims[k][0].name == "POS"
                          else not TRUTH.truth(fold.compiled.claims[k][1]) for k in r]
                self.assertEqual(flags.tolist(), expect)

    def test_class_typicalities_and_truth(self):
        self.assertEqual(len(STRUCT.class_atoms), len(INPUTS.class_units))
        self.assertEqual(STRUCT.typ_sorted.tolist(), sorted(u.mu_pos.value for u in INPUTS.class_units.values()))
        self.assertEqual(STRUCT.class_truth.tolist(), [TRUTH.truth(a) for a in STRUCT.class_atoms])

    def test_an_ineligible_world_stops_with_a_constant_message(self):
        truth, inputs = toy_world(SEED)
        all_true = ToyWorld(set(inputs.vocab))  # no wrong positive claim anywhere: some component lacks a wrong claim
        with self.assertRaises(WorldIneligible) as ctx:
            ST.build_world_struct(0, inputs, LabelsOf(all_true), 5)
        self.assertEqual(str(ctx.exception), "an evaluation fold lacks a correct or a wrong claim in a component")

    def test_an_implicated_report_outside_the_pool_fails_the_run(self):
        real = ST.learn_support

        def broken(*args):
            support, rec = real(*args)
            rec = copy.deepcopy(rec)
            first = next(iter(rec["sources"]))
            rec["sources"][first]["c_s"] = 10 ** 6
            return support, rec

        with mock.patch.object(ST, "learn_support", broken):
            with self.assertRaises(PlasmodeError):
                ST.build_world_struct(0, INPUTS, LabelsOf(TRUTH), 5)

    def test_the_sealed_columns_never_reach_a_repr(self):
        self.assertEqual(repr(STRUCT), "WorldStruct()")
        self.assertEqual(repr(STRUCT.folds[0]), "FoldStruct()")


class PairingStructureTests(unittest.TestCase):
    def test_the_pair_permutations_come_from_the_label_free_pairing(self):
        from audit.v06 import pairs as P
        from audit.v06.folds import fold_reports_balanced

        assignment = split_relation_atoms_balanced(INPUTS.vocab, 5, 4)
        folds = fold_reports_balanced(INPUTS.reports, assignment, 4)
        for f, fold in enumerate(STRUCT.folds):
            profile = P.access_profile(INPUTS.class_units, folds[f], INPUTS.rules, INPUTS.vocab, INPUTS.sources)
            pairing = P.pair_sources(fold.M_s.tolist(), fold.n_s.tolist(), profile["OC"], profile["OR"], profile["D"])
            expected = P.within_pair_permutations(pairing.matching, len(INPUTS.sources))
            self.assertTrue(np.array_equal(fold.pair_perms, expected))
            self.assertEqual(fold.pair_perms.shape, (4, 4))  # four toy sources: two pairs, 2^2 permutations
            self.assertEqual(fold.pair_perms[0].tolist(), [0, 1, 2, 3])  # the identity first

    def test_the_pairing_features_are_label_free(self):
        from audit.v06 import pairs as P

        assignment = split_relation_atoms_balanced(INPUTS.vocab, 5, 4)
        for f in range(4):
            training = tuple(r for r in INPUTS.reports if assignment[r.atom] != f)
            M = P.source_counts(P.opportunity_reports(training, INPUTS.class_units), INPUTS.sources)
            self.assertEqual(M, STRUCT.folds[f].M_s.tolist())  # M_s from the reporting structure alone
        import inspect

        for fn in (P.opportunity_reports, P.coverage_counts, P.r1_accessibility, P.access_profile, P.pair_sources):
            self.assertFalse([n for n in inspect.signature(fn).parameters if "label" in n or "truth" in n or "correct" in n])


if __name__ == "__main__":
    unittest.main()
