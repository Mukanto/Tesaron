"""The two ways of `facts` on hand-made and generated worlds, their differences, invariance and what can be read.

Generated worlds lie under the prefix "v09-test/". Of their degrees nothing is printed; the assertions are about the
structure and the equality of the ways.
"""

from __future__ import annotations

import inspect
import os
import random
import subprocess
import sys
import unittest
from dataclasses import FrozenInstanceError, replace
from unittest import mock

from sharing_common import (ENTITIES, ROOT, F, Atom, EpistemicStatus, MeaningUnit, Membership, adapter, generated,
                            random_world)

from counting import checks

from facts import common, first, learn, second

from facts_common import fact_world, heavy_fact, spec_example


def agree(test, world, label):
    for estimator in learn.ESTIMATORS:
        one, other = (learn.learn(world, estimator, ways) for ways in ("first", "fast"))
        both = learn.learn(world, estimator, "both")
        test.assertTrue(both == one, f"{label} {estimator}: both returns the first way")
        test.assertTrue(one.pairs == other.pairs, f"{label} {estimator}: m, h, weights")
        test.assertTrue([(f.entity, f.checks) for f in one.facts] == [(f.entity, f.checks) for f in other.facts],
                        f"{label} {estimator}: facts")
        test.assertTrue(all(abs(a.pi - b.pi) <= 1e-9 for a, b in zip(one.facts, other.facts)), f"{label}: pi")
        test.assertEqual(set(one.degrees), set(other.degrees))
        test.assertTrue(all(abs(one.degrees[s] - other.degrees[s]) <= F(2, 10 ** 9) for s in one.degrees),
                        f"{label} {estimator}: degrees")
        test.assertTrue(all(10 ** 9 % d.denominator == 0 for d in one.degrees.values()), f"{label}: rounded")


class Ways(unittest.TestCase):
    def test_hand_made(self):
        for label, world in (("example", spec_example(False)), ("heavy", heavy_fact(violated_every=3))):
            agree(self, world, label)
        for seed in range(3):
            agree(self, fact_world(seed), f"facts {seed}")
            agree(self, random_world(seed), f"random {seed}")

    def test_generated(self):
        pair = generated(0)
        anchors = []
        for name, world in (("on", pair.on), ("off", pair.off)):
            adapted = adapter.adapt(world.A.system_input)
            agree(self, adapted, name)
            for estimator in learn.ESTIMATORS:
                found = learn.learn(adapted, estimator, "first")
                self.assertEqual([f.checks for f in found.facts], [14] * 8, f"{name} {estimator}")
                self.assertEqual([p.m for p in found.pairs], [40] * 4)
                if estimator == "s14rf":
                    anchors.append(dict(found.degrees))
        self.assertTrue(anchors[0] == anchors[1], "S-14RF does not depend on the copying")

    def test_system_input_and_adapted_form_are_the_same(self):
        world = generated(0).on.A.system_input
        self.assertTrue(learn.learn(world, "s16f", "both") == learn.learn(adapter.adapt(world), "s16f", "both"))


class Differences(unittest.TestCase):
    """A difference of the two ways is not passed over."""

    def changed(self, change):
        original = second.run

        def other(adapted, name, anchor=None):
            return change(original(adapted, name, anchor))

        with mock.patch.object(second, "run", other):
            learn.learn(fact_world(1), "s16f", "both")

    @staticmethod
    def pairs(**change):
        return lambda outcome: outcome._replace(pairs=tuple(p._replace(**change) for p in outcome.pairs))

    @staticmethod
    def facts(**change):
        return lambda outcome: outcome._replace(
            facts=tuple(f._replace(**{k: v(f) for k, v in change.items()}) for f in outcome.facts))

    @staticmethod
    def degrees(by):
        return lambda outcome: outcome._replace(degrees={s: v + by for s, v in outcome.degrees.items()})

    def test_raises(self):
        for message, change in (("weights", self.pairs(weight=F(1, 3))), ("m of", self.pairs(m=1)),
                                ("h of", self.pairs(h=1)), ("class facts", self.facts(checks=lambda f: f.checks + 1)),
                                ("degrees", self.degrees(F(2, 10 ** 8))),
                                ("a pi", self.facts(pi=lambda f: f.pi + 2e-6)),
                                ("a pi", self.facts(pi=lambda f: float("nan")))):
            with self.subTest(message=message), self.assertRaisesRegex(learn.WaysDiffer, message):
                self.changed(change)

    def test_tolerance(self):
        self.changed(self.degrees(F(1, 10 ** 8)))
        self.changed(self.facts(pi=lambda f: f.pi + 5e-7))

    def test_checks(self):
        with mock.patch.object(checks, "by_scan", lambda adapted: checks.by_truth_table(adapted)[1:]):
            with self.assertRaisesRegex(learn.WaysDiffer, "checks"):
                learn.learn(fact_world(1), "s14rf", "both")


