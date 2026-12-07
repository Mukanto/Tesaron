"""A27 to A29 (PREREG_v0.6 section 3.3, A.9): the H3 key, the 16 within-pair permutations, the S arm and Delta_H3, descriptive.

Every expected value below is computed by hand: the hand-built fold of `audit.v06.confirm.h3_fixture` (AUC = (1 + u) / 6 per choice,
u = the number of unswapped pairs), a two-source world whose key was worked out on paper, and hand-built summaries. No label of a
real world, no real AUC."""

import ast
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

from audit.v06 import pairs as PAIRS
from audit.v06.confirm import h3 as H3
from audit.v06.confirm import h3_fixture as FX
from audit.v06.groups import GROUPS
from tesaron.atoms import Atom, build_vocabulary
from tesaron.decoder.datalog import Literal, Rule
from tesaron.degrees import Membership
from tesaron.enums import Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.worlds.generator import ReportRow
from tests.test_v06_confirm_desc_common import fixture_labels, fixture_record, hand_groups

POS = Channel.POS
F = Fraction


def fixture_estimate(degrees=None, matching=None):
    fx = FX.build()
    support = degrees or fx.degrees
    from audit.v06.universe import evaluate_pass

    scores = evaluate_pass(fx.class_units, fx.eval_reports, {"L": support}, fx.rules, fx.vocab)["L"]
    groups = hand_groups(fx)
    labels = {c: fx.label(c) for c in groups}
    return fx, H3.fold_estimate(fx.train_reports, fx.eval_reports, fx.class_units, fx.rules, fx.vocab, fx.sources, support, groups,
                                labels, matching=matching or fx.matching, l_scores=scores)


class SixteenPermutationTests(unittest.TestCase):
    def test_the_sixteen_macro_aucs_equal_the_hand_formula_with_the_identity_first(self):
        _, fold = fixture_estimate()
        self.assertEqual(len(fold.perm_macros), 16)
        for c in range(16):
            u = 4 - bin(c).count("1")  # the pairs left unswapped
            self.assertEqual(fold.perm_macros[c], F(1 + u, 6), c)
            self.assertEqual(fold.perm_components[c], {"OC": F(1, 2), "OR": F(u, 4), "D": F(u, 4)}, c)
        self.assertEqual(fold.perm_macros[0], F(5, 6))  # the identity is first
        self.assertEqual(fold.perm_macros[15], F(1, 6))  # all four pairs reversed

    def test_the_aggregate_is_the_exact_mean_of_the_sixteen_never_one_auc_of_averaged_degrees(self):
        _, fold = fixture_estimate()
        self.assertEqual(fold.s_macro, F(1, 2))  # the mean of u over the 16 choices is 2: (1 + 2) / 6
        self.assertEqual(fold.s_macro, sum(fold.perm_macros, F(0)) / 16)
        self.assertEqual(fold.s_components, {"OC": F(1, 2), "OR": F(1, 2), "D": F(1, 2)})
        self.assertEqual(len(set(fold.perm_macros)), 5)  # u = 0 .. 4: the sixteen values are not one value
        self.assertEqual(fold.l_macro, F(5, 6))  # L itself is the identity assignment
        self.assertEqual(fold.l_components, {"OC": F(1, 2), "OR": F(1), "D": F(1)})

    def test_each_permutation_is_applied_to_the_whole_fold_and_the_claims_are_scored_again(self):
        fx = FX.build()
        perms = PAIRS.within_pair_permutations(fx.matching, 8)
        scores = H3.permutation_scores(fx.class_units, fx.eval_reports, fx.rules, fx.vocab, fx.degrees, fx.sources, perms)
        self.assertEqual(len(scores), 16)
        claim_or = (POS, Atom("r0", ("e0", "e1")))  # reported by s0
        claim_d = (POS, Atom("r1", ("e0", "e1")))  # derived from s0's report
        claim_oc = (POS, Atom("c0", ("e0",)))
        self.assertEqual((scores[0][claim_or], scores[0][claim_d], scores[0][claim_oc]), (0.9, 0.9, 0.9))
        # choice 1 swaps pair 0 = (s0, s1): s0 receives s1's degree 0.3, in the OR claim AND in the D claim derived from it
        self.assertEqual((scores[1][claim_or], scores[1][claim_d], scores[1][claim_oc]), (0.3, 0.3, 0.9))
        # choice 2 swaps pair 1 only: s0's claims keep 0.9
        self.assertEqual((scores[2][claim_or], scores[2][claim_d]), (0.9, 0.9))
        for sc in scores:  # the same universe in every permutation, every score above 0
            self.assertEqual(set(sc), set(scores[0]))
            self.assertTrue(all(v > 0 for v in sc.values()))

    def test_permuted_supports_by_hand(self):
        sources = ("a", "b", "c", "d")
        support = {"a": 0.1, "b": 0.2, "c": 0.3, "d": 0.4}
        perms = PAIRS.within_pair_permutations(((0, 1), (2, 3)), 4)
        got = H3.permuted_supports(support, sources, perms)
        self.assertEqual(got[0], support)
        self.assertEqual(got[1], {"a": 0.2, "b": 0.1, "c": 0.3, "d": 0.4})
        self.assertEqual(got[2], {"a": 0.1, "b": 0.2, "c": 0.4, "d": 0.3})
        self.assertEqual(got[3], {"a": 0.2, "b": 0.1, "c": 0.4, "d": 0.3})

    def test_equal_degree_vectors_are_never_merged(self):
        fx = FX.build()
        flat = {s: 0.6 for s in fx.sources}
        _, fold = fixture_estimate(degrees=flat)
        self.assertEqual(len(fold.perm_macros), 16)  # sixteen assignments over source identities, all identical here
        self.assertEqual(set(fold.perm_macros), {F(1, 2)})
        self.assertEqual(fold.s_macro, F(1, 2))

    def test_swapping_two_sources_with_the_same_degree_changes_nothing(self):
        fx = FX.build()
        degrees = dict(fx.degrees)
        degrees["s1"] = degrees["s0"]  # pair 0 now holds two equal degrees
        _, fold = fixture_estimate(degrees=degrees)
        for c in range(0, 16, 2):  # choice c and c + 1 differ only in the swap of pair 0
            self.assertEqual(fold.perm_macros[c], fold.perm_macros[c + 1], c)


