"""What `claims.values` computes, where its degrees come from, its stops and what it shows."""

from __future__ import annotations

import dataclasses
import re
import unittest
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from types import SimpleNamespace
from unittest import mock

from tests.claims_common import EXAMPLE, example_pair, generated, ineligible_pair
from tests.common import slow

from claims import values
from counting import weighted
from counting.learn import learn

from evaluation import arms, as_adapted, gate, scoring, truth
from evaluation import pair as pairs
from evaluation import ranking

F = Fraction
EXAMPLE_B = EXAMPLE["B_reports"]


@lru_cache(maxsize=None)
def fast(seed: int):
    return values.evaluate(generated(seed), ways="fast", direct_mean=False)


class Values(unittest.TestCase):
    def test_pair_values(self):
        got = fast(0)
        s13, s14, r = got.arms["s13"], got.arms["s14"], got.arms["r"]
        self.assertEqual(tuple(got.arms), values.ARMS)
        self.assertEqual(got.C2, s13.G - r.G / 2)
        self.assertEqual(got.C4, s13.delta["Delta"] - r.delta["Delta"] / 2)
        self.assertEqual(got.D2, s14.G - s13.G)
        self.assertEqual(got.D4, s14.delta["Delta"] - s13.delta["Delta"])
        self.assertEqual(len({got.C2, got.C4, got.D2, got.D4}), 4)

    def test_against_the_frozen_evaluation(self):
        pair, got = generated(0), fast(0)
        for arm in ("s13", "s14"):
            frozen = pairs.evaluate_given(pair, arms.synthetic(dict(got.arms[arm].degrees)))
            self.assertEqual((got.arms[arm].G, got.arms[arm].M, dict(got.arms[arm].delta)),
                             (frozen.G, frozen.M, frozen.delta), arm)
            self.assertEqual(dict(got.counts), frozen.counts)
        self.assertEqual(dict(got.accuracies), truth.accuracies(pair.B))
        for name, of in got.arms.items():
            self.assertEqual(of.G, ranking.G(arms.synthetic(dict(of.degrees)).numbers(), dict(got.accuracies)), name)

    def test_where_the_degrees_come_from(self):
        pair, got = generated(0), fast(0)
        first = as_adapted(pair.A.system_input)
        for name in ("s12", "s13", "s14"):
            self.assertTrue(dict(got.arms[name].degrees) == dict(learn(first, name, "fast").values), name)
        self.assertEqual(dict(got.arms["r"].degrees), truth.reliabilities(pair))
        n = Counter(r.source for r in first.reports)
        self.assertEqual(dict(got.arms["count"].degrees), {s: F(n[s], n[s] + 1) for s in first.sources})
        self.assertEqual(dict(got.arms["equal"].degrees), {s: F(1, 2) for s in first.sources})

    def test_the_degrees_do_not_depend_on_B(self):
        other = example_pair(reports_b=list(reversed(EXAMPLE_B))[3:])
        one, two = (values.evaluate(p, ways="fast", direct_mean=False) for p in (example_pair(), other))
        for name in values.ARMS:
            self.assertEqual(one.arms[name].degrees, two.arms[name].degrees, name)
        self.assertNotEqual(one.accuracies, two.accuracies)

    def test_the_estimators_get_the_system_input_of_A_alone(self):
        pair = example_pair()
        seen = []

        def spy(system_input, estimator, ways):
            seen.append(system_input)
            return learn(system_input, estimator, ways)

        with mock.patch.object(values, "learn", spy), mock.patch.object(
                values, "as_adapted", side_effect=as_adapted) as adapted:
            values.evaluate(pair, ways="fast", direct_mean=False)
        adapted.assert_called_once_with(pair.A.system_input)
        self.assertTrue(seen and all(x is seen[0] for x in seen))
        self.assertEqual(seen[0].reports, as_adapted(pair.A.system_input).reports)

    def routes(self, **arguments) -> list:
        seen = []

        def spy(system_input, estimator, ways):
            seen.append((estimator, ways))
            return learn(system_input, estimator, ways)

        with mock.patch.object(values, "learn", spy):
            values.evaluate(example_pair(), direct_mean=False, **arguments)
        return seen

    def test_which_way_learns_what(self):
        self.assertEqual(self.routes(ways="fast"), [("s12", "fast"), ("s13", "fast"), ("s14", "fast")])
        self.assertEqual(self.routes(ways="both"),
                         [("s12", "fast"), ("s13", "both"), ("s14", "both"), ("s14", "fast")])
        self.assertEqual(self.routes(ways="both", general_s12=True),
                         [("s12", "both"), ("s13", "both"), ("s14", "both"), ("s14", "fast")])

    def test_wrong_arguments(self):
        pair = example_pair()
        for ways in ("first", "slow"):
            with self.assertRaisesRegex(ValueError, "unknown ways"):
                values.evaluate(pair, ways=ways, direct_mean=False)
        with self.assertRaisesRegex(ValueError, "general_s12"):
            values.evaluate(pair, ways="fast", direct_mean=False, general_s12=True)

    def test_an_ineligible_pair_has_counts_alone(self):
        for ways in ("fast", "both"):
            got = values.evaluate(ineligible_pair(), ways=ways, direct_mean=ways == "both")
            self.assertFalse(got.eligible)
            self.assertEqual(got.counts["D"], (0, 0))
            rest = [f.name for f in dataclasses.fields(got) if f.name not in ("eligible", "counts")]
            self.assertTrue(rest and all(getattr(got, name) is None for name in rest))


