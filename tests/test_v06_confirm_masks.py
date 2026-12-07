"""A34, A35, A38 (PREREG_v0.6 section 3.3; A.9: "equal-degree swap in the assignment mask"): the source-path-sensitive subset, the
assignment-sensitive subset and the safety-wall sensitivity. Every expected value is worked out by hand on the fixture fold of
`audit.v06.confirm.h3_fixture` (eight sources; OC 4, OR 8, D 8 claims) or on small hand-built data. No label of a real world."""

import inspect
import unittest
from fractions import Fraction

from audit.v06 import pairs as PAIRS
from audit.v06.confirm import h3 as H3
from audit.v06.confirm import h3_fixture as FX
from audit.v06.confirm import masks as M
from audit.v06.groups import GROUPS
from tesaron.atoms import Atom
from tesaron.enums import Channel
from tests.test_v06_confirm_desc_common import fixture_labels, fixture_record

F = Fraction
POS, NEG = Channel.POS, Channel.NEG


def fixture_perm_scores(degrees=None):
    fx = FX.build()
    perms = PAIRS.within_pair_permutations(fx.matching, 8)
    return fx, H3.permutation_scores(fx.class_units, fx.eval_reports, fx.rules, fx.vocab, degrees or fx.degrees, fx.sources, perms)


class SourcePathMaskTests(unittest.TestCase):
    def test_the_mask_of_the_fixture_by_hand(self):
        """s_all1: every source at 1, the class units as they are (0.9). s_class: the class evidence alone. OC claims c0(e): both
        0.9 (R1 can only give min(1, 0.9) = 0.9): equal, not sensitive. An OR claim r0: 1 against 0 (it is in no class-only closure):
        sensitive. A D claim r1: 1 against 0: sensitive."""
        fx = FX.build()
        universe = set(fixture_record(fx).folds[0].groups)
        mask = M.source_path(fx.class_units, fx.eval_reports, fx.rules, fx.vocab, fx.sources, universe)
        self.assertEqual({c for c, v in mask.items() if v}, {c for c in universe if c[1].pred in ("r0", "r1")})
        self.assertEqual({c for c, v in mask.items() if not v}, {(POS, Atom("c0", (e,))) for e in FX.ENTITIES})
        self.assertEqual(sum(mask.values()), 16)

    def test_it_takes_no_labels_and_no_arm(self):
        self.assertEqual(list(inspect.signature(M.source_path).parameters), ["class_units", "eval_reports", "rules", "vocab", "sources", "universe"])

    def test_a_universe_that_differs_from_the_all_ones_claim_set_is_refused(self):
        fx = FX.build()
        with self.assertRaises(ValueError):
            M.source_path(fx.class_units, fx.eval_reports, fx.rules, fx.vocab, fx.sources, {(POS, Atom("c0", ("e0",)))})


class AssignmentMaskTests(unittest.TestCase):
    def test_the_mask_is_a_direct_comparison_max_greater_than_min_with_epsilon_zero(self):
        a, b, c = (POS, Atom("c0", ("e0",))), (POS, Atom("c0", ("e1",))), (POS, Atom("c0", ("e2",)))
        scores = [{a: 0.5, b: 0.5, c: 0.5}, {a: 0.5, b: 0.5 + 1e-12, c: 0.4}, {a: 0.5, b: 0.5, c: 0.5}]
        self.assertEqual(M.assignment(scores), {a: False, b: True, c: True})  # a difference of 1e-12 already counts

    def test_it_takes_scores_only_no_label(self):
        self.assertEqual(list(inspect.signature(M.assignment).parameters), ["perm_scores"])

    def test_the_fixture_mask_by_hand(self):
        _, scores = fixture_perm_scores()
        mask = M.assignment(scores)
        # each OR or D claim takes 0.9 under some permutations and 0.3 under others; an OC claim is 0.9 everywhere
        self.assertEqual({c for c, v in mask.items() if v}, {c for c in mask if c[1].pred in ("r0", "r1")})
        self.assertFalse(any(mask[(POS, Atom("c0", (e,)))] for e in FX.ENTITIES))

    def test_an_equal_degree_swap_leaves_the_mask_at_zero(self):
        """s0 and s1 get the same degree: exchanging them cannot change any score of their claims, so M_A = 0 for the OR and D
        claims that only the pair (s0, s1) affects, while the claims of the other sources stay at 1."""
        fx = FX.build()
        degrees = dict(fx.degrees)
        degrees["s1"] = degrees["s0"]
        _, scores = fixture_perm_scores(degrees)
        mask = M.assignment(scores)
        by_source = {k: (POS, Atom("r0", pair)) for k, pair in enumerate(FX.REPORTED)}
        derived = {k: (POS, Atom("r1", pair)) for k, pair in enumerate(FX.REPORTED)}
        for k in (0, 1):
            self.assertFalse(mask[by_source[k]], k)
            self.assertFalse(mask[derived[k]], k)
        for k in range(2, 8):
            self.assertTrue(mask[by_source[k]], k)
            self.assertTrue(mask[derived[k]], k)

    def test_it_is_kept_separate_from_the_source_path_mask(self):
        self.assertNotEqual(M.assignment.__code__, M.source_path.__code__)
        self.assertEqual(set(inspect.signature(M.assignment).parameters) & set(inspect.signature(M.source_path).parameters), set())

    def test_no_permutations_or_unequal_claim_sets_are_refused(self):
        with self.assertRaises(ValueError):
            M.assignment([])
        a = (POS, Atom("c0", ("e0",)))
        with self.assertRaises(ValueError):
            M.assignment([{a: 1.0}, {}])


