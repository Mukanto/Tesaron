"""The calls of the gate: K alone for N5, the narrow calculation (full=False), `general_no_class`, a vector of one value
and `evaluate_given_many`.

Absolute values on the hand-made pair. On the diagnostic normal pair only degrees that were not learned are evaluated, and
their values are compared, never printed. The named tests of the last three broken variants are in `FreshGateValues`.
"""

from __future__ import annotations

import copy
import dataclasses
import pickle
import traceback
import unittest
from fractions import Fraction as F
from unittest import mock

from evaluation import arms, as_adapted, forms, ranking, truth
from evaluation import degrees as estimator
from evaluation import pair as P
from tests import test_ev2_common as common

EXPECTED = common.EXPECTED
EQUAL = (775,) * 8
NARROW_G = ("rules", "no_rules", "r")


def n5_like(hand=None) -> P.StudyPair:
    """Hand-made content under the mode of gate world N5."""
    return common.like_a_generated_pair(common.example_pair() if hand is None else hand, None, mode="N5")


def narrow(pair, ways="fast", direct_mean=False):
    return P.evaluate(pair, ways=ways, direct_mean=direct_mean, full=False)


def recorded_ways(call):
    """(result, {(arm, method)}) of every degree calculation during `call`."""
    seen = set()
    original = estimator.exact_degrees

    def exact_degrees(world, arm, method="general"):
        seen.add((arm, method))
        return original(world, arm, method)

    with mock.patch.object(estimator, "exact_degrees", exact_degrees):
        return call(), seen


def constant(value: float) -> arms.Degrees:
    return arms.synthetic(common.by_name([value] * 8))


def several_vectors(pair) -> dict:
    """Vectors inside and outside the conditions of the table, in an order that puts the latter after a table was read."""
    reference = arms.of_reliability(truth.reliabilities(pair))
    return {
        "reference": reference,
        "shuffled": arms.reassigned(reference, (1, 2, 3, 4, 5, 6, 7, 0)),
        "reversed": arms.reassigned(reference, (7, 6, 5, 4, 3, 2, 1, 0)),
        "count": arms.learn(pair.A.system_input, "count", "fast"),
        "tied": arms.synthetic(common.by_name([0.5, 0.5, 0.6, 0.6, 0.7, 0.7, 0.8, 0.8])),
        "below weak": arms.synthetic(common.by_name([0.001] + [0.3 + k / 20 for k in range(7)])),
        "above strong": arms.synthetic(common.by_name([1.0] + [0.3 + k / 20 for k in range(7)])),
        "constant": constant(0.5),
    }


class FreshGateValues(unittest.TestCase):
    """The named tests of the broken variants 14 to 16."""

    def test_an_n5_pair_gives_k_alone(self):
        out = common.fast(n5_like())
        self.assertIs(type(out), P.OnlyK)
        self.assertEqual(out.K, F(1, 56))

    def test_the_narrow_c4(self):
        self.assertEqual(narrow(common.example_pair()).C4, F(EXPECTED["C4"]))

    def test_the_delta_of_a_constant_reference(self):
        r = common.fast(common.example_pair(reliabilities=EQUAL))
        self.assertEqual((r.delta["r"]["Delta"], r.C4), (0, F(EXPECTED["learned"]["Delta"])))


