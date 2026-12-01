"""The side of an unreachable H3 target (PLAN, "Decided (author, 2026-12-01): the side of an unreachable H3 target is reported", and its
designer's operationalization) and the K0 reference run when the target is unreachable from above. Toy target functions and toy
structures only: no development world is scored, nothing numeric of one is read."""

import unittest
from unittest import mock

import numpy as np

from audit.v06.allowlist import OutputRefused, problems
from audit.v06.plasmode import banks as BK
from audit.v06.plasmode import calibrate as CAL
from audit.v06.plasmode import output as OUT
from audit.v06.plasmode import runner as RUN
from audit.v06.plasmode.calibrate import Bank, calibrate_joint, k0_reference, run_with_growth
from audit.v06.plasmode.simulate import FrozenParams, Params
from tests.test_v06_plasmode_calibrate import ToyEvaluator, f_delta, f_macro
from tests.test_v06_plasmode_runner import quiet, toy_pool

H1 = 0.57  # reachable at every u by the toy macro function (0.50 + 0.2 (A - 0.5) + 0.04 u)


class ZeroMeanEvaluator(ToyEvaluator):
    """The toy evaluator with noise +-sigma by draw parity: exactly mean zero over an even number of draws, common random numbers
    across parameters, and a known standard error: sigma / sqrt(n_worlds * B)."""

    def evaluate(self, base, scenario, params, d0, d1, need_delta, guard):
        out = super().evaluate(base, scenario, params, d0, d1, need_delta, guard)
        z = np.array([[(-1.0) ** d for d in range(d0, d1)] for _ in range(self.n_worlds)])
        out[:, :, 0] = self.fm(params) + self.noise * z
        out[:, :, 1] = (self.fd(params) + self.noise * z) if need_delta else np.nan
        return out


def joint(ev, **kw):
    return calibrate_joint(Bank(ev, 0, kw.pop("size", 20)), kw.pop("h1", H1), kw.pop("h3", 0.020), **kw)


def fd_with_gap(gap, slope=0.03):  # D(0) = 0.0205 + gap
    return lambda p: 0.0205 + gap + slope * p.u