class SafetyWallTests(unittest.TestCase):
    def setUp(self):
        self.fx = FX.build()

    def keep(self, train, class_units=None, extra=()):
        fx = self.fx
        universe = set(fixture_record(fx).folds[0].groups) | set(extra)
        return M.safety_wall(train, class_units or fx.class_units, fx.rules, fx.vocab, universe)

    def test_by_hand_the_closure_atoms_are_removed_in_both_polarities(self):
        """Training reports of r0(e0,e1) and r0(e0,e2); class facts c0(e0..e3) at mu+ 0.9 >= 0.7. The closure has the atoms c0(e0..e3),
        r0(e0,e1), r0(e0,e2), r1(e0,e1), r1(e0,e2) (R1 and the derivation rule add nothing else): their claims go, whatever the polarity."""
        fx = self.fx
        train = fx.eval_reports[:2]
        extra = [(NEG, Atom("r0", ("e0", "e1"))), (NEG, Atom("c0", ("e2",)))]  # the opposite polarities of two exposed atoms
        keep = self.keep(train, extra=extra)
        removed = {c for c, k in keep.items() if not k}
        expected = {(ch, Atom("c0", (e,))) for e in FX.ENTITIES for ch in (POS, NEG) if (ch, Atom("c0", (e,))) in keep}
        for pair in (("e0", "e1"), ("e0", "e2")):
            for pred in ("r0", "r1"):
                expected |= {(ch, Atom(pred, pair)) for ch in (POS, NEG) if (ch, Atom(pred, pair)) in keep}
        self.assertEqual(removed, expected)
        self.assertEqual(len(removed), 10)  # 4 class POS + NEG c0(e2) + 2 r0 + NEG r0(e0,e1) + 2 r1
        self.assertIn((NEG, Atom("r0", ("e0", "e1"))), removed)
        self.assertIn((NEG, Atom("c0", ("e2",))), removed)
        kept = {c for c, k in keep.items() if k}
        self.assertEqual(kept, {(POS, Atom(pred, FX.REPORTED[k])) for k in range(2, 8) for pred in ("r0", "r1")})

    def test_only_class_facts_with_mu_plus_at_least_0_7_enter_the_closure(self):
        from tesaron.degrees import Membership
        from tesaron.enums import EpistemicStatus
        from tesaron.meaning import MeaningUnit

        fx = self.fx
        low = Atom("c0", ("e3",))
        units = dict(fx.class_units)
        units[low] = MeaningUnit(low, Membership(0.69), Membership(0.0), ("f3",), EpistemicStatus.OBSERVED)
        keep = self.keep((), units)
        self.assertTrue(keep[(POS, low)])  # 0.69 < 0.7: not a class fact of S-12, so not in the closure
        self.assertFalse(keep[(POS, Atom("c0", ("e0",)))])

    def test_the_same_mask_is_used_in_every_arm_and_no_label_is_taken(self):
        self.assertEqual(list(inspect.signature(M.safety_wall).parameters), ["train_reports", "class_units", "rules", "vocab", "universe"])


