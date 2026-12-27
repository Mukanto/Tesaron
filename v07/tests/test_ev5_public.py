"""The success path of a real study pair up to the two table writers, for the two development seeds of `DEV_SEEDS.md`
and no other: generation, admission, the eight tables. Nothing is learned or evaluated and no value of a pair is printed
or saved. The class does not derive from `Guarded`: it is the one that makes study pairs."""

from __future__ import annotations

import unittest

from second import generator
from worldgen import spec2

from evaluation import pair as pairs
from evaluation import study

SEEDS = (990000001, 990000002)
TABLE_NAMES = ("reports", "features", "true_atoms", "reliabilities")


class DevelopmentSeeds(unittest.TestCase):
    def test_a_study_pair_is_admitted_and_both_generators_agree(self):
        self.assertEqual(SEEDS, study.DEV_SEEDS)
        configuration = spec2.LockedConfiguration(spec2.VERSION, "NORMAL", 2, 40)
        self.assertEqual(study._configuration(), configuration)
        for seed in SEEDS:
            with self.subTest(seed=seed):
                made = spec2.GenerateNormalPairV2(seed, configuration)
                admitted = pairs.study_pair(made, seed, configuration)
                self.assertEqual(admitted.namespace, "study")
                second = generator.tables(seed, "study", "", 2, 40)
                for W, world in (("A", admitted.A), ("B", admitted.B)):
                    first = spec2.tables(world)
                    self.assertEqual(sorted(second[W]), sorted(TABLE_NAMES))
                    for name in TABLE_NAMES:
                        self.assertTrue(second[W][name] == first[name], f"different bytes: {W} {name}")
                # the driver's own steps on the same seed: they raise if they refuse or differ
                of_driver = study._admit(study._generate(seed, False), seed, False)
                study._check_tables(of_driver, seed, False, 0)


if __name__ == "__main__":
    unittest.main()
