"""The identities on development pairs and the hand-made examples; each of them broken by a deliberate change."""

from __future__ import annotations

import unittest
from fractions import Fraction
from unittest import mock

import gate_common as gc
from gate_common import F, PLACE, SOURCES

from evaluation import arms, as_adapted  # noqa: E402

from facts import first, second  # noqa: E402
from facts import learn as facts_learn  # noqa: E402

from gatetest import examples, experiments, identities, pools  # noqa: E402


def degrees_by_way(adapted, estimator="s14f"):
    return {way: dict(facts_learn.learn(adapted, estimator, way).degrees) for way in ("first", "fast")}


def observe(seed=0):
    return experiments.observe("one", gc.pair_of("one", seed), seed, ways="fast", direct_mean=False, place=PLACE)


class Holding(unittest.TestCase):
    def test_on_development_pairs(self):
        for seed in range(2):
            found = observe(seed)
            self.assertEqual(found.holds, dict.fromkeys(("N6", "T", *experiments.IDENTITIES), True), seed)

    def test_d_claims_are_not_empty(self):
        pair = gc.pair_of("one", 0)
        numbers = arms.synthetic(pools.rho_of(pair)).numbers()
        claims, auc = identities.d_claims(pair.on.B, numbers)
        self.assertGreater(len(claims), 10)
        self.assertEqual(identities.d_claims(pair.off.B, numbers), (claims, auc))


class Broken(unittest.TestCase):
    """Each identity fails when what it says is made false."""

    def test_equal_degrees(self):
        unequal = {name: F(1, 2) for name in SOURCES}
        unequal["s0"] = F(3, 5)
        with mock.patch.object(pools, "equal_vector", lambda: unequal):
            self.assertFalse(observe().holds["equal"])

    def test_d_claims(self):
        pair = gc.pair_of("one", 0)
        other = gc.pair_of("one", 1)
        rho = pools.rho_of(pair)
        self.assertTrue(identities.same_d(pair, rho))
        swapped = type(pair)(pair.on, other.off, pair.reference_on, pair.reference_off, pair.shared, pair.habits,
                             pair.records)
        self.assertFalse(identities.same_d(swapped, rho))

    def test_s14rf_of_the_two_versions(self):
        real = facts_learn.learn

        def turned(world, estimator, ways):
            found = real(world, estimator, ways)
            if estimator == "s14rf" and world is turned.off:
                return real(world, "s14f", ways)
            return found

        pair = gc.pair_of("one", 0)
        turned.off = as_adapted(pair.off.A.system_input)
        with mock.patch.object(experiments, "as_adapted",
                               lambda system: turned.off if system is pair.off.A.system_input else as_adapted(system)):
            with mock.patch.object(facts_learn, "learn", turned):
                self.assertFalse(observe().holds["s14rf"])

    def test_weights_of_one(self):
        adapted = as_adapted(gc.pair_of("one", 0).on.A.system_input)
        plain = degrees_by_way(adapted)
        self.assertTrue(identities.weights_one(adapted, plain))
        self.assertNotEqual(dict(facts_learn.learn(adapted, "s16f", "fast").degrees), plain["fast"])
        self.assertFalse(identities.weights_one(adapted, degrees_by_way(adapted, "s14rf")))
        weighted = [p.weight for p in facts_learn.learn(adapted, "s16f", "fast").pairs if p.weight is not None]
        self.assertLess(min(weighted), 1)  # the weight function is back after the identity

    def test_weights_one_is_compared_by_both_ways(self):
        adapted = as_adapted(gc.pair_of("one", 0).on.A.system_input)
        plain = degrees_by_way(adapted)
        for way in ("first", "fast"):
            changed = dict(plain)
            changed[way] = {**plain[way], "s0": plain[way]["s0"] + F(1, 10 ** 9)}
            self.assertFalse(identities.weights_one(adapted, changed), way)


class HandMade(unittest.TestCase):
    def test_weights(self):
        found = examples.weights()
        self.assertTrue(found["holds"])
        self.assertEqual(found["v"], ["1/2", "1/2"])

    def test_weights_ignored_by_either_way(self):
        for module in (first, second):
            with mock.patch.object(module, "weight_s16", lambda a, m, h: Fraction(1)):
                self.assertFalse(examples.weights()["holds"], module.__name__)

    def test_one_check(self):
        found = examples.one_check()
        self.assertGreaterEqual(len(found), 2)
        for entry in found:
            self.assertTrue(entry["holds"])
            self.assertEqual(entry["checks_per_fact"], 1)
            self.assertLessEqual(max(entry["first"], entry["second"]), 1e-12)
        for rows, facts in examples.ONE_CHECK:  # the inputs say something
            degrees = facts_learn.learn(examples.world(rows, facts), "s14f", "both").degrees
            self.assertGreater(max(degrees.values()) - min(degrees.values()), 0.1)

    def test_a_fact_in_two_checks_is_not_of_this_kind(self):
        rows, facts = examples.ONE_CHECK[0]
        twice = ((*rows, ("s4", "+0", 1), ("s5", "-1", 1)), facts)
        with mock.patch.object(examples, "ONE_CHECK", (twice, examples.ONE_CHECK[1])):
            found = examples.one_check()
        self.assertEqual([entry["holds"] for entry in found], [False, True])

    def test_disagreement_with_s14_fails(self):
        with mock.patch.object(examples, "CLOSE_ONE_CHECK", -1.0):
            self.assertEqual([entry["holds"] for entry in examples.one_check()], [False, False])


if __name__ == "__main__":
    unittest.main()