class SideTests(unittest.TestCase):
    def test_not_applicable_when_the_target_is_reachable(self):
        res = joint(ToyEvaluator(f_macro, f_delta))
        self.assertEqual(res.side, "not_applicable")
        self.assertTrue(res.flags["h3"]["target_reached"])
        self.assertIsNotNone(res.frozen)
        self.assertIsNone(res.k0)
        self.assertFalse(res.ambiguous)

    def test_below_sets_target_reached_false_and_runs_no_k0(self):
        res = joint(ToyEvaluator(f_macro, lambda p: 0.01 * p.u))
        self.assertEqual(res.side, "below")
        self.assertEqual(res.flags["h3"], {"target_reached": False, "calibration_valid": True})
        self.assertIsNone(res.frozen)
        self.assertIsNone(res.k0)

    def test_above_sets_target_reached_false_and_carries_the_k0_reference(self):
        res = joint(ToyEvaluator(f_macro, fd_with_gap(0.01)))
        self.assertEqual(res.side, "above")
        self.assertEqual(res.flags["h3"], {"target_reached": False, "calibration_valid": True})
        self.assertIsNone(res.frozen)
        self.assertIsNotNone(res.k0)

    def test_the_end_point_thresholds_use_the_config_target_and_tolerance(self):
        # D(0) = 0.0215, D(1) = 0.0515; target 0.020 +- 0.0005: above (0.0215 > 0.0205); target 0.0215 +- 0.0005: reachable
        ev = ToyEvaluator(f_macro, fd_with_gap(0.001))
        self.assertEqual(joint(ev).side, "above")
        self.assertEqual(joint(ev, h3=0.0215).side, "not_applicable")  # moved target, same functions
        self.assertEqual(joint(ev, h3=0.0210).side, "not_applicable")  # D(0) = 0.0215 <= 0.0210 + 0.0005
        self.assertEqual(joint(ev, h3=0.0209).side, "above")  # D(0) = 0.0215 > 0.0209 + 0.0005
        self.assertEqual(joint(ToyEvaluator(f_macro, lambda p: 0.01 * p.u), h3=0.0104).side, "not_applicable")  # D(1) = 0.01 >= 0.0104 - 0.0005
        self.assertEqual(joint(ToyEvaluator(f_macro, lambda p: 0.01 * p.u), h3=0.0107).side, "below")
        self.assertEqual(joint(ev, tol_h3=0.01, h3=0.012).side, "not_applicable")  # a wider tolerance moves both boundaries

    def test_a_non_monotone_path_is_indeterminate_and_the_reachability_is_not_decided(self):
        res = joint(ToyEvaluator(f_macro, lambda p: 0.02 + 0.5 * np.sin(6 * p.u) * 0.05))
        self.assertEqual(res.side, "indeterminate")
        self.assertIsNone(res.flags["h3"]["target_reached"])
        self.assertEqual(res.flags["h3"]["calibration_valid"], False)
        self.assertIsNone(res.frozen)
        self.assertIsNone(res.k0)

    def test_an_unreached_inner_h1_solve_at_any_grid_u_is_the_h1_gate(self):
        res = joint(ToyEvaluator(f_macro, f_delta), h1=0.9)  # unreachable everywhere
        self.assertEqual(res.side, "not_evaluated_h1_gate")
        self.assertEqual(res.flags["h3"], {"target_reached": None, "calibration_valid": None})
        self.assertEqual(res.flags["h1"], {"target_reached": False, "calibration_valid": True})
        # unreachable at u = 0 too: K0 cannot run, reported as not_run_h1_gate (author: "ayrıca raporlanmalı")
        self.assertEqual(res.k0.status, "not_run_h1_gate")
        self.assertIsNone(res.k0.frozen)
        # unreachable at the small u only: still the gate (the rule covers every point of the outer grid), never "H3 unreachable"
        low = lambda p: 0.50 + 0.2 * p.u + 0.02 * (p.A - 0.5)  # noqa: E731
        res_low = joint(ToyEvaluator(low, f_delta), h1=0.55)
        self.assertEqual(res_low.side, "not_evaluated_h1_gate")
        self.assertEqual(res_low.k0.status, "not_run_h1_gate")
        # reachable at u = 0 but not at a larger u: the gate, and no K0 status of its own (the runner reports not_run)
        falling = lambda p: 0.60 - 0.2 * p.u  # noqa: E731
        res_fall = joint(ToyEvaluator(falling, f_delta), h1=0.55)
        self.assertEqual(res_fall.side, "not_evaluated_h1_gate")
        self.assertIsNone(res_fall.k0)
        # the gate wins over an `above` end point
        self.assertEqual(joint(ToyEvaluator(low, fd_with_gap(0.01)), h1=0.55).side, "not_evaluated_h1_gate")

    def test_an_invalid_inner_solve_is_indeterminate(self):
        def kinked(p):  # the macro function falls by 0.03 along A at every u: the inner pre-scan is not monotone
            return f_macro(p) - 0.03 * (p.A >= 0.8)

        res = joint(ToyEvaluator(kinked, f_delta))
        self.assertEqual(res.side, "indeterminate")
        self.assertEqual(res.flags["h1"]["calibration_valid"], False)
        self.assertIsNone(res.flags["h3"]["target_reached"])

    def test_the_gate_check_precedes_the_invalid_check_and_both_precede_monotonicity(self):
        mixed = lambda p: 0.5 + 0.01 * p.u - 0.03 * (p.A >= 0.8 and p.u >= 0.5)  # noqa: E731  unreached for u < 0.5, invalid above
        self.assertEqual(joint(ToyEvaluator(mixed, f_delta), h1=0.9).side, "not_evaluated_h1_gate")
        everywhere_invalid = lambda p: 0.5 + 0.01 * p.u - 0.03 * (p.A >= 0.8)  # noqa: E731
        self.assertEqual(joint(ToyEvaluator(everywhere_invalid, f_delta), h1=0.9).side, "indeterminate")
        res = joint(ToyEvaluator(f_macro, lambda p: 0.02 + 0.5 * np.sin(6 * p.u) * 0.05), h1=0.9)
        self.assertEqual(res.side, "not_evaluated_h1_gate")  # unreachable H1 beats a non-monotone path

    def test_the_five_codes(self):
        self.assertEqual(CAL.SIDES, ("below", "above", "not_applicable", "indeterminate", "not_evaluated_h1_gate"))


