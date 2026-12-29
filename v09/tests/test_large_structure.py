"""Large tests, items 1 to 3 (sections 7.2, 7.3 and 7.4), on small sizes: the same functions that
`large_run.py` runs on the sizes of the texts."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import large_common as lc  # noqa: E402
import large_items as items  # noqa: E402

CONFIG = lc.SMALL


class Case(unittest.TestCase):
    def passes(self, tally):
        self.assertGreater(tally.counts["checks"], 0)
        self.assertEqual(tally.failures[:5], [])


class Independence(Case):
    def test_structure_unchanged_under_every_intervention(self):
        tally = lc.Tally()
        for seed in range(CONFIG.seeds1):
            items.run_structure(seed, CONFIG, tally)
        self.passes(tally)
        changed = [name for name, count in tally.counts.items() if name.startswith("changed:") and count]
        self.assertEqual(len(changed), items.INTERVENTIONS1, "an intervention never changed any content")

    def test_the_structure_constructor_opens_no_other_stream(self):
        tally = lc.Tally()
        items.forbidden_streams(0, CONFIG, tally)
        self.passes(tally)


class Exchangeability(Case):
    def test_sampled_permutations(self):
        """Every 499th of the 40,320 permutations; the exhaustive count is the large run's."""
        tally = lc.Tally()
        for unit in items.units2(CONFIG):
            if unit[0] in ("coverage", "matching", "relabel"):
                items.run2(unit, CONFIG, tally)
        self.passes(tally)
        sampled = len(items.permutation_positions(CONFIG))
        self.assertEqual(sum(map(sum, tally.tables["coverage"])), 8 * sampled)
        self.assertEqual(tally.counts["matching permutations"], sampled)

    def test_the_permutation_of_a_position(self):
        import itertools

        for position, permutation in enumerate(itertools.islice(itertools.permutations(range(8)), 0, None, 499)):
            self.assertEqual(items.nth_permutation(499 * position), list(permutation))

    def test_worlds_share_no_stream(self):
        tally = lc.Tally()
        items.stream_names(0, CONFIG, tally)
        self.passes(tally)

    def test_structure_streams_of_one_world_and_role_frequencies(self):
        tally = lc.Tally()
        items.role_frequencies(0, CONFIG, tally)
        items.stream_overrides(0, CONFIG, tally)
        self.passes(tally)
        self.assertEqual(tally.counts["structure overrides"], 14)


class Isolation(Case):
    def test_a_world_stream_leaves_the_other_world(self):
        tally = lc.Tally()
        items.isolation(0, CONFIG, tally)
        self.passes(tally)
        self.assertEqual(tally.counts["world streams replaced"], 2 * 28)

    def test_no_constructor_takes_the_other_world(self):
        tally = lc.Tally()
        items.constructor_signatures(CONFIG, tally)
        self.passes(tally)


if __name__ == "__main__":
    unittest.main()
