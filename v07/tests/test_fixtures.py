"""SHA-256 of the canonical tables for a few seeds of each entry point (task item 6; S2 7.10).

`tests/fixtures.json` was recorded with the first verified implementation (WORLDGEN_WRITE_FIXTURES=1 adds missing
entries, it never overwrites one). The public normal entry point is covered by `test_public`. Gate entry points are
called with the two development seeds only (DEV_SEEDS.md)."""

from __future__ import annotations

import unittest

from worldgen import gates, spec1, spec2
from worldgen.streams import Streams

from tests.helpers import check_fixture

SEEDS = (990000001, 990000002)
CONFIGURATION = spec2.LockedConfiguration(spec2.VERSION, "NORMAL", 3, 56)


class Fixtures(unittest.TestCase):
    def test_normal_generator_in_the_diagnostic_namespace(self):
        for seed, (g, J) in ((1, (3, 56)), (2, (2, 40)), (3, (4, 72))):
            check_fixture(self, f"normal-diagnostic/g{g}-J{J}/seed{seed}",
                          spec2.generate_pair(seed, g, J, namespace="diagnostic", prefix="fixture/"))

    def test_calibration_world(self):
        world = spec2.generate_calibration_world(SEEDS[0], 3, 56)
        check_fixture(self, f"calibration/g3-J56/seed{SEEDS[0]}", spec2.Pair(world, world, ()))

    def test_gate_entry_points(self):
        switch = gates.BROKEN_B1_RELIABILITY_DEPENDENT_COUNTS
        for seed in SEEDS:
            check_fixture(self, f"N1/seed{seed}", gates.GenerateGateN1PairV2(seed, CONFIGURATION))
            check_fixture(self, f"N3/seed{seed}", gates.GenerateGateN3PairV2(seed, CONFIGURATION))
            check_fixture(self, f"N5/seed{seed}", gates.GenerateGateN5PairV2(seed, CONFIGURATION))
            check_fixture(self, f"B1/seed{seed}", gates.GenerateBrokenB1PairV2(seed, CONFIGURATION, switch=switch))
            check_fixture(self, f"P1/seed{seed}", gates.GenerateGateP1PairV1(seed))

    def test_both_mixture_branches(self):
        found = {}
        for seed in range(64):
            bit = Streams(spec2.VERSION, seed, "diagnostic", "fixture/").stream("pair/mixture").bit()
            found.setdefault(bit, seed)
        for bit in (0, 1):
            check_fixture(self, f"N5-diagnostic/bit{bit}",
                          gates.n5_pair(found[bit], 3, 56, namespace="diagnostic", prefix="fixture/"))

    def test_first_draft_generator_off_its_defaults(self):
        check_fixture(self, "P1-diagnostic/L14-J2/seed1",
                      spec1.generate_pair(1, 14, 2, namespace="diagnostic", prefix="fixture/"))


if __name__ == "__main__":
    unittest.main()
