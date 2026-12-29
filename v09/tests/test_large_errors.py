"""Large tests, items 4 and 5 (sections 7.5 and 7.6), on small sizes. No statistic is judged here."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import large_common as lc  # noqa: E402
import large_items as items  # noqa: E402

CONFIG = lc.SMALL


class Case(unittest.TestCase):
    def passes(self, function, seeds):
        tally = lc.Tally()
        for seed in seeds:
            function(seed, CONFIG, tally)
        self.assertGreater(tally.counts["checks"], 0)
        self.assertEqual(tally.failures[:5], [])
        return tally


class Errors(Case):
    def test_one_trial_per_report(self):
        self.passes(items.one_trial_per_report, range(CONFIG.trials4))

    def test_one_trial_across_its_threshold(self):
        tally = self.passes(items.threshold, range(CONFIG.threshold4))
        for category in items.CATEGORIES:
            self.assertGreater(tally.counts[f"exercised:{category}"], 0, category)

    def test_a_change_of_share(self):
        tally = self.passes(items.share_change, range(CONFIG.share4))
        self.assertGreater(tally.counts["published signs moved by a share"], 0)
        self.assertGreater(tally.counts["references moved by a share"], 0)

    def test_one_extra_stream(self):
        self.passes(items.extra_stream, range(CONFIG.extra4))


class Copying(Case):
    def test_published_signs_are_the_original_s_report(self):
        self.passes(items.copy_rules, range(CONFIG.trials4))

    def test_the_version_without_copying(self):
        self.passes(items.matched_version, range(CONFIG.trials4))

    def test_reference_formula(self):
        self.passes(items.reference_formula, range(CONFIG.trials4))


class Counts(unittest.TestCase):
    def test_counts_from_the_serialized_reports(self):
        for seed in range(2):
            self.assertEqual(lc.count_failures(lc.generate(seed, lc.prefix(5, CONFIG))), [])


class StatisticalCounting(unittest.TestCase):
    def test_the_counts_that_the_large_run_adds_up(self):
        tally = lc.Tally()
        items.error_statistics(0, CONFIG.worlds4, CONFIG, tally)
        self.assertEqual(tally.failures, [])
        self.assertEqual(tally.counts["worlds"], CONFIG.worlds4)
        self.assertEqual(len(tally.tables["within"]), 8)
        self.assertEqual(len(tally.tables["between"]), 28)
        self.assertEqual(len(tally.rows["copying"]), 2 * CONFIG.worlds4)
        self.assertNotIn("count failures", tally.rows)
        # 1,080 reports give 540 adjacent pairs, one fewer for each source with an odd number of reports
        self.assertTrue(all(532 * CONFIG.worlds4 <= sum(map(sum, tally.tables["within"])) <= 540 * CONFIG.worlds4
                            for _ in range(1)))


if __name__ == "__main__":
    unittest.main()
