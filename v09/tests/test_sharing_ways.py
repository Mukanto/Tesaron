"""The two ways on hand-made and generated worlds, invariance under names and order, what the estimators can read."""

from __future__ import annotations

import inspect
import os
import random
import subprocess
import sys
import unittest
from dataclasses import FrozenInstanceError, replace
from fractions import Fraction
from types import SimpleNamespace
from unittest import mock

from sharing_common import ROOT, F, adapter, common_atoms, fixture, frozen_example, generated, random_world

from counting import checks

from sharing import common, first, learn, second

SEEDS_RANDOM = range(4)
SEEDS_GENERATED = (0,)


def facts(result) -> list:
    return [(t.sources, t.m, t.h, t.left_out) for t in result.pairs]


class Ways(unittest.TestCase):
    def assert_both(self, world, label):
        for estimator in learn.ESTIMATORS:
            one, other = (learn.learn(world, estimator, ways) for ways in ("first", "fast"))
            both = learn.learn(world, estimator, "both")
            self.assertEqual(both, one, f"{label} {estimator}: both returns the first way")
            self.assertTrue(facts(one) == facts(other), f"{label} {estimator}: m, h, left out")
            if estimator == "s16":
                self.assertTrue([t.weight for t in one.pairs] == [t.weight for t in other.pairs], f"{label}: weights")
            self.assertTrue(all(abs(one.degrees[s] - other.degrees[s]) <= learn.CLOSE for s in one.degrees),
                            f"{label} {estimator}: degrees")
            self.assertEqual(set(one.degrees), set(other.degrees))
            self.assertTrue(all(10 ** 9 % d.denominator == 0 and F(1, 133) <= d <= F(132, 133)
                                for d in one.degrees.values()), f"{label} {estimator}: rounded and inside the bounds")

    def test_hand_made(self):
        self.assert_both(frozen_example(), "example")
        for seed in SEEDS_RANDOM:
            self.assert_both(random_world(seed), f"random {seed}")

    def test_random_worlds_reach_both_sides_of_the_filter(self):
        out = [t.left_out for seed in SEEDS_RANDOM for t in learn.learn(random_world(seed), "s15c", "first").pairs]
        self.assertIn(True, out)
        self.assertIn(False, out)

    def test_generated(self):
        for seed in SEEDS_GENERATED:
            pair = generated(seed)
            for name, world in (("on", pair.on), ("off", pair.off)):
                adapted = adapter.adapt(world.A.system_input)
                self.assert_both(adapted, f"pair {seed} {name}")
                for estimator in learn.ESTIMATORS:
                    result = learn.learn(adapted, estimator, "first")
                    self.assertEqual([(t.m, t.sources[0] < t.sources[1]) for t in result.pairs], [(40, True)] * 4)

    def test_system_input_and_adapted_form_are_the_same(self):
        world = generated(0).on.A.system_input
        self.assertEqual(learn.learn(world, "s16", "both"), learn.learn(adapter.adapt(world), "s16", "both"))

    def test_result_cannot_be_changed(self):
        result = learn.learn(frozen_example(), "s16", "both")
        with self.assertRaises(FrozenInstanceError):
            result.steps = 0
        with self.assertRaises(TypeError):
            result.degrees["s0"] = F(1)
        with self.assertRaises(AttributeError):
            result.pairs[0].m = 0
        self.assertIsInstance(result.pairs, tuple)


class Differences(unittest.TestCase):
    """A difference of the two ways is not passed over."""

    def changed(self, estimator, **change):
        original = second.run

        def other(adapted, name, anchor=None):
            outcome = original(adapted, name, anchor)
            if "degrees" in change:
                return outcome._replace(degrees={s: v + change["degrees"] for s, v in outcome.degrees.items()})
            return outcome._replace(pairs=tuple(t._replace(**change) for t in outcome.pairs))

        with mock.patch.object(second, "run", other):
            learn.learn(frozen_example(), estimator, "both")

    def test_raises(self):
        for estimator, change in (("s15", {"left_out": False}), ("s15c", {"left_out": True}),
                                  ("s16", {"weight": F(1, 3)}), ("s17", {"h": 6}),
                                  ("s17", {"degrees": F(2, 10 ** 8)})):
            with self.subTest(estimator=estimator, change=change), self.assertRaises(learn.WaysDiffer):
                self.changed(estimator, **change)

    def test_tolerance(self):
        self.changed("s17", degrees=F(1, 10 ** 8))
        self.changed("s17", weight=0.5)  # the weights of s17 are not compared

    def test_checks(self):
        with mock.patch.object(checks, "by_scan", lambda adapted: checks.by_truth_table(adapted)[1:]):
            with self.assertRaises(learn.WaysDiffer):
                learn.learn(frozen_example(), "s14r", "both")