class OnlyKOfN5(unittest.TestCase):
    def test_three_fields_and_no_more(self):
        out = common.fast(n5_like())
        self.assertEqual([f.name for f in dataclasses.fields(P.OnlyK)], ["eligible", "counts", "K"])
        self.assertEqual(repr(out), "OnlyK(eligible=True)")
        self.assertEqual(str(out), "OnlyK(eligible=True)")
        self.assertFalse(hasattr(out, "__dict__"))
        with self.assertRaises(TypeError):
            vars(out)
        self.assertEqual(sorted(n for n in dir(out) if not n.startswith("__")), ["K", "counts", "eligible"])
        base = common.example_result()
        self.assertEqual(dataclasses.astuple(out), (True, base.counts, base.K))
        for again in (copy.deepcopy(out), pickle.loads(pickle.dumps(out))):
            self.assertEqual(dataclasses.astuple(again), dataclasses.astuple(out))
        with self.assertRaises(AttributeError):
            out.G

    def test_every_setting_gives_the_same(self):
        expected = common.fast(n5_like())
        for name, out in (("both", P.evaluate(n5_like(), ways="both", direct_mean=True)), ("narrow", narrow(n5_like()))):
            with self.subTest(setting=name):
                self.assertEqual(out, expected)

    def test_no_delta_and_no_other_arm_is_computed(self):
        def not_called(*_args, **_kwargs):
            raise AssertionError("not part of K")

        with mock.patch.object(P, "_delta", not_called), mock.patch.object(P, "_scores", not_called):
            out, seen = recorded_ways(lambda: P.evaluate(n5_like(), ways="both", direct_mean=True))
        self.assertIs(type(out), P.OnlyK)
        self.assertEqual({arm for arm, _ in seen}, {"rules", "no_rules"})

    def test_an_ineligible_n5_pair(self):
        out = common.fast(n5_like(common.ineligible_pair()))
        self.assertEqual((type(out), out.eligible, out.counts["D"], out.K), (P.OnlyK, False, (0, 0), None))

    def test_an_error_tells_no_value(self):
        def raising(*_args, **_kwargs):
            raise ValueError("G is 0.918273645")

        error = None
        with mock.patch.object(ranking, "G", raising):
            try:  # not assertRaises: it takes the traceback away
                common.fast(n5_like())
            except Exception as raised:
                error = raised
        self.assertEqual(type(error).__name__, "SealedFailure")
        self.assertIn("ValueError", str(error))
        self.assertIsNone(error.__context__)
        self.assertIsNone(error.__cause__)
        self.assertNotIn("0.918273645", "".join(traceback.format_exception(error)))
        frame = error.__traceback__.tb_next
        while frame is not None:
            self.assertFalse([v for v in frame.tb_frame.f_locals.values()
                              if isinstance(v, (F, P.Result, arms.Degrees))])
            frame = frame.tb_next


class NarrowCalculation(unittest.TestCase):
    def check_equal(self, small: P.Result, big: P.Result):
        """Every value of the narrow result is the one of the full result."""
        self.assertIs(type(small), P.Result)
        self.assertTrue((small.eligible, small.counts) == (big.eligible, big.counts), "eligibility or counts differ")
        self.assertTrue(small.G == {arm: big.G[arm] for arm in NARROW_G}, "G differs")
        self.assertTrue(small.delta == big.delta, "Delta differs")
        self.assertTrue((small.C2, small.C4, small.K) == (big.C2, big.C4, big.K), "C2, C4 or K differs")
        for name in ("degrees", "accuracies", "labels", "scores", "auc", "M"):
            self.assertIsNone(getattr(small, name), name)

    def test_on_the_hand_made_pair_on_both_ways_and_fast_ways(self):
        for ways in ("fast", "both"):
            with self.subTest(ways=ways):
                out, seen = recorded_ways(lambda: narrow(common.example_pair(), ways, direct_mean=True))
                self.check_equal(out, common.example_result())
                self.assertEqual({arm for arm, _ in seen}, {"rules", "no_rules"})
                self.assertEqual((out.C2, out.C4, out.K), tuple(F(EXPECTED[k]) for k in ("C2", "C4", "K")))

    def test_both_ways_still_compare_the_scores(self):
        from evaluation import scoring
        original = scoring.general

        def shifted(world, degrees):
            return {k: v / 2 for k, v in original(world, degrees).items()}

        with mock.patch.object(scoring, "general", shifted), self.assertRaises(P.WaysDiffer):
            narrow(common.example_pair(), "both")

    def test_on_the_open_gate_worlds(self):
        for name, pair in (("N1", common.n1_pair(1)), ("P1", common.p1_pair(1))):
            with self.subTest(world=name):
                self.check_equal(narrow(pair), common.fast(pair))

    def test_an_ineligible_pair(self):
        self.assertEqual(narrow(common.ineligible_pair()), common.fast(common.ineligible_pair()))

    def test_a_normal_looking_pair_stays_sealed(self):
        out = narrow(common.like_a_generated_pair(common.example_pair(), "study"))
        self.assertEqual(type(out).__name__, "Sealed")


class NoGeneralNoClass(unittest.TestCase):
    def test_only_that_arm_loses_the_general_way(self):
        def call(flag):
            return recorded_ways(lambda: P.evaluate(common.example_pair(), ways="both", direct_mean=True,
                                                    general_no_class=flag))

        with_it, all_ways = call(True)
        without_it, fewer = call(False)
        self.assertEqual(all_ways - fewer, {("no_class", "general")})
        self.assertEqual(fewer - all_ways, set())
        self.assertIn(("no_class", "local"), fewer)
        self.assertEqual({("rules", "general"), ("no_rules", "general")} - fewer, set())
        self.assertEqual(without_it, with_it)


