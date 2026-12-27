"""Task test 3 and the blindness rule: the conditions on the hand-made pair of `ornek_ab.json` with absolute values, the
means over the coin and over all 40,320 reassignments, and a normal pool that calls no learner.

On the hand-made pair only reliabilities, their reassignments and the report counts are evaluated.
"""

from __future__ import annotations

import ast
import itertools
import unittest
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
from unittest import mock

from evaluation import arms, as_adapted, forms, gate, learn_process, ranking, truth
from evaluation import degrees as estimator
from evaluation import pair as P
from tests import test_ev2_common as hand_common
from tests import test_ev4_common as common
from tests.helpers import size

from worldgen import measures

DEV = common.KW
ORDERS = tuple(itertools.permutations(range(8)))
IDENTITY = tuple(range(8))
NAMES = tuple(f"s{s}" for s in range(8))

G_R, DELTA_R = F(19, 56), F(1697, 20160)  # `expected.true` of the example
RELIABILITIES = (905, 612, 760, 688, 951, 843, 799, 655)
REVERSED = (655, 951, 799, 843, 612, 688, 760, 905)  # by rank: 612 gets 951, 655 gets 905, and so on


def vector(thousandths) -> arms.Degrees:
    return arms.of_reliability(hand_common.by_name([F(v, 1000) for v in thousandths]))


def hand_values(conditions) -> tuple:
    """(pair, {name: Given}) of the hand-made pair, seed 0 for the streams."""
    hand = hand_common.example_pair()
    return hand, gate.pair_values("normal", hand, 0, conditions=conditions, **DEV)


@lru_cache(maxsize=None)
def _ground() -> tuple:
    hand = hand_common.example_pair()
    adapted = as_adapted(hand.B.system_input)
    return (forms.build(adapted), truth.labels(hand.B, adapted=adapted), truth.accuracies(hand.B))


@lru_cache(maxsize=None)
def own_g_and_m(values: tuple) -> tuple:
    """(G, M) of a vector of numbers in source order, by the functions of part 1 and without the gate or `pair`."""
    closed, labels, accuracies = _ground()
    degrees = dict(zip(NAMES, values))
    return ranking.G(degrees, accuracies), ranking.M(forms.evaluate(closed, degrees), labels)


def numbers(degrees: arms.Degrees) -> tuple:
    return tuple(degrees.numbers()[name] for name in NAMES)


class ExactValues(unittest.TestCase):
    def test_the_reference_is_the_one_of_the_example(self):
        hand, out = hand_values(("T",))
        self.assertEqual(truth.reliabilities(hand), dict(vector(RELIABILITIES).values))
        self.assertEqual((out["T"].G, out["T"].delta["Delta"]), (G_R, DELTA_R))

    def test_t(self):
        hand, out = hand_values(("T",))
        seen = gate.observe("normal", hand, out, conditions=("T",))
        self.assertEqual((seen.values["T", "C2"], seen.values["T", "C4"]), (F(19, 112), F(1697, 40320)))
        self.assertEqual(seen.identities, {"T": True})

    def test_n6(self):
        hand, out = hand_values(("N6",))
        seen = gate.observe("normal", hand, out, conditions=("N6",))
        self.assertEqual(gate.n6_vector(vector(RELIABILITIES)), vector(REVERSED))
        self.assertEqual((seen.values["N6", "C2"], seen.values["N6", "C4"]), (F(-57, 112), F(-3343, 40320)))
        self.assertEqual(seen.identities, {"N6": True})

    def test_n3(self):
        hand, out = hand_values(("N3",))
        reports = (5, 4, 2, 3, 5, 1, 3, 4)  # of A, `expected.arms.rules.n`
        counted = gate.n3_vector(hand)
        self.assertEqual(counted.origin, "structure")
        self.assertEqual(dict(counted.values), hand_common.by_name([F(n, n + 1) for n in reports]))
        seen = gate.observe("normal", hand, out, conditions=("N3",))
        self.assertEqual((seen.values["N3", "G"], seen.values["N3", "Delta"]), (F(1, 28), F(-1585, 28224)))

    def test_n2_and_n7_take_their_streams(self):
        hand, out = hand_values(("N2", "N7"))
        r = vector(RELIABILITIES)
        tie, order = gate.draw_n2(0, **DEV)
        self.assertEqual(out["N2"].G, own_g_and_m(numbers(arms.reassigned(r, order)))[0])
        self.assertIsNone(tie)
        coin, order = gate.draw_n7(0, **DEV)
        self.assertEqual((coin, out["N7"].G), (1, own_g_and_m(numbers(arms.reassigned(r, order)))[0]))

    def test_the_vector_of_a_tie(self):
        r = vector(RELIABILITIES)
        tied = gate.n2_vector(r, (4, 1), IDENTITY)
        self.assertEqual(tied, vector((905, 951, 760, 688, 951, 843, 799, 655)))
        self.assertEqual(gate.n2_vector(r, (4, 1), (1, 0, 2, 3, 4, 5, 6, 7)),
                         vector((951, 905, 760, 688, 951, 843, 799, 655)))
        self.assertEqual(gate.n2_vector(r, None, IDENTITY), r)
        self.assertEqual(gate.n7_vector(r, 0, (7, 6, 5, 4, 3, 2, 1, 0)), r)


