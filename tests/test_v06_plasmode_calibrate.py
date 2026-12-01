"""Calibration on toy TARGET FUNCTIONS (no world, no label, no AUC): the pre-scan, the bracketing, the bisection, the failure
flags, the nested joint algorithm, the H1-only order, the precision rule with bank growth and seed extension, and the frozen
parameter gate."""

import math
import pickle
import unittest

import numpy as np

from audit.v06.plasmode import calibrate as CAL
from audit.v06.plasmode.banks import (derive_hb, derive_k0, generate_power_bank, variance_stress, verify_h, verify_j)
from audit.v06.plasmode.calibrate import (A_GRID, PI_GRID, TOL_H1, TOL_H3, U_GRID, Bank, calibrate_h, calibrate_joint,
                                           run_with_growth, solve)
from audit.v06.plasmode.errors import PlasmodeError
from audit.v06.plasmode.simulate import FrozenParams, Params, freeze


class ToyEvaluator:
    """macro_L = fm(params) and Delta = fd(params), plus per-(world, draw) noise that does not depend on the parameters
    (common random numbers). Records every call."""

    def __init__(self, fm, fd, n_worlds=4, noise=0.0):
        self.fm, self.fd, self.noise, self.n_worlds = fm, fd, noise, n_worlds
        self.calls = []

    def evaluate(self, base, scenario, params, d0, d1, need_delta, guard):
        self.calls.append((base, scenario, tuple(params), d0, d1, need_delta, guard))
        z = np.array([[np.random.default_rng([w, d]).standard_normal() for d in range(d0, d1)] for w in range(self.n_worlds)])
        out = np.empty((self.n_worlds, d1 - d0, 2))
        out[:, :, 0] = self.fm(params) + self.noise * z
        out[:, :, 1] = (self.fd(params) + self.noise * z) if need_delta else np.nan
        return out


def f_macro(p):  # non-decreasing in u and A, non-increasing in pi
    return (0.50 + 0.04 * p.u + 0.10 * (p.A - 0.5) * 2) * (1.0 - 0.8 * p.pi) + 0.5 * 0.8 * p.pi


def f_delta(p):  # grows with u; a little with A
    return 0.045 * p.u + 0.004 * (p.A - 0.5)


TOL = TOL_H3  # the solver tests use the 0.0005 band


