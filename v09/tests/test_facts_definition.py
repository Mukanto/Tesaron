"""The fact-level estimators against the specification: the example of section 3, the plain enumeration, the relations to
the older estimators, hard cases and refused inputs."""

from __future__ import annotations

import random
import unittest
from dataclasses import replace
from fractions import Fraction
from types import SimpleNamespace
from unittest import mock

import numpy as np

from sharing_common import ENTITIES, F, fixture

from counting import checks, weighted

from sharing import common as shared
from sharing import first as sharing_first
from sharing import learn as sharing_learn
from sharing import second as sharing_second

from facts import common, first, learn, second

from facts_common import (SOURCES, class_check, enumerate_patterns, fact_world, heavy_fact, spec_example)

HALF = F(1, 2)
THREE = ("s0", "s1", "s2")
NAMES = (*THREE, checks.CLASS_FACTS)
# SPEC section 3: R, W, pi, w of s0 and s1 in the first check, w of s0 and s2 in the second, the new q of s0, s1, s2
# and of the facts, and the same with S-14
EXAMPLE = {
    True: dict(R=F(25, 16), W=F(9, 16), pi=F(3, 28), w1=F(1, 7), w2=F(1, 7),
               q=(F(19, 28), F(13, 21), F(13, 21), F(53, 84)), s14=(F(2, 3), F(11, 18), F(11, 18), F(2, 3))),
    False: dict(R=F(15, 16), W=F(15, 16), pi=F(1, 4), w1=F(1, 5), w2=F(2, 5),
                q=(F(3, 5), F(3, 5), F(8, 15), F(7, 12)), s14=(F(13, 21), F(11, 18), F(23, 42), F(13, 21))),
}


def start(names=NAMES) -> dict:
    return {name: 0.75 for name in names}


class Example(unittest.TestCase):
    """Every number of section 3, both ways."""

    def assert_near(self, found, exact, what):
        self.assertLess(abs(Fraction(found) - exact), F(1, 10 ** 15), what)

    def test_the_checks(self):
        for holds, expected in EXAMPLE.items():
            world = spec_example(holds)
            found = checks.by_truth_table(world)
            self.assertEqual([(c.kind, c.holds) for c in found],
                             [("with_class_fact", True), ("with_class_fact", holds)])
            of_first = first.facts_of(found, world)
            self.assertEqual({e: len(c) for e, c in of_first.items()}, {ENTITIES[0]: 2})
            self.assertEqual(second.facts_of(checks.by_scan(world), world),
                             {ENTITIES[0]: [("s0", "s1", 0), ("s0", "s2", int(not holds))]})

    def test_first_way_step_by_step(self):
        for holds, expected in EXAMPLE.items():
            world = spec_example(holds)
            its = first.facts_of(checks.by_truth_table(world), world)[ENTITIES[0]]
            right, wrong, pi = first.fact_probabilities(its, start())
            self.assert_near(right, expected["R"], "R")
            self.assert_near(wrong, expected["W"], "W")
            self.assert_near(pi, expected["pi"], "pi")
            self.assert_near(first.member_wrong(0.75, 0.75, True, pi), expected["w1"], "w in the first check")
            self.assert_near(first.member_wrong(0.75, 0.75, holds, pi), expected["w2"], "w in the second check")
            new, of_step = first.fact_step([], [], {ENTITIES[0]: its}, start())
            self.assert_near(of_step[ENTITIES[0]], expected["pi"], "pi of the step")
            for name, value in zip(NAMES, expected["q"]):
                self.assert_near(new[name], value, f"new q of {name}")

    def test_second_way_step_by_step(self):
        for holds, expected in EXAMPLE.items():
            world = spec_example(holds)
            its = second.facts_of(checks.by_scan(world), world)
            system = second.System([], its, NAMES)
            q = np.full(len(NAMES), 0.75)
            pi, right = system.posterior(q)
            self.assert_near(float(pi[0]), expected["pi"], "pi")
            for k, value in enumerate((expected["w1"], expected["w2"])):
                for side in (0, 1):
                    self.assert_near(1.0 - float(right[side, k]), value, f"w in check {k}")
            new, of_step = system.step(q, np.ones(0))
            self.assert_near(float(of_step[0]), expected["pi"], "pi of the step")
            for name, found, value in zip(NAMES, new, expected["q"]):
                self.assert_near(float(found), value, f"new q of {name}")

    def test_s14_of_the_example(self):
        for holds, expected in EXAMPLE.items():
            world = spec_example(holds)
            new = weighted.formula_step(checks.by_truth_table(world), start())
            other = weighted.pattern_step(weighted.arrays(checks.by_scan(world), NAMES), np.full(len(NAMES), 0.75))
            for i, (name, value) in enumerate(zip(NAMES, expected["s14"])):
                self.assert_near(new[name], value, f"S-14, {name}")
                self.assert_near(float(other[i]), value, f"S-14 by patterns, {name}")

    def test_one_step_of_learn(self):
        """Without agreements the three estimators are the same here; the pi that is kept is that of the step's q."""
        for holds, expected in EXAMPLE.items():
            world = spec_example(holds)
            with mock.patch.object(shared, "MAX_STEPS", 1):
                for estimator in learn.ESTIMATORS:
                    for ways in ("first", "fast", "both"):
                        found = learn.learn(world, estimator, ways)
                        self.assertEqual((found.steps, found.at_limit), (1, True))
                        self.assertEqual(dict(found.degrees),
                                         {s: Fraction(round(v * 10 ** 9), 10 ** 9)
                                          for s, v in zip(THREE, expected["q"])})
                        self.assertEqual([(f.entity, f.checks) for f in found.facts], [(ENTITIES[0], 2)])
                        self.assert_near(found.facts[0].pi, expected["pi"], f"{estimator} {ways}: pi")


