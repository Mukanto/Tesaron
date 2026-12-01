"""Simulated experiments on toy banks (no world, no label): two-level resampling, the sequential t tests, the pairing of the 1x and 2x
curves, the Wilson decision rule, the N rule with the 'stays above' condition and the monotone-within-Monte-Carlo-error boolean."""

import unittest

import numpy as np

from audit.v06.plasmode import experiments as EXP
from audit.v06.plasmode.errors import PlasmodeError
from audit.v06.ttest import t_test_one_sided, wilson_lcb


class ResampleTests(unittest.TestCase):
    def test_worlds_are_iid_uniform_with_replacement_and_draws_are_distinct_within_a_repeated_world(self):
        rng = np.random.default_rng(1)
        world, draw = EXP.resample(rng, n_worlds=20, bank_size=40, n=60, n_exp=300)
        self.assertEqual(world.shape, (300, 60))
        counts = np.bincount(world.ravel(), minlength=20) / world.size
        self.assertTrue(np.all(np.abs(counts - 0.05) < 0.01))  # uniform worlds
        repeats = 0
        for e in range(300):
            seen = {}
            for w, d in zip(world[e], draw[e]):
                seen.setdefault(int(w), []).append(int(d))
            for w, ds in seen.items():
                self.assertEqual(len(ds), len(set(ds)), (e, w))  # distinct plasmode randomizations
                repeats += len(ds) > 1
            self.assertTrue(all(0 <= d < 40 for d in draw[e]))
        self.assertGreater(repeats, 0)

    def test_a_single_unit_draw_is_uniform_over_the_bank(self):
        rng = np.random.default_rng(2)
        _, draw = EXP.resample(rng, n_worlds=100, bank_size=5, n=30, n_exp=2000)
        freq = np.bincount(draw.ravel(), minlength=5) / draw.size
        self.assertTrue(np.all(np.abs(freq - 0.2) < 0.01))

    def test_a_world_repeated_more_often_than_its_bank_is_an_error_outside_the_quick_mode(self):
        rng = np.random.default_rng(3)
        with self.assertRaises(PlasmodeError):
            EXP.resample(rng, n_worlds=2, bank_size=4, n=30, n_exp=5)
        world, draw = EXP.resample(rng, n_worlds=2, bank_size=4, n=30, n_exp=5, exhausted_ok=True)
        self.assertEqual(draw.shape, (5, 30))

    def test_for_more_than_100_units_worlds_repeat_and_still_get_distinct_draws(self):
        rng = np.random.default_rng(4)
        world, draw = EXP.resample(rng, n_worlds=100, bank_size=500, n=300, n_exp=20)
        for e in range(20):
            pairs = set(zip(world[e].tolist(), draw[e].tolist()))
            self.assertEqual(len(pairs), 300)


class TTestRowsTests(unittest.TestCase):
    def test_equals_the_scalar_one_sided_t_test(self):
        rng = np.random.default_rng(5)
        for n in (5, 30, 120):
            x = 0.3 * rng.standard_normal((50, n)) + rng.uniform(-0.1, 0.4)
            got = EXP.t_reject(x, 0.0)
            for row in range(50):
                self.assertEqual(bool(got[row]), t_test_one_sided(x[row], 0.0))

    def test_zero_spread_rows(self):
        x = np.array([[0.2, 0.2, 0.2], [0.0, 0.0, 0.0], [-1.0, -1.0, -1.0]])
        self.assertEqual(EXP.t_reject(x, 0.0).tolist(), [True, False, False])