class SolveTests(unittest.TestCase):
    def run_solve(self, f, grid, target, **kw):
        kw.setdefault("tol", TOL)
        return solve(lambda g: [f(x) for x in g], f, grid, target, **kw)

    def test_increasing_two_sided_bisection(self):
        f = lambda x: 0.1 + 0.4 * x * x  # noqa: E731
        r = self.run_solve(f, U_GRID, 0.25)
        self.assertTrue(r.reached and r.valid and r.converged)
        self.assertLessEqual(abs(f(r.x) - 0.25), TOL)
        self.assertEqual(r.value, f(r.x))

    def test_decreasing_function(self):
        f = lambda x: 0.6 - 0.2 * x  # noqa: E731
        r = self.run_solve(f, PI_GRID, 0.52, increasing=False)
        self.assertTrue(r.reached and r.valid)
        self.assertLessEqual(abs(f(r.x) - 0.52), TOL)

    def test_a_grid_point_within_the_tolerance_is_accepted_without_bisection(self):
        calls = []
        f = lambda x: (calls.append(x), 0.5 + 0.1 * x)[1]  # noqa: E731
        r = self.run_solve(f, U_GRID, 0.55)  # x = 0.5 is a grid point with value exactly 0.55
        self.assertEqual(r.x, 0.5)
        self.assertEqual(len(calls), len(U_GRID))  # only the pre-scan

    def test_end_points_must_bracket_the_target(self):
        f = lambda x: 0.1 + 0.2 * x  # noqa: E731
        above = self.run_solve(f, U_GRID, 0.9)
        below = self.run_solve(f, U_GRID, 0.05)
        for r in (above, below):
            self.assertFalse(r.reached)
            self.assertTrue(r.valid)
            self.assertIsNone(r.x)

    def test_a_reversal_larger_than_the_tolerance_makes_the_prescan_invalid(self):
        wiggly = {x: v for x, v in zip(U_GRID, [0.1, 0.2, 0.3, 0.4, 0.5, 0.45, 0.6, 0.7, 0.8, 0.9, 1.0])}
        r = self.run_solve(lambda x: wiggly[x], U_GRID, 0.65)
        self.assertFalse(r.valid)
        self.assertFalse(r.reached)
        small = [0.1, 0.2, 0.3, 0.4, 0.5, 0.4997, 0.6, 0.7, 0.8, 0.9, 1.0]
        self.assertTrue(self.run_solve(lambda x: float(np.interp(x, U_GRID, small)), U_GRID, 0.65).valid)  # <= 0.0005: not counted

    def test_a_midpoint_outside_its_bracket_makes_the_calibration_invalid(self):
        grid_vals = {x: 0.1 + 0.8 * x for x in U_GRID}

        def f(x):
            return grid_vals[x] if x in grid_vals else 0.0  # every bisection midpoint is far below its bracket
        r = self.run_solve(f, U_GRID, 0.445)
        self.assertTrue(r.reached)
        self.assertFalse(r.valid)

    def test_not_converging_within_40_halvings_is_reported(self):
        f = lambda x: 0.1 if x < 0.4321 else 0.9  # a jump: no x gives the target value  # noqa: E731
        r = self.run_solve(f, U_GRID, 0.5, max_halvings=40)
        self.assertTrue(r.reached and r.valid)
        self.assertFalse(r.converged)

    def test_an_acceptance_condition_keeps_the_bisection_halving_inside_the_tolerance(self):
        f = lambda x: 0.1 + 0.8 * x  # noqa: E731
        plain = self.run_solve(f, U_GRID, 0.4437)
        strict = self.run_solve(f, U_GRID, 0.4437, accept=lambda x, v: abs(v - 0.4437) <= 0.0001)
        self.assertLessEqual(abs(strict.value - 0.4437), 0.0001)
        self.assertLessEqual(abs(plain.value - 0.4437), TOL)
        never = self.run_solve(f, U_GRID, 0.4437, accept=lambda x, v: False)
        self.assertTrue(never.reached and never.valid and not never.converged)  # 40 halvings, not accepted
        self.assertLessEqual(abs(never.value - 0.4437), 1e-9)

    def test_the_number_of_halvings_is_bounded(self):
        calls = []
        f = lambda x: (calls.append(x), 0.1 if x < 0.4321 else 0.9)[1]  # noqa: E731
        self.run_solve(f, U_GRID, 0.5)
        self.assertLessEqual(len(calls) - len(U_GRID), 40)

    def test_one_sided_finds_the_smallest_x_reaching_the_target(self):
        f = lambda x: 0.5 + 0.1 * x  # noqa: E731
        r = self.run_solve(f, A_GRID, 0.58, increasing=True, one_sided=True)
        self.assertGreaterEqual(f(r.x), 0.58)
        self.assertLessEqual(f(r.x) - 0.58, TOL)
        self.assertLess(f(r.x - 0.002), 0.58)  # smallest up to the tolerance
        first = self.run_solve(f, A_GRID, 0.4, one_sided=True)  # already above at the first grid point
        self.assertEqual(first.x, A_GRID[0])
        none = self.run_solve(f, A_GRID, 0.9, one_sided=True)
        self.assertFalse(none.reached)
        with self.assertRaises(ValueError):
            self.run_solve(f, A_GRID, 0.5, increasing=False, one_sided=True)

    def test_the_fixed_grids(self):
        self.assertEqual(U_GRID, tuple(k / 10 for k in range(11)))
        self.assertEqual(PI_GRID, U_GRID)
        self.assertEqual([round(a, 10) for a in A_GRID], [round(0.5 + 0.05 * k, 10) for k in range(11)])
        self.assertEqual(A_GRID[-1], 1.0)
        self.assertEqual(CAL.SIZES, (20, 40, 80, 160, 320, 640))
        self.assertEqual((CAL.TOL_H1, CAL.TOL_H3, CAL.H1_TARGET, CAL.H3_TARGET), (0.0014, 0.0005, 0.556, 0.020))
        self.assertEqual(CAL.TOL_H1, 0.0014)  # 2.5% of 0.556 - 0.500
        self.assertAlmostEqual(CAL.TOL_H1, 0.025 * (0.556 - 0.500), places=12)
        self.assertAlmostEqual(CAL.TOL_H3, 0.025 * 0.020, places=12)  # 2.5% of 0.020


