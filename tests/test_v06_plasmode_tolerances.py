"""Equal relative calibration precision (PLAN, "Decided (author, 2026-12-01, after run 1): equal relative calibration precision, option
(a); run 2"): the two tolerances TOL_H1 = 0.0014 and TOL_H3 = 0.0005 where the plan puts them, the bank growth to 320 and 640 draws per
world, the separate H1 gates of the H-only and the joint scenario, and the new output constants. Toy target functions and a stub
pool only: no world is scored."""

import unittest

import numpy as np

from audit.v06.allowlist import OutputRefused
from audit.v06.plasmode import calibrate as CAL
from audit.v06.plasmode import output as OUT
from audit.v06.plasmode import runner as RUN
from audit.v06.plasmode.banks import verify_h, verify_j, verify_k0
from audit.v06.plasmode.calibrate import Bank, calibrate_h, calibrate_joint, run_with_growth
from audit.v06.plasmode.simulate import POWER_BASE, Params
from tests.test_v06_plasmode_calibrate import f_delta, f_macro

H1 = 0.57


class StubPool:
    """macro_L = fm(params) and Delta = fd(params) plus +-noise by draw parity (exactly mean zero over an even number of draws; SE_w =
    noise / sqrt(n_worlds B)), with a separate noise level per scenario index and statistic. Records every request."""

    def __init__(self, fm=f_macro, fd=f_delta, noise_macro=None, noise_delta=None, n_worlds=4):
        self.fm, self.fd, self.n_worlds = fm, fd, n_worlds
        self.noise_macro, self.noise_delta = noise_macro or {}, noise_delta or {}
        self.calls = []

    def evaluate(self, base, scenario, params, d0, d1, need_delta, guard):
        self.calls.append((base, scenario, tuple(params), d0, d1, need_delta, guard))
        z = np.broadcast_to((-1.0) ** np.arange(d0, d1), (self.n_worlds, d1 - d0))
        out = np.empty((self.n_worlds, d1 - d0, 2))
        out[:, :, 0] = self.fm(params) + self.noise_macro.get(scenario, 0.0) * z
        out[:, :, 1] = (self.fd(params) + self.noise_delta.get(scenario, 0.0) * z) if need_delta else np.nan
        return out


