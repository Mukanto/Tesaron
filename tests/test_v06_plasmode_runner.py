"""The plasmode runner on toy structures (no development world is scored): the whole sealed run through the real calibration, power
banks, variance stress and experiments; its open document; failure flags; the CLI's refusals. The targets of the toy run are the
toy's own (the design targets 0.556 and 0.020 are for the real worlds), with a loose tolerance."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from audit.v06.plasmode import runner as RUN
from audit.v06.plasmode.output import ALLOWED_KEYS, validate_output
from audit.v06.plasmode.pool import LocalPool
from tests.test_v06_plasmode_common import toy_builder

TOY = RUN.Config(n_worlds=6, cal_sizes=(10, 20), power_draws=40, n_experiments=100, n_grid=(30, 35, 40), quick=False,
                 h1_target=0.58, h3_target=0.034, tol_h1=0.03, tol_h3=0.03)


def quiet(fn, *args, **kw):
    with contextlib.redirect_stderr(io.StringIO()) as err:
        return fn(*args, **kw), err.getvalue()


def toy_pool(n=6):
    pool = LocalPool(range(n), builder=toy_builder, n_perm=8)
    pool.build()
    return pool


class ConfigTests(unittest.TestCase):
    def test_the_full_and_quick_configurations_are_the_contract_ones(self):
        f, q = RUN.FULL, RUN.QUICK
        self.assertEqual((f.n_worlds, f.cal_sizes, f.power_draws, f.n_experiments), (100, (20, 40, 80, 160, 320, 640), 500, 2000))
        self.assertEqual(f.n_grid, tuple(range(30, 305, 5)))
        self.assertEqual((f.h1_target, f.h3_target, f.tol_h1, f.tol_h3), (0.556, 0.020, 0.0014, 0.0005))
        self.assertEqual((q.n_worlds, q.cal_sizes, q.power_draws, q.n_experiments, q.n_grid, q.quick),
                         (2, (2,), 4, 20, (30, 35), True))


class EndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pool = toy_pool()
        cls.doc, _ = quiet(RUN.run_plasmode, cls.pool, TOY)

    def test_the_document_passes_the_output_allowlist_and_has_the_open_sections(self):
        validate_output(self.doc)
        for key in ("flags", "curves", "N", "monotone_within_mc", "reachable_H1_target", "reachable_H3_target",
                    "auc_s_prime_valid", "sizes", "seeds", "timing", "python", "numpy"):
            self.assertIn(key, self.doc)
        self.assertEqual(set(self.doc["N"]), {"N_H1", "N_joint", "N0"})
        self.assertEqual(set(self.doc["curves"]), {"H", "J1x", "J2x", "K0", "HB"})
        self.assertEqual(set(self.doc["curves"]["J2x"]), {"R1", "R1R3"})
        self.assertEqual(set(self.doc["curves"]["H"]), {"R1"})
        self.assertEqual(set(self.doc["curves"]["HB"]), {"R1"})
        self.assertEqual(self.doc["seeds"]["calibration_base"], 760000)
        self.assertEqual(self.doc["seeds"]["power_base"], 770000)
        self.assertEqual(self.doc["seeds"]["experiment_base"], 780000)

    def test_no_hidden_number_is_in_the_document(self):
        paths = []

        def walk(x, path=""):
            if isinstance(x, dict):
                for k, v in x.items():
                    walk(v, path + "/" + k)
            else:
                paths.append(path)

        walk(self.doc)
        for banned in ("kappa", "lambda", "/pi", "d_ref", "history", "bank_size", "auc/"):
            self.assertFalse([p for p in paths if banned in p], banned)
        # the sizes section holds only the starting calibration bank size, never the final one
        self.assertEqual(self.doc["sizes"]["calibration_bank_start"], 10)

    def test_flags_and_n_follow_the_contract(self):
        flags = self.doc["flags"]
        self.assertEqual(set(flags), {"J", "H", "K0"})
        for t in flags["J"].values():
            self.assertEqual(set(t), {"target_reached", "calibration_valid", "calibration_precise", "verified"})
        self.assertEqual(self.doc["reachable_H1_target"], flags["H"]["h1"]["target_reached"])
        self.assertEqual(self.doc["reachable_H3_target"], flags["J"]["h3"]["target_reached"])
        self.assertTrue(all(v is True for t in flags["H"].values() for v in t.values()))
        n = self.doc["N"]
        self.assertEqual(n["N_H1"]["status"], "ok")
        self.assertIn(n["N_joint"]["status"], ("ok", "above_300", "not_produced"))
        if n["N_H1"]["status"] == "ok" and n["N_joint"]["status"] == "ok":
            self.assertEqual(n["N0"]["N"], max(n["N_H1"]["N"], n["N_joint"]["N"]))

    def test_curves_have_one_row_per_grid_n_and_the_wilson_bound(self):
        for name, sub in self.doc["curves"].items():
            for key, rows in sub.items():
                self.assertEqual(len(rows["successes"]), 3)
                self.assertEqual(rows["n"], [100] * 3)
                for k, p, lcb in zip(rows["successes"], rows["p_hat"], rows["lcb"]):
                    self.assertEqual(p, k / 100)
                    self.assertLessEqual(lcb, p)
        j1, j2 = self.doc["curves"]["J1x"], self.doc["curves"]["J2x"]
        self.assertEqual(j1["R1"], j2["R1"])  # the H1 side of the 1x and 2x curves is the same (macro_L is not transformed)
        for name in ("J1x", "J2x", "K0"):
            for a, b in zip(self.doc["curves"][name]["R1"]["successes"], self.doc["curves"][name]["R1R3"]["successes"]):
                self.assertLessEqual(b, a)

    def test_the_same_run_gives_the_same_document_apart_from_timing(self):
        again, _ = quiet(RUN.run_plasmode, toy_pool(), TOY)
        first = dict(self.doc)
        for d in (first, again):
            d.pop("runtime_seconds", None)
            d["timing"] = None
        self.assertEqual(first, again)


class QuickDocumentTests(unittest.TestCase):
    def test_the_quick_document_omits_curve_values_and_ns(self):
        quick = RUN.Config(n_worlds=6, cal_sizes=(10,), power_draws=8, n_experiments=20, n_grid=(30, 35), quick=True,
                           h1_target=0.58, h3_target=0.034, tol_h1=0.01, tol_h3=0.01)
        doc, _ = quiet(RUN.run_plasmode, toy_pool(), quick)
        validate_output(doc)
        for key in ("curves", "N", "monotone_within_mc", "lcb_threshold", "decision_rule"):
            self.assertNotIn(key, doc)
        self.assertTrue(doc["quick"])
        self.assertIn("flags", doc)
        self.assertIn("timing", doc)


class FailureTests(unittest.TestCase):
    def test_unreachable_targets_give_false_flags_no_power_bank_and_no_n(self):
        cfg = RUN.Config(n_worlds=6, cal_sizes=(10,), power_draws=8, n_experiments=20, n_grid=(30, 35), quick=False,
                         h1_target=0.95, h3_target=0.5, tol_h1=0.01, tol_h3=0.01)
        doc, _ = quiet(RUN.run_plasmode, toy_pool(), cfg)
        validate_output(doc)
        self.assertFalse(doc["reachable_H1_target"])
        self.assertIsNone(doc["reachable_H3_target"])  # the H1 gate: H3 reachability is not evaluated
        self.assertEqual(doc["h3_unreachable_side"], "not_evaluated_h1_gate")
        self.assertEqual(doc["k0_status"], "not_run_h1_gate")  # the H1 condition fails at kappa = 0 too: K0 cannot run
        self.assertEqual(doc["scenarios_run"], {"J": False, "H": False, "K0": False, "HB": False})
        self.assertEqual(doc["curves"], {})
        for key in ("N_H1", "N_joint", "N0"):
            self.assertEqual(doc["N"][key], {"N": None, "status": "not_produced"})
        self.assertIsNone(doc["flags"]["J"]["h3"]["verified"])
        self.assertIsNone(doc["flags"]["J"]["h3"]["calibration_precise"])
        self.assertIsNone(doc["auc_s_prime_valid"])


class CliTests(unittest.TestCase):
    def test_quick_output_is_refused_under_prereg_and_run_before_anything_runs(self):
        for folder in ("prereg", "run"):
            out = RUN.ROOT / folder / "v06_plasmode_quick_refused_test.json"
            code, err = quiet(RUN.main, ["--quick", "--out", str(out)])
            self.assertEqual(code, 2)
            self.assertFalse(out.exists())
            self.assertIn("prereg/ or run/", err)

    def test_an_existing_output_file_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "p.json"
            out.write_text("keep", encoding="utf-8")
            code, err = quiet(RUN.main, ["--quick", "--out", str(out)])
            self.assertEqual(code, 2)
            self.assertEqual(out.read_text(encoding="utf-8"), "keep")
            self.assertIn("already exists", err)

    def test_the_output_option_is_required(self):
        with self.assertRaises(SystemExit):
            quiet(RUN.main, [])
        self.assertEqual(RUN.ROOT, Path(__file__).resolve().parent.parent)

    def test_a_failing_run_writes_nothing_and_prints_a_constant_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "p.json"
            with mock.patch.object(RUN, "_world_indices", side_effect=RuntimeError("secret value 0.123")):
                code, err = quiet(RUN.main, ["--quick", "--out", str(out), "--workers", "0"])
            self.assertEqual(code, 3)
            self.assertFalse(out.exists())
            self.assertNotIn("0.123", err)
            self.assertIn("failed a check", err)


class ModuleDocTests(unittest.TestCase):
    def test_every_allowed_key_is_a_plain_string(self):
        self.assertTrue(all(isinstance(k, str) and k for k in ALLOWED_KEYS))


class K0ScreenTests(unittest.TestCase):
    GRID = (30, 35, 40)

    def curves(self, k):
        return {"K0": {"R1R3": {"successes": [0, k, 0]}}}

    def test_the_boundary_177_passes_and_178_fails(self):
        ok = RUN._k0_screen({"N": 35, "status": "ok"}, self.curves(177), self.GRID, 2000)
        self.assertEqual((ok["status"], ok["N"], ok["successes"], ok["pass"]), ("evaluated", 35, 177, True))
        self.assertAlmostEqual(ok["upper"], 0.09951, places=5)
        bad = RUN._k0_screen({"N": 35, "status": "ok"}, self.curves(178), self.GRID, 2000)
        self.assertEqual((bad["successes"], bad["pass"]), (178, False))
        self.assertAlmostEqual(bad["upper"], 0.10004, places=5)

    def test_it_reads_the_successes_at_n0_only(self):
        c = {"K0": {"R1R3": {"successes": [5, 177, 400]}}}
        self.assertTrue(RUN._k0_screen({"N": 35, "status": "ok"}, c, self.GRID, 2000)["pass"])
        self.assertFalse(RUN._k0_screen({"N": 40, "status": "ok"}, c, self.GRID, 2000)["pass"])
        self.assertTrue(RUN._k0_screen({"N": 30, "status": "ok"}, c, self.GRID, 2000)["pass"])

    def test_not_evaluated_without_n0_or_without_a_released_k0_curve(self):
        none = {"status": "not_evaluated", "N": None, "successes": None, "upper": None, "pass": None}
        self.assertEqual(RUN._k0_screen({"N": None, "status": "not_produced"}, self.curves(1), self.GRID, 2000), none)
        self.assertEqual(RUN._k0_screen({"N": None, "status": "above_300"}, self.curves(1), self.GRID, 2000), none)
        self.assertEqual(RUN._k0_screen({"N": 35, "status": "ok"}, {}, self.GRID, 2000), none)
        self.assertEqual(RUN._k0_screen({"N": 35, "status": "ok"}, {"H": {}}, self.GRID, 2000), none)

    def test_the_limit_is_0_10(self):
        self.assertEqual(RUN.K0_SCREEN_LIMIT, 0.10)


class ConditionalDocumentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc, _ = quiet(RUN.run_plasmode, toy_pool(), TOY)

    def test_the_s_arm_constant_and_n_perm_16(self):
        self.assertEqual(self.doc["s_arm"], "within-pair, 16 enumerated permutations incl. identity")
        self.assertEqual(self.doc["sizes"]["n_perm"], 16)
        from audit.v06.plasmode.output import CONSTANT_STRINGS, S_ARM

        self.assertIn(S_ARM, CONSTANT_STRINGS)
        validate_output(self.doc)

    def test_the_k0_screen_is_reported_and_changes_nothing(self):
        screen = self.doc["k0_screen"]
        self.assertIn(screen["status"], ("evaluated", "not_evaluated"))
        n0 = self.doc["N"]["N0"]
        if n0["status"] == "ok" and "K0" in self.doc["curves"]:
            self.assertEqual(screen["N"], n0["N"])
            idx = list(self.doc["sizes"]["grid_N"]).index(n0["N"])
            self.assertEqual(screen["successes"], self.doc["curves"]["K0"]["R1R3"]["successes"][idx])
            self.assertEqual(screen["pass"], screen["upper"] <= 0.10)
        else:
            self.assertEqual(screen["status"], "not_evaluated")
            self.assertIsNone(screen["pass"])
        self.assertEqual(set(self.doc["N"]), {"N_H1", "N_joint", "N0"})  # no N from K0

    def test_the_quick_document_has_no_screen_values(self):
        quick = RUN.Config(n_worlds=6, cal_sizes=(10,), power_draws=8, n_experiments=20, n_grid=(30, 35), quick=True,
                           h1_target=0.58, h3_target=0.034, tol_h1=0.03, tol_h3=0.03)
        doc, _ = quiet(RUN.run_plasmode, toy_pool(), quick)
        validate_output(doc)
        self.assertNotIn("k0_screen", doc)
        self.assertEqual(doc["s_arm"], "within-pair, 16 enumerated permutations incl. identity")
        self.assertEqual(doc["sizes"]["n_perm"], 16)


if __name__ == "__main__":
    unittest.main()
