"""The pairing of the matched within-pair H3 on toy keys and a hand-built toy structure: exact ranks and distances (Fractions),
the canonical enumeration of the perfect matchings, the first-minimal tie rule, the 2^pairs within-pair permutations and the
coverage counts k_s^g (exact 1 / 0.5 scores, class facts at 1, no typicality, no label). No development world, no AUC."""

import unittest
from fractions import Fraction as F

import numpy as np

from audit.v06 import pairs as P
from tesaron.atoms import Atom
from tesaron.decoder.datalog import Literal, Rule
from tesaron.degrees import Membership
from tesaron.enums import Channel, EpistemicStatus
from tesaron.meaning import MeaningUnit
from tesaron.worlds import ReportRow
from tests.test_v06_plasmode_common import RULES, SOURCES, VOCAB, toy_world

POS, NEG = Channel.POS, Channel.NEG


class RankTests(unittest.TestCase):
    def test_average_ranks_with_ties_are_exact(self):
        self.assertEqual(P.average_ranks([3, 1, 2, 2]), [F(4), F(1), F(5, 2), F(5, 2)])
        self.assertEqual(P.average_ranks([5, 5, 5]), [F(2)] * 3)
        self.assertEqual(P.average_ranks([1, 2, 3]), [F(1), F(2), F(3)])
        self.assertTrue(all(isinstance(r, F) for r in P.average_ranks([0.5, 0.5, 1])))

    def test_z_is_the_rank_minus_one_over_n_minus_one(self):
        self.assertEqual(P.rank_z(list(range(8))), [F(k, 7) for k in range(8)])
        self.assertEqual(P.rank_z([3, 1, 2, 2]), [F(1), F(0), F(1, 2), F(1, 2)])
        two_groups = P.rank_z([1, 1, 1, 1, 2, 2, 2, 2])
        self.assertEqual(two_groups, [F(3, 14)] * 4 + [F(11, 14)] * 4)  # ranks 2.5 and 6.5

    def test_a_constant_variable_gives_one_half_to_every_source(self):
        for n in (4, 8):
            self.assertEqual(P.rank_z([7] * n), [F(1, 2)] * n)
        self.assertEqual(P.rank_z([0] * 8), [F(1, 2)] * 8)


class DistanceTests(unittest.TestCase):
    def test_the_weights_and_the_formula(self):
        self.assertEqual(P.WEIGHTS, (F(1, 4), F(1, 4), F(1, 6), F(1, 6), F(1, 6)))
        self.assertEqual(sum(P.WEIGHTS), 1)
        z = [[F(0), F(1)], [F(1, 2), F(1, 7)], [F(0), F(1, 7)], [F(1), F(0)], [F(1, 3), F(1, 3)]]
        expected = F(1, 4) * 1 + F(1, 4) * F(5, 14) + F(1, 6) * F(1, 7) + F(1, 6) * 1 + F(1, 6) * 0
        self.assertEqual(P.distance(z, 0, 1), expected)
        self.assertEqual(P.distance(z, 0, 1), P.distance(z, 1, 0))
        self.assertIsInstance(P.distance(z, 0, 1), F)

    def test_the_distance_is_exact_not_float(self):
        z = [P.rank_z(v) for v in ([1, 2, 3, 4, 5, 6, 7, 8], [8, 7, 6, 5, 4, 3, 2, 1], [0] * 8, [0, 0, 1, 1, 2, 2, 3, 3], [5] * 8)]
        d = P.distance(z, 0, 7)
        # z_M: 0 vs 1; z_n: 1 vs 0; OC constant; OR: average ranks 1.5 and 7.5, z = 1/14 and 13/14; D constant
        self.assertEqual(d, F(1, 4) * 1 + F(1, 4) * 1 + F(1, 6) * F(12, 14))
        self.assertEqual(d, F(9, 14))
        self.assertIsInstance(d, F)


