"""A45 (PREREG_v0.6 section 6.1, F6): the independent H3 estimator and the sign fixture.

1. The independent implementation (`audit.v06.indep.h3`, written again from section 3.3) reproduces the production implementation's
   key features, distances, chosen matching, 16 permutation AUCs and aggregate (exact fractions) on the hand-built fixture and on a
   real development world's truth-free record with synthetic labels; a perturbed production result is detected.
2. The sign fixture: Delta_identity > 0 and Delta_reverse < 0 with Delta_pi = AUC_pi - (1/16) sum_sigma AUC_sigma, the values worked
   out by hand (1/3 and -1/3).
These are implementation-correctness checks only; no label of a real world and no real AUC is used."""

import hashlib
import unittest
from dataclasses import replace
from fractions import Fraction

from audit.v06 import pairs as PAIRS
from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import h3 as H3
from audit.v06.confirm import h3_fixture as FX
from audit.v06.indep import h3 as IH
from audit.v06.indep.closure import fact_key
from tests.test_v06_confirm_desc_common import fixture_labels, fixture_record, hand_groups
from tests.test_v06_indep_common import real_record

F = Fraction


def plain(labels):
    return {fact_key(*c): bool(v) for c, v in labels.items()}


def synthetic_labels(claims):
    """A deterministic synthetic label per claim (a bit of a hash): no truth function."""
    return {c: bool(hashlib.sha256(repr(c).encode("utf-8")).digest()[0] & 1) for c in claims}


class RanksAndMatchingTests(unittest.TestCase):
    def test_average_ranks_and_z_by_hand(self):
        self.assertEqual(IH.average_ranks([5, 1, 5, 3]), [F(7, 2), F(1), F(7, 2), F(2)])  # 1 < 3 < 5 = 5: ranks 1, 2, 3.5, 3.5
        self.assertEqual(IH.z_ranks([5, 1, 5, 3]), [F(5, 6), F(0), F(5, 6), F(1, 3)])  # (rank - 1) / (n - 1)
        self.assertEqual(IH.z_ranks([2, 2, 2, 2]), [F(1, 2)] * 4)  # a constant variable gives 1/2 to all

    def test_the_matchings_in_canonical_order(self):
        m = IH.matchings(8)
        self.assertEqual(len(m), 105)
        self.assertEqual(m[0], ((0, 1), (2, 3), (4, 5), (6, 7)))
        self.assertEqual(m[1], ((0, 1), (2, 3), (4, 6), (5, 7)))
        self.assertEqual(m[2], ((0, 1), (2, 3), (4, 7), (5, 6)))
        self.assertEqual(m[-1], ((0, 7), (1, 6), (2, 5), (3, 4)))
        self.assertEqual(IH.matchings(4), [((0, 1), (2, 3)), ((0, 2), (1, 3)), ((0, 3), (1, 2))])
        self.assertEqual(list(PAIRS.matchings(8)), m)

    def test_the_best_matching_of_four_sources_by_hand(self):
        # M = n = (1, 1, 5, 5), the rest constant: z_M = z_n = (1/6, 1/6, 5/6, 5/6); d(0,1) = 0, d(0,2) = 1/4 * 2/3 + 1/4 * 2/3 = 1/3
        feats = {"M": [1, 1, 5, 5], "n": [1, 1, 5, 5], "rOC": [0] * 4, "kOR": [0] * 4, "kD": [0] * 4}
        best = IH.best_matching(feats)
        self.assertEqual(best["matching"], ((0, 1), (2, 3)))
        self.assertEqual((best["total"], best["second"], best["count"]), (F(0), F(2, 3), 3))
        self.assertEqual(best["distances"], [F(0), F(0)])
        mine = PAIRS.pair_sources(feats["M"], feats["n"], feats["rOC"], feats["kOR"], feats["kD"])
        self.assertEqual((mine.matching, mine.total, mine.second), (best["matching"], best["total"], best["second"]))

    def test_the_first_minimal_matching_wins_a_tie(self):
        feats = {k: [7] * 4 for k in IH.FEATURE_NAMES}
        self.assertEqual(IH.best_matching(feats)["matching"], ((0, 1), (2, 3)))
        # (0,3),(1,2) and (0,2),(1,3) tie with each other at a higher total; the first of the minimum is still ((0,1),(2,3))
        feats = {"M": [0, 3, 3, 0], "n": [0, 3, 3, 0], "rOC": [0] * 4, "kOR": [0] * 4, "kD": [0] * 4}
        self.assertEqual(IH.best_matching(feats)["matching"], ((0, 3), (1, 2)))  # the unique minimum

    def test_the_permutation_choices_identity_first_never_merged(self):
        perms = IH.permutation_choices(((0, 1), (2, 3)), 4)
        self.assertEqual(perms, [[0, 1, 2, 3], [1, 0, 2, 3], [0, 1, 3, 2], [1, 0, 3, 2]])
        self.assertEqual(len(IH.permutation_choices(((0, 1), (2, 3), (4, 5), (6, 7)), 8)), 16)
        self.assertEqual(IH.permuted_degrees({"a": 1, "b": 2, "c": 3, "d": 4}, "abcd", [1, 0, 3, 2]), {"a": 2, "b": 1, "c": 4, "d": 3})


