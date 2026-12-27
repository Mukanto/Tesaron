"""The one test that calls the public normal entry point (namespace `study`), with the two development seeds of
DEV_SEEDS.md. No other test and no development script may call it."""

from __future__ import annotations

import unittest

from worldgen import spec2, verify

from tests.helpers import check_fixture, check_validity

DEVELOPMENT_SEEDS = (990000001, 990000002)


class PublicNormalEntry(unittest.TestCase):
    def test_public_entry_with_the_two_development_seeds(self):
        configuration = spec2.LockedConfiguration(spec2.VERSION, "NORMAL", 3, 56)
        pairs = []
        for seed in DEVELOPMENT_SEEDS:
            pair = spec2.GenerateNormalPairV2(seed, configuration)
            check_validity(pair.A)
            check_validity(pair.B)
            verify.verify_normal_pair(pair, seed, configuration)
            check_fixture(self, f"normal-public/seed{seed}", pair)
            pairs.append(pair)
        self.assertNotEqual(pairs[0].A.system_input, pairs[1].A.system_input)
        for wrong in (spec2.LockedConfiguration("WORLD-SPEC-1", "NORMAL", 3, 56),
                      spec2.LockedConfiguration(spec2.VERSION, "N1", 3, 56),
                      spec2.LockedConfiguration(spec2.VERSION, "NORMAL", 5, 56),
                      spec2.LockedConfiguration(spec2.VERSION, "NORMAL", 3, 48)):
            with self.assertRaises(ValueError):
                spec2.GenerateNormalPairV2(DEVELOPMENT_SEEDS[0], wrong)
        with self.assertRaises(TypeError):
            spec2.GenerateNormalPairV2(DEVELOPMENT_SEEDS[0], (3, 56))


if __name__ == "__main__":
    unittest.main()