class GrowthTests(unittest.TestCase):
    SIGMA = 0.01  # SE_w = sigma / sqrt(4 B): 2 SE_w = 0.0022, 0.0016, 0.0011, 0.0008, 0.0006, 0.0004 at B = 20 ... 640

    def run_growth(self, gap):
        ev = ZeroMeanEvaluator(f_macro, fd_with_gap(gap), n_worlds=4, noise=self.SIGMA)
        bank = Bank(ev, 0, 20)
        res, size = run_with_growth(bank, lambda b: calibrate_joint(b, H1, 0.020))
        return res, size, ev

    def test_an_ambiguous_end_point_grows_the_bank_and_is_classified_again(self):
        res, size, ev = self.run_growth(0.0015)  # 2 SE_w exceeds the gap at 20 and 40, not at 80
        self.assertEqual(res.side, "above")
        self.assertEqual(size, 80)
        self.assertEqual(sorted({c[4] for c in ev.calls}), [20, 40, 80])  # the bank grew 20 -> 40 -> 80 (new draws only)

    def test_the_first_size_decides_when_the_margin_is_clear(self):
        res, size, _ = self.run_growth(0.01)
        # the side is clear at B = 20, but the K0 reference follows the growth rule (designer, before run 2): 2 SE_w(macro_L)
        # = 0.0022 and 0.0016 at B = 20 and 40 exceed the H1 tolerance, 0.0011 at B = 80 does not
        self.assertEqual((res.side, size), ("above", 80))
        self.assertEqual(res.k0.status, "run_reference_above")

    def test_still_ambiguous_at_the_largest_size_is_indeterminate(self):
        res, size, ev = self.run_growth(0.0003)  # the gap stays below 2 SE_w (0.0004) even at 640
        self.assertEqual(size, 640)
        self.assertEqual(res.side, "indeterminate")
        self.assertFalse(res.ambiguous)
        self.assertIsNone(res.flags["h3"]["target_reached"])
        self.assertIsNone(res.frozen)
        self.assertEqual(max(c[4] for c in ev.calls), 640)

    def test_an_ambiguous_below_end_point_also_grows(self):
        ev = ZeroMeanEvaluator(f_macro, lambda p: 0.0188 + 0.0005 * p.u, n_worlds=4, noise=self.SIGMA)
        res, size = run_with_growth(Bank(ev, 0, 20), lambda b: calibrate_joint(b, H1, 0.020))
        self.assertEqual(size, 640)
        self.assertEqual(res.side, "indeterminate")  # D(1) = 0.0193 sits 0.0002 below the band's edge, inside 2 SE_w at 640
        ev = ZeroMeanEvaluator(f_macro, lambda p: 0.0185 - 0.0003 * p.u, n_worlds=4, noise=self.SIGMA)  # D(1) = 0.0182
        res, size = run_with_growth(Bank(ev, 0, 20), lambda b: calibrate_joint(b, H1, 0.020))
        self.assertEqual((res.side, size), ("below", 80))  # 0.0182 + 2 SE_w < 0.0195 first holds at B = 80

    def test_other_outcomes_do_not_grow_the_bank(self):
        for fd, side in ((lambda p: 0.01 * p.u, "below"), (lambda p: 0.02 + 0.05 * np.sin(6 * p.u), "indeterminate")):
            ev = ZeroMeanEvaluator(f_macro, fd, n_worlds=4, noise=0.0)
            res, size = run_with_growth(Bank(ev, 0, 20), lambda b: calibrate_joint(b, H1, 0.020))
            self.assertEqual((res.side, size), (side, 20))