class OtherDegrees(unittest.TestCase):
    """`evaluate_vectors` takes any degrees in the places of the arms (the gate does)."""

    def evaluated(self, **replaced):
        vectors = {name: of.degrees for name, of in fast(0).arms.items()}
        return values.evaluate_vectors(generated(0), {**vectors, **replaced}, ways="fast", direct_mean=False)

    def test_r_in_the_place_of_s13(self):
        got = self.evaluated(s13=arms.of_reliability(truth.reliabilities(generated(0))))
        self.assertEqual(got.C2, got.arms["r"].G / 2)
        self.assertEqual(got.C4, got.arms["r"].delta["Delta"] / 2)
        self.assertEqual((got.steps, got.at_limit), (None, None))

    def test_r_reversed_in_the_place_of_s13(self):
        got = self.evaluated(s13=gate.n6_vector(arms.of_reliability(truth.reliabilities(generated(0)))))
        self.assertEqual(got.C2, F(-3, 2) * got.arms["r"].G)
        self.assertLess(got.C4, 0)

    def test_the_degrees_given_as_r_are_the_reference(self):
        got = self.evaluated(r=fast(0).arms["count"].degrees)
        self.assertEqual(got.C2, got.arms["s13"].G - got.arms["count"].G / 2)
        self.assertEqual(got.C4, got.arms["s13"].delta["Delta"] - got.arms["count"].delta["Delta"] / 2)

    def test_learned_degrees_of_the_frozen_package(self):
        learned = arms.learn(as_adapted(generated(0).A.system_input), "rules", "fast")
        self.assertEqual(learned.origin, "learned")
        got = self.evaluated(s14=learned)
        self.assertEqual(got.arms["s14"].degrees, learned.values)
        self.assertEqual(got.D2, got.arms["s14"].G - got.arms["s13"].G)

    def test_equal_twins_give_zero_differences(self):
        got = self.evaluated(s14=fast(0).arms["s13"].degrees)
        self.assertEqual((got.D2, got.D4), (0, 0))


def result_of_example():
    return values.evaluate(example_pair(), ways="fast", direct_mean=False)