class BankTests(unittest.TestCase):
    def test_growth_extends_the_same_streams_and_keeps_earlier_draws(self):
        ev = ToyEvaluator(f_macro, f_delta, noise=0.01)
        bank = Bank(ev, 0, 20)
        p = Params(0.3, 0.7, 0.0)
        first = bank.values(p, False).copy()
        self.assertEqual(first.shape, (4, 20, 2))
        bank.grow(40)
        grown = bank.values(p, False)
        self.assertEqual(grown.shape, (4, 40, 2))
        self.assertTrue(np.array_equal(grown[:, :20], first, equal_nan=True))  # earlier draws are kept
        self.assertEqual([c[3:5] for c in ev.calls], [(0, 20), (20, 40)])  # only the new draws were computed
        with self.assertRaises(PlasmodeError):
            bank.grow(20)

    def test_means_and_se_w(self):
        ev = ToyEvaluator(f_macro, f_delta, n_worlds=5, noise=0.02)
        bank = Bank(ev, 0, 20)
        p = Params(0.0, 0.5, 0.0)
        a = bank.values(p, False)[:, :, 0]
        self.assertAlmostEqual(bank.macro(p), float(a.mean()), places=14)
        self.assertAlmostEqual(bank.se_w(p, 0), math.sqrt(np.sum(a.var(axis=1, ddof=1) / 20)) / 5, places=14)
        self.assertAlmostEqual(bank.delta(p), float(bank.values(p, True)[:, :, 1].mean()), places=14)

    def test_verify_recomputes_with_the_guard_on_and_checks_equality(self):
        ev = ToyEvaluator(f_macro, f_delta)
        bank = Bank(ev, 0, 20)
        p = Params(0.3, 0.7, 0.0)
        bank.values(p, True)
        bank.verify(p, True)
        self.assertTrue(ev.calls[-1][-1])  # guard on
        ev.fm = lambda q: f_macro(q) + 1e-6  # the guarded recomputation now differs from the cache
        with self.assertRaises(PlasmodeError):
            bank.verify(p, True)

    def test_verify_compares_only_the_requested_columns(self):
        ev = ToyEvaluator(f_macro, f_delta)
        bank = Bank(ev, 0, 20)
        p = Params(0.3, 0.7, 0.0)
        bank.values(p, True)  # the delta bank is cached
        bank.verify(p, False)  # a macro-only check must not trip over the delta column (nan in the fresh array)

    def test_the_cache_is_keyed_by_parameters(self):
        ev = ToyEvaluator(f_macro, f_delta)
        bank = Bank(ev, 0, 20)
        bank.macro(Params(0.1, 0.5, 0.0))
        bank.macro(Params(0.1, 0.5, 0.0))
        self.assertEqual(len(ev.calls), 1)
        bank.delta(Params(0.1, 0.5, 0.0))  # a delta request computes the delta bank once
        bank.macro(Params(0.1, 0.5, 0.0))
        self.assertEqual(len(ev.calls), 2)


class HOnlyCalibrationTests(unittest.TestCase):
    def test_starting_below_the_target_uses_lambda_and_leaves_pi_zero(self):
        ev = ToyEvaluator(f_macro, f_delta)
        res = calibrate_h(Bank(ev, 1, 20), h1_target=0.58)
        self.assertTrue(res.flags["h1"]["target_reached"] and res.flags["h1"]["calibration_valid"])
        self.assertEqual((res.params.u, res.params.pi), (0.0, 0.0))
        self.assertGreater(res.params.A, 0.5)
        self.assertLessEqual(abs(f_macro(res.params) - 0.58), TOL_H1)
        self.assertIsInstance(res.frozen, FrozenParams)
        self.assertEqual(res.precise, {"h1": True})

    def test_starting_above_the_target_fixes_lambda_at_zero_and_dilutes(self):
        ev = ToyEvaluator(lambda p: f_macro(p) + 0.06 * (1.0 - p.pi), f_delta)
        res = calibrate_h(Bank(ev, 1, 20), h1_target=0.556)
        self.assertEqual((res.params.u, res.params.A), (0.0, 0.5))
        self.assertGreater(res.params.pi, 0.0)
        self.assertLessEqual(abs(f_macro(res.params) + 0.06 * (1.0 - res.params.pi) - 0.556), TOL_H1 + 1e-9)

    def test_a_start_within_the_tolerance_is_accepted(self):
        ev = ToyEvaluator(lambda p: 0.5562 - 0.1 * p.pi, f_delta)
        res = calibrate_h(Bank(ev, 1, 20))
        self.assertEqual(res.params, Params(0.0, 0.5, 0.0))

    def test_unreachable_targets_set_the_flag_and_force_nothing(self):
        for fm, target in ((f_macro, 0.9), (lambda p: 0.7, 0.556)):  # above the range / below the dilution range
            ev = ToyEvaluator(fm, f_delta)
            res = calibrate_h(Bank(ev, 1, 20), h1_target=target)
            self.assertFalse(res.flags["h1"]["target_reached"])
            self.assertIsNone(res.frozen)
            self.assertIsNone(res.params)
            self.assertIsNone(res.precise)

    def test_kappa_stays_zero(self):
        ev = ToyEvaluator(f_macro, f_delta)
        res = calibrate_h(Bank(ev, 1, 20), h1_target=0.58)
        for call in ev.calls:
            self.assertEqual(call[2][0], 0.0)  # u = 0 in every evaluation