class CurveTests(unittest.TestCase):
    def banks(self, shift=0.04, delta_mean=0.03, n_worlds=30, bank=40, seed=6):
        rng = np.random.default_rng(seed)
        macro = 0.5 + shift + 0.05 * rng.standard_normal((n_worlds, bank))
        delta = delta_mean + 0.03 * rng.standard_normal((n_worlds, bank))
        return macro, delta

    def test_r1r3_is_never_larger_than_r1_and_h3_is_tested_only_after_h1(self):
        macro, delta = self.banks()
        res = EXP.run_curves(macro, {"D": delta}, 0, n_grid=(30, 60, 100), n_exp=200)
        self.assertTrue(all(b <= a for a, b in zip(res["R1"], res["D"])) or all(b <= a for a, b in zip(res["R1"], res["D"])))
        # an effect-free H1 side cannot be rescued by a strong H3 side
        macro0 = np.full_like(macro, 0.4)  # the mean is below 0.50: H1 is never rejected
        res0 = EXP.run_curves(macro0 + 0.001 * np.random.default_rng(1).standard_normal(macro.shape), {"D": delta + 1.0}, 0,
                              n_grid=(30,), n_exp=100)
        self.assertEqual(res0["R1"], [0])
        self.assertEqual(res0["D"], [0])

    def test_power_grows_with_n(self):
        macro, delta = self.banks()
        res = EXP.run_curves(macro, {"D": delta}, 0, n_grid=(30, 100, 300), n_exp=400)
        self.assertEqual(res["R1"], sorted(res["R1"]))
        self.assertGreater(res["R1"][-1], 380)
        self.assertGreater(res["D"][-1], res["D"][0])

    def test_two_curves_of_one_scenario_use_the_same_resampled_indices(self):
        macro, delta = self.banks()
        res = EXP.run_curves(macro, {"J1x": delta, "J2x": delta}, 0, n_grid=(30, 60), n_exp=300)
        self.assertEqual(res["J1x"], res["J2x"])  # identical inputs on identical resamples give identical successes
        res2 = EXP.run_curves(macro, {"J1x": delta, "J2x": delta * 0.0}, 0, n_grid=(30, 60), n_exp=300)
        self.assertEqual(res2["J2x"], [0, 0])  # a never-rejecting variant leaves R1 untouched
        self.assertEqual(res2["R1"], res["R1"])
        self.assertEqual(res2["J1x"], res["J1x"])

    def test_the_stream_is_seeded_by_scenario_index_and_n(self):
        macro, delta = self.banks(shift=0.003, delta_mean=0.004)
        a = EXP.run_curves(macro, {"D": delta}, 0, n_grid=(30, 35), n_exp=50)
        b = EXP.run_curves(macro, {"D": delta}, 0, n_grid=(30, 35), n_exp=50)
        c = EXP.run_curves(macro, {"D": delta}, 1, n_grid=(30, 35), n_exp=50)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        rng = np.random.default_rng(np.random.SeedSequence(780000, spawn_key=(0, 35)))
        self.assertEqual(rng.random(), np.random.Generator(np.random.PCG64(np.random.SeedSequence(780000, spawn_key=(0, 35)))).random())
        self.assertEqual(EXP.EXP_BASE, 780000)
        # the stream of N = 35 does not depend on whether N = 30 was run before
        only35 = EXP.run_curves(macro, {"D": delta}, 0, n_grid=(35,), n_exp=50)
        self.assertEqual(only35["R1"][0], a["R1"][1])
        self.assertEqual(only35["D"][0], a["D"][1])

    def test_the_grid_and_sizes(self):
        self.assertEqual(EXP.N_GRID, tuple(range(30, 305, 5)))
        self.assertEqual(len(EXP.N_GRID), 55)
        self.assertEqual(EXP.N_EXPERIMENTS, 2000)

    def test_curve_rows(self):
        rows = EXP.curve([1630, 1629, 0], 2000)
        self.assertEqual(rows["successes"], [1630, 1629, 0])
        self.assertEqual(rows["n"], [2000] * 3)
        self.assertEqual(rows["p_hat"], [0.815, 0.8145, 0.0])
        self.assertEqual(rows["lcb"], [wilson_lcb(1630, 2000), wilson_lcb(1629, 2000), 0.0])
        self.assertGreaterEqual(rows["lcb"][0], 0.80)
        self.assertLess(rows["lcb"][1], 0.80)


class NRuleTests(unittest.TestCase):
    GRID = (30, 35, 40, 45, 50)

    def test_smallest_n_with_the_bound_at_or_above_the_threshold_and_staying_above(self):
        self.assertEqual(EXP.n_required(self.GRID, [0.5, 0.6, 0.81, 0.85, 0.9]), 40)
        self.assertEqual(EXP.n_required(self.GRID, [0.5, 0.82, 0.7, 0.85, 0.9]), 45)  # a single chance crossing is not enough
        self.assertEqual(EXP.n_required(self.GRID, [0.82, 0.83, 0.84, 0.85, 0.9]), 30)
        self.assertIsNone(EXP.n_required(self.GRID, [0.82, 0.83, 0.84, 0.85, 0.79]))  # not met at the largest N: "> 300"
        self.assertIsNone(EXP.n_required(self.GRID, [0.1] * 5))
        self.assertEqual(EXP.n_required(self.GRID, [0.5, 0.5, 0.5, 0.5, 0.80]), 50)  # the bound exactly at 0.80 counts

    def test_the_wilson_threshold_at_2000_experiments(self):
        lcbs = [wilson_lcb(k, 2000) for k in (1629, 1630)]
        self.assertEqual(EXP.n_required((30, 35), lcbs), 35)

    def test_monotone_within_monte_carlo_error(self):
        self.assertTrue(EXP.monotone_within_mc([0.2, 0.4, 0.6, 0.8, 0.9]))
        self.assertTrue(EXP.monotone_within_mc([0.80, 0.805, 0.795, 0.81]))  # a dip inside 2 sqrt(SE1^2 + SE2^2)
        self.assertFalse(EXP.monotone_within_mc([0.2, 0.9, 0.6, 0.95]))
        se = np.sqrt(2 * 0.8 * 0.2 / 2000)
        self.assertTrue(EXP.monotone_within_mc([0.8 + 1.9 * se, 0.8]))
        self.assertFalse(EXP.monotone_within_mc([0.8 + 2.1 * se, 0.8]))
        self.assertTrue(EXP.monotone_within_mc([1.0, 1.0, 1.0]))


if __name__ == "__main__":
    unittest.main()
