"""Large tests, items 6 to 8 (sections 7.7, 7.8 and 7.9), on small sizes. No statistic is judged here."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import large_common as lc  # noqa: E402
import large_items_b as items  # noqa: E402

CONFIG = lc.SMALL


class Case(unittest.TestCase):
    def passes(self, tally):
        self.assertGreater(tally.counts["checks"], 0)
        self.assertEqual(tally.failures[:5], [])


class Truth(Case):
    def test_structure_and_multiplicities_ignore_the_truth(self):
        tally = lc.Tally()
        for seed in range(CONFIG.det6):
            items.truth_interventions(seed, CONFIG, tally)
        self.passes(tally)

    def test_the_tables_of_the_large_run(self):
        tally = lc.Tally()
        items.truth_statistics(0, CONFIG.worlds6, CONFIG, tally)
        self.assertEqual([sum(map(sum, t)) for t in tally.tables["multiplicity and truth"]],
                         [380 * CONFIG.worlds6] * 5)
        self.assertNotIn("count failures", tally.rows)


class Rules(Case):
    def test_ground_instances_and_closures(self):
        tally = lc.Tally()
        for unit in items.units7(CONFIG):
            items.run7(unit, CONFIG, tally)
        self.passes(tally)
        self.assertEqual(tally.counts["ground instances"], 4 * 3040 * CONFIG.pairs7)


class Eligibility(Case):
    def test_perturbation_table(self):
        tally = lc.Tally()
        for name in CONFIG.variants8:
            items.perturbations(0, name, CONFIG, tally)
        self.passes(tally)
        self.assertEqual(tally.counts["closures"], 2 * 7 * len(CONFIG.variants8))
        self.assertGreater(tally.counts["signs moved by copying"], 0)

    def test_every_variant_of_the_large_run_is_well_formed(self):
        pre = lc.prefix(8, CONFIG)
        for name, variant in items.variants8().items():
            overrides = items.variant_overrides(0, pre, variant)
            probe = lc.generate(0, pre, overrides=overrides)
            self.assertTrue(items.wrong_reports(probe, variant, ()) <= {r.id for r in probe.on.B.audit_data.structure},
                            name)

    def test_rejected_words_and_ledger(self):
        tally = lc.Tally()
        items.rejected_words(CONFIG, tally)
        items.study_ledger(CONFIG, tally)
        self.passes(tally)


if __name__ == "__main__":
    unittest.main()
