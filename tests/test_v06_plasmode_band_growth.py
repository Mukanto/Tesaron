"""Two designer refinements made before plasmode run 2 (PLAN, implementation record items 13 and 14): the joint scenario's inner
H1 solve searches with the finer resolution band TOL_H3 while its precision rule keeps TOL_H1, and the K0 reference of the
`above` case follows the same bank-growth rule as the joint and H1-only scenarios. Toy target functions only."""

import unittest

from audit.v06.plasmode import calibrate as CAL
from audit.v06.plasmode.calibrate import A_GRID, Bank, calibrate_joint, run_with_growth, solve
from tests.test_v06_plasmode_calibrate import ToyEvaluator, f_macro
from tests.test_v06_plasmode_side import ZeroMeanEvaluator

H1 = 0.57


def above_delta(p):  # D(0) = 0.05: unreachable from above with a clear margin at every bank size
    return 0.05 + 0.03 * p.u


class BandTests(unittest.TestCase):
    def test_the_one_sided_band_is_a_resolution_and_defaults_to_the_tolerance(self):
        f = lambda a: a  # noqa: E731
        grid = list(A_GRID)
        wide = solve(lambda g: [f(x) for x in g], f, grid, 0.7002, tol=CAL.TOL_H1, one_sided=True)
        fine = solve(lambda g: [f(x) for x in g], f, grid, 0.7002, tol=CAL.TOL_H1, one_sided=True, band=CAL.TOL_H3)
        for res in (wide, fine):
            self.assertTrue(res.reached and res.valid and res.converged)
            self.assertGreaterEqual(res.value, 0.7002)
        self.assertLessEqual(wide.value - 0.7002, CAL.TOL_H1)
        self.assertLessEqual(fine.value - 0.7002, CAL.TOL_H3)
        self.assertLessEqual(fine.x, wide.x)  # never a larger x than the wide band

    def test_the_inner_h1_solve_of_the_joint_scenario_uses_the_fine_band(self):
        res = calibrate_joint(Bank(ToyEvaluator(f_macro, above_delta), 0, 20), H1, 0.020)
        self.assertEqual(res.side, "above")
        p = res.k0.frozen.params
        self.assertGreaterEqual(f_macro(p), H1)
        self.assertLessEqual(f_macro(p) - H1, CAL.TOL_H3)  # lambda* within the fine band, not only within TOL_H1


class K0GrowthTests(unittest.TestCase):
    """ZeroMeanEvaluator: noise +-sigma by draw parity, so E = f exactly and SE_w = sigma / (2 sqrt(B - 1)) with 4 worlds."""

    def grow(self, sigma):
        ev = ZeroMeanEvaluator(f_macro, above_delta, n_worlds=4, noise=sigma)
        res, size = run_with_growth(Bank(ev, 0, 20), lambda b: calibrate_joint(b, H1, 0.020))
        return res, size, ev

    def test_an_imprecise_k0_reference_grows_the_bank_until_it_is_precise(self):
        # sigma = 0.0245: 2 SE_w = 0.00194 at B = 160 (> 0.0014 + 0.0005: imprecise), 0.00137 at B = 320 (precise)
        res, size, ev = self.grow(0.0245)
        self.assertEqual(res.side, "above")
        self.assertEqual(size, 320)
        self.assertEqual(res.k0.status, "run_reference_above")
        self.assertIs(res.k0.flags["calibration_precise"], True)
        self.assertIsNotNone(res.k0.frozen)
        self.assertEqual(max(c[4] for c in ev.calls), 320)

    def test_still_imprecise_at_640_is_not_run_and_never_grows_further(self):
        res, size, ev = self.grow(0.1)  # 2 SE_w = 0.0040 at B = 640
        self.assertEqual((res.side, size), ("above", 640))
        self.assertEqual(res.k0.status, "not_run")
        self.assertIs(res.k0.flags["calibration_precise"], False)
        self.assertIsNone(res.k0.frozen)
        self.assertEqual(max(c[4] for c in ev.calls), 640)

    def test_a_precise_reference_at_the_first_size_does_not_grow(self):
        res, size, _ = self.grow(0.0)
        self.assertEqual((res.side, size, res.k0.status), ("above", 20, "run_reference_above"))

    def test_an_unreached_k0_condition_does_not_grow(self):
        # the H1 condition fails at every u: the gate, K0 not_run_h1_gate, no growth
        ev = ZeroMeanEvaluator(f_macro, above_delta, n_worlds=4, noise=0.0245)
        res, size = run_with_growth(Bank(ev, 0, 20), lambda b: calibrate_joint(b, 0.95, 0.020))
        self.assertEqual((res.side, size), ("not_evaluated_h1_gate", 20))
        self.assertEqual(res.k0.status, "not_run_h1_gate")


if __name__ == "__main__":
    unittest.main()
