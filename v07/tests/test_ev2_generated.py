"""Task test 3: generated worlds (namespace `diagnostic`, prefix `evaluation-part2/`).

On normal pairs `evaluate` only ever returns sealed results, and they stay closed. Degrees that were not learned are
evaluated openly; their values are compared, never printed: every assertion on them uses `assertTrue` with its own
message. N1 and P1 are open gate worlds; an N5 pair gives K alone.
"""

from __future__ import annotations

import unittest
from fractions import Fraction

from evaluation import arms, seal, truth
from evaluation import pair as P
from evaluation.degrees import LEARNED_ARMS
from tests import test_ev2_common as common
from tests.helpers import full_only, size

NORMAL_SEEDS = tuple(range(1, size(20, 100) + 1))
BOTH_SEEDS = NORMAL_SEEDS[:size(2, 4)]
DIRECT_SEEDS = BOTH_SEEDS[:size(1, 4)]
THREE_HALVES = Fraction(3, 2)


def reference(pair) -> arms.Degrees:
    return arms.of_reliability(truth.reliabilities(pair))


def reversed_order(degrees) -> arms.Degrees:
    """The same values with the order of the sources turned round (the values are pairwise different)."""
    values = list(degrees.values.values())
    ranks = sorted(range(len(values)), key=values.__getitem__)
    order = [None] * len(values)
    for rank, source in enumerate(ranks):
        order[source] = ranks[len(values) - 1 - rank]
    return arms.reassigned(degrees, order)


class NormalPairs(unittest.TestCase):
    def test_evaluate_seals_on_both_ways_and_on_fast_ways(self):
        done = 0
        for seed in NORMAL_SEEDS:
            out = P.evaluate(common.normal_pair(seed), ways="both" if seed in BOTH_SEEDS else "fast",
                             direct_mean=seed in DIRECT_SEEDS)
            self.assertTrue(type(out) is seal.Sealed, f"seed {seed}: the result is not sealed")
            self.assertTrue(out.eligible, f"seed {seed}: not eligible")
            self.assertEqual(repr(out), "Sealed(eligible=True)")
            done += 1
        self.assertGreaterEqual(done, 20)

    def test_the_reference_gives_half_of_its_own_values(self):
        """Gate state T: with the reference in the place of the learned degrees C2 = G(r)/2 and C4 = Delta(r)/2."""
        done = 0
        for seed in NORMAL_SEEDS:
            pair = common.normal_pair(seed)
            given = P.evaluate_given(pair, reference(pair))
            self.assertTrue(type(given) is P.Given and given.eligible, f"seed {seed}: no open result")
            self.assertTrue(type(given.G) is Fraction and type(given.delta["Delta"]) is Fraction, f"seed {seed}: type")
            self.assertTrue(given.C2 == given.G / 2, f"seed {seed}: C2 is not half of G")
            self.assertTrue(given.C4 == given.delta["Delta"] / 2, f"seed {seed}: C4 is not half of Delta")
            done += 1
        self.assertGreaterEqual(done, 20)

    def test_the_reversed_reference(self):
        """Gate state N6: C2 = -(3/2) G(r)."""
        done = 0
        for seed in NORMAL_SEEDS:
            pair = common.normal_pair(seed)
            straight = reference(pair)
            backwards = reversed_order(straight)
            self.assertEqual(backwards.origin, "reliability")
            of_reference, of_reversed = P.evaluate_given(pair, straight), P.evaluate_given(pair, backwards)
            self.assertTrue(of_reversed.G == -of_reference.G, f"seed {seed}: G does not change its sign")
            self.assertTrue(of_reversed.C2 == -THREE_HALVES * of_reference.G, f"seed {seed}: C2")
            done += 1
        self.assertGreaterEqual(done, 20)

    def test_counts_are_open_to_evaluate_given_on_both_ways(self):
        pair = common.normal_pair(NORMAL_SEEDS[0])
        counts = arms.learn(pair.A.system_input, "count", "fast")
        self.assertEqual(counts.origin, "structure")
        fast = P.evaluate_given(pair, counts)
        both = P.evaluate_given(pair, counts, ways="both", direct_mean=size(0, 1) == 1)
        same = (fast.G, fast.M, fast.C2, fast.C4) == (both.G, both.M, both.C2, both.C4)
        self.assertTrue(same, "the two ways differ")

    def test_learned_degrees_are_refused_openly(self):
        pair = common.normal_pair(NORMAL_SEEDS[0])
        for arm in (*LEARNED_ARMS, "equal"):
            with self.subTest(arm=arm):
                with self.assertRaises(ValueError):
                    P.evaluate_given(pair, arms.learn(pair.A.system_input, arm, "fast"))

    def test_only_an_admitted_pair_counts_as_a_study_pair(self):
        """A diagnostic pair fails the admission check of the study namespace. (No pair of the study is generated.)"""
        from worldgen import spec2, verify
        configuration = spec2.LockedConfiguration(spec2.VERSION, "NORMAL", common.G_SETTING, common.J_SETTING)
        with self.assertRaises(verify.AdmissionError):
            P.study_pair(common.normal_pair(1), 1, configuration)


