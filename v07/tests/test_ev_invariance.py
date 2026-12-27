"""Invariances (task test 5) on a diagnostic world with coin labels, invented degrees and invented accuracies."""

from __future__ import annotations

import random
import unittest
from dataclasses import replace
from fractions import Fraction

from worldgen import adapter  # noqa: F401  (sets up the path of the frozen package)

from tesaron.atoms import Atom

from evaluation import as_adapted, forms, ranking, scoring
from tests.test_ev_common import coin_labels, invented_degrees, pair, worlds


def shuffled(items, seed: int) -> list:
    out = list(items)
    random.Random(seed).shuffle(out)
    return out


def results(world, labels: dict, vector: dict, accuracies: dict) -> tuple:
    closed = forms.build(world)
    scores = forms.evaluate(closed, vector)
    return (scores, ranking.M(scores, labels), ranking.delta(closed, labels, vector),
            ranking.delta(closed, labels, vector, "direct"), ranking.G(vector, accuracies))


class Invariances(unittest.TestCase):
    def setUp(self):
        self.name, self.world = worlds(2)[1]
        self.vector = invented_degrees(11, self.world.sources)
        self.accuracies = {s: Fraction(i * i % 11, 13) for i, s in enumerate(self.world.sources)}
        self.labels = coin_labels(forms.build(self.world).statements, 12)
        self.base = results(self.world, self.labels, self.vector, self.accuracies)

    def test_renaming_the_sources_consistently(self):
        new = dict(zip(self.world.sources, shuffled(self.world.sources, 1)))
        self.assertNotEqual(list(new), list(new.values()))
        world = replace(self.world, reports=tuple(replace(r, source=new[r.source]) for r in self.world.reports))
        got = results(world, self.labels, {new[s]: d for s, d in self.vector.items()},
                      {new[s]: a for s, a in self.accuracies.items()})
        self.assertEqual(got, self.base)

    def test_order_of_reports_and_of_mapping_entries(self):
        world = replace(self.world, reports=tuple(shuffled(self.world.reports, 2)),
                        sources=tuple(shuffled(self.world.sources, 3)))
        got = results(world, dict(shuffled(self.labels.items(), 4)), dict(shuffled(self.vector.items(), 5)),
                      dict(shuffled(self.accuracies.items(), 6)))
        self.assertEqual(got, self.base)
        self.assertEqual(scoring.general(world, dict(shuffled(self.vector.items(), 7))),
                         scoring.general(self.world, self.vector))

    def test_order_of_the_system_input_and_of_the_entities(self):
        g, J, seed, W = self.name
        system_input = getattr(pair(g, J, seed), W).system_input
        moved = shuffled(range(16), 8)
        features = tuple(shuffled((r._replace(entity=moved[r.entity]) for r in system_input.features), 9))
        reports = tuple(shuffled((r._replace(atom=r.atom._replace(args=tuple(moved[x] for x in r.atom.args)))
                                  for r in system_input.reports), 10))
        world = as_adapted(replace(system_input, features=features, reports=reports,
                                   rules=tuple(shuffled(system_input.rules, 11))))

        def rename(k):
            return k[0], k[1], Atom(k[2].pred, tuple(f"e{moved[int(e[1:])]:02d}" for e in k[2].args))

        got = results(world, {rename(k): v for k, v in self.labels.items()}, self.vector, self.accuracies)
        self.assertEqual(got[0], {rename(k): v for k, v in self.base[0].items()})
        self.assertEqual(got[1:], self.base[1:])

    def test_strictly_increasing_change_of_the_degrees(self):
        changed = {s: 0.05 + 0.9 * d * d for s, d in self.vector.items()}
        closed = forms.build(self.world)
        self.assertEqual(ranking.table_failures(closed, changed), [])
        self.assertNotEqual(changed, self.vector)
        got = results(self.world, self.labels, changed, self.accuracies)
        self.assertNotEqual(got[0], self.base[0])
        self.assertEqual(got[1:], self.base[1:])


if __name__ == "__main__":
    unittest.main()