class JointCalibrationTests(unittest.TestCase):
    def test_nested_algorithm_meets_both_conditions(self):
        ev = ToyEvaluator(f_macro, f_delta)
        res = calibrate_joint(Bank(ev, 0, 20), h1_target=0.57, h3_target=0.020)
        flags = res.flags
        self.assertTrue(all(v for t in flags.values() for v in t.values()))
        p = res.params
        self.assertEqual(p.pi, 0.0)
        self.assertLessEqual(abs(f_delta(p) - 0.020), TOL_H3)
        self.assertGreaterEqual(f_macro(p), 0.57)
        self.assertLessEqual(f_macro(p) - 0.57, TOL_H1)  # the smallest lambda_T that reaches it, up to the tolerance
        self.assertEqual(res.precise, {"h3": True, "h1": True})
        self.assertIsInstance(res.frozen, FrozenParams)

    def test_lambda_stays_zero_when_the_agreement_effect_already_exceeds_the_target(self):
        ev = ToyEvaluator(lambda p: f_macro(p) + 0.1, f_delta)
        res = calibrate_joint(Bank(ev, 0, 20), h1_target=0.556)
        self.assertEqual(res.params.A, 0.5)  # "at least 0.556": lambda_T = 0
        self.assertGreater(f_macro(res.params) + 0.1, 0.556 + TOL_H1)
        self.assertTrue(res.frozen is not None)

    def test_h3_target_out_of_range_is_a_failure_and_nothing_is_forced(self):
        ev = ToyEvaluator(f_macro, lambda p: 0.01 * p.u)  # Delta never reaches 0.020
        res = calibrate_joint(Bank(ev, 0, 20), h1_target=0.57)
        self.assertFalse(res.flags["h3"]["target_reached"])
        self.assertIsNone(res.params)
        self.assertIsNone(res.frozen)
        ev = ToyEvaluator(f_macro, lambda p: 0.03 + 0.01 * p.u)  # Delta is above 0.020 already at kappa = 0
        self.assertFalse(calibrate_joint(Bank(ev, 0, 20), h1_target=0.57).flags["h3"]["target_reached"])

    def test_h1_target_unreachable_even_at_lambda_infinity_is_the_h1_gate_not_an_h3_failure(self):
        ev = ToyEvaluator(lambda p: 0.52 + 0.01 * p.u + 0.01 * (p.A - 0.5), f_delta)
        res = calibrate_joint(Bank(ev, 0, 20), h1_target=0.9)
        self.assertEqual(res.side, "not_evaluated_h1_gate")
        self.assertIsNone(res.flags["h3"]["target_reached"])  # H3 reachability is not decided
        self.assertFalse(res.flags["h1"]["target_reached"])
        self.assertIsNone(res.frozen)

    def test_a_non_monotone_path_is_invalid(self):
        ev = ToyEvaluator(f_macro, lambda p: 0.02 + 0.5 * math.sin(6 * p.u) * 0.05)
        res = calibrate_joint(Bank(ev, 0, 20), h1_target=0.57)
        self.assertFalse(res.flags["h3"]["calibration_valid"])
        self.assertIsNone(res.frozen)

    def test_the_final_point_is_recomputed_with_the_guard(self):
        ev = ToyEvaluator(f_macro, f_delta)
        calibrate_joint(Bank(ev, 0, 20), h1_target=0.57)
        self.assertTrue(ev.calls[-1][-1])
        self.assertFalse(any(c[-1] for c in ev.calls[:-1]))


