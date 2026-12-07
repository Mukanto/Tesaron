"""PREREG_v0.6 section 6.1: F6's fixture checks need no world and run before the confirmatory generation; `runner.confirmatory_run`
hands their result to the analysis, where a failure blocks the H3 block only (never H1). Synthetic fixtures (the phase-1 fake worlds)."""

import json
import unittest
from unittest import mock

from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import runner as RUNNER
from audit.v06.confirm import seeds as SEEDS
from audit.v06.ttest import t_crit_95
from tests.test_v06_confirm_chain import SKIP_GIT
from tests.test_v06_confirm_common import hand_built_records
from tests.test_v06_confirm_salt import SALT_HEX, PrecheckCase
from tests.test_v06_confirm_seal import FakeWorlds, Spies


@unittest.skipIf(SKIP_GIT, "TESARON_SKIP_GIT_TESTS=1")
class RunnerOrderTests(PrecheckCase):
    def test_the_f6_fixture_check_runs_once_before_the_first_generation(self):
        self.build()
        core = json.loads((self.root / "prereg/v06/FREEZE_v0.6.json").read_text(encoding="utf-8"))["core_sha256"]
        table = SEEDS.SeedTable.from_salt(core, SALT_HEX)
        labels = {}
        worlds = FakeWorlds(table, labels)
        spies = Spies()
        spies.labels_for = lambda claim: labels[claim]

        def fixture():
            worlds.calls.append("f6 fixture")
            return []

        with spies, hand_built_records(), mock.patch.object(FID, "f6_fixture", fixture):
            out = RUNNER.confirmatory_run(self.root, entry=None, hooks=worlds.hooks, n_required=2, max_attempts=4, crit=t_crit_95(1))
        self.assertEqual(worlds.calls[0], "f6 fixture")
        self.assertEqual(worlds.calls.count("f6 fixture"), 1)
        self.assertEqual(out.result.outcome, "supported")
        self.assertIsNone(out.result.h3)  # hand-built records (hand_built_records): no descriptive block, no F6 on worlds

    def test_a_failed_chain_never_reaches_the_f6_fixture(self):
        self.build(addendum=None)
        calls = []
        with Spies(), mock.patch.object(FID, "f6_fixture", lambda: calls.append(1) or []):
            out = RUNNER.confirmatory_run(self.root, entry=None)
        self.assertEqual((out.result.outcome, calls), ("invalid", []))


if __name__ == "__main__":
    unittest.main()