class Anchor(unittest.TestCase):
    def moved(self, by):
        original = second.anchor_of

        def other(adapted, found, facts):
            anchor, *rest = original(adapted, found, facts)
            return ({s: value + by for s, value in anchor.items()}, *rest)

        return mock.patch.object(second, "anchor_of", side_effect=other)

    def test_a_difference_of_one_rounding_step_passes(self):
        world = fact_world(1)
        recorded = first.run(world, "s16f")
        unmoved = learn.learn(world, "s16f", "both")
        for by in (F(1, 10 ** 9), -F(1, 10 ** 9), learn.CLOSE):
            with self.subTest(by=by), self.moved(by) as spy:
                self.assertEqual(learn.learn(world, "s16f", "both"), unmoved)
                self.assertEqual(spy.call_count, 1)  # the second way did compute its own
                other = second.run(world, "s16f", anchor=recorded.anchor)
                self.assertEqual(other.anchor, {s: v + by for s, v in recorded.anchor.items()})
                self.assertEqual(other.pairs, recorded.pairs)

    def test_fast_uses_its_own_anchor(self):
        world = fact_world(1)
        recorded = first.run(world, "s16f")
        self.assertLess(min(p.weight for p in recorded.pairs if p.weight is not None), 1)
        with self.moved(F(1, 10 ** 6)):
            self.assertNotEqual(learn.learn(world, "s16f", "fast").pairs, recorded.pairs)

    def test_a_larger_difference_raises(self):
        for by in (learn.CLOSE + F(1, 10 ** 9), -2 * learn.CLOSE):
            with self.subTest(by=by), self.moved(by), self.assertRaisesRegex(learn.WaysDiffer, "the anchor"):
                learn.learn(fact_world(1), "s16f", "both")


def renamed(world, rng) -> tuple:
    """The world with other names of sources and entities, the reports in another order and with other row ids."""
    sources = dict(zip(world.sources, rng.sample(world.sources, len(world.sources))))
    entities = dict(zip(ENTITIES, rng.sample(ENTITIES, len(ENTITIES))))
    numbers = rng.sample(range(len(world.reports)), len(world.reports))
    reports = [replace(r, row_id=f"R{n:04d}", source=sources[r.source],
                       atom=Atom(r.atom.pred, tuple(entities[x] for x in r.atom.args)))
               for r, n in zip(world.reports, numbers)]
    rng.shuffle(reports)
    units = {}
    for atom in world.class_units:
        unit = MeaningUnit(Atom(atom.pred, (entities[atom.args[0]],)), Membership(1.0), Membership(0.0), (),
                           EpistemicStatus.OBSERVED)
        units[unit.atom] = unit
    other = adapter.Adapted(world.entities, world.sources, world.vocabulary, world.rules, tuple(reports), units,
                            world.fit)
    return other, sources, entities


class Invariance(unittest.TestCase):
    def test_names_and_order(self):
        for seed in range(3):
            world = fact_world(seed)
            other, sources, entities = renamed(world, random.Random(1000 + seed))
            for estimator in learn.ESTIMATORS:
                one, two = first.run(world, estimator), first.run(other, estimator)
                for name, value in one.q.items():
                    self.assertAlmostEqual(two.q[sources.get(name, name)], value, delta=1e-12,
                                           msg=f"world {seed} {estimator} {name}")
                self.assertTrue(all(abs(two.degrees[sources[s]] - d) <= F(1, 10 ** 9) for s, d in one.degrees.items()))
                self.assertEqual(sorted((tuple(sorted(sources[s] for s in p.sources)), p.m, p.h, p.weight)
                                        for p in one.pairs), [tuple(p) for p in two.pairs])
                expected = sorted((entities[f.entity], f.checks, f.pi) for f in one.facts)
                self.assertEqual([(e, n) for e, n, _ in expected], [(f.entity, f.checks) for f in two.facts])
                for (_, _, pi), found in zip(expected, two.facts):
                    self.assertAlmostEqual(found.pi, pi, delta=1e-12)


class Inputs(unittest.TestCase):
    def test_signatures(self):
        for function, names in ((learn.learn, ["system_input_A", "estimator", "ways"]),
                                (first.run, ["adapted", "estimator"]),
                                (second.run, ["adapted", "estimator", "anchor"])):
            self.assertEqual(list(inspect.signature(function).parameters), names)

    def test_world_generator_is_not_loaded(self):
        code = ("import sys; sys.path.insert(0, sys.argv[1]); from facts import learn; "
                "print(sorted(n for n in sys.modules if n.split('.')[0] in ('worlds', 'explore', 'choice')))")
        done = subprocess.run([sys.executable, "-B", "-c", code, str(ROOT)], capture_output=True, text=True,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "[]"), done.stderr)

    def test_result_cannot_be_changed(self):
        result = learn.learn(fact_world(1), "s16f", "both")
        with self.assertRaises(FrozenInstanceError):
            result.steps = 0
        for mapping in (result.degrees, result.anchor):
            with self.assertRaises(TypeError):
                mapping["s0"] = F(1)
        for item, field in ((result.pairs[0], "m"), (result.facts[0], "pi")):
            with self.assertRaises(AttributeError):
                setattr(item, field, 0)
        self.assertIsInstance(result.pairs, tuple)
        self.assertIsInstance(result.facts, tuple)
        self.assertEqual(common.ESTIMATORS, ("s14rf", "s14f", "s16f"))


if __name__ == "__main__":
    unittest.main()