class PrecisionRuleTests(unittest.TestCase):
    def test_the_bank_grows_until_the_precision_rule_holds(self):
        ev = ToyEvaluator(f_macro, f_delta, n_worlds=20, noise=0.02)  # SE_w = 0.02 / sqrt(20 B)
        bank = Bank(ev, 1, 20)
        res, size = run_with_growth(bank, lambda b: calibrate_h(b, 0.58))
        self.assertEqual(res.precise, {"h1": True})
        self.assertGreater(size, 20)
        a = bank.values(res.params, False)[:, :, 0]
        se = math.sqrt(np.sum(a.var(axis=1, ddof=1) / a.shape[1])) / 20
        self.assertLessEqual(abs(a.mean() - 0.58) + 2 * se, TOL_H1)
        self.assertIsNotNone(res.frozen)

    def test_not_met_at_640_is_calibration_precise_false_and_no_frozen_parameters(self):
        ev = ToyEvaluator(f_macro, f_delta, n_worlds=4, noise=0.05)
        res, size = run_with_growth(Bank(ev, 1, 20), lambda b: calibrate_h(b, 0.58))
        self.assertEqual(size, 640)
        self.assertEqual(res.precise, {"h1": False})
        self.assertIsNone(res.frozen)
        self.assertTrue(res.flags["h1"]["target_reached"])

    def test_growth_stops_at_once_when_a_flag_is_false(self):
        ev = ToyEvaluator(f_macro, f_delta)
        res, size = run_with_growth(Bank(ev, 1, 20), lambda b: calibrate_h(b, 0.95))
        self.assertEqual(size, 20)
        self.assertIsNone(res.precise)

    def test_the_joint_precision_rule_has_both_targets(self):
        ev = ToyEvaluator(f_macro, f_delta, n_worlds=20, noise=0.01)
        res, size = run_with_growth(Bank(ev, 0, 20), lambda b: calibrate_joint(b, 0.57, 0.020))
        self.assertEqual(set(res.precise), {"h3", "h1"})
        self.assertTrue(all(res.precise.values()))
        self.assertGreater(size, 20)


class FrozenGateTests(unittest.TestCase):
    def test_a_power_bank_accepts_only_a_frozen_parameter_object(self):
        ev = ToyEvaluator(f_macro, f_delta)
        for bad in (Params(0.1, 0.5, 0.0), (0.1, 0.5, 0.0), None, 0.5):
            with self.assertRaises(TypeError):
                generate_power_bank(ev, "J", bad, 4)
        self.assertEqual(ev.calls, [])
        ok = freeze(Params(0.1, 0.5, 0.0))
        bank = generate_power_bank(ev, "J", ok, 4)
        self.assertEqual(bank.shape, (4, 4, 2))
        self.assertEqual(ev.calls[0][0], 770000)  # the power stream
        self.assertEqual(ev.calls[0][-1], True)  # every power-bank draw is guarded

    def test_frozen_parameters_cannot_be_constructed_changed_or_serialized(self):
        with self.assertRaises(TypeError):
            FrozenParams(Params(0.1, 0.5, 0.0))
        fp = freeze(Params(0.1, 0.5, 0.0))
        with self.assertRaises(TypeError):
            fp.params = Params(0.9, 0.9, 0.0)
        with self.assertRaises(TypeError):
            pickle.dumps(fp)
        self.assertEqual(repr(fp), "FrozenParams()")  # the values never reach a log line

    def test_k0_and_hb_are_derived_from_frozen_parameters_only(self):
        j, h = freeze(Params(0.7, 0.8, 0.0)), freeze(Params(0.0, 0.9, 0.3))
        self.assertEqual(derive_k0(j).params, Params(0.0, 0.8, 0.0))
        self.assertEqual(derive_hb(h).params, Params(0.0, 0.9, 1.0))
        for bad in (Params(0.7, 0.8, 0.0), None):
            with self.assertRaises(TypeError):
                derive_k0(bad)
            with self.assertRaises(TypeError):
                derive_hb(bad)