class Enumeration(unittest.TestCase):
    """One step of both ways against the listing of all error patterns, in exact fractions."""

    SOURCES = ("s0", "s1", "s2", "s3")

    def case(self, rng, sizes) -> tuple:
        facts = [[(*rng.sample(self.SOURCES, 2), rng.randrange(2)) for _ in range(n)] for n in sizes]
        q = {s: F(rng.randint(1, 19), 20) for s in self.SOURCES}
        return facts, q, F(rng.randint(1, 19), 20)

    def exact_step(self, facts, q, q_c, joint: bool) -> tuple:
        if joint:
            pi, right = enumerate_patterns(facts, q, q_c)
        else:
            found = [enumerate_patterns([its], q, q_c) for its in facts]
            pi, right = [p[0] for p, _ in found], [r[0] for _, r in found]
        above, below = {s: F(0) for s in self.SOURCES}, {s: 0 for s in self.SOURCES}
        for its, of_fact in zip(facts, right):
            for (one, two, _), values in zip(its, of_fact):
                for source, value in zip((one, two), values):
                    above[source] += value
                    below[source] += 1
        new = {s: (above[s] + 1) / (below[s] + 2) for s in self.SOURCES}
        new[checks.CLASS_FACTS] = (sum(1 - p for p in pi) + 1) / (len(facts) + 2)
        return new, pi

    def compare(self, facts, q, q_c, joint: bool):
        exact, pi = self.exact_step(facts, q, q_c, joint)
        names = (*self.SOURCES, checks.CLASS_FACTS)
        floats = {**{s: float(v) for s, v in q.items()}, checks.CLASS_FACTS: float(q_c)}
        entities = [ENTITIES[f] for f in range(len(facts))]
        number = iter(range(1000))
        made = {e: [class_check(one, two, not violated, next(number)) for one, two, violated in its]
                for e, its in zip(entities, facts)}
        one_way, of_one = first.fact_step([], [], made, floats)
        system = second.System([], dict(zip(entities, facts)), names)
        other_way, of_other = system.step(np.array([floats[n] for n in names]), np.ones(0))
        for i, name in enumerate(names):
            self.assertAlmostEqual(one_way[name], float(exact[name]), delta=1e-13, msg=f"first {name}")
            self.assertAlmostEqual(float(other_way[i]), float(exact[name]), delta=1e-13, msg=f"second {name}")
        for f, entity in enumerate(entities):
            self.assertAlmostEqual(of_one[entity], float(pi[f]), delta=1e-13)
            self.assertAlmostEqual(float(of_other[f]), float(pi[f]), delta=1e-13)

    def test_one_and_two_facts_up_to_four_checks(self):
        rng = random.Random(5)
        sizes = [(1,), (2,), (3,), (4,), (1, 1), (4, 2), (3, 4), (4, 4)]
        for number, size in enumerate(sizes):
            with self.subTest(sizes=size):
                self.compare(*self.case(rng, size), joint=False)

    def test_two_facts_listed_together(self):
        """The patterns of both facts at once: the facts do not influence each other."""
        rng = random.Random(11)
        for size in ((2, 2), (3, 2), (1, 4)):
            with self.subTest(sizes=size):
                self.compare(*self.case(rng, size), joint=True)