class GateWorlds(unittest.TestCase):
    def test_n5_with_differing_reliabilities_has_k_zero_on_every_pair(self):
        done = 0
        seed = 0
        while done < size(20, 100):
            pair = common.n5_pair(seed)
            seed += 1
            if len(set(pair.reliabilities)) == 1:  # the branch with equal reliabilities
                continue
            out = common.fast(pair)
            self.assertTrue(type(out) is P.OnlyK and out.eligible, f"seed {seed - 1}: not K alone")
            self.assertTrue(out.K == 0, f"seed {seed - 1}: K is not zero")
            learned = [arms.learn(pair.A.system_input, arm, "fast") for arm in ("rules", "no_rules")]
            self.assertTrue(learned[0] == learned[1], f"seed {seed - 1}: the arms differ")
            done += 1

    def test_the_broken_generator_gives_counts_the_values_of_the_reference(self):
        """Gate state B1: n/(n+1) orders the sources as the reliabilities do."""
        done = 0
        for seed in range(1, size(20, 100) + 1):
            pair = common.b1_pair(seed)
            counts = P.evaluate_given(pair, arms.learn(pair.A.system_input, "count", "fast"))
            of_reference = P.evaluate_given(pair, reference(pair))
            self.assertTrue(counts.eligible, f"seed {seed}: not eligible")
            self.assertTrue(counts.G == of_reference.G, f"seed {seed}: G differs")
            self.assertTrue(counts.delta["Delta"] == of_reference.delta["Delta"], f"seed {seed}: Delta differs")
            done += 1
        self.assertGreaterEqual(done, 20)

    def test_the_broken_generator_is_sealed_under_evaluate(self):
        """B1 is not one of the open gate worlds."""
        out = common.fast(common.b1_pair(1))
        self.assertTrue(type(out) is seal.Sealed, "not sealed")

    def test_n5_with_the_other_theory_on_both_ways(self):
        """The second way of this theory is the piece-by-piece one against the frozen estimator."""
        seed = next(s for s in range(64) if len(set(common.n5_pair(s).reliabilities)) > 1)
        out = P.evaluate(common.n5_pair(seed), ways="both", direct_mean=False)
        self.assertTrue(type(out) is P.OnlyK and out.K == 0, "not K alone with K = 0")

    def test_n1_and_p1_are_open(self):
        for name, pair in (("N1", common.n1_pair(1)), ("P1", common.p1_pair(1))):
            with self.subTest(world=name):
                out = common.fast(pair)
                self.assertTrue(type(out) is P.Result and out.eligible, "no open result")

    @full_only
    def test_n1_and_p1_on_both_ways(self):
        for name, pair in (("N1", common.n1_pair(1)), ("P1", common.p1_pair(1))):
            with self.subTest(world=name):
                out = P.evaluate(pair, ways="both", direct_mean=True)
                self.assertTrue(type(out) is P.Result and out == common.fast(pair), "the two ways differ")


if __name__ == "__main__":
    unittest.main()