class MatchingTests(unittest.TestCase):
    def test_all_105_matchings_in_the_canonical_order(self):
        ms = list(P.matchings(8))
        self.assertEqual(len(ms), 105)
        self.assertEqual(len(set(ms)), 105)
        self.assertEqual(ms[0], ((0, 1), (2, 3), (4, 5), (6, 7)))
        self.assertEqual(ms[1], ((0, 1), (2, 3), (4, 6), (5, 7)))
        self.assertEqual(ms[2], ((0, 1), (2, 3), (4, 7), (5, 6)))
        self.assertEqual(ms[3], ((0, 1), (2, 4), (3, 5), (6, 7)))
        self.assertEqual(ms[-1], ((0, 7), (1, 6), (2, 5), (3, 4)))
        for m in ms:
            self.assertEqual(sorted(x for p in m for x in p), list(range(8)))
            self.assertEqual([p[0] for p in m], sorted(p[0] for p in m))  # ordered by the lowest index
            self.assertTrue(all(a < b for a, b in m))
        self.assertEqual(ms, sorted(ms))  # the canonical order is the lexicographic one

    def test_counts_for_other_sizes(self):
        self.assertEqual(len(list(P.matchings(2))), 1)
        self.assertEqual(len(list(P.matchings(4))), 3)
        self.assertEqual(len(list(P.matchings(6))), 15)
        with self.assertRaises(ValueError):
            list(P.matchings(7))


class PairingTests(unittest.TestCase):
    def test_a_unique_optimum(self):
        # sources come in near-identical couples (0,5), (1,4), (2,7), (3,6) by every feature
        base = [0, 1, 2, 3, 1, 0, 3, 2]
        r = P.pair_sources(base, base, base, base, base)
        self.assertEqual(r.matching, ((0, 5), (1, 4), (2, 7), (3, 6)))
        self.assertEqual(r.total, 0)
        self.assertGreater(r.gap, 0)
        self.assertEqual(r.n_matchings, 105)
        self.assertEqual(r.distances, (F(0),) * 4)

    def test_exact_ties_take_the_first_minimal_matching_in_the_canonical_order(self):
        r = P.pair_sources([1] * 8, [2] * 8, [0] * 8, [3] * 8, [4] * 8)  # every variable constant: all 105 totals are 0
        self.assertEqual(r.matching, ((0, 1), (2, 3), (4, 5), (6, 7)))
        self.assertEqual((r.total, r.second, r.gap), (0, 0, 0))  # the second best equals the best: a tie, gap 0
        # two groups of four identical sources: 9 matchings (pairs inside the groups) have total 0; the first one wins
        two = [0, 0, 0, 0, 1, 1, 1, 1]
        r = P.pair_sources(two, two, two, two, two)
        self.assertEqual(r.matching, ((0, 1), (2, 3), (4, 5), (6, 7)))
        self.assertEqual(r.gap, 0)
        # the same optimum value reached later in the order never replaces the earlier one
        shuffled = [0, 1, 0, 1, 0, 1, 0, 1]  # sources of equal value: any within-class pairing is optimal; first one: (0,2),(1,3),..
        r = P.pair_sources(shuffled, shuffled, shuffled, shuffled, shuffled)
        self.assertEqual(r.matching, ((0, 2), (1, 3), (4, 6), (5, 7)))
        self.assertEqual(r.total, 0)
        self.assertEqual(r.gap, 0)

    def test_the_total_is_the_sum_of_the_pair_distances_and_the_minimum_over_all_matchings(self):
        rng = np.random.default_rng(3)
        for _ in range(20):
            feats = [list(map(int, rng.integers(0, 6, 8))) for _ in range(5)]
            r = P.pair_sources(*feats)
            z = [P.rank_z(f) for f in feats]
            totals = sorted(sum((P.distance(z, a, b) for a, b in m), F(0)) for m in P.matchings(8))
            self.assertEqual(r.total, totals[0])
            self.assertEqual(r.second, totals[1])
            self.assertEqual(sum(r.distances, F(0)), r.total)
            self.assertEqual(r.gap, totals[1] - totals[0])
            first_min = next(m for m in P.matchings(8) if sum((P.distance(z, a, b) for a, b in m), F(0)) == totals[0])
            self.assertEqual(r.matching, first_min)

    def test_five_features_with_their_own_weights_decide(self):
        # only the M feature varies: couples by M rank; the weights 1/4 apply
        M = [0, 0, 1, 1, 2, 2, 3, 3]
        const = [0] * 8
        r = P.pair_sources(M, const, const, const, const)
        self.assertEqual(r.matching, ((0, 1), (2, 3), (4, 5), (6, 7)))
        self.assertEqual(r.total, 0)
        # M and n pull in opposite directions with equal weight 1/4: two matchings tie exactly, the first one is kept
        r = P.pair_sources([0, 0, 1, 1], [0, 1, 0, 1], const[:4], const[:4], const[:4])
        self.assertEqual(r.matching, ((0, 1), (2, 3)))
        self.assertEqual((r.total, r.second, r.gap), (F(1, 3), F(1, 3), 0))

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            P.pair_sources([1, 2], [1, 2, 3], [1, 2], [1, 2], [1, 2])