def s14_q(world, way: str) -> dict:
    """The unrounded q of S-14 (frozen), over the whole iteration."""
    names = (*world.sources, checks.CLASS_FACTS)
    if way == "first":
        found = checks.by_truth_table(world)
        return sharing_first.iterate(names, lambda q: weighted.formula_step(found, q))[0]
    arrays = weighted.arrays(checks.by_scan(world), names)
    q = sharing_second._iterate(len(names), lambda values: weighted.pattern_step(arrays, values))[0]
    return dict(zip(names, map(float, q)))


class Relations(unittest.TestCase):
    def test_every_fact_in_one_check_is_s14(self):
        for seed in range(4):
            world = fact_world(seed, single=True)
            for way in (first, second):
                found = way.run(world, "s14f")
                self.assertEqual([f.checks for f in found.facts], [1] * 5)
                old = s14_q(world, "first" if way is first else "second")
                self.assertGreater(max(old.values()) - min(old.values()), 0.1, "the world says something")
                for name, value in old.items():
                    self.assertAlmostEqual(found.q[name], value, delta=1e-12, msg=f"world {seed} {name}")

    def test_no_class_check_is_the_old_estimators_bit_for_bit(self):
        for seed in range(3):
            world = replace(fact_world(seed), class_units={})
            found = checks.by_truth_table(world)
            names = (*world.sources, checks.CLASS_FACTS)

            def old_q(kept, weights):
                return sharing_first.iterate(names, lambda q: sharing_first.weighted_step(kept, weights, q))

            rule_checks = [c for c in found if len(c.members) == 3]
            s16 = sharing_first.run(world, "s16")
            weight = {t.sources: t.weight for t in s16.pairs}
            weights = [float(weight[tuple(sorted(m.owner for m in c.members))])
                       if len(c.members) == 2 and c.holds else 1.0 for c in found]
            self.assertLess(min(weights), 1.0)
            of_old = {"s14rf": old_q(rule_checks, [1.0] * len(rule_checks)),
                      "s14f": old_q(found, [1.0] * len(found)),
                      "s16f": old_q(found, weights)}
            for estimator, (q, steps, at_limit) in of_old.items():
                new = first.run(world, estimator)
                self.assertEqual(new.facts, ())
                self.assertEqual((new.q, new.steps, new.at_limit), (q, steps, at_limit), f"{seed} {estimator}")
            degrees = {"s14rf": sharing_learn.learn(world, "s14r", "first").degrees,
                       "s14f": weighted.by_formula(world).degrees, "s16f": s16.degrees}
            for estimator, expected in degrees.items():
                self.assertEqual(dict(learn.learn(world, estimator, "both").degrees), dict(expected), estimator)

    def test_a_fact_without_a_check_plays_no_part(self):
        world = fixture([("s0", "+0", 0), ("s1", "-1", 0), ("s2", "+0", 40)], [("c1", 0), ("c0", 38)])
        alone = replace(world, class_units={a: u for a, u in world.class_units.items() if a.args == (ENTITIES[0],)})
        self.assertEqual((len(world.class_units), len(alone.class_units)), (2, 1))
        for estimator in learn.ESTIMATORS:
            self.assertEqual(learn.learn(world, estimator, "both"), learn.learn(alone, estimator, "both"))
            self.assertEqual([f.entity for f in learn.learn(world, estimator, "both").facts], [ENTITIES[0]])

    def test_all_weights_one_is_s14f_bit_for_bit(self):
        world = fact_world(1)
        self.assertLess(min(p.weight for p in first.run(world, "s16f").pairs if p.weight is not None), 1)
        with mock.patch.object(first, "weight_s16", lambda a, m, h: F(1)):
            weighted_one = first.run(world, "s16f")
        plain = first.run(world, "s14f")
        self.assertEqual({p.weight for p in weighted_one.pairs if p.weight is not None}, {F(1)})
        self.assertEqual((weighted_one.q, weighted_one.degrees, weighted_one.steps, weighted_one.facts),
                         (plain.q, plain.degrees, plain.steps, plain.facts))

    def test_weights_only_on_agreements_of_s16f(self):
        world = fact_world(1)
        for estimator in learn.ESTIMATORS:
            found = learn.learn(world, estimator, "both")
            self.assertEqual([p.weight is not None for p in found.pairs],
                             [estimator == "s16f" and p.h > 0 for p in found.pairs], estimator)
            self.assertEqual(found.anchor is not None, estimator == "s16f")
        self.assertEqual(dict(learn.learn(world, "s16f", "both").anchor),
                         dict(learn.learn(world, "s14rf", "both").degrees))
        self.assertNotEqual(dict(learn.learn(world, "s14rf", "both").degrees),
                            dict(sharing_learn.learn(world, "s14r", "both").degrees))  # the two anchors differ here