class SplitToleranceTests(unittest.TestCase):
    def test_the_constants_and_their_derivation(self):
        self.assertEqual((CAL.TOL_H1, CAL.TOL_H3), (0.0014, 0.0005))
        self.assertAlmostEqual(CAL.TOL_H1, 0.025 * (0.556 - 0.500), places=12)
        self.assertAlmostEqual(CAL.TOL_H3, 0.025 * 0.020, places=12)
        self.assertEqual(CAL.SIZES, (20, 40, 80, 160, 320, 640))
        self.assertFalse(hasattr(CAL, "TOL"))  # no single tolerance is left

    def test_h1_only_accepts_a_start_value_within_0_0014_that_0_0005_would_refuse(self):
        ev = StubPool(fm=lambda p: 0.557 - 0.1 * p.pi + 0.0 * p.A)  # start 0.001 above the target
        wide = calibrate_h(Bank(ev, 1, 20))
        self.assertEqual(wide.params, Params(0.0, 0.5, 0.0))  # |0.557 - 0.556| = 0.001 <= 0.0014
        narrow = calibrate_h(Bank(ev, 1, 20), tol_h1=0.0005)
        self.assertGreater(narrow.params.pi, 0.0)  # with 0.0005 the start is not within the band: the dilution is solved
        self.assertLessEqual(abs(0.557 - 0.1 * narrow.params.pi - 0.556), 0.0005 + 1e-9)

    def test_h1_precision_uses_0_0014(self):
        # 2 SE_w = 0.0011 at B = 20 (4 worlds, sigma 0.005): precise for 0.0014, not for 0.0005
        ev = StubPool(noise_macro={1: 0.005})
        self.assertEqual(calibrate_h(Bank(ev, 1, 20), 0.58).precise, {"h1": True})
        self.assertEqual(calibrate_h(Bank(ev, 1, 20), 0.58, tol_h1=0.0005).precise, {"h1": False})

    def test_h1_monotonicity_prescan_tolerates_a_reversal_of_0_001_but_the_h3_path_does_not(self):
        dip = lambda p: f_macro(p) - 0.011 * (abs(p.A - 0.7) < 1e-9)  # noqa: E731  a 0.001 reversal along A
        ev = StubPool(fm=dip)
        self.assertTrue(calibrate_h(Bank(ev, 1, 20), 0.58).flags["h1"]["calibration_valid"])
        self.assertFalse(calibrate_h(Bank(ev, 1, 20), 0.58, tol_h1=0.0005).flags["h1"]["calibration_valid"])
        # the same size of reversal in the Delta path along u is invalid at TOL_H3
        fd = lambda p: 0.015 + 0.05 * p.u - 0.006 * (abs(p.u - 0.5) < 1e-9)  # noqa: E731
        res = calibrate_joint(Bank(StubPool(fd=fd), 0, 20), H1, 0.020)
        self.assertEqual(res.side, "indeterminate")
        self.assertEqual(res.flags["h3"], {"target_reached": None, "calibration_valid": False})
        self.assertEqual(calibrate_joint(Bank(StubPool(fd=fd), 0, 20), H1, 0.020, tol_h3=0.0014).side, "not_applicable")

    def test_the_inner_one_sided_band_is_h1_and_the_outer_bisection_is_h3(self):
        ev = StubPool()
        res = calibrate_joint(Bank(ev, 0, 20), H1, 0.020)
        p = res.params
        self.assertLessEqual(f_macro(p) - H1, CAL.TOL_H1)  # the inner stopping band
        self.assertLessEqual(abs(f_delta(p) - 0.020), CAL.TOL_H3)  # the outer value
        self.assertGreater(f_macro(p) - H1, -1e-12)

    def test_the_side_thresholds_are_0_020_plus_minus_tol_h3(self):
        ev = StubPool(fd=lambda p: 0.0213 + 0.03 * p.u)  # D(0) = 0.0213: above 0.0205, inside 0.020 + 0.0014
        self.assertEqual(calibrate_joint(Bank(ev, 0, 20), H1, 0.020).side, "above")
        self.assertEqual(calibrate_joint(Bank(ev, 0, 20), H1, 0.020, tol_h3=0.0014).side, "not_applicable")

    def test_the_h3_precision_still_needs_0_0005_while_h1_passes_at_the_same_size(self):
        ev = StubPool(noise_macro={0: 0.005}, noise_delta={0: 0.005})  # 2 SE_w = 0.0011 at B = 20
        res = calibrate_joint(Bank(ev, 0, 20), H1, 0.020)
        self.assertEqual(res.precise, {"h3": False, "h1": True})
        self.assertIsNone(res.frozen)
        res, size = run_with_growth(Bank(StubPool(noise_macro={0: 0.005}, noise_delta={0: 0.005}), 0, 20),
                                    lambda b: calibrate_joint(b, H1, 0.020))
        self.assertEqual(res.precise, {"h3": True, "h1": True})
        self.assertGreaterEqual(size, 160)  # the H3 rule (2 SE_w <= 0.0005) needs the larger bank

    def test_the_k0_reference_precision_and_the_k0_and_j_verifications_use_h1(self):
        ev = StubPool(fd=lambda p: 0.0305 + 0.01 * p.u, noise_macro={0: 0.005})  # above; 2 SE_w(macro) = 0.0011 at B = 20
        res = calibrate_joint(Bank(ev, 0, 20), H1, 0.020)
        self.assertEqual(res.side, "above")
        self.assertEqual(res.k0.status, "run_reference_above")  # 0.0011 passes the 0.0014 rule
        narrow = calibrate_joint(Bank(StubPool(fd=lambda p: 0.0305 + 0.01 * p.u, noise_macro={0: 0.005}), 0, 20), H1, 0.020,
                                 tol_h1=0.0005)
        self.assertEqual(narrow.k0.status, "not_run")
        bank = np.zeros((2, 4, 2))
        bank[:, :, 0] = 0.5547
        self.assertTrue(verify_k0(bank, 0.556))  # >= 0.556 - 0.0014 = 0.5546
        bank[:, :, 0] = 0.5545
        self.assertFalse(verify_k0(bank, 0.556))
        bank[:, :, 1] = 0.0206
        self.assertEqual(verify_j(bank, 0.556, 0.020), {"h3": False, "h1": False})
        bank[:, :, 0] = 0.5547
        self.assertEqual(verify_j(bank, 0.556, 0.020), {"h3": False, "h1": True})
        self.assertTrue(verify_h(np.full((1, 1, 2), 0.5572), 0.556)["h1"])

    def test_the_bank_cache_keeps_the_grid_points_when_it_grows(self):
        ev = StubPool()
        bank = Bank(ev, 0, 20)
        grid_point, off_grid = Params(0.3, 0.7, 0.0), Params(0.3123, 0.8123, 0.0)
        bank.values(grid_point, False)
        bank.values(off_grid, False)
        bank.grow(40)
        n_before = len(ev.calls)
        bank.values(grid_point, False)  # extended from the cached 20 draws: only draws 20..39 are computed
        self.assertEqual(ev.calls[n_before][3:5], (20, 40))
        n_before = len(ev.calls)
        bank.values(off_grid, False)  # dropped on growth: all 40 draws again (same values, same seed streams)
        self.assertEqual(ev.calls[n_before][3:5], (0, 40))
        self.assertTrue(np.array_equal(bank.values(off_grid, False)[:, :20, 0], Bank(ev, 0, 20).values(off_grid, False)[:, :, 0]))