class PermutationTests(unittest.TestCase):
    MATCHING = ((0, 5), (1, 4), (2, 7), (3, 6))

    def test_sixteen_permutations_identity_first_bits_in_matching_order(self):
        perms = P.within_pair_permutations(self.MATCHING, 8)
        self.assertEqual(perms.shape, (16, 8))
        self.assertEqual(perms[0].tolist(), list(range(8)))
        self.assertEqual(perms[1].tolist(), [5, 1, 2, 3, 4, 0, 6, 7])  # bit 0 = the first pair (0, 5)
        self.assertEqual(perms[2].tolist(), [0, 4, 2, 3, 1, 5, 6, 7])  # bit 1 = the second pair (1, 4)
        self.assertEqual(perms[8].tolist(), [0, 1, 2, 6, 4, 5, 3, 7])  # bit 3 = the fourth pair (3, 6)
        self.assertEqual(perms[15].tolist(), [5, 4, 7, 6, 1, 0, 3, 2])
        self.assertEqual(len({tuple(p) for p in perms}), 16)
        for p in perms:
            self.assertEqual(sorted(p.tolist()), list(range(8)))  # a permutation of the source indices
            for a, b in self.MATCHING:  # never across pairs
                self.assertEqual({int(p[a]), int(p[b])}, {a, b})

    def test_the_permutation_maps_source_k_to_the_source_whose_degree_it_receives(self):
        d = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8])
        perms = P.within_pair_permutations(self.MATCHING, 8)
        received = d[perms[1]]  # pair (0, 5) swapped
        self.assertEqual(received.tolist(), [0.6, 0.2, 0.3, 0.4, 0.5, 0.1, 0.7, 0.8])

    def test_equal_degree_vectors_are_never_merged(self):
        perms = P.within_pair_permutations(self.MATCHING, 8)
        d = np.array([0.5] * 8)  # every permutation gives the same degree vector, and still 16 permutations are enumerated
        self.assertEqual(len({tuple(d[p]) for p in perms}), 1)
        self.assertEqual(len(perms), 16)

    def test_other_sizes(self):
        self.assertEqual(P.within_pair_permutations(((0, 1), (2, 3)), 4).tolist(), [[0, 1, 2, 3], [1, 0, 2, 3], [0, 1, 3, 2], [1, 0, 3, 2]])


def toy_units(mu):
    return {a: MeaningUnit(a, Membership(mu), Membership(0.0), ("f",), EpistemicStatus.OBSERVED)
            for a in sorted(VOCAB) if a.pred.startswith("c")}


def rep(n, source, atom, pol=POS):
    return ReportRow(f"r{n:04d}", source, atom, pol)


