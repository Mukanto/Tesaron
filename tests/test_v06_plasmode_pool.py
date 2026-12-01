"""The worker pool: results do not depend on the number of workers (toy worlds built by a module-level builder in each worker)."""

import unittest

import numpy as np

from audit.v06.plasmode.pool import LocalPool, WorldPool
from audit.v06.plasmode.simulate import CAL_BASE, Params
from tests.test_v06_plasmode_common import TOY_SEEDS, toy_builder, toy_struct

INDICES = (0, 1, 2, 3, 4, 5)


class PoolTests(unittest.TestCase):
    def test_toy_seeds_are_eligible_worlds(self):
        for seed in TOY_SEEDS:
            struct, _, _ = toy_struct(seed)
            self.assertEqual(len(struct.folds), 4)

    def test_results_do_not_depend_on_the_number_of_workers(self):
        params = Params(0.6, 0.8, 0.0)
        local = LocalPool(INDICES, builder=toy_builder, n_perm=5)
        local.build()
        ref = local.evaluate(CAL_BASE, 0, params, 0, 6, True, False)
        self.assertEqual(ref.shape, (6, 6, 2))
        for workers in (1, 3):
            pool = WorldPool(INDICES, workers, n_perm=5, builder=toy_builder)
            try:
                counter = []
                pool.build(lambda done, total: counter.append((done, total)))
                self.assertEqual(counter[-1], (6, 6))
                got = pool.evaluate(CAL_BASE, 0, params, 0, 6, True, False)
                self.assertTrue(np.array_equal(ref, got), workers)
                # a second call with other draws extends the stream; the draws are the same as the local ones
                self.assertTrue(np.array_equal(local.evaluate(CAL_BASE, 0, params, 3, 8, False, True)[:, :, 0],
                                               pool.evaluate(CAL_BASE, 0, params, 3, 8, False, True)[:, :, 0]))
            finally:
                pool.close()
        local.close()

    def test_worlds_keep_their_own_streams(self):
        local = LocalPool(INDICES[:2], builder=toy_builder, n_perm=3)
        local.build()
        out = local.evaluate(CAL_BASE, 0, Params(0, 0.5, 0), 0, 4, False, False)
        self.assertFalse(np.array_equal(out[0], out[1]))
        local.close()

    def test_a_pool_needs_a_worker(self):
        with self.assertRaises(ValueError):
            WorldPool(INDICES, 0)


if __name__ == "__main__":
    unittest.main()