class FixtureTests(unittest.TestCase):
    def estimate(self):
        fx = FX.build()
        mine = IH.fold_estimate(fx.train_reports, fx.eval_reports, fx.class_units, fx.rules, fx.vocab, fx.sources, fx.degrees,
                                plain({c: fx.label(c) for c in hand_groups(fx)}), matching=fx.matching)
        return fx, mine

    def test_the_sixteen_aucs_equal_the_hand_formula(self):
        _, mine = self.estimate()
        for c in range(16):
            u = 4 - bin(c).count("1")
            self.assertEqual(mine["perm_macros"][c], F(1 + u, 6), c)
        self.assertEqual(mine["S_macro"], F(1, 2))

    def test_the_sign_fixture_identity_positive_and_all_reversed_negative(self):
        _, mine = self.estimate()
        sign = IH.sign_check(mine["perm_macros"])
        self.assertGreater(sign["identity"], 0)
        self.assertLess(sign["reverse"], 0)
        self.assertEqual((sign["identity"], sign["reverse"]), (F(1, 3), F(-1, 3)))  # 5/6 - 1/2 and 1/6 - 1/2, by hand

    def test_the_production_estimator_agrees_on_the_fixture_and_the_check_function_passes(self):
        fx, mine = self.estimate()
        theirs = H3.world_h3(fixture_record(fx), fixture_labels(fx)).folds[0]
        self.assertEqual(IH.compare_fold(IH.fold_estimate(fx.train_reports, fx.eval_reports, fx.class_units, fx.rules, fx.vocab,
                                                          fx.sources, fx.degrees, plain(fixture_labels(fx)[0])), theirs, "fold 0"), [])
        self.assertEqual(FID.f6_fixture(), [])
        self.assertEqual(FID.result("F6", FID.f6_fixture()).ok, True)

    def test_a_production_result_that_differs_is_detected_in_every_part(self):
        fx = FX.build()
        record, labels = fixture_record(fx), fixture_labels(fx)
        world = H3.world_h3(record, labels)
        fold = world.folds[0]
        mine = IH.fold_estimate(fx.train_reports, fx.eval_reports, fx.class_units, fx.rules, fx.vocab, fx.sources, fx.degrees,
                                plain(labels[0]))
        self.assertEqual(IH.compare_fold(mine, fold, "fold 0"), [])
        wrong_macros = tuple(fold.perm_macros[1:]) + (fold.perm_macros[0],)
        bad = {
            "feature": replace(fold, features={**fold.features, "kOR": [1] * 7 + [2]}),
            "matching": replace(fold, matching=((0, 2), (1, 3), (4, 5), (6, 7))),
            "distances": replace(fold, pair_distances=(F(1),) + tuple(fold.pair_distances[1:])),
            "totals": replace(fold, second_distance=F(1)),
            "macros": replace(fold, perm_macros=wrong_macros),
            "components": replace(fold, perm_components=tuple(fold.perm_components[1:]) + (fold.perm_components[0],)),
            "aggregate": replace(fold, s_macro=F(1, 3)),
            "aggregate components": replace(fold, s_components={**fold.s_components, "OR": F(1, 3)}),
        }
        for name, production in bad.items():
            self.assertTrue(IH.compare_fold(mine, production, "fold 0"), name)

    def test_the_world_check_compares_with_the_labels_it_is_given(self):
        record, labels = fixture_record(), fixture_labels()
        world = H3.world_h3(record, labels)
        self.assertEqual(FID.f6_world(world, record, labels), [])
        flipped = tuple({c: (not v) if c[1].pred == "r0" and c[1].args == ("e0", "e1") else v for c, v in fold.items()} for fold in labels)
        problems = FID.f6_world(world, record, flipped)
        self.assertTrue(problems)
        self.assertTrue(all("fold " in p for p in problems))
        self.assertEqual(FID.result("F6", problems).ok, False)


class RealWorldTests(unittest.TestCase):
    """One real development world's truth-free record (cached), synthetic labels; production against the independent estimator."""

    @classmethod
    def setUpClass(cls):
        _, cls.record = real_record()
        cls.labels = tuple(synthetic_labels(fr.universe) for fr in cls.record.folds)

    def test_the_independent_estimator_reproduces_the_production_h3_on_a_real_world(self):
        # the labels need not make the world eligible: the H3 arithmetic is defined whenever every component has both classes;
        # take the folds' labels as they are and skip a world whose component is undefined
        try:
            world = H3.world_h3(self.record, self.labels)
        except ValueError:
            self.skipTest("a component is undefined under these synthetic labels")
        self.assertEqual(FID.f6_world(world, self.record, self.labels), [])
        for fr, fold in zip(self.record.folds, world.folds):
            self.assertEqual(len(fold.perm_macros), 16)
            self.assertEqual(fold.matching, tuple(fold.matching))
            self.assertEqual(len(fold.matching), 4)
            self.assertEqual(sorted(s for pair in fold.matching for s in pair), list(range(8)))


if __name__ == "__main__":
    unittest.main()