class CoverageTests(unittest.TestCase):
    REPORTS = [rep(1, "s0", Atom("r0", ("e0", "e1"))), rep(2, "s1", Atom("r0", ("e2", "e3"))),
               rep(3, "s0", Atom("r0", ("e4", "e5"))), rep(4, "s1", Atom("r0", ("e4", "e5")))]

    def test_hand_computed_counts(self):
        k = P.coverage_counts(toy_units(0.5), self.REPORTS, RULES, VOCAB, SOURCES)
        # s0 alone supports r0(e0,e1) (an OR claim) and, through R3, the derived claim r1(e1,e0) (D); r0(e4,e5) has a second reporter
        self.assertEqual(k["OC"], [0, 0, 0, 0])  # class facts are at degree 1: no OC score can drop
        self.assertEqual(k["OR"], [1, 1, 0, 0])
        self.assertEqual(k["D"], [1, 1, 0, 0])
        self.assertTrue(all(isinstance(v, int) for g in k.values() for v in g))

    def test_no_typicality_and_no_label_enter(self):
        a = P.coverage_counts(toy_units(0.05), self.REPORTS, RULES, VOCAB, SOURCES)
        b = P.coverage_counts(toy_units(0.95), self.REPORTS, RULES, VOCAB, SOURCES)
        self.assertEqual(a, b)
        import inspect

        self.assertEqual(list(inspect.signature(P.coverage_counts).parameters), ["class_units", "eval_reports", "rules", "vocab", "sources"])

    def test_the_component_of_a_claim_never_depends_on_the_intervention(self):
        # a claim is counted in the component of the common universe, once: the three counts of one source never exceed the universe
        k = P.coverage_counts(toy_units(0.5), self.REPORTS, RULES, VOCAB, SOURCES)
        for s in range(4):
            self.assertLessEqual(sum(k[g][s] for g in ("OC", "OR", "D")), 4)

    def test_every_source_gets_its_own_intervention_on_a_random_toy_world(self):
        truth, inputs = toy_world(0)
        k = P.coverage_counts(inputs.class_units, inputs.reports[:40], inputs.rules, inputs.vocab, inputs.sources)
        self.assertEqual({len(v) for v in k.values()}, {4})
        self.assertEqual(k["OC"], [0] * 4)
        self.assertGreater(sum(k["OR"]), 0)  # sources that report alone on an atom are visible

    def test_an_intervention_that_does_not_drop_exactly_is_refused(self):
        from audit.v04.diagnosis import StudyCheckError

        with self.assertRaises(StudyCheckError):
            real = P.evaluate_pass

            def bent(*a):
                out = real(*a)
                first = next(iter(out["d0"]))
                out["d0"][first] = 0.75
                return out

            P.evaluate_pass = bent
            try:
                P.coverage_counts(toy_units(0.5), self.REPORTS, RULES, VOCAB, SOURCES)
            finally:
                P.evaluate_pass = real


class FeatureTests(unittest.TestCase):
    def test_opportunity_reports_use_the_estimators_supply_count(self):
        units = toy_units(0.5)  # no class unit reaches 0.7: class facts add no supply
        reports = [rep(1, "s0", Atom("r0", ("e0", "e1"))), rep(2, "s1", Atom("r0", ("e0", "e1"))), rep(3, "s1", Atom("r0", ("e2", "e3"))),
                   rep(4, "s2", Atom("r0", ("e2", "e3"), ), NEG)]
        opp = P.opportunity_reports(reports, units)
        self.assertEqual([r.row_id for r in opp], ["r0003", "r0004"])  # r0(e0,e1) POS is supplied twice; the NEG fact once
        self.assertEqual(P.source_counts(opp, SOURCES), [0, 1, 1, 0])
        self.assertEqual(P.source_counts(reports, SOURCES), [1, 2, 1, 0])