class KeyTests(unittest.TestCase):
    def test_the_key_of_a_two_source_world_by_hand(self):
        """Entities e0, e1; R1: c0(Y) <- r0(X, Y) and c0(X). Training: t1 s0 r0(e1,e0), t2 s0 r1(e0,e1), t3 s1 r0(e1,e0). Facts:
        (r0(e1,e0)) is given by t1 and t3 (supply 2), r1(e0,e1) by t2 alone, c0(e0) is a class fact (mu+ 0.9 >= 0.7).
        M = [1, 0] (t2 only), n = [2, 1]. Evaluation: a1 s0 r0(e0,e1), a2 s1 r1(e0,e1). The claims c0(e0), c0(e1) (OC), r0(e0,e1),
        r1(e0,e1) (OR). Lowering s0 to 0.5 drops r0(e0,e1) only (c0(e1) is its own class fact at 1): k_OR = [1, 1], k_D = [0, 0];
        c0(e1) has an R1 path through r0(e0,e1), reported by s0 alone: r_OC = [1, 0]."""
        vocab = build_vocabulary(("e0", "e1"), 1, 2)
        rules = (Rule("R1", Literal("c0", ("Y",), POS), (Literal("r0", ("X", "Y"), POS), Literal("c0", ("X",), POS))),)
        units = {Atom("c0", ("e0",)): MeaningUnit(Atom("c0", ("e0",)), Membership(0.9), Membership(0.0), ("f0",), EpistemicStatus.OBSERVED),
                 Atom("c0", ("e1",)): MeaningUnit(Atom("c0", ("e1",)), Membership(0.3), Membership(0.0), ("f1",), EpistemicStatus.OBSERVED)}
        train = (ReportRow("t1", "s0", Atom("r0", ("e1", "e0")), POS), ReportRow("t2", "s0", Atom("r1", ("e0", "e1")), POS),
                 ReportRow("t3", "s1", Atom("r0", ("e1", "e0")), POS))
        evaluation = (ReportRow("a1", "s0", Atom("r0", ("e0", "e1")), POS), ReportRow("a2", "s1", Atom("r1", ("e0", "e1")), POS))
        key = H3.fold_key(train, evaluation, units, rules, vocab, ("s0", "s1"))
        self.assertEqual(key, {"M": [1, 0], "n": [2, 1], "rOC": [1, 0], "kOR": [1, 1], "kD": [0, 0]})

    def test_the_fixture_key_is_constant_and_the_canonical_first_matching_wins_the_tie(self):
        fx = FX.build()
        key = H3.fold_key(fx.train_reports, fx.eval_reports, fx.class_units, fx.rules, fx.vocab, fx.sources)
        self.assertEqual(key, {"M": [0] * 8, "n": [0] * 8, "rOC": [1] * 8, "kOR": [1] * 8, "kD": [1] * 8})
        fold = H3.world_h3(fixture_record(), fixture_labels()).folds[0]
        self.assertEqual(fold.matching, ((0, 1), (2, 3), (4, 5), (6, 7)))  # the first of the 105 in the canonical order
        self.assertEqual((fold.total_distance, fold.second_distance), (0, 0))
        self.assertEqual(fold.features, key)