class HardCases(unittest.TestCase):
    def assert_inside_the_bounds(self, world, facts: int):
        """A degree lies between 1 / (n + 2) and (n + 1) / (n + 2), n the memberships; q of the facts likewise."""
        found = checks.by_truth_table(world)
        for estimator in learn.ESTIMATORS:
            result = learn.learn(world, estimator, "both")
            kept = [c for c in found if estimator != "s14rf" or len(c.members) == 3]
            for source, degree in result.degrees.items():
                n = sum(member.owner == source for c in kept for member in c.members)
                self.assertTrue(F(1, n + 2) - F(1, 10 ** 9) <= degree <= F(n + 1, n + 2) + F(1, 10 ** 9),
                                f"{estimator} {source}")
            q_c = first.run(world, estimator).q[checks.CLASS_FACTS]
            self.assertTrue(1 / (facts + 2) - 1e-12 <= q_c <= (facts + 1) / (facts + 2) + 1e-12)
            self.assertTrue(all(0.0 <= f.pi <= 1.0 for f in result.facts))

    def test_sixty_checks_of_one_fact(self):
        world = heavy_fact()
        for estimator in learn.ESTIMATORS:
            self.assertEqual([f.checks for f in learn.learn(world, estimator, "both").facts], [60])
        self.assert_inside_the_bounds(world, 1)
        high = learn.learn(world, "s14rf", "both")
        self.assertGreater(min(high.degrees.values()), F(95, 100))  # everything holds: near the upper bound
        self.assertLess(high.facts[0].pi, 1e-6)

    def test_conflicting_evidence_and_parameters_near_the_bounds(self):
        for world in (heavy_fact(violated_every=3), heavy_fact(violated_every=1), heavy_fact(sources_agree=False)):
            self.assert_inside_the_bounds(world, 1)
        violated = learn.learn(heavy_fact(violated_every=1), "s14rf", "both")
        self.assertGreater(violated.facts[0].pi, 0.999)

    def test_step_limit(self):
        world = fact_world(0)
        with mock.patch.object(shared, "MAX_STEPS", 3):
            for estimator in learn.ESTIMATORS:
                for ways in ("first", "fast", "both"):
                    found = learn.learn(world, estimator, ways)
                    self.assertEqual((found.steps, found.at_limit), (3, True))
        self.assertFalse(learn.learn(world, "s14rf", "both").at_limit)

    def test_unusable_fit(self):
        world = replace(fact_world(0), fit=SimpleNamespace(usable=False))
        refuse = mock.Mock(side_effect=AssertionError("computed"))
        with mock.patch.object(first, "run", refuse), mock.patch.object(second, "run", refuse):
            for ways in ("first", "fast", "both"):
                with self.assertRaises(learn.UnusableFit):
                    learn.learn(world, "s16f", ways)


class Refused(unittest.TestCase):
    def test_unknown_names(self):
        world = spec_example(True)
        with self.assertRaisesRegex(ValueError, "estimator"):
            learn.learn(world, "s16", "both")
        with self.assertRaisesRegex(ValueError, "ways"):
            learn.learn(world, "s16f", "quick")
        for way in (first.run, second.run):
            with self.assertRaisesRegex(ValueError, "estimator"):
                way(world, "s14")

    def test_two_admitted_facts_for_one_entity(self):
        in_a_check = fixture([("s0", "+0", 0), ("s1", "-1", 0)], [("c0", 0), ("c1", 0)])
        without = fixture([("s0", "+0", 40)], [("c0", 0), ("c1", 0)])
        for world in (in_a_check, without):
            for ways in ("first", "fast", "both"):
                with self.assertRaisesRegex(common.FactError, "two admitted"):
                    learn.learn(world, "s14f", ways)

    def test_reports_of_a_class_check_with_different_entities(self):
        world = fixture([("s0", "+0", 0), ("s1", "-1", 40)], [("c1", 0)])
        made = class_check("s0", "s1", True, 0)
        self.assertEqual([r.row_id for r in world.reports], ["R0000", "R0001"])
        for way in (first.facts_of, second.facts_of):
            with self.assertRaisesRegex(common.FactError, "different entities"):
                way([made], world)

    def test_the_same_atom_twice_in_one_source(self):
        world = fixture([("s0", "+2", 0), ("s0", "-2", 0)])
        for ways in ("first", "fast"):
            with self.assertRaisesRegex(ValueError, "inside one source"):
                learn.learn(world, "s14f", ways)


if __name__ == "__main__":
    unittest.main()