class ConstantVectors(unittest.TestCase):
    def closed_and_labels(self, hand):
        adapted = as_adapted(hand.B.system_input)
        return forms.build(adapted), truth.labels(hand.B, adapted=adapted)

    def test_delta_is_zero_and_the_mean_is_m(self):
        hand = common.example_pair()
        closed, labels = self.closed_and_labels(hand)
        for value in (0.001, 0.5, 1.0):
            with self.subTest(value=value):
                given = P.evaluate_given(hand, constant(value), ways="both", direct_mean=True)
                delta = given.delta
                self.assertEqual((delta["method"], delta["Delta"], delta["delta_or"], delta["delta_d"]),
                                 ("constant", 0, 0, 0))
                self.assertEqual((delta["mean_m"], delta["M"]), (given.M, given.M))
                direct = ranking.delta(closed, labels, constant(value).numbers(), "direct")
                self.assertEqual({**delta, "method": None}, {**direct, "method": None})

    def test_no_assignment_is_counted(self):
        def not_called(*_args, **_kwargs):
            raise AssertionError("a constant vector needs no mean")

        with mock.patch.object(ranking, "delta", not_called):
            given = P.evaluate_given(common.example_pair(reliabilities=EQUAL), constant(0.5))
        self.assertEqual(given.delta["Delta"], 0)

    def test_equal_reliabilities(self):
        r = P.evaluate(common.example_pair(reliabilities=EQUAL), ways="both", direct_mean=True)
        self.assertEqual((r.delta["r"]["method"], r.delta["r"]["Delta"]), ("constant", 0))
        self.assertEqual(r.delta["r"]["mean_m"], F(7, 12))  # OR 1/2 and D 2/3, the values of the equal arm
        self.assertEqual((r.C2, r.C4), (F(EXPECTED["learned"]["G"]), F(EXPECTED["learned"]["Delta"])))


class ManyVectors(unittest.TestCase):
    def check(self, pair, ways="fast", direct_mean=False):
        vectors = several_vectors(pair)
        together = P.evaluate_given_many(pair, vectors, ways=ways, direct_mean=direct_mean)
        self.assertEqual(list(together), list(vectors))
        adapted = as_adapted(pair.B.system_input)
        closed, labels = forms.build(adapted), truth.labels(pair.B, adapted=adapted)
        for name, degrees in vectors.items():
            with self.subTest(vector=name):
                alone = P.evaluate_given(pair, degrees, ways=ways, direct_mean=direct_mean)
                self.assertTrue(together[name] == alone, "not the values of the single call")
                # part 1's own function, which reads no mean that was kept from another vector
                own = ranking.delta(closed, labels, degrees.numbers())
                got = together[name].delta
                if len(set(degrees.values.values())) == 1:
                    got, own = {**got, "method": None}, {**own, "method": None}
                self.assertTrue(got == own, "not the values of ranking.delta")
        return {name: given.delta["method"] for name, given in together.items()}

    def test_on_the_hand_made_pair(self):
        methods = self.check(common.example_pair(), ways="both", direct_mean=True)
        self.assertEqual(methods, {"reference": "table", "shuffled": "table", "reversed": "table", "count": "direct",  # ties
                                   "tied": "direct", "below weak": "direct", "above strong": "direct",
                                   "constant": "constant"})

    def test_on_a_normal_pair(self):
        self.check(common.normal_pair(1))

    def test_one_refused_vector_stops_everything(self):
        learned = common.example_result().degrees["rules"]

        def not_called(*_args, **_kwargs):
            raise AssertionError("computed before the refusal")

        vectors = {**several_vectors(common.example_pair()), "learned": learned}
        with mock.patch.object(P, "_ground", not_called), self.assertRaises(ValueError):
            P.evaluate_given_many(common.example_pair(), vectors)

    def test_the_count_arm_is_the_one_of_part_1(self):
        for pair in (common.example_pair(), common.normal_pair(1)):
            system_input = pair.A.system_input
            counted = arms.learn(system_input, "count", "fast")
            self.assertEqual(counted, arms.learn(as_adapted(system_input), "count", "fast"))
            self.assertEqual(dict(counted.values), estimator.exact_degrees(system_input, "count"))


if __name__ == "__main__":
    unittest.main()