class MeansOfTheNullConditions(unittest.TestCase):
    """Exact zero means. G and M of every vector are computed by part 1's functions; the gate's own values are compared
    with them on a sample."""

    def mean_m(self, degrees: arms.Degrees) -> F:
        """The permutation mean of the chain for these values."""
        given = P.evaluate_given(hand_common.example_pair(), degrees)
        return given.M - given.delta["Delta"]

    def check_n2(self, tie):
        r = vector(RELIABILITIES)
        base = gate.n2_vector(r, tie, IDENTITY)
        mean = self.mean_m(base)
        total_g, total_delta = F(0), F(0)
        distinct = set()
        for order in ORDERS:
            values = numbers(gate.n2_vector(r, tie, order))
            G, M = own_g_and_m(values)
            total_g += G
            total_delta += M - mean
            distinct.add(values)
        self.assertEqual(len(distinct), 40_320 if tie is None else 20_160)
        self.assertEqual((total_g, total_delta), (0, 0))
        for order in ORDERS[::size(8009, 401)]:
            given = P.evaluate_given(hand_common.example_pair(), gate.n2_vector(r, tie, order))
            G, M = own_g_and_m(numbers(gate.n2_vector(r, tie, order)))
            self.assertEqual((given.G, given.delta["Delta"]), (G, M - mean))

    def test_n2_without_a_tie(self):
        self.check_n2(None)

    def test_n2_with_a_tie(self):
        self.check_n2((4, 1))

    def test_n7_over_the_coin_and_all_reassignments(self):
        hand = hand_common.example_pair()
        r = vector(RELIABILITIES)
        mean = self.mean_m(r)
        total_c2, total_c4 = F(0), F(0)
        for coin in (0, 1):
            for order in ORDERS:
                G, M = own_g_and_m(numbers(gate.n7_vector(r, coin, order)))
                total_c2 += G - G_R / 2
                total_c4 += M - mean - DELTA_R / 2
        self.assertEqual((total_c2, total_c4), (0, 0))
        for coin, order in ((0, ORDERS[-1]), (1, ORDERS[-1]), (1, ORDERS[12345])):
            degrees = gate.n7_vector(r, coin, order)
            given = P.evaluate_given(hand, degrees)
            G, M = own_g_and_m(numbers(degrees))
            self.assertEqual((given.C2, given.C4), (G - G_R / 2, M - mean - DELTA_R / 2))


class TheNormalPoolIsBlind(unittest.TestCase):
    PATH = Path(gate.__file__)

    def test_the_source(self):
        tree = ast.parse(self.PATH.read_text(encoding="utf-8"))
        functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
        reached, waiting = set(), ["_normal_values", "_observe_normal"]
        while waiting:
            name = waiting.pop()
            if name not in reached:
                reached.add(name)
                waiting += [n.id for n in ast.walk(functions[name]) if isinstance(n, ast.Name) and n.id in functions]
        self.assertTrue({"n2_vector", "n3_vector", "n6_vector", "n7_vector", "draw_n2", "draw_n7"} <= reached)
        used = {n.attr for name in reached for n in ast.walk(functions[name]) if isinstance(n, ast.Attribute)}
        used |= {n.id for name in reached for n in ast.walk(functions[name]) if isinstance(n, ast.Name)}
        for forbidden in ("evaluate", "_values", "_only_k", "exact_degrees", "estimate_support", "learn_separately"):
            self.assertNotIn(forbidden, used)
        learn_calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                       and n.func.attr == "learn"]
        self.assertEqual([call.args[1].value for call in learn_calls], ["count"])
        imported = {alias.name for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))
                    for alias in n.names}
        self.assertFalse(imported & {"degrees", "learn_process", "truth"})

    def test_with_every_learner_raising(self):
        def not_called(*_args, **_kwargs):
            raise AssertionError("a learner was called on a normal pair")

        original = arms.learn

        def count_only(system_input_A, arm, ways):
            if arm != "count":
                not_called()
            return original(system_input_A, arm, ways)

        learners = [mock.patch.object(estimator, name, not_called)
                    for name in ("exact_degrees", "degrees", "_general", "_local", "_topicwise", "estimate_support")]
        learners += [mock.patch.object(arms, "learn", count_only), mock.patch.object(arms, "_fast_way", not_called),
                     mock.patch.object(measures, "local_oracle", not_called),
                     mock.patch.object(learn_process, "learn_separately", not_called),
                     mock.patch.object(P, "_values", not_called), mock.patch.object(P, "_only_k", not_called)]
        for patch in learners:
            patch.start()
            self.addCleanup(patch.stop)
        made = gate.experiment("normal", 0, n=4, **DEV)  # with the slow way on seeds 0 and 1
        self.assertEqual((made["eligible"] + made["dropped"], made["slow_way_agrees"]), (4, True))
        self.assertTrue(all(made["conditions"][c]["identity"] for c in ("T", "N6")))


if __name__ == "__main__":
    unittest.main()