class Names(unittest.TestCase):
    """s13, s14 and r are required; further arms go under names of their own."""

    PAIR_VALUES = ("C2", "C4", "D2", "D4")

    def vectors(self) -> dict:
        return {name: of.degrees for name, of in fast(0).arms.items()}

    def evaluated(self, vectors: dict):
        return values.evaluate_vectors(generated(0), vectors, ways="fast", direct_mean=False)

    def assert_same_arm(self, one, other, name: str):
        self.assertTrue((one.degrees, one.G, one.M, dict(one.delta))
                        == (other.degrees, other.G, other.M, dict(other.delta)), name)

    def test_the_three_required_arms_alone(self):
        vectors = self.vectors()
        got = self.evaluated({name: vectors[name] for name in ("r", "s14", "s13")})
        self.assertEqual(tuple(got.arms), ("s13", "s14", "r"))
        for name in got.arms:
            self.assert_same_arm(got.arms[name], fast(0).arms[name], name)
        for name in self.PAIR_VALUES:
            self.assertEqual(getattr(got, name), getattr(fast(0), name), name)
        self.assertEqual(got.accuracies, fast(0).accuracies)

    def test_further_arms(self):
        vectors = self.vectors()
        extra = {"first extra": gate.n6_vector(arms.of_reliability(truth.reliabilities(generated(0)))),
                 "x": vectors["s12"]}
        with mock.patch.object(pairs, "evaluate_given_many", wraps=pairs.evaluate_given_many) as frozen:
            got = self.evaluated({**extra, **vectors})
        self.assertEqual(frozen.call_count, 1)
        self.assertEqual(tuple(got.arms), ("s13", "s14", "r", "first extra", "x", "s12", "count", "equal"))
        for name in values.ARMS:
            self.assert_same_arm(got.arms[name], fast(0).arms[name], name)
        for name in self.PAIR_VALUES:
            self.assertEqual(getattr(got, name), getattr(fast(0), name), name)
        for name, degrees in extra.items():
            in_the_place_of_s13 = self.evaluated({**vectors, "s13": degrees})
            self.assert_same_arm(got.arms[name], in_the_place_of_s13.arms["s13"], name)
        self.assertNotEqual(got.arms["first extra"].G, got.arms["s13"].G)

    def test_a_required_arm_is_missing(self):
        for name in ("s13", "s14", "r"):
            vectors = {k: v for k, v in self.vectors().items() if k != name}
            with self.subTest(name), self.assertRaisesRegex(ValueError, "arms s13, s14, r are required"):
                self.evaluated(vectors)

    def test_a_name_that_is_not_a_non_empty_string(self):
        vectors = self.vectors()
        for name in (1, ("s13",), None, ""):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "non-empty string"):
                self.evaluated({**vectors, name: vectors["r"]})


class Stops(unittest.TestCase):
    def no_number(self, error):
        self.assertIsNone(re.search(r"\d[./,]\d", str(error)), "a value in the message")
        self.assertIsNone(error.__context__)
        self.assertIsNone(error.__cause__)

    def evaluate(self, ways="both"):
        return values.evaluate(example_pair(), ways=ways, direct_mean=False)

    def test_the_second_way_of_s14_must_give_the_same_G(self):
        real = values.learn

        def reversed_second(system_input, estimator, ways):
            out = real(system_input, estimator, ways)
            if (estimator, ways) != ("s14", "fast"):
                return out
            return dataclasses.replace(out, values={s: F(k + 1, 10) for k, s in enumerate(out.values)})

        with mock.patch.object(values, "learn", reversed_second):
            with self.assertRaisesRegex(values.WaysDiffer, "^G of s14$") as caught:
                self.evaluate()
        self.no_number(caught.exception)

    def test_each_quantity_of_the_second_way_is_compared(self):
        first = SimpleNamespace(G=F(1, 3), delta={"Delta": F(1, 7)})
        values._require_same_of_s14(first, SimpleNamespace(G=F(1, 3), delta={"Delta": F(1, 7)}))
        for name, other in (("G", SimpleNamespace(G=F(1, 4), delta={"Delta": F(1, 7)})),
                            ("Delta", SimpleNamespace(G=F(1, 3), delta={"Delta": F(1, 8)}))):
            with self.assertRaisesRegex(values.WaysDiffer, f"^{name} of s14$"):
                values._require_same_of_s14(first, other)

    def test_the_two_ways_of_the_estimators_are_compared(self):
        real = weighted.by_patterns

        def shifted(adapted):
            out = real(adapted)
            return out._replace(degrees={s: d + F(1, 10 ** 6) for s, d in out.degrees.items()})

        with mock.patch.object(weighted, "by_patterns", shifted):
            with self.assertRaisesRegex(values.WaysDiffer, "^the degrees of s14$") as caught:
                self.evaluate()
        self.no_number(caught.exception)

    def test_the_two_ways_of_the_frozen_evaluation_are_compared(self):
        real = scoring.general

        def shifted(adapted, vector):
            return {k: v / 2 for k, v in real(adapted, vector).items()}

        with mock.patch.object(scoring, "general", shifted):
            with self.assertRaisesRegex(values.WaysDiffer, "^the scores$") as caught:
                self.evaluate()
        self.no_number(caught.exception)
        with mock.patch.object(scoring, "general", shifted):  # ways="fast" does not call it
            self.assertTrue(self.evaluate("fast").eligible)

    def test_the_permutation_mean_is_compared_only_with_direct_mean(self):
        real = ranking.delta

        def shifted(closed, labels, degrees, method="auto"):
            out = real(closed, labels, degrees, method)
            return {**out, "Delta": out["Delta"] + 1} if method == "direct" else out

        vectors = {name: of.degrees for name, of in result_of_example().arms.items()}
        with mock.patch.object(pairs.ranking, "delta", shifted):
            with self.assertRaisesRegex(values.WaysDiffer, "^the permutation mean$") as caught:
                values.evaluate_vectors(example_pair(), vectors, ways="both", direct_mean=True)
            self.assertTrue(values.evaluate_vectors(example_pair(), vectors, ways="both", direct_mean=False).eligible)
        self.no_number(caught.exception)

    def test_an_unexpected_error_loses_its_message(self):
        for target, name in ((pairs.ranking, "G"), (values, "learn")):
            with mock.patch.object(target, name, side_effect=ValueError("the value 0.125 of s0")):
                with self.assertRaisesRegex(values.EvaluationFailed, "ValueError") as caught:
                    self.evaluate("fast")
            self.no_number(caught.exception)
            self.assertNotIn("s0", str(caught.exception))

    def test_an_unusable_class_fit(self):
        real = values.as_adapted
        with mock.patch.object(values, "as_adapted", lambda world: dataclasses.replace(
                real(world), fit=SimpleNamespace(usable=False))):
            with self.assertRaisesRegex(values.UnusableFit, "of A") as caught:
                self.evaluate("fast")
        self.no_number(caught.exception)


