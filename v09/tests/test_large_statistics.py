"""Large tests, items 9 and 10 (sections 7.10, 7.12, 7.1 and the independence of the habits), the distributions and
the path from parts to judgement, on small sizes. No statistic of the generator is judged here."""

from __future__ import annotations

import math
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import large_common as lc  # noqa: E402
import large_items_b as items  # noqa: E402
import large_run  # noqa: E402

CONFIG = lc.SMALL


class Case(unittest.TestCase):
    def passes(self, tally):
        self.assertGreater(tally.counts["checks"], 0)
        self.assertEqual(tally.failures[:5], [])


class Habits(Case):
    def test_habits_ignore_the_reliabilities(self):
        tally = lc.Tally()
        for seed in range(CONFIG.det10):
            items.habits_and_reliabilities(seed, CONFIG, tally)
        self.passes(tally)


class Reproducibility(Case):
    def test_same_pair_other_order_and_streams(self):
        tally = lc.Tally()
        items.reproducibility(0, CONFIG, tally)
        items.in_any_order(CONFIG, tally)
        self.passes(tally)

    def test_entry_points_leave_other_outputs(self):
        tally = lc.Tally()
        items.entry_points(CONFIG, tally)
        self.passes(tally)

    def test_the_rows_of_the_large_run(self):
        tally = lc.Tally()
        items.coverage_worlds(0, CONFIG.coverage9, CONFIG, tally)
        items.stratum_draws(0, CONFIG.stratum9, CONFIG, tally)
        self.passes(tally)
        self.assertEqual([len(tally.rows[n]) for n in ("by source", "by stratum", "source by stratum")],
                         [CONFIG.coverage9, CONFIG.coverage9, CONFIG.stratum9])


class Distributions(unittest.TestCase):
    def test_chi_square_with_five_degrees(self):
        self.assertAlmostEqual(lc.chi_square_sf_5(11.0705), 0.05, places=5)
        self.assertAlmostEqual(lc.chi_square_sf_5(15.0863), 0.01, places=5)
        self.assertAlmostEqual(lc.chi_square_sf_5(1e-12), 1.0, places=9)

    def test_binomial_against_the_definition(self):
        for n, p in ((5, Fraction(1, 2)), (40, Fraction(1, 3)), (12, Fraction(9, 10))):
            weights = [math.comb(n, k) * p**k * (1 - p) ** (n - k) for k in range(n + 1)]
            for used in range(n + 1):
                exact = sum(w for w in weights if w <= weights[used])
                self.assertEqual(lc.binomial_two_sided(used, n, p.numerator, p.denominator), float(exact))
        self.assertEqual(lc.binomial_two_sided(0, 40, 0, lc.L), 1.0)
        self.assertEqual(lc.binomial_two_sided(1, 40, 0, lc.L), 0.0)
        self.assertEqual(lc.binomial_two_sided(40, 40, lc.L, lc.L), 1.0)

    def test_kolmogorov_smirnov(self):
        n = 10000
        regular = [(i + 0.5) / n for i in range(n)]
        d, p = lc.kolmogorov_smirnov_uniform(regular)
        self.assertAlmostEqual(d, 0.5 / n, places=12)
        self.assertAlmostEqual(p, 1.0, places=9)
        shift = 1.3581 / (math.sqrt(n) + 0.12 + 0.11 / math.sqrt(n))  # the 5 per cent point
        d, p = lc.kolmogorov_smirnov_uniform([min(1.0, v + shift - 0.5 / n) for v in regular])
        self.assertAlmostEqual(p, 0.05, places=4)
        self.assertLess(lc.kolmogorov_smirnov_uniform([v * v for v in regular])[1], 1e-12)


class Pipeline(unittest.TestCase):
    """The parts, their JSON form, the check that every unit is there once, and the judgement functions."""

    def test_parts_add_up_to_the_whole(self):
        import json

        whole = large_run.compute(10, 0, 1, CONFIG)
        parts = [json.loads(json.dumps(large_run.compute(10, i, 2, CONFIG))) for i in range(2)]
        one = large_run.merge_item(10, [whole], CONFIG)
        two = large_run.merge_item(10, parts, CONFIG)
        self.assertEqual(one.counts, two.counts)
        self.assertEqual(one.tables, two.tables)
        self.assertEqual(sorted(one.rows["copiers"]), sorted(two.rows["copiers"]))
        with self.assertRaises(ValueError):
            large_run.merge_item(10, parts[:1], CONFIG)
        with self.assertRaises(ValueError):
            large_run.merge_item(10, [parts[0], parts[0]], CONFIG)
        entries = large_run.judge.judge10(two, CONFIG)
        self.assertEqual(len(entries), 5)
        self.assertEqual(entries[0]["result"], "PASS")  # the deterministic entry; the four others are not judged


if __name__ == "__main__":
    unittest.main()
