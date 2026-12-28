"""The pools and the twin pair of `gatecheck.worlds`, and the sign of the twin differences."""

from __future__ import annotations

import unittest
from unittest import mock

from tests.common import slow
from tests.gate_common import PLACE, ROOT, computed, made

from gatecheck import experiments, worlds
from claims import values
from counting.learn import learn

from worldgen import gates, spec2
from worldgen.streams import Streams

from evaluation import arms, gate, truth

TWIN_NAMES = (("N8", "G_s14"), ("N8", "Delta_s14"), ("N8", "G_s13"), ("N8", "Delta_s13"))


class Pools(unittest.TestCase):
    def test_setting(self):
        self.assertEqual((worlds.G_SETTING, worlds.J_SETTING, worlds.N, worlds.NAMESPACE), (2, 40, 1000, "gate"))
        self.assertEqual(worlds.EXPERIMENTS, {"normal": 1, "n1": 500, "twin": 500})
        self.assertEqual(worlds.POOLS, ("normal", "n1", "twin"))

    def test_the_gate_namespace_and_the_prefixes(self):
        """Every generator is replaced: no pair of the namespace "gate" is made."""
        with mock.patch.object(spec2, "generate_pair") as normal, mock.patch.object(gates, "n1_pair") as equal, \
                mock.patch.object(worlds, "twin_pair") as twin:
            for pool in worlds.POOLS:
                worlds.make_pair(pool, 5)
        for called, prefix in ((normal, "v08-normal/"), (equal, "v08-n1/"), (twin, "v08-twin/")):
            called.assert_called_once_with(5, 2, 40, namespace="gate", prefix=prefix)
        with self.assertRaisesRegex(ValueError, "unknown pool"):
            worlds.make_pair("n5", 0)

    def test_the_pairs_of_the_pools(self):
        for pool, expected in (
                ("normal", spec2.generate_pair(3, 2, 40, namespace="diagnostic", prefix=ROOT + "v08-normal/")),
                ("n1", gates.n1_pair(3, 2, 40, namespace="diagnostic", prefix=ROOT + "v08-n1/"))):
            self.assertTrue(made(pool, 3) == expected, pool)