class GrowthPathTests(unittest.TestCase):
    def grow(self, sigma):
        ev = StubPool(noise_macro={1: sigma})  # 2 SE_w = sigma / sqrt(B) with 4 worlds
        return run_with_growth(Bank(ev, 1, 20), lambda b: calibrate_h(b, 0.58))

    def test_the_precision_is_reached_at_320(self):
        res, size = self.grow(0.019)  # 2 SE_w: 0.0015 at 160, 0.0011 at 320
        self.assertEqual((size, res.precise), (320, {"h1": True}))
        self.assertIsNotNone(res.frozen)

    def test_the_precision_is_reached_at_640(self):
        res, size = self.grow(0.03)  # 2 SE_w: 0.0017 at 320, 0.0012 at 640
        self.assertEqual((size, res.precise), (640, {"h1": True}))
        self.assertIsNotNone(res.frozen)

    def test_not_precise_at_640_is_a_failed_calibration_without_frozen_parameters(self):
        res, size = self.grow(0.05)  # 2 SE_w = 0.0020 at 640
        self.assertEqual((size, res.precise), (640, {"h1": False}))
        self.assertIsNone(res.frozen)
        self.assertTrue(res.flags["h1"]["target_reached"])

    def test_the_same_seed_streams_are_extended_and_earlier_draws_are_kept(self):
        ev = StubPool(noise_macro={1: 0.05})
        run_with_growth(Bank(ev, 1, 20), lambda b: calibrate_h(b, 0.58))
        ranges = sorted({c[3:5] for c in ev.calls})
        starts = {a for a, _ in ranges}
        self.assertTrue({0, 20, 40, 80, 160, 320} <= starts)  # new draws begin where the previous bank ended
        self.assertEqual(max(b for _, b in ranges), 640)


def cfg(**kw):
    base = dict(n_worlds=4, cal_sizes=CAL.SIZES, power_draws=60, n_experiments=50, n_grid=(30, 35), quick=False, h1_target=0.57,
                h3_target=0.020)
    base.update(kw)
    return RUN.Config(**base)