class SubsetWorldTests(unittest.TestCase):
    def world(self, keep_of, perms=True, degrees=None):
        fx = FX.build()
        record, labels = fixture_record(fx), fixture_labels(fx)
        perm_scores = None
        if perms:
            perm_scores = [fixture_perm_scores()[1]] * 4
        keeps = [keep_of(fr) for fr in record.folds]
        return M.subset_world(record.folds, labels, perm_scores, keeps), record

    def test_the_source_path_subset_by_hand_and_an_undefined_component_is_stated(self):
        fx = FX.build()

        def keep(fr):
            return M.source_path(fx.class_units, fx.eval_reports, fx.rules, fx.vocab, fx.sources, set(fr.groups))

        w, _ = self.world(keep)
        # OC has no kept claim: its AUC is undefined (None), so is every macro; OR and D keep all 8 claims each
        self.assertEqual(w.n_kept, {"OC": 0, "OR": 32, "D": 32})
        self.assertEqual(w.n_removed, 16)  # the 4 OC claims of each of the four folds
        self.assertEqual(w.comps["L"], {"OC": None, "OR": F(1), "D": F(1)})
        self.assertEqual(w.comps["S"], {"OC": None, "OR": F(1, 2), "D": F(1, 2)})
        self.assertEqual(w.comps["E"], {"OC": None, "OR": F(1, 2), "D": F(1, 2)})
        self.assertEqual((w.macro["L"], w.macro["S"], w.macro["E"]), (None, None, None))  # never renormalized
        self.assertEqual(w.diff_comps, {"OC": None, "OR": F(1, 2), "D": F(1, 2)})
        self.assertIsNone(w.diff_macro)

    def test_the_assignment_subset_keeps_every_arm_on_the_same_claims(self):
        def keep(fr):
            return M.assignment(fixture_perm_scores()[1])

        w, _ = self.world(keep)
        self.assertEqual(w.n_kept, {"OC": 0, "OR": 32, "D": 32})
        self.assertEqual(w.comps["L"]["OR"], F(1))  # the S arm: the mean of the 16 permutations' AUCs on the same claims
        self.assertEqual(w.comps["S"]["OR"], F(1, 2))

    def test_the_whole_universe_reproduces_the_unrestricted_values(self):
        w, _ = self.world(lambda fr: {c: True for c in fr.groups})
        self.assertEqual(w.comps["L"], {"OC": F(1, 2), "OR": F(1), "D": F(1)})
        self.assertEqual(w.comps["S"], {"OC": F(1, 2), "OR": F(1, 2), "D": F(1, 2)})
        self.assertEqual((w.macro["L"], w.macro["S"], w.diff_macro), (F(5, 6), F(1, 2), F(1, 3)))  # the H3 values of the fixture
        self.assertEqual(w.n_removed, 0)

    def test_without_the_s_arm_nothing_s_dependent_is_computed(self):
        w, _ = self.world(lambda fr: {c: True for c in fr.groups}, perms=False)
        self.assertEqual(w.comps["S"], {g: None for g in GROUPS})
        self.assertIsNone(w.macro["S"])
        self.assertIsNone(w.diff_macro)
        self.assertEqual(w.macro["L"], F(5, 6))

    def test_the_summary_counts_the_undefined_values_and_the_affected_worlds(self):
        fx = FX.build()
        w, _ = self.world(lambda fr: M.source_path(fx.class_units, fx.eval_reports, fx.rules, fx.vocab, fx.sources, set(fr.groups)))
        full, _ = self.world(lambda fr: {c: True for c in fr.groups})
        s = M.subset_summary([w, full])
        self.assertEqual((s.n_worlds, s.n_removed, s.n_affected_worlds), (2, 16, 1))
        self.assertEqual(s.arms["L"]["macro"]["n_undefined"], 1)
        self.assertEqual(s.arms["L"]["macro"]["summary"].mean, F(5, 6))  # only the world with a defined value
        self.assertEqual(s.arms["L"]["OR"]["summary"].mean, F(1))
        self.assertEqual(s.difference["OR"]["summary"].mean, F(1, 2))
        self.assertEqual(s.n_kept, {"OC": 16, "OR": 64, "D": 64})