class Twins(unittest.TestCase):
    def test_construction(self):
        prefix = ROOT + "v08-twin/"
        for seed in (0, 1, 2):
            of_twin, of_pair = [], []
            twin = worlds.twin_pair(seed, 2, 40, namespace="diagnostic", prefix=prefix, log=of_twin)
            alone = spec2.generate_pair(seed, 2, 40, namespace="diagnostic", prefix=prefix, log=of_pair, mode="N8")
            # A_1, B and the reliabilities are what they are without A_2; only the mode differs from a normal pair
            self.assertTrue(twin.pair == alone, seed)
            usual = spec2.generate_pair(seed, 2, 40, namespace="diagnostic", prefix=prefix)
            for world, other in ((twin.pair.A, usual.A), (twin.pair.B, usual.B)):
                self.assertTrue(world.system_input == other.system_input and world.scoring_data == other.scoring_data)
            self.assertEqual(twin.pair.reliabilities, usual.reliabilities)
            # A_2 as the text says it, with the reliabilities of the pair
            second = spec2.generate_world(Streams(spec2.VERSION, seed, "diagnostic", prefix + "second/"), "A", 2, 40,
                                          usual.reliabilities, mode="N8")
            self.assertTrue(twin.second == second, seed)
            self.assertEqual(twin.second.scoring_data.reliabilities, usual.reliabilities)
            self.assertTrue(twin.second.system_input != twin.pair.A.system_input)
            self.assertTrue(twin.second.system_input != twin.pair.B.system_input)
            self.assertEqual([w.audit_data.mode for w in (twin.pair.A, twin.pair.B, twin.second)], ["N8"] * 3)
            self.assertNotEqual("N8", spec2.MODE_NORMAL)
            # no stream is shared, and the reliabilities are drawn once
            self.assertEqual(of_twin[:len(of_pair)], of_pair)
            of_second = of_twin[len(of_pair):]
            self.assertTrue(of_second and all(name.startswith(prefix + "second/A/") for name in of_second))
            self.assertFalse(set(of_second) & set(of_pair))
            self.assertEqual(sum("reliability" in name for name in of_twin), 2)

    def test_the_make_pair_of_the_twins(self):
        twin = made("twin", 2)
        self.assertTrue(twin == worlds.twin_pair(2, 2, 40, namespace="diagnostic", prefix=ROOT + "v08-twin/"))

    def test_the_differences_equal_those_in_the_places_of_s14_and_s13(self):
        seed = 2
        twin, (result, _) = made("twin", seed), computed("twin", seed)
        observed = experiments.observe("twin", result, computed("twin", seed)[1])
        first, second = twin.pair.A.system_input, twin.second.system_input
        r = truth.reliabilities(twin.pair)
        for estimator in ("s14", "s13"):
            vectors = {"s14": learn(first, estimator, "fast").values, "s13": learn(second, estimator, "fast").values,
                       "r": r}
            placed = values.evaluate_vectors(twin.pair, vectors, ways="fast", direct_mean=False)
            self.assertTrue(observed.values["N8", f"G_{estimator}"] == placed.D2, estimator)
            self.assertTrue(observed.values["N8", f"Delta_{estimator}"] == placed.D4, estimator)

    def test_the_reversed_r_equals_that_in_the_place_of_s13(self):
        pair, (result, estimates) = made("normal", 2), computed("normal", 2)
        observed = experiments.observe("normal", result, estimates)
        r = truth.reliabilities(pair)
        reverse = gate.n6_vector(arms.of_reliability(r))
        self.assertEqual(sorted(reverse.values.values()), sorted(r.values()))
        ranked = sorted(r, key=r.get)
        self.assertEqual([reverse.values[s] for s in ranked], [r[s] for s in reversed(ranked)])
        placed = values.evaluate_vectors(pair, {"s13": reverse, "s14": r, "r": r}, ways="fast", direct_mean=False)
        self.assertEqual((observed.values["N6", "C2"], observed.values["N6", "C4"]), (placed.C2, placed.C4))
        first = pair.A.system_input
        learned = values.evaluate_vectors(pair, {"s13": learn(first, "s12", "fast").values,
                                                 "s14": learn(first, "s13", "fast").values, "r": r},
                                          ways="fast", direct_mean=False)
        self.assertTrue((observed.values["P2", "G"], observed.values["P2", "Delta"]) == (learned.D2, learned.D4))


def swap_changes_every_sign(case: unittest.TestCase, seeds) -> int:
    """The number of differences that are not zero; each pair is computed with A_1 and A_2 in both places."""
    nonzero = 0
    for seed in seeds:
        twin = worlds.make_pair("twin", seed, **PLACE)
        swapped = worlds.Twin(spec2.Pair(twin.second, twin.pair.B, twin.pair.reliabilities), twin.pair.A)
        one, other = (experiments.observe("twin", *experiments.compute("twin", t, "fast", False))
                      for t in (twin, swapped))
        case.assertEqual(one.eligible, other.eligible, seed)
        if one.eligible:
            case.assertEqual(sorted(one.values), sorted(TWIN_NAMES))
            case.assertTrue(all(other.values[name] == -one.values[name] for name in TWIN_NAMES), seed)
            nonzero += sum(one.values[name] != 0 for name in TWIN_NAMES)
    return nonzero


class Swap(unittest.TestCase):
    def test_a_few_pairs(self):
        self.assertGreater(swap_changes_every_sign(self, range(10, 14)), 8)


@slow
class SwapOfTwoHundred(unittest.TestCase):
    """200 pairs in four parts that can run side by side."""

    def part(self, k: int) -> None:
        self.assertGreater(swap_changes_every_sign(self, range(100 + 50 * k, 150 + 50 * k)), 100)

    def test_part_0(self):
        self.part(0)

    def test_part_1(self):
        self.part(1)

    def test_part_2(self):
        self.part(2)

    def test_part_3(self):
        self.part(3)


if __name__ == "__main__":
    unittest.main()
