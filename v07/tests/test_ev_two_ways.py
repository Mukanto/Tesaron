"""Two ways, exact equality (task test 1): degrees general and local, scores general and fast, AUC by counting and the
frozen `tie_aware_auc`, permutation mean by table and by enumeration, and the fallback of the table.

Learned degrees of generated worlds are only compared between the two ways: they are not printed (every assertion on
them carries its own message only) and are never combined with labels.
"""

from __future__ import annotations

import random
import unittest
from collections import Counter
from dataclasses import replace
from fractions import Fraction

from worldgen import adapter  # noqa: F401  (sets up the path of the frozen package)

from audit.v06.auc import tie_aware_auc
from audit.v06.estimate import equal_c

from evaluation import degrees, forms, ranking, scoring
from tests.helpers import size
from tests.test_ev_common import coin_labels, general_degrees, invented_degrees, worlds


class TwoWaysDegrees(unittest.TestCase):
    def test_general_and_local_degrees_agree(self):
        """About 23 s per world for the general way: two worlds in the normal suite, six in the full one."""
        done = 0
        for name, world in worlds(size(2, 6)):
            for arm in degrees.LEARNED_ARMS:
                general = general_degrees(name, arm)
                local = degrees.exact_degrees(world, arm, "local")
                self.assertTrue(general == local, f"world {name}, arm {arm}: the two ways differ")
                self.assertTrue(all(type(d) is Fraction for d in (*general.values(), *local.values())))
            done += 1
        self.assertEqual(done, size(2, 6))

    def test_derived_arms(self):
        name, world = worlds(1)[0]
        learned = degrees.degrees(world, "rules", "local")
        common = degrees.degrees(world, "equal", "local")
        self.assertTrue(common == {s: equal_c(learned) for s in world.sources}, f"world {name}: equal arm")
        counts = Counter(r.source for r in world.reports)
        self.assertEqual(degrees.exact_degrees(world, "count"), {s: Fraction(n, n + 1) for s, n in counts.items()})
        self.assertEqual(degrees.degrees(world, "count"), {s: n / (n + 1) for s, n in counts.items()})

    def test_local_way_refuses_what_it_does_not_cover(self):
        _, world = worlds(1)[0]
        other = replace(world, rules=world.rules[:4])
        with self.assertRaises(ValueError):
            degrees.exact_degrees(other, "rules", "local")


class TwoWaysScores(unittest.TestCase):
    def test_general_and_fast_scores_are_the_same_binary64_numbers(self):
        done = 0
        for index, (name, world) in enumerate(worlds(18)):
            closed = forms.build(world)
            for number in range(3):
                vector = invented_degrees(100 * index + number, world.sources, ties=number == 2)
                general = scoring.general(world, vector)
                fast = forms.evaluate(closed, vector)
                with self.subTest(world=name, vector=number):
                    self.assertEqual(len(set(vector.values())) < 8, number == 2)
                    self.assertEqual({k for k in general if k[0] != "OC"}, set(fast))
                    self.assertEqual(sum(general[k] != fast[k] for k in fast), 0)
                    self.assertEqual(sum(k[0] == "OC" for k in general), 32)
            done += 1
        self.assertEqual(done, 18)
        self.assertEqual(scoring.fast(world, vector), fast)

    def test_auc_by_counting_equals_the_frozen_auc(self):
        rng = random.Random(7)
        for _ in range(300):
            correct = [rng.randrange(6) / 7 for _ in range(rng.randrange(0, 9))]
            wrong = [rng.randrange(6) / 7 for _ in range(rng.randrange(0, 9))]
            self.assertEqual(ranking.auc(correct, wrong), tie_aware_auc(correct, wrong))
        for index, (name, world) in enumerate(worlds(6)):
            scores = scoring.fast(world, invented_degrees(index, world.sources, ties=index % 2 == 1))
            labels = coin_labels(scores, index)
            for component, (correct, wrong) in ranking.split(scores, labels).items():
                sides = [s for _, s in correct], [s for _, s in wrong]
                with self.subTest(world=name, component=component):
                    self.assertEqual(ranking.auc(*sides), tie_aware_auc(*sides))


class TwoWaysPermutationMean(unittest.TestCase):
    def test_table_equals_enumeration(self):
        done = 0
        for index, (name, world) in enumerate(worlds(size(6, 18))):
            closed = forms.build(world)
            vector = invented_degrees(index, world.sources)
            labels = coin_labels(closed.statements, 1000 + index)
            with self.subTest(world=name):
                self.assertEqual(ranking.table_failures(closed, vector), [])
                table = ranking.permutation_mean_table(closed, labels, vector)
                self.assertEqual(table, ranking.permutation_mean_direct(closed, labels, vector))
                self.assertEqual(ranking.permutation_mean(closed, labels, vector), {**table, "method": "table"})
            done += 1
        self.assertEqual(done, size(6, 18))

    def test_table_has_233_shapes(self):
        self.assertEqual(len(forms.shape_list(8)), 233)
        index, table = ranking._table()
        self.assertEqual(table.shape, (233, 233))
        weak = index["weak",]
        for f in range(233):  # every pair of forms is counted 2 x 8! times between the two orders
            if f != weak:
                self.assertTrue((table[f] + table[:, f] == 2 * 40320).all())

    def test_fallback_outside_the_conditions(self):
        name, world = worlds(2)[1]
        closed = forms.build(world)
        labels = coin_labels(closed.statements, 5)
        weak = sorted(v for v in closed.class_values if forms.is_weak(v))
        strong = sorted(v for v in closed.class_values if not forms.is_weak(v))
        first = world.sources[0]
        base = invented_degrees(3, world.sources)
        cases = {
            "two degrees equal": invented_degrees(3, world.sources, ties=True),
            "equal to a weak score": {**base, first: weak[0]},
            "below a weak score": {**base, first: weak[0] / 2},
            "equal to a strong score": {**base, first: strong[0]},
        }
        for case, vector in cases.items():
            with self.subTest(world=name, case=case):
                with self.assertRaises(ranking.TableNotApplicable):
                    ranking.permutation_mean_table(closed, labels, vector)
                got = ranking.permutation_mean(closed, labels, vector)
                self.assertEqual(got["method"], "direct")
                self.assertEqual(got, {**ranking.permutation_mean_direct(closed, labels, vector), "method": "direct"})
                general = scoring.general(world, vector)
                fast = forms.evaluate(closed, vector)
                self.assertEqual(sum(general[k] != fast[k] for k in fast), 0)

    def test_degrees_are_checked(self):
        _, world = worlds(1)[0]
        vector = invented_degrees(0, world.sources)
        for bad in (0.0, 1.5, float("nan")):
            with self.assertRaises(ValueError):
                scoring.fast(world, {**vector, world.sources[0]: bad})
        with self.assertRaises(TypeError):
            scoring.general(world, {**vector, world.sources[0]: Fraction(1, 2)})
        with self.assertRaises(ValueError):
            scoring.fast(world, {s: vector[s] for s in world.sources[1:]})


if __name__ == "__main__":
    unittest.main()