class R1AccessibilityTests(unittest.TestCase):
    """r_s^OC on a hand-built structure: the generator's R1 shape c1(Y) <- r0(X, Y), c0(X) and a rule that derives a relation premise."""

    R1 = Rule("R1", Literal("c1", ("Y",), POS), (Literal("r0", ("X", "Y"), POS), Literal("c0", ("X",), POS)))
    DERIVE = Rule("R2", Literal("r0", ("X", "Y"), POS), (Literal("r1", ("X", "Y"), POS),))  # a derived, unreported r0 premise
    RULES = (R1, DERIVE)

    def units(self, mu=0.5, drop=("c1(e5)",)):
        out = {}
        for a in sorted(VOCAB):
            if a.pred.startswith("c") and f"{a.pred}({a.args[0]})" not in drop:
                out[a] = MeaningUnit(a, Membership(mu), Membership(0.0), ("f",), EpistemicStatus.OBSERVED)
        return out

    def reports(self):
        def r0(x, y):
            return Atom("r0", (f"e{x}", f"e{y}"))

        rows = [
            ("s0", r0(1, 0)),  # (a) a single-source premise: claim c1(e0) counts for s0
            ("s0", r0(0, 1)), ("s1", r0(0, 1)),  # (b) a two-source premise: claim c1(e1) counts for no one
            ("s2", Atom("r1", ("e3", "e4"))),  # (c) r0(e3,e4) is derived, unreported: claim c1(e4) counts for no one
            ("s0", r0(0, 2)), ("s3", r0(1, 2)),  # (d) two sources, each with a single-source path to c1(e2): counts for both
            ("s1", r0(0, 3)), ("s1", r0(2, 3)),  # (e) two paths of the same source to c1(e3): counts once
            ("s2", r0(0, 5)),  # (f) the head c1(e5) is not an OC claim (no observed class unit): does not count
        ]
        return [rep(n + 1, s, a) for n, (s, a) in enumerate(rows)]

    def test_every_case_of_the_contract(self):
        r = P.r1_accessibility(self.units(), self.reports(), self.RULES, VOCAB, SOURCES)
        # s0: c1(e0) and c1(e2); s1: c1(e3) once; s2: nothing (derived premise, non-OC head); s3: c1(e2)
        self.assertEqual(r, [2, 1, 0, 1])

    def test_the_same_claim_counts_for_each_source_and_once_per_source(self):
        reports = self.reports()
        only_d = [x for x in reports if x.atom in (Atom("r0", ("e0", "e2")), Atom("r0", ("e1", "e2")))]
        self.assertEqual(P.r1_accessibility(self.units(), only_d, self.RULES, VOCAB, SOURCES), [1, 0, 0, 1])
        only_e = [x for x in reports if x.atom in (Atom("r0", ("e0", "e3")), Atom("r0", ("e2", "e3")))]
        self.assertEqual(P.r1_accessibility(self.units(), only_e, self.RULES, VOCAB, SOURCES), [0, 1, 0, 0])

    def test_a_premise_with_two_reporters_counts_for_no_one_and_a_derived_premise_for_no_one(self):
        reports = self.reports()
        two = [x for x in reports if x.atom == Atom("r0", ("e0", "e1"))]
        self.assertEqual(len(two), 2)
        self.assertEqual(P.r1_accessibility(self.units(), two, self.RULES, VOCAB, SOURCES), [0, 0, 0, 0])
        derived = [x for x in reports if x.atom == Atom("r1", ("e3", "e4"))]
        self.assertEqual(P.r1_accessibility(self.units(), derived, self.RULES, VOCAB, SOURCES), [0, 0, 0, 0])

    def test_a_head_that_is_not_an_oc_claim_does_not_count(self):
        only_f = [x for x in self.reports() if x.atom == Atom("r0", ("e0", "e5"))]
        self.assertEqual(P.r1_accessibility(self.units(), only_f, self.RULES, VOCAB, SOURCES), [0, 0, 0, 0])
        with_unit = P.r1_accessibility(self.units(drop=()), only_f, self.RULES, VOCAB, SOURCES)
        self.assertEqual(with_unit, [0, 0, 1, 0])  # the same path counts once the head is an OC claim

    def test_the_polarity_of_the_relation_premise_is_the_one_of_the_rule(self):
        neg = [rep(1, "s0", Atom("r0", ("e1", "e0")), NEG)]  # a NEG report: the premise (POS, r0(e1,e0)) has no reporter
        self.assertEqual(P.r1_accessibility(self.units(), neg, self.RULES, VOCAB, SOURCES), [0, 0, 0, 0])

    def test_no_typicality_enters(self):
        a = P.r1_accessibility(self.units(0.05), self.reports(), self.RULES, VOCAB, SOURCES)
        b = P.r1_accessibility(self.units(0.95), self.reports(), self.RULES, VOCAB, SOURCES)
        self.assertEqual(a, b)
        self.assertEqual(a, [2, 1, 0, 1])
        import inspect

        self.assertEqual(list(inspect.signature(P.r1_accessibility).parameters),
                         ["class_units", "eval_reports", "rules", "vocab", "sources"])

    def test_exactly_one_r1_and_exactly_one_relation_premise(self):
        from audit.v04.diagnosis import StudyCheckError

        with self.assertRaises(StudyCheckError):
            P.r1_accessibility(self.units(), self.reports(), (self.DERIVE,), VOCAB, SOURCES)  # no R1
        with self.assertRaises(StudyCheckError):
            P.r1_accessibility(self.units(), self.reports(), self.RULES + (self.R1,), VOCAB, SOURCES)  # two R1
        two_rel = Rule("R1", Literal("c1", ("Y",), POS), (Literal("r0", ("X", "Y"), POS), Literal("r1", ("X", "Y"), POS)))
        with self.assertRaises(StudyCheckError):
            P.r1_accessibility(self.units(), self.reports(), (two_rel,), VOCAB, SOURCES)
        no_rel = Rule("R1", Literal("c1", ("Y",), POS), (Literal("c0", ("Y",), POS),))
        with self.assertRaises(StudyCheckError):
            P.r1_accessibility(self.units(), self.reports(), (no_rel,), VOCAB, SOURCES)

    def test_the_premise_is_identified_by_kind_not_by_position(self):
        flipped = Rule("R1", Literal("c1", ("Y",), POS), (Literal("c0", ("X",), POS), Literal("r0", ("X", "Y"), POS)))
        a = P.r1_accessibility(self.units(), self.reports(), (flipped, self.DERIVE), VOCAB, SOURCES)
        self.assertEqual(a, [2, 1, 0, 1])

    def test_the_access_profile_adds_r_oc_and_keeps_the_score_sensitivity_diagnostic_at_zero(self):
        prof = P.access_profile(self.units(), self.reports(), self.RULES, VOCAB, SOURCES)
        self.assertEqual(prof["OC"], [2, 1, 0, 1])
        self.assertEqual(prof["OC_score_sensitivity"], [0, 0, 0, 0])
        cover = P.coverage_counts(self.units(), self.reports(), self.RULES, VOCAB, SOURCES)
        self.assertEqual((prof["OR"], prof["D"]), (cover["OR"], cover["D"]))

    def test_r_is_bounded_by_the_number_of_oc_claims_on_a_random_toy_world(self):
        _, inputs = toy_world(0)
        r = P.r1_accessibility(inputs.class_units, inputs.reports[:60], inputs.rules, inputs.vocab, inputs.sources)
        self.assertTrue(all(isinstance(v, int) and 0 <= v <= len(inputs.class_units) for v in r))