class WorldTests(unittest.TestCase):
    def test_delta_h3_of_the_fixture_world_by_hand(self):
        w = H3.world_h3(fixture_record(), fixture_labels())
        self.assertEqual((w.m_l, w.m_s, w.delta), (F(5, 6), F(1, 2), F(1, 3)))
        self.assertEqual(w.comp_l, {"OC": F(1, 2), "OR": F(1), "D": F(1)})
        self.assertEqual(w.comp_s, {"OC": F(1, 2), "OR": F(1, 2), "D": F(1, 2)})
        self.assertEqual(w.comp_delta, {"OC": F(0), "OR": F(1, 2), "D": F(1, 2)})
        self.assertEqual(len(w.folds), 4)

    def test_the_world_summary_at_n_zero_one_two_and_three(self):
        def world(delta, comps):
            return SimpleNamespace(delta=F(delta), comp_delta={g: F(c) for g, c in zip(GROUPS, comps)})

        s0 = H3.summarize_worlds([])
        self.assertTrue(all(not s0[k].computable for k in ("macro",) + GROUPS))
        s1 = H3.summarize_worlds([world(F(1, 3), (0, F(1, 2), F(1, 2)))])
        self.assertEqual((s1["macro"].mean, s1["macro"].median, s1["macro"].q1, s1["macro"].q3, s1["macro"].sd),
                         (F(1, 3), F(1, 3), F(1, 3), F(1, 3), None))
        s2 = H3.summarize_worlds([world(F(1, 10), (0, 0, 0)), world(F(3, 10), (1, 1, 1))])
        self.assertEqual((s2["macro"].mean, s2["macro"].median, s2["macro"].q1, s2["macro"].q3), (F(1, 5), F(1, 5), F(1, 10), F(3, 10)))
        self.assertAlmostEqual(s2["macro"].sd, (0.02) ** 0.5, places=12)  # variance ((.1)^2 + (.1)^2) / 1 = 0.02
        self.assertEqual(s2["OC"].mean, F(1, 2))
        s3 = H3.summarize_worlds([world(F(x), (0, 0, 0)) for x in (F(1, 10), F(5, 10), F(2, 10))])
        self.assertEqual((s3["macro"].median, s3["macro"].q1, s3["macro"].q3), (F(2, 10), F(3, 20), F(7, 20)))  # hinges of 1/10, 2/10, 5/10
        res = H3.analyze([world(F(1, 10), (0, 0, 0))])
        self.assertEqual((res.n, res.summaries["macro"].mean), (1, F(1, 10)))


class ThirtyWorldSummaryTests(unittest.TestCase):
    def test_at_n_30_q1_is_the_8th_and_q3_the_23rd_sorted_value(self):
        worlds = [SimpleNamespace(delta=F(k, 100), comp_delta={g: F(k, 100) for g in GROUPS}) for k in reversed(range(1, 31))]
        s = H3.summarize_worlds(worlds)["macro"]
        self.assertEqual((s.n, s.q1, s.q3, s.median, s.mean), (30, F(8, 100), F(23, 100), F(31, 200), F(31, 200)))


class NoInferenceTests(unittest.TestCase):
    def test_h3_has_no_bootstrap_p_value_k0_correction_or_reverse_contrast(self):
        text = (Path(H3.__file__)).read_text(encoding="utf-8")
        tree = ast.parse(text)
        imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names} | {
            n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertNotIn("bootstrap", " ".join(str(i) for i in imported))
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
        for forbidden in ("t_cdf", "p_value", "k0", "K0", "reverse_contrast", "interval", "lower_bound"):
            self.assertNotIn(forbidden, names)
        self.assertNotIn("p_value", {f for f in H3.H3Result.__dataclass_fields__})


if __name__ == "__main__":
    unittest.main()