class Anchor(unittest.TestCase):
    """The second way's own anchor is moved; the world has degrees far from 1/2 and S-16 weights below 1."""

    def setUp(self):
        rows = common_atoms("s0", "s1", 40, 40)
        for topic in range(200, 230):
            rows += [("s0", "+2", topic), ("s1", "-3", topic), ("s2", "+4", topic)]
        self.world = fixture(rows)

    def moved(self, by):
        original = second.anchor_of

        def other(adapted, found):
            anchor, *rest = original(adapted, found)
            return ({s: value + by for s, value in anchor.items()}, *rest)

        return mock.patch.object(second, "anchor_of", side_effect=other)

    def test_a_difference_of_one_rounding_step_passes(self):
        for estimator in ("s15", "s16"):
            recorded = first.run(self.world, estimator)
            self.assertGreater(recorded.anchor["s0"], F(9, 10))
            unmoved = learn.learn(self.world, estimator, "both")
            for by in (F(1, 10 ** 9), -F(1, 10 ** 9), learn.CLOSE):
                with self.subTest(estimator=estimator, by=by), self.moved(by) as spy:
                    self.assertEqual(learn.learn(self.world, estimator, "both"), unmoved)
                    self.assertEqual(spy.call_count, 1)  # the second way did compute its own
                    other = second.run(self.world, estimator, anchor=recorded.anchor)
                    self.assertEqual(other.anchor, {s: v + by for s, v in recorded.anchor.items()})
                    self.assertEqual(facts(other), facts(recorded))
                    self.assertEqual([t.weight for t in other.pairs], [t.weight for t in recorded.pairs])

    def test_fast_uses_its_own_anchor(self):
        recorded = first.run(self.world, "s16")
        self.assertLess(recorded.pairs[0].weight, 1)
        with self.moved(F(1, 10 ** 9)):
            self.assertNotEqual(learn.learn(self.world, "s16", "fast").pairs[0].weight, recorded.pairs[0].weight)

    def test_a_larger_difference_raises(self):
        for estimator in ("s15", "s16"):
            for by in (learn.CLOSE + F(1, 10 ** 9), -2 * learn.CLOSE):
                with self.subTest(estimator=estimator, by=by), self.moved(by), \
                        self.assertRaisesRegex(learn.WaysDiffer, "the anchor"):
                    learn.learn(self.world, estimator, "both")

    def test_only_s15_and_s16_have_an_anchor_to_compare(self):
        for estimator in learn.ESTIMATORS:
            for way in (first.run, second.run):
                self.assertEqual(way(self.world, estimator).anchor is not None, estimator in ("s15", "s16"), estimator)


class Invariance(unittest.TestCase):
    def test_names_and_order(self):
        for seed in SEEDS_RANDOM:
            world = random_world(seed)
            rng = random.Random(1000 + seed)
            renamed = dict(zip(world.sources, rng.sample(world.sources, len(world.sources))))
            reports = [replace(r, source=renamed[r.source]) for r in world.reports]
            rng.shuffle(reports)
            other = adapter.Adapted(world.entities, world.sources, world.vocabulary, world.rules, tuple(reports),
                                    world.class_units, world.fit)
            for estimator in learn.ESTIMATORS:
                one, two = (learn.learn(w, estimator, "first") for w in (world, other))
                self.assertTrue({renamed[s]: d for s, d in one.degrees.items()} == dict(two.degrees),
                                f"world {seed} {estimator}: degrees")
                self.assertEqual((one.steps, one.at_limit), (two.steps, two.at_limit))
                self.assertEqual(sorted((tuple(sorted(renamed[s] for s in t.sources)), t.m, t.h, t.left_out,
                                         t.weight) for t in one.pairs),
                                 [(t.sources, t.m, t.h, t.left_out, t.weight) for t in two.pairs])
                fast = learn.learn(other, estimator, "fast").degrees
                self.assertTrue(all(abs(fast[s] - two.degrees[s]) <= learn.CLOSE for s in fast))


class Inputs(unittest.TestCase):
    def test_signatures(self):
        for function, names in ((learn.learn, ["system_input_A", "estimator", "ways"]),
                                (first.run, ["adapted", "estimator"]),
                                (second.run, ["adapted", "estimator", "anchor"])):
            self.assertEqual(list(inspect.signature(function).parameters), names)

    def test_world_generator_is_not_loaded(self):
        code = ("import sys; sys.path.insert(0, sys.argv[1]); from sharing import learn; "
                "print(sorted(n for n in sys.modules if n.split('.')[0] in ('worlds', 'explore')))")
        done = subprocess.run([sys.executable, "-B", "-c", code, str(ROOT)], capture_output=True, text=True,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "[]"), done.stderr)

    def test_only_the_input_of_a(self):
        """An object that offers the adapted input and nothing else is enough."""
        world = frozen_example()
        for estimator in learn.ESTIMATORS:
            self.assertEqual(learn.learn(world, estimator, "both").estimator, estimator)

    def test_unusable_fit(self):
        world = frozen_example()
        unusable = adapter.Adapted(world.entities, world.sources, world.vocabulary, world.rules, world.reports,
                                   world.class_units, SimpleNamespace(usable=False))
        refuse = mock.Mock(side_effect=AssertionError("computed"))
        with mock.patch.object(first, "run", refuse), mock.patch.object(second, "run", refuse):
            for ways in ("first", "fast", "both"):
                with self.assertRaises(learn.UnusableFit):
                    learn.learn(unusable, "s15", ways)


if __name__ == "__main__":
    unittest.main()
