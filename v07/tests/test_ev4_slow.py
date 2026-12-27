"""The slow way of the gate on its own pools: namespace `gate`, pool prefixes, pair seeds 990000001 and 990000002 (the
development seeds of DEV_SEEDS.md, far above every seed of a gate experiment).

Fast ways against both ways with the enumerated permutation mean. Only "the same or not" leaves a comparison. The normal
suite takes N1 at one seed and N5 at the other, since they are the slow ones; WORLDGEN_FULL=1 takes every pool at both.
"""

from __future__ import annotations

import unittest
from dataclasses import replace
from fractions import Fraction
from unittest import mock

from evaluation import gate
from tests.helpers import FULL

from worldgen import streams

SEEDS = (990000001, 990000002)
NORMAL_SUITE = {SEEDS[0]: ("normal", "n1", "b1", "p1"), SEEDS[1]: ("normal", "n5", "b1", "p1")}


class SlowWayOfTheGatePools(unittest.TestCase):
    def test_the_slow_way_agrees(self):
        for seed in SEEDS:
            for pool in gate.POOLS if FULL else NORMAL_SUITE[seed]:
                with self.subTest(pool=pool, seed=seed):
                    self.assertTrue(gate.slow_agrees(pool, gate.make_pair(pool, seed), seed))

    def test_a_value_that_differs_is_noticed(self):
        original = gate.pair_values

        def shifted(pool, made, seed, **kwargs):
            """One value of the slow way alone is moved."""
            out = original(pool, made, seed, **kwargs)
            if kwargs["ways"] == "both":
                out["count"] = replace(out["count"], G=out["count"].G + Fraction(1, 10 ** 9))
            return out

        made = gate.make_pair("b1", SEEDS[0])
        with mock.patch.object(gate, "pair_values", shifted):
            self.assertFalse(gate.slow_agrees("b1", made, SEEDS[0]))

    def test_the_pools_are_those_of_the_gate(self):
        """Every generator stream of a gate pool lies in the namespace `gate` under the pool's prefix."""
        original = streams.stream_input
        for pool, prefix in (("normal", "eval-normal/"), ("n1", "eval-n1/"), ("n5", "eval-n5/"), ("b1", "eval-b1/"),
                             ("p1", "")):
            read = []

            def stream_input(label, seed, namespace, stream_name):
                read.append((namespace, stream_name))
                return original(label, seed, namespace, stream_name)

            with mock.patch.object(streams, "stream_input", stream_input):
                gate.make_pair(pool, SEEDS[0])
            with self.subTest(pool=pool):
                self.assertEqual({namespace for namespace, _ in read}, {"gate"})
                roots = {name[len(prefix):].split("/")[0] for _, name in read if name.startswith(prefix)}
                self.assertEqual(len([name for _, name in read if not name.startswith(prefix)]), 0)
                self.assertLessEqual(roots, {"", "pair", "A", "B"})
                self.assertLessEqual({"A", "B"}, roots)


if __name__ == "__main__":
    unittest.main()
