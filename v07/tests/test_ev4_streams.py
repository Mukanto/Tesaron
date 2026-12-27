"""Task test 2: the gate's own streams (N2 and N7).

The known answers were computed with `hashlib` alone, outside the package; `_Words` repeats that calculation here.
Streams are not worlds: the seeds of this file generate none, apart from the eight pairs of the name test.
"""

from __future__ import annotations

import hashlib
import itertools
import unittest
import unittest.mock
from collections import Counter

from evaluation import gate
from tests import test_ev4_common as common
from tests.helpers import full_only

from worldgen import gates, spec1, spec2
from worldgen.streams import LABEL_SPEC_1, LABEL_SPEC_2

DEV = common.KW


class _Words:
    """S2 section 3.2 written a second time: the words of one SHAKE256 stream, rejection sampling, Fisher-Yates."""

    def __init__(self, seed: int, name: str, namespace: str):
        data = b"\0".join([b"TESARON-V07-EVAL", seed.to_bytes(16, "big"), namespace.encode(), name.encode()])
        raw = hashlib.shake_256(data).digest(8 * 64)
        self.words = iter(int.from_bytes(raw[i:i + 8], "big") for i in range(0, len(raw), 8))

    def below(self, n: int) -> int:
        word = next(self.words)
        while word >= (2 ** 64 // n) * n:
            word = next(self.words)
        return word % n

    def shuffle(self) -> tuple:
        a = list(range(8))
        for i in range(7, 0, -1):
            j = self.below(i + 1)
            a[i], a[j] = a[j], a[i]
        return tuple(a)


def independent_n2(seed: int) -> tuple:
    name = "evaluation-part4/eval-normal/N2/"
    words = _Words(seed, name + "tie", "diagnostic")
    tie = words.shuffle()[:2] if words.below(64) == 0 else None
    return tie, _Words(seed, name + "order", "diagnostic").shuffle()


def independent_n7(seed: int) -> tuple:
    name = "evaluation-part4/eval-normal/N7/"
    return (_Words(seed, name + "coin", "diagnostic").below(2),
            _Words(seed, name + "order", "diagnostic").shuffle())


class KnownAnswers(unittest.TestCase):
    N2 = {0: (None, (6, 3, 4, 1, 0, 7, 5, 2)), 1: (None, (2, 5, 7, 0, 6, 4, 3, 1)),
          2: (None, (4, 2, 1, 5, 7, 6, 0, 3)), 60: ((5, 3), (1, 2, 5, 6, 4, 7, 3, 0))}
    N7 = {0: (1, (0, 5, 7, 6, 3, 2, 1, 4)), 1: (1, (1, 3, 7, 6, 4, 0, 5, 2)),
          2: (1, (0, 5, 6, 2, 1, 7, 4, 3)), 60: (1, (0, 5, 7, 6, 4, 1, 2, 3))}

    def test_the_pinned_answers(self):
        for seed, expected in self.N2.items():
            self.assertEqual(gate.draw_n2(seed, **DEV), expected)
        for seed, expected in self.N7.items():
            self.assertEqual(gate.draw_n7(seed, **DEV), expected)

    def test_the_gate_namespace_has_its_own_stream_input(self):
        # a development seed: no draw of a gate experiment is looked at
        self.assertEqual(gate.draw_n2(990000001), (None, (6, 4, 1, 0, 5, 7, 2, 3)))
        self.assertEqual(gate.draw_n7(990000001), (0, (0, 5, 7, 3, 6, 1, 4, 2)))

    def test_against_the_second_calculation_on_500_seeds(self):
        for seed in range(500):
            self.assertEqual(gate.draw_n2(seed, **DEV), independent_n2(seed))
            self.assertEqual(gate.draw_n7(seed, **DEV), independent_n7(seed))


class Properties(unittest.TestCase):
    def test_independent_of_the_order_of_the_calls(self):
        seeds = list(range(100))
        forward = [(gate.draw_n2(s, **DEV), gate.draw_n7(s, **DEV)) for s in seeds]
        backward = []
        for s in reversed(seeds):
            seven = gate.draw_n7(s, **DEV)
            backward.append((gate.draw_n2(s, **DEV), seven))
        self.assertEqual(forward, backward[::-1])

    def test_ties_and_coins_occur_in_both_forms(self):
        ties = [gate.draw_n2(s, **DEV)[0] for s in range(2000)]
        found = [t for t in ties if t is not None]
        self.assertTrue(10 < len(found) < 60, "about one in 64")
        self.assertTrue(all(i != j and 0 <= i < 8 and 0 <= j < 8 for i, j in found))
        coins = Counter(gate.draw_n7(s, **DEV)[0] for s in range(2000))
        self.assertTrue(set(coins) == {0, 1} and 800 < coins[0] < 1200)

    def test_no_name_in_common_with_a_generator_stream(self):
        generator: list = []
        for pool, make in (("normal", spec2.generate_pair), ("n1", gates.n1_pair), ("n5", gates.n5_pair),
                           ("b1", gates.b1_pair)):
            for seed in (0, 1):
                make(seed, 2, 40, namespace="diagnostic", prefix=common.KW["root"] + gate.PREFIXES[pool],
                     log=generator)
        spec1.generate_pair(0, namespace="diagnostic", prefix=common.KW["root"], log=generator)
        own = {gate.stream_name(c, p, root=common.KW["root"])
               for c, p in (("N2", "tie"), ("N2", "order"), ("N7", "coin"), ("N7", "order"))}
        self.assertEqual(len(own), 4)
        self.assertGreater(len(set(generator)), 100)
        self.assertFalse(own & set(generator))
        self.assertNotIn(gate.EVAL_LABEL, (LABEL_SPEC_1, LABEL_SPEC_2))

    def test_no_generator_stream_is_read_for_a_draw(self):
        names = []
        original = gate.Streams.stream

        def stream(self, name):
            names.append((self.label, self.prefix + name))
            return original(self, name)

        with unittest.mock.patch.object(gate.Streams, "stream", stream):
            for seed in range(20):
                gate.draw_n2(seed, **DEV)
                gate.draw_n7(seed, **DEV)
        self.assertEqual({label for label, _ in names}, {"TESARON-V07-EVAL"})
        self.assertEqual(len({name for _, name in names}), 4)


@full_only
class Uniformity(unittest.TestCase):
    def test_the_40320_orders_are_uniform(self):
        per_cell = 10
        counts = Counter(gate.draw_n2(seed, **DEV)[1] for seed in range(40_320 * per_cell))
        cells = list(itertools.permutations(range(8)))
        statistic = sum((counts[c] - per_cell) ** 2 for c in cells) / per_cell
        freedom = len(cells) - 1
        self.assertEqual(sum(counts[c] for c in cells), 40_320 * per_cell)
        self.assertLess(abs(statistic - freedom), 5 * (2 * freedom) ** 0.5)


if __name__ == "__main__":
    unittest.main()