class SeparateGatesTests(unittest.TestCase):
    """J's H1 precision and H's H1 precision are checked separately: one passing never stands in for the other."""

    def run_doc(self, pool):
        doc, _ = __import__("tests.test_v06_plasmode_runner", fromlist=["quiet"]).quiet(RUN.run_plasmode, pool, cfg())
        return doc

    def test_both_pass_and_the_open_constants_are_reported(self):
        pool = StubPool(noise_macro={0: 0.001, 1: 0.001}, noise_delta={0: 0.001})
        doc = self.run_doc(pool)
        OUT.validate_output(doc)
        self.assertEqual((doc["sizes"]["tolerance_h1"], doc["sizes"]["tolerance_h3"], doc["sizes"]["calibration_bank_max"]),
                         (0.0014, 0.0005, 640))
        self.assertTrue(all(v is True for t in doc["flags"]["H"].values() for v in t.values()))
        self.assertTrue(all(v is True for t in doc["flags"]["J"].values() for v in t.values()))
        self.assertEqual(set(doc["curves"]), {"H", "HB", "J1x", "J2x", "K0"})
        self.assertEqual(doc["N"]["N_H1"]["status"], "ok")

    def test_h_fails_at_640_while_j_passes(self):
        pool = StubPool(noise_macro={0: 0.001, 1: 0.05}, noise_delta={0: 0.001})
        doc = self.run_doc(pool)
        OUT.validate_output(doc)
        self.assertEqual(doc["flags"]["H"]["h1"]["calibration_precise"], False)
        self.assertIsNone(doc["flags"]["H"]["h1"]["verified"])
        self.assertEqual(doc["scenarios_run"], {"J": True, "H": False, "K0": True, "HB": False})
        self.assertEqual(set(doc["curves"]), {"J1x", "J2x", "K0"})  # no H, no HB
        self.assertEqual(doc["N"]["N_H1"], {"N": None, "status": "not_produced"})
        self.assertEqual(doc["N"]["N0"], {"N": None, "status": "not_produced"})
        self.assertEqual(doc["N"]["N_joint"]["status"], "ok")  # J is not gated by H
        self.assertFalse(any(c[1] == 1 and c[0] == POWER_BASE for c in pool.calls))  # no power-bank draw of H
        self.assertTrue(all(v is True for t in doc["flags"]["J"].values() for v in t.values()))

    def test_js_h1_precision_fails_at_640_while_h_passes(self):
        pool = StubPool(noise_macro={0: 0.2, 1: 0.001}, noise_delta={0: 0.0})  # J's macro_L is noisy, its Delta is exact
        doc = self.run_doc(pool)
        OUT.validate_output(doc)
        j = doc["flags"]["J"]
        self.assertEqual((j["h3"]["calibration_precise"], j["h1"]["calibration_precise"]), (True, False))
        self.assertEqual((j["h3"]["verified"], j["h1"]["verified"]), (None, None))
        self.assertEqual(doc["scenarios_run"], {"J": False, "H": True, "K0": False, "HB": True})
        self.assertEqual(doc["k0_status"], "not_run")
        self.assertEqual(set(doc["curves"]), {"H", "HB"})
        self.assertEqual(doc["N"]["N_joint"], {"N": None, "status": "not_produced"})
        self.assertEqual(doc["N"]["N0"], {"N": None, "status": "not_produced"})
        self.assertEqual(doc["N"]["N_H1"]["status"], "ok")
        self.assertTrue(all(v is True for t in doc["flags"]["H"].values() for v in t.values()))
        self.assertFalse(any(c[1] == 0 and c[0] == POWER_BASE for c in pool.calls))  # no power-bank draw of J

    def test_no_parameters_reach_a_power_bank_before_the_precision_check_passes(self):
        pool = StubPool(noise_macro={0: 0.05, 1: 0.05}, noise_delta={0: 0.05})
        doc = self.run_doc(pool)
        self.assertFalse(any(c[0] == POWER_BASE for c in pool.calls))  # not a single power-bank request
        self.assertEqual(doc["curves"], {})
        self.assertEqual(doc["scenarios_run"], {"J": False, "H": False, "K0": False, "HB": False})
        for key in ("N_H1", "N_joint", "N0"):
            self.assertEqual(doc["N"][key], {"N": None, "status": "not_produced"})


class OutputConstantsTests(unittest.TestCase):
    def test_the_new_keys_pass_and_the_final_bank_size_stays_sealed(self):
        OUT.validate_output({"sizes": {"calibration_bank_start": 20, "calibration_bank_max": 640, "tolerance_h1": 0.0014,
                                       "tolerance_h3": 0.0005}})
        for key in ("calibration_bank_final", "calibration_bank_size", "calibration_bank_reached", "tolerance", "bank_size"):
            with self.assertRaises(OutputRefused, msg=key):
                OUT.validate_output({"sizes": {key: 160}})
        self.assertNotIn("calibration_bank_final", OUT.ALLOWED_KEYS)

    def test_the_documents_constants_are_the_configs(self):
        from tests.test_v06_plasmode_runner import quiet

        doc, _ = quiet(RUN.run_plasmode, StubPool(noise_macro={0: 0.001, 1: 0.001}, noise_delta={0: 0.001}), cfg())
        self.assertEqual(doc["sizes"]["calibration_bank_start"], 20)
        self.assertEqual(doc["sizes"]["calibration_bank_max"], RUN.FULL.cal_sizes[-1])
        self.assertEqual(RUN.FULL.cal_sizes[-1], 640)
        self.assertEqual((RUN.FULL.tol_h1, RUN.FULL.tol_h3), (0.0014, 0.0005))


if __name__ == "__main__":
    unittest.main()