class K0ReferenceTests(unittest.TestCase):
    def test_the_frozen_reference_parameters_and_the_guarded_recomputation(self):
        ev = ToyEvaluator(f_macro, fd_with_gap(0.01))
        res = joint(ev)
        k0 = res.k0
        self.assertEqual(k0.status, "run_reference_above")
        self.assertEqual(k0.flags, {"target_reached": True, "calibration_valid": True, "calibration_precise": True})
        self.assertIsInstance(k0.frozen, FrozenParams)
        p = k0.frozen.params
        self.assertEqual((p.u, p.pi), (0.0, 0.0))
        self.assertGreater(p.A, 0.5)  # f_macro(0, 0.5) = 0.50 < 0.57: lambda* > 0
        self.assertGreaterEqual(f_macro(p), H1)
        self.assertLessEqual(f_macro(p) - H1, CAL.TOL_H1)  # the smallest lambda_T that meets the H1 condition
        self.assertTrue(ev.calls[-1][-1])  # the last evaluation is the guarded recomputation
        self.assertEqual(ev.calls[-1][2], tuple(p))
        self.assertFalse(ev.calls[-1][5])  # macro only

    def test_lambda_star_is_zero_when_the_agreement_effect_already_meets_the_h1_condition(self):
        res = joint(ToyEvaluator(lambda p: f_macro(p) + 0.1, fd_with_gap(0.01)))
        self.assertEqual(res.side, "above")
        self.assertEqual(res.k0.frozen.params, Params(0.0, 0.5, 0.0))

    def test_an_imprecise_reference_is_not_run(self):
        ev = ZeroMeanEvaluator(f_macro, lambda p: 0.05 + 0.03 * p.u, n_worlds=4, noise=0.1)  # SE_w = 0.011 at B = 20
        res = joint(ev)
        self.assertEqual(res.side, "above")
        self.assertEqual(res.k0.status, "not_run")
        self.assertEqual(res.k0.flags["calibration_precise"], False)
        self.assertIsNone(res.k0.frozen)
        self.assertFalse(any(c[-1] for c in ev.calls))  # no guarded recomputation for an imprecise reference

    def test_an_unreached_or_invalid_inner_solve_is_not_run(self):
        bank = Bank(ToyEvaluator(f_macro, f_delta), 0, 20)
        unreached = k0_reference(bank, (1.0, CAL.Solve(False, True, False, None, None)), H1)
        self.assertEqual((unreached.status, unreached.flags["target_reached"]), ("not_run_h1_gate", False))
        self.assertIsNone(unreached.frozen)
        invalid = k0_reference(bank, (1.0, CAL.Solve(False, False, False, None, None)), H1)
        self.assertEqual((invalid.status, invalid.flags["calibration_valid"]), ("not_run", False))
        self.assertIsNone(invalid.frozen)

    def test_the_token_discipline_is_kept(self):
        k0 = joint(ToyEvaluator(f_macro, fd_with_gap(0.01))).k0
        with self.assertRaises(TypeError):
            FrozenParams(Params(0.0, 0.9, 0.0))
        with self.assertRaises(TypeError):
            k0.frozen.params = Params(0.0, 0.5, 0.0)
        self.assertEqual(repr(k0.frozen), "FrozenParams()")
        self.assertEqual(BK.generate_power_bank(ToyEvaluator(f_macro, f_delta), "K0", k0.frozen, 4).shape, (4, 4, 2))

    def test_the_k0_verification_is_pass_fail_on_macro_l(self):
        bank = np.full((3, 5, 2), 0.0)
        bank[:, :, 0] = 0.5696
        self.assertTrue(BK.verify_k0(bank, 0.57, 0.0005))
        bank[:, :, 0] = 0.5694
        self.assertFalse(BK.verify_k0(bank, 0.57, 0.0005))
        bank[:, :, 0] = 0.9
        self.assertTrue(BK.verify_k0(bank, 0.57, 0.0005))  # "at least": no upper bound


TOY_ABOVE = RUN.Config(n_worlds=6, cal_sizes=(10, 20), power_draws=40, n_experiments=100, n_grid=(30, 35), quick=False,
                       h1_target=0.58, h3_target=-0.01, tol_h1=0.03, tol_h3=0.003)  # the toy conditional Delta at kappa = 0 is about 0.01


class RunnerSideTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pool = toy_pool()
        cls.above, _ = quiet(RUN.run_plasmode, cls.pool, TOY_ABOVE)

    def test_above_runs_k0_as_the_reference_and_nothing_else_of_the_joint_scenario(self):
        d = self.above
        OUT.validate_output(d)
        self.assertEqual(d["h3_unreachable_side"], "above")
        self.assertIs(d["reachable_H3_target"], False)
        self.assertEqual(d["k0_status"], "run_reference_above")
        self.assertEqual(d["k0_label"], OUT.K0_LABEL)
        self.assertEqual(d["scenarios_run"]["K0"], True)
        self.assertEqual(d["scenarios_run"]["J"], False)
        k0 = d["flags"]["K0"]["h1"]
        self.assertEqual(k0, {"target_reached": True, "calibration_valid": True, "calibration_precise": True, "verified": True})
        self.assertEqual(set(d["curves"]), {"H", "HB", "K0"})  # no J1x, no J2x
        self.assertEqual(set(d["curves"]["K0"]), {"R1", "R1R3"})
        self.assertEqual(d["N"]["N_joint"], {"N": None, "status": "not_produced"})
        self.assertEqual(d["N"]["N0"], {"N": None, "status": "not_produced"})
        self.assertEqual(set(d["N"]), {"N_H1", "N_joint", "N0"})  # never an N from K0
        self.assertIsNone(d["auc_s_prime_valid"])
        self.assertIsNone(d["flags"]["J"]["h3"]["verified"])

    def test_the_curves_are_released_only_if_the_k0_bank_is_verified(self):
        with mock.patch.object(BK, "verify_k0", return_value=False):
            d, _ = quiet(RUN.run_plasmode, self.pool, TOY_ABOVE)
        self.assertEqual(d["flags"]["K0"]["h1"]["verified"], False)
        self.assertEqual(d["k0_status"], "run_reference_above")
        self.assertNotIn("K0", d["curves"])
        self.assertEqual(set(d["curves"]), {"H", "HB"})
        self.assertEqual(d["scenarios_run"]["K0"], True)

    def test_below_runs_no_k0(self):
        cfg = RUN.Config(n_worlds=6, cal_sizes=(10, 20), power_draws=40, n_experiments=20, n_grid=(30, 35), quick=False,
                         h1_target=0.58, h3_target=0.5, tol_h1=0.03, tol_h3=0.03)
        d, _ = quiet(RUN.run_plasmode, self.pool, cfg)
        OUT.validate_output(d)
        self.assertEqual((d["h3_unreachable_side"], d["reachable_H3_target"], d["k0_status"]), ("below", False, "not_run"))
        self.assertNotIn("K0", d["curves"])
        self.assertEqual(d["flags"]["K0"]["h1"], {"target_reached": None, "calibration_valid": None, "calibration_precise": None,
                                                  "verified": None})

    def test_the_h1_gate_gives_null_reachability_and_no_k0(self):
        cfg = RUN.Config(n_worlds=6, cal_sizes=(10,), power_draws=8, n_experiments=20, n_grid=(30, 35), quick=False,
                         h1_target=0.95, h3_target=0.02, tol_h1=0.03, tol_h3=0.03)
        d, _ = quiet(RUN.run_plasmode, self.pool, cfg)
        OUT.validate_output(d)
        # the H1 condition fails at kappa = 0 as well: K0 cannot run, reported as such
        self.assertEqual((d["h3_unreachable_side"], d["k0_status"]), ("not_evaluated_h1_gate", "not_run_h1_gate"))
        self.assertEqual(d["flags"]["K0"]["h1"], {"target_reached": False, "calibration_valid": True,
                                                  "calibration_precise": None, "verified": None})
        self.assertIsNone(d["reachable_H3_target"])
        self.assertEqual(d["flags"]["J"]["h3"], {"target_reached": None, "calibration_valid": None, "calibration_precise": None,
                                                 "verified": None})
        self.assertEqual(d["curves"], {})

    def test_the_normal_path_is_unchanged_k0_runs_with_the_joint_scenario_unverified(self):
        d, _ = quiet(RUN.run_plasmode, self.pool, mock_cfg_normal())
        OUT.validate_output(d)
        self.assertEqual((d["h3_unreachable_side"], d["reachable_H3_target"], d["k0_status"]),
                         ("not_applicable", True, "run_with_joint"))
        self.assertEqual(set(d["curves"]), {"H", "HB", "J1x", "J2x", "K0"})
        self.assertEqual(d["flags"]["K0"]["h1"]["verified"], None)  # no verification of K0 in the normal case
        self.assertEqual(set(d["N"]), {"N_H1", "N_joint", "N0"})

    def test_quick_documents_carry_the_codes_but_no_curves_or_ns(self):
        cfg = RUN.Config(n_worlds=6, cal_sizes=(10,), power_draws=8, n_experiments=20, n_grid=(30, 35), quick=True,
                         h1_target=0.58, h3_target=-0.01, tol_h1=0.03, tol_h3=0.003)
        d, _ = quiet(RUN.run_plasmode, self.pool, cfg)
        OUT.validate_output(d)
        for key in ("h3_unreachable_side", "k0_status", "k0_label", "reachable_H3_target"):
            self.assertIn(key, d)
        for key in ("curves", "N", "monotone_within_mc"):
            self.assertNotIn(key, d)