class Shown(unittest.TestCase):
    def test_no_value_in_a_repr(self):
        got = values.evaluate(example_pair(), ways="fast", direct_mean=False)
        self.assertEqual(repr(got), "Result(eligible=True)")
        for of in got.arms.values():
            self.assertEqual(repr(of), "Arm()")
        self.assertNotIn("Fraction", repr(dict(got.arms)))

    def test_the_result_cannot_be_changed(self):
        got = values.evaluate(example_pair(), ways="fast", direct_mean=False)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            got.C2 = F(0)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            got.arms["s13"].G = F(0)
        for mapping in (got.arms, got.counts, got.accuracies, got.arms["s13"].degrees, got.arms["s13"].delta):
            with self.assertRaises(TypeError):
                mapping["x"] = 0


class BothWays(unittest.TestCase):
    @slow
    def test_a_generated_pair_both_ways(self):
        both = values.evaluate(generated(0), ways="both", direct_mean=True, general_s12=True)
        one = fast(0)
        for name in ("C2", "C4", "D2", "D4", "steps", "at_limit"):
            self.assertEqual(getattr(both, name), getattr(one, name), name)
        for name in values.ARMS:
            self.assertEqual((both.arms[name].G, both.arms[name].M, both.arms[name].delta["Delta"]),
                             (one.arms[name].G, one.arms[name].M, one.arms[name].delta["Delta"]), name)

    @slow
    def test_the_step_limit_is_reported(self):
        with mock.patch.object(weighted, "MAX_STEPS", 5):
            got = values.evaluate(generated(1), ways="both", direct_mean=False)
        self.assertEqual((got.steps, got.at_limit), (5, True))


class Limit(unittest.TestCase):
    def test_steps_and_limit_are_those_of_s14(self):
        first = as_adapted(generated(0).A.system_input)
        learned = learn(first, "s14", "fast")
        self.assertEqual((fast(0).steps, fast(0).at_limit), (learned.steps, False))
        with mock.patch.object(weighted, "MAX_STEPS", 5):
            got = values.evaluate(example_pair(), ways="fast", direct_mean=False)
        self.assertEqual((got.steps, got.at_limit), (5, True))