class MonotoneTests(unittest.TestCase):
    """The reading "source-independent claim = s_all1 equals s_class" (A39b) needs the score to be monotone non-decreasing in every
    source degree. Why it holds: the initial degree of a relation channel is the largest degree among its reporters (a t-conorm
    maximum, `units.relation_units`), a channel with degree 0 gives no fact, the rules are positive two-channel Datalog rules (no
    negation as failure: the NEG channel is a second kind of fact, not an absence), and the score is the max-min fixed point: the best
    derivation of the smallest premise score. s_class is the score at the all-zero vector, s_all1 at the all-ones vector. Shown below on
    hand-chosen degree vectors in [0, 1]^8 (no seed): equal ends make the score constant, different ends make it vary."""

    VECTORS = (
        (0.0,) * 8, (1.0,) * 8, (0.5,) * 8, (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8), (1.0, 0.0) * 4, (0.0, 1.0) * 4,
        (0.9, 0.3) * 4, (0.25,) * 4 + (0.75,) * 4, (1.0,) + (0.0,) * 7, (0.0,) * 7 + (1.0,),
    )

    def scores(self, fx, class_units, degrees):
        from audit.v06.scores import claim_scores, initial_facts
        from audit.v06.units import relation_units

        units = {**class_units, **relation_units(fx.eval_reports, dict(zip(fx.sources, degrees)), fx.vocab)}
        return claim_scores(initial_facts(units, fx.vocab), fx.rules, fx.vocab)  # degree 0 allowed here: it gives no fact

    def test_a_claim_with_s_all1_equal_to_s_class_has_one_score_at_every_degree_vector(self):
        fx = FX.build()
        universe = set(fixture_record(fx).folds[0].groups)
        mask = M.source_path(fx.class_units, fx.eval_reports, fx.rules, fx.vocab, fx.sources, universe)
        runs = [self.scores(fx, fx.class_units, d) for d in self.VECTORS]
        oc = [c for c, v in mask.items() if not v]
        self.assertEqual(len(oc), 4)
        for c in oc:
            self.assertEqual({r.get(c, 0.0) for r in runs}, {0.9})  # the same score at all ten vectors, 0 and 1 included

    def test_a_claim_with_s_all1_different_from_s_class_changes(self):
        fx = FX.build()
        universe = set(fixture_record(fx).folds[0].groups)
        mask = M.source_path(fx.class_units, fx.eval_reports, fx.rules, fx.vocab, fx.sources, universe)
        runs = [self.scores(fx, fx.class_units, d) for d in self.VECTORS]
        for c in (c for c, v in mask.items() if v):
            self.assertGreater(len({r.get(c, 0.0) for r in runs}), 1, c)  # it takes at least two values over the ten vectors

    def test_a_derived_class_claim_by_hand_changes_with_the_degree_of_its_only_reporter(self):
        """c0(e1) has the class unit 0.3 and R1 (c0(Y) <- r0(X, Y) and c0(X)) derives it from r0(e0, e1), reported by s0 alone, with
        c0(e0) at 0.9: score = max(0.3, min(d_s0, 0.9)). s_class = 0.3, s_all1 = 0.9: path-sensitive."""
        from tesaron.degrees import Membership
        from tesaron.enums import EpistemicStatus
        from tesaron.meaning import MeaningUnit

        fx = FX.build()
        e1 = Atom("c0", ("e1",))
        units = dict(fx.class_units)
        units[e1] = MeaningUnit(e1, Membership(0.3), Membership(0.0), ("f1",), EpistemicStatus.OBSERVED)
        claim = (POS, e1)
        values = {}
        for d0 in (0.0, 0.2, 0.5, 0.9, 1.0):
            values[d0] = self.scores(fx, units, (d0,) + (0.0,) * 7).get(claim, 0.0)
        self.assertEqual(values, {0.0: 0.3, 0.2: 0.3, 0.5: 0.5, 0.9: 0.9, 1.0: 0.9})  # by hand: max(0.3, min(d, 0.9))
        mask = M.source_path(units, fx.eval_reports, fx.rules, fx.vocab, fx.sources, set(self.scores(fx, units, (1.0,) * 8)))
        self.assertTrue(mask[claim])

    def test_the_score_never_decreases_when_a_degree_rises(self):
        fx = FX.build()
        comparable = [((0.0,) * 8, (1.0,) * 8), ((0.1,) * 8, (0.2,) * 8), ((0.0,) * 8, (0.5,) * 8), ((0.5,) * 8, (1.0,) * 8),
                      ((0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8), (0.2, 0.2, 0.3, 0.9, 0.5, 0.6, 0.7, 1.0)),
                      ((0.0,) * 7 + (0.4,), (0.0,) * 7 + (0.6,))]
        for lo, hi in comparable:
            self.assertTrue(all(a <= b for a, b in zip(lo, hi)))
            low, high = self.scores(fx, fx.class_units, lo), self.scores(fx, fx.class_units, hi)
            for claim, value in low.items():
                self.assertLessEqual(value, high.get(claim, 0.0), claim)  # no claim of the lower vector scores higher or disappears

    def test_the_rules_of_a_generated_world_are_positive_two_channel_rules(self):
        """Every literal is (predicate, arguments, channel): there is no negation as failure, so more facts give more closure."""
        from dataclasses import fields

        from tesaron.decoder.datalog import Literal
        from tests.test_v06_indep_common import real_record

        self.assertEqual([f.name for f in fields(Literal)], ["pred", "args", "channel"])
        _, record = real_record()
        for rule in record.inputs.rules:
            for lit in (rule.head, *rule.body):
                self.assertIn(lit.channel, (POS, NEG), rule.id)


if __name__ == "__main__":
    unittest.main()