def mock_cfg_normal():
    return RUN.Config(n_worlds=6, cal_sizes=(10, 20), power_draws=40, n_experiments=100, n_grid=(30, 35, 40), quick=False,
                      h1_target=0.58, h3_target=0.034, tol_h1=0.03, tol_h3=0.03)


class OutputLayerTests(unittest.TestCase):
    NEW = {"reachable_H3_target": None, "h3_unreachable_side": "not_evaluated_h1_gate", "k0_status": "run_reference_above",
           "k0_label": OUT.K0_LABEL,
           "flags": {"K0": {"h1": {"target_reached": True, "calibration_valid": True, "calibration_precise": None, "verified": False}}}}

    def test_the_new_keys_and_values_pass(self):
        OUT.validate_output(self.NEW)
        for side in CAL.SIDES:
            OUT.validate_output({"h3_unreachable_side": side})
        for status in ("run_with_joint", "run_reference_above", "not_run_h1_gate", "not_run"):
            OUT.validate_output({"k0_status": status})
        for v in (True, False, None):
            OUT.validate_output({"reachable_H3_target": v})

    def test_the_label_is_the_constant_of_the_plan(self):
        self.assertEqual(OUT.K0_LABEL, "rejection behaviour in the opportunity-conditional kappa = 0 reference scenario; "
                                       "not the type-I error of the exact H3 null; not evidence for the R1-2 null family")
        self.assertGreater(len(OUT.K0_LABEL), 120)  # longer than the generic string limit: accepted only as an exact constant
        self.assertEqual(problems({"k0_label": OUT.K0_LABEL}, OUT.ALLOWED_KEYS), ["string that may carry an identity: /k0_label"])
        self.assertEqual(problems({"k0_label": OUT.K0_LABEL}, OUT.ALLOWED_KEYS, constants=OUT.CONSTANT_STRINGS), [])

    def test_the_identity_refusal_is_not_weakened(self):
        for bad in (OUT.K0_LABEL + " ", OUT.K0_LABEL[:-1], "x" * 121, "c0(e01)", "r0001", "s3", "e07"):
            with self.assertRaises(OutputRefused, msg=bad):
                OUT.validate_output({"k0_label": bad})
        with self.assertRaises(OutputRefused):
            OUT.validate_output({"k0_status": "c0(e01)"})
        with self.assertRaises(OutputRefused):
            OUT.validate_output({"unknown_key": "run_with_joint"})
        self.assertEqual(OUT.CONSTANT_STRINGS, frozenset({OUT.K0_LABEL, OUT.S_ARM}))

    def test_a_constant_inside_a_list_or_under_another_key_is_still_a_string_check(self):
        with self.assertRaises(OutputRefused):
            OUT.validate_output({"grid_N": [OUT.K0_LABEL]})  # lists hold numbers only
        OUT.validate_output({"status": OUT.K0_LABEL})  # the exact constant is accepted wherever a string value is allowed


if __name__ == "__main__":
    unittest.main()