class FeatureKeyTests(unittest.TestCase):
    def test_the_key_is_m_n_r_oc_k_or_k_d_with_the_weights_unchanged(self):
        self.assertEqual(P.FEATURES, ("M", "n", "rOC", "kOR", "kD"))
        self.assertEqual(P.WEIGHTS, (F(1, 4), F(1, 4), F(1, 6), F(1, 6), F(1, 6)))

    def test_a_constant_dimension_gets_one_half_and_its_weight_is_never_redistributed(self):
        const = [3] * 8
        vary = [0, 1, 2, 3, 4, 5, 6, 7]
        # only M varies: every distance is 1/4 |dz_M| (the other weights are not added to it); the maximal distance is 1/4
        r = P.pair_sources(vary, const, const, const, const)
        self.assertEqual(r.z[1:], tuple((F(1, 2),) * 8 for _ in range(4)))
        z = [P.rank_z(v) for v in (vary, const, const, const, const)]
        self.assertEqual(P.distance(z, 0, 7), F(1, 4))
        self.assertEqual(P.distance(z, 0, 1), F(1, 4) * F(1, 7))
        # only r^OC varies: its weight stays 1/6
        z = [P.rank_z(v) for v in (const, const, vary, const, const)]
        self.assertEqual(P.distance(z, 0, 7), F(1, 6))
        self.assertEqual(P.WEIGHTS, (F(1, 4), F(1, 4), F(1, 6), F(1, 6), F(1, 6)))  # not modified by any call

    def test_the_third_feature_is_r_oc_the_pairing_uses_it(self):
        const = [0] * 8
        r_oc = [0, 5, 0, 5, 0, 5, 0, 5]  # sources of equal r^OC are matched: (0,2), (1,3), ...
        r = P.pair_sources(const, const, r_oc, const, const)
        self.assertEqual(r.matching, ((0, 2), (1, 3), (4, 6), (5, 7)))
        self.assertEqual(r.total, 0)
        # a constant third feature leaves the matching to the others
        self.assertEqual(P.pair_sources(const, const, const, const, const).matching, ((0, 1), (2, 3), (4, 5), (6, 7)))
        # the weight of the third dimension is 1/6, not the 1/4 of the first two: the distance of unequal sources differs
        z3 = [P.rank_z(v) for v in (const, const, r_oc, const, const)]
        z1 = [P.rank_z(v) for v in (r_oc, const, const, const, const)]
        self.assertEqual(P.distance(z3, 0, 1) / P.distance(z1, 0, 1), F(2, 3))


if __name__ == "__main__":
    unittest.main()