class VerificationTests(unittest.TestCase):
    def bank(self, macro, delta):
        out = np.empty((3, 5, 2))
        out[:, :, 0], out[:, :, 1] = macro, delta
        return out

    def test_joint_verification_is_pass_fail_with_the_one_sided_h1_condition(self):
        self.assertEqual(verify_j(self.bank(0.5562, 0.0204)), {"h3": True, "h1": True})
        self.assertEqual(verify_j(self.bank(0.5548, 0.0204))["h1"], True)  # >= 0.556 - 0.0014 = 0.5546
        self.assertEqual(verify_j(self.bank(0.5544, 0.0204))["h1"], False)
        self.assertEqual(verify_j(self.bank(0.70, 0.0204))["h1"], True)  # "at least"

    def test_the_h3_part_of_the_joint_verification_keeps_0_0005(self):
        self.assertEqual(verify_j(self.bank(0.56, 0.0204))["h3"], True)
        self.assertEqual(verify_j(self.bank(0.56, 0.0206))["h3"], False)  # 0.0006 off: a 0.0014 band would accept it
        self.assertEqual(verify_j(self.bank(0.56, 0.0194))["h3"], False)
        self.assertEqual(verify_j(self.bank(0.56, 0.0196))["h3"], True)

    def test_h1_only_verification_is_two_sided_with_the_h1_tolerance(self):
        self.assertTrue(verify_h(self.bank(0.5562, 0.0))["h1"])
        self.assertTrue(verify_h(self.bank(0.5572, 0.0))["h1"])  # 0.0012 off: inside 0.0014
        self.assertTrue(verify_h(self.bank(0.5548, 0.0))["h1"])
        self.assertFalse(verify_h(self.bank(0.5576, 0.0))["h1"])  # 0.0016 off
        self.assertFalse(verify_h(self.bank(0.5544, 0.0))["h1"])


class VarianceStressTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(41)
        self.macro = 0.556 + 0.03 * rng.standard_normal((100, 50))
        self.delta = 0.0203 + 0.01 * (0.6 * rng.standard_normal((100, 50)) + 0.4 * (self.macro - 0.556) / 0.03)
        self.bank = np.stack([self.macro, self.delta], axis=2)

    def test_the_mean_is_unchanged_the_sd_doubles_and_the_shape_is_kept(self):
        delta2, valid = variance_stress(self.bank)
        self.assertAlmostEqual(float(delta2.mean()), float(self.delta.mean()), places=14)
        self.assertAlmostEqual(float(delta2.std()), 2 * float(self.delta.std()), places=14)
        self.assertAlmostEqual(float(np.corrcoef(delta2.ravel(), self.macro.ravel())[0, 1]),
                               float(np.corrcoef(self.delta.ravel(), self.macro.ravel())[0, 1]), places=12)

        def skew(x):
            return float(((x - x.mean()) ** 3).mean() / x.std() ** 3)

        self.assertAlmostEqual(skew(delta2), skew(self.delta), places=10)
        self.assertTrue(valid)

    def test_the_centre_is_the_banks_own_mean_taken_once(self):
        delta2, _ = variance_stress(self.bank)
        d_ref = float(self.delta.mean())
        self.assertTrue(np.array_equal(delta2, d_ref + 2 * (self.delta - d_ref)))

    def test_the_gate_fails_without_clipping_when_the_auc_would_leave_the_unit_interval(self):
        bank = self.bank.copy()
        bank[3, 7, 0] = 0.02  # macro_L - Delta' < 0 here
        delta2, valid = variance_stress(bank)
        self.assertFalse(valid)
        d_ref = float(bank[:, :, 1].mean())
        self.assertTrue(np.array_equal(delta2, d_ref + 2 * (bank[:, :, 1] - d_ref)))  # never clipped
        bank = self.bank.copy()
        bank[0, 0, 1] = -0.99  # macro - Delta' > 1
        self.assertFalse(variance_stress(bank)[1])

    def test_the_gate_uses_unrounded_numbers_at_the_boundary(self):
        bank = np.stack([np.full((2, 2), 0.5), np.full((2, 2), 0.0)], axis=2)
        bank[0, 0, 0] = 0.0
        bank[0, 0, 1] = 0.0  # Delta' = 0 - exactly 0 and AUC'_S = 0.0: valid
        self.assertTrue(variance_stress(bank)[1])
        bank[0, 0, 0] = -1e-18
        self.assertFalse(variance_stress(bank)[1])


if __name__ == "__main__":
    unittest.main()
