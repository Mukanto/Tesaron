"""The one call: what it refuses, what its result is and that "both" notices a difference."""

from __future__ import annotations

import dataclasses
import inspect
import unittest
from fractions import Fraction
from types import SimpleNamespace
from unittest import mock

from tests.common import E0, E1, system_input, world

from counting import checks, plain, weighted
from counting import learn as learn_module
from counting.learn import UnusableFit, WaysDiffer, learn

from worldgen import adapter

from evaluation import pair as pairs

F = Fraction
WORLD = world([(0, "+r2", E0, E1), (1, "+r3", E0, E1), (2, "-r4", E0, E1)])
SOURCE = WORLD.sources[0]


def moved(way, by: Fraction):
    """The way of `weighted`, with the degree of one source moved."""
    def changed(adapted):
        run = way(adapted)
        return run._replace(degrees={**run.degrees, SOURCE: run.degrees[SOURCE] + by})
    return changed


def another_run(way, **fields):
    """The way of `weighted`, with other steps or another `at_limit`."""
    def changed(adapted):
        return way(adapted)._replace(**fields)
    return changed


class Call(unittest.TestCase):
    def test_it_takes_the_system_input_of_a_alone(self):
        self.assertEqual(list(inspect.signature(learn).parameters), ["system_input_A", "estimator", "ways"])

    def test_unknown_names_are_refused(self):
        with self.assertRaises(ValueError):
            learn(WORLD, "r", "both")
        with self.assertRaises(ValueError):
            learn(WORLD, "s14", "quick")

    def test_the_result_names_its_estimator_and_cannot_be_changed(self):
        for estimator in ("s12", "s13", "s14"):
            for ways in ("first", "fast", "both"):
                with self.subTest(estimator, ways=ways):
                    result = learn(WORLD, estimator, ways)
                    self.assertEqual(result.estimator, estimator)
                    self.assertEqual(sorted(result.values), sorted(WORLD.sources))
                    self.assertTrue(all(isinstance(v, Fraction) for v in result.values.values()))
                    with self.assertRaises(TypeError):
                        result.values[SOURCE] = F(1, 2)
                    for name, value in (("values", {}), ("estimator", "s12"), ("steps", 1), ("at_limit", True)):
                        with self.assertRaises(dataclasses.FrozenInstanceError):
                            setattr(result, name, value)


class Steps(unittest.TestCase):
    def test_s12_and_s13_have_none(self):
        for estimator in ("s12", "s13"):
            for ways in ("first", "fast", "both"):
                with self.subTest(estimator, ways=ways):
                    result = learn(WORLD, estimator, ways)
                    self.assertEqual((result.steps, result.at_limit), (None, None))

    def test_s14_shows_them(self):
        for ways, way in (("first", weighted.by_formula), ("fast", weighted.by_patterns),
                          ("both", weighted.by_formula)):
            with self.subTest(ways):
                run = way(WORLD)
                result = learn(WORLD, "s14", ways)
                self.assertEqual((dict(result.values), result.steps, result.at_limit), (run.degrees, run.steps, False))
                with mock.patch.object(weighted, "MAX_STEPS", 3):
                    cut = learn(WORLD, "s14", ways)
                self.assertEqual((cut.steps, cut.at_limit), (3, True))

    def test_both_gives_those_of_the_first_way_and_at_limit_alone_is_no_error(self):
        first = weighted.by_formula(WORLD)
        other = another_run(weighted.by_patterns, steps=first.steps + 1, at_limit=True)
        with mock.patch.object(weighted, "by_patterns", other):
            result = learn(WORLD, "s14", "both")
        self.assertEqual((result.steps, result.at_limit), (first.steps, False))


class Fit(unittest.TestCase):
    def refused_before_anything(self, given):
        computed = AssertionError("an estimator ran")
        with mock.patch.object(learn_module, "_s12", side_effect=computed), \
                mock.patch.object(learn_module, "_s13", side_effect=computed), \
                mock.patch.object(learn_module, "_s14", side_effect=computed):
            for estimator in ("s12", "s13", "s14"):
                for ways in ("first", "fast", "both"):
                    with self.subTest(estimator, ways=ways), self.assertRaises(UnusableFit):
                        learn(given, estimator, ways)

    def test_an_unusable_class_fit_is_refused(self):
        self.assertIs(UnusableFit, pairs.UnusableFit)
        self.refused_before_anything(dataclasses.replace(WORLD, fit=SimpleNamespace(usable=False)))

    def test_from_the_system_input(self):
        given = system_input(0)
        flat = dataclasses.replace(given, features=tuple(r._replace(quarters=(0,)) for r in given.features))
        self.assertFalse(adapter.adapt(flat).fit.usable)  # every feature row the same: no two classes to find
        self.refused_before_anything(flat)


class Differ(unittest.TestCase):
    def raises(self, estimator: str, message: str):
        with self.assertRaises(WaysDiffer) as caught:
            learn(WORLD, estimator, "both")
        self.assertEqual(str(caught.exception), message)  # it holds no value

    def test_checks(self):
        lost = checks.by_scan(WORLD)[:-1]
        with mock.patch.object(checks, "by_scan", lambda adapted: lost):
            self.raises("s13", "the checks of the world")
            self.raises("s14", "the checks of the world")

    def test_s13(self):
        values = plain.from_s12(WORLD)
        other = {**values, SOURCE: values[SOURCE] + F(1, 10 ** 12)}
        with mock.patch.object(plain, "from_s12", lambda adapted: other):
            self.raises("s13", "the degrees of s13")

    def test_s14_beyond_the_tolerance(self):
        way = weighted.by_patterns
        first = weighted.by_formula(WORLD).degrees
        self.assertEqual(way(WORLD).degrees, first)
        for by in (F(1, 10 ** 8), F(-1, 10 ** 8)):
            with mock.patch.object(weighted, "by_patterns", moved(way, by)):
                self.assertEqual(dict(learn(WORLD, "s14", "both").values), first)  # of the first way
        for by in (F(11, 10 ** 9), F(-11, 10 ** 9)):
            with mock.patch.object(weighted, "by_patterns", moved(way, by)):
                self.raises("s14", "the degrees of s14")
