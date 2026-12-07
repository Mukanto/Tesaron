"""PREREG_v0.6 section 6.3 ("The structural dry run before the certificate") and Appendix A49 and A50: the dry run `audit.v06.gate.dryrun`, in a FRESH Python process,
on a FIXTURE study. It builds one sample of every stream and the paired minus sample, checks Truth_Gate's general data contract, calls no criterion, no judge, no
`confirm.values` and no `h1_test`, writes nothing, and ends with the `sys.modules` check of A50. The real study is never run: no test builds a real
development world, and the command itself is only checked with the dry run replaced by a stand-in."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from audit.v06.gate import dryrun as DRY
from audit.v06.gate import lock as LOCK
from tests.test_v06_gate_common import fixture_study_source
from tests.test_v06_gate_lock import Repo, rmtree

ROOT = Path(__file__).resolve().parent.parent

HARNESS = textwrap.dedent("""
    import builtins, json, sys
    sys.path.insert(0, {root!r})
    sys.dont_write_bytecode = True
    builtins.GATE_CALLS = []
    args = json.loads(sys.argv[1])
    from audit.v06.gate import common as G, dryrun as D

    def record(name, fn):
        def wrapper(*a, **k):
            builtins.GATE_CALLS.append(name)
            return fn(*a, **k)
        return wrapper

    G.judge_h1 = record("judge_h1", G.judge_h1)
    G.VALUES.component_aucs = record("values.component_aucs", G.VALUES.component_aucs)
    G.VALUES.world_value = record("values.world_value", G.VALUES.world_value)
    G.H1.h1_test = record("h1_test", G.H1.h1_test)
    before = D.forbidden_loaded()
    expected = tuple(args["expected"]) if args["expected"] is not None else None
    result = D.run(args["study"], args["checkout"], args["tag"], expected)
    print(json.dumps({{"result": result, "calls": builtins.GATE_CALLS, "forbidden_before": before, "forbidden_after": D.forbidden_loaded(),
                      "loaded_gate": sorted(m for m in sys.modules if m.startswith("audit.v06.gate"))}}))
""")


class DryRunCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(rmtree, self.tmp)
        self.repo = Repo(self.tmp, "kapi")
        self.expected = list(self.repo.identity())
        self.harness = self.tmp / "harness.py"
        self.harness.write_text(HARNESS.format(root=str(ROOT)), encoding="utf-8")

    def study(self, **options) -> Path:
        path = self.tmp / "study.py"
        path.write_bytes(fixture_study_source(**options).encode("utf-8"))
        return path

    def run_dry(self, study, expected="default", checkout=None):
        args = {"study": str(study), "checkout": str(checkout or self.repo.root), "tag": LOCK.TAG, "expected": self.expected if expected == "default" else expected}
        res = subprocess.run([sys.executable, "-B", str(self.harness), json.dumps(args)], capture_output=True, text=True, cwd=str(self.tmp))
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout.strip().splitlines()[-1])

    @staticmethod
    def steps(out):
        return [(n, ok) for n, ok, _ in out["result"]["steps"]]


class DryRunStepTests(DryRunCase):
    def test_all_seven_steps_pass_on_the_fixture_study_and_nothing_is_written(self):
        study = self.study()
        listing = sorted(os.listdir(self.tmp))
        gate_listing = sorted(os.listdir(ROOT / "audit" / "v06" / "gate"))
        out = self.run_dry(study)
        self.assertEqual(self.steps(out), [(n, True) for n in range(1, 8)])
        self.assertIsNone(out["result"]["stopped_at"])
        self.assertEqual(sorted(os.listdir(self.tmp)), listing)  # no certificate, no GATE_TOOL.json, no file at all
        self.assertEqual(sorted(os.listdir(ROOT / "audit" / "v06" / "gate")), gate_listing)

    def test_one_sample_of_every_stream_and_the_paired_minus_sample_were_built_with_five_keys_in_order(self):
        out = self.run_dry(self.study())
        streams = out["result"]["streams"]
        self.assertEqual(sorted(streams), ["control:two_components_reversed", "paired minus (identity check)", "probe:noise", "probe:zeros", "world:minus",
                                           "world:null", "world:plus"])
        rows = 30 * 4 * 3 * 4
        for name in ("world:plus", "world:minus", "world:null", "control:two_components_reversed", "paired minus (identity check)"):
            self.assertEqual(streams[name], {"score": f"float64[{rows}]", "label": f"int8[{rows}]", "world": f"int16[{rows}]", "fold": f"int8[{rows}]",
                                             "component": f"int8[{rows}]"}, name)
            self.assertEqual(list(streams[name]), ["score", "label", "world", "fold", "component"], name)

    def test_the_noise_and_zeros_samples_are_not_domain_valid_and_are_not_expected_to_be(self):
        streams = self.run_dry(self.study())["result"]["streams"]
        for name in ("probe:noise", "probe:zeros"):
            self.assertEqual(set(streams[name].values()), {f"float64[{30 * 4 * 3 * 4}]"}, name)  # every array float64: not the D1 types, and the dry run accepts them

    def test_no_criterion_judge_values_or_h1_test_is_called(self):
        out = self.run_dry(self.study(spy_criterion=True))
        self.assertEqual(out["calls"], [])  # neither the fixture's criterion (the spy) nor judge_h1, values or h1_test
        self.assertEqual(self.steps(out)[-1], (7, True))
        out = self.run_dry(self.study())
        self.assertEqual(out["calls"], [])

    def test_the_run_gives_no_holds_fails_or_h1_result(self):
        out = self.run_dry(self.study())
        self.assertEqual(set(out["result"]), {"steps", "stopped_at", "forbidden", "streams"})
        self.assertNotIn("HOLDS", json.dumps(out["result"]))
        self.assertNotIn("FAILS", json.dumps(out["result"]))

    def test_the_sys_modules_check_of_a50_is_clean_in_the_fresh_process(self):
        out = self.run_dry(self.study())
        self.assertEqual((out["forbidden_before"], out["forbidden_after"], out["result"]["forbidden"]), ([], [], []))
        self.assertIn("audit.v06.gate.certify", out["loaded_gate"])


class StopTests(DryRunCase):
    def test_a_missing_expected_identity_stops_at_step_1_before_the_study_is_loaded(self):
        out = self.run_dry(self.study(), expected=None)
        self.assertEqual(out["result"]["stopped_at"], 1)
        self.assertEqual(self.steps(out), [(1, False)])
        self.assertIn("no expected tag identity", out["result"]["steps"][0][2])
        self.assertEqual(out["result"]["streams"], {})
        self.assertEqual(out["calls"], [])

    def test_a_wrong_identity_or_a_dirty_checkout_stops_at_step_1(self):
        wrong = list(self.expected)
        wrong[2] = "0" * 40
        self.assertEqual(self.run_dry(self.study(), expected=wrong)["result"]["stopped_at"], 1)
        self.repo.put("kapi/b.py", "dirty\n")
        self.assertEqual(self.run_dry(self.study())["result"]["stopped_at"], 1)

    def test_a_study_that_cannot_be_loaded_stops_at_step_2(self):
        path = self.tmp / "broken.py"
        path.write_text("raise RuntimeError('no study')\n", encoding="utf-8")
        out = self.run_dry(path)
        self.assertEqual(out["result"]["stopped_at"], 2)
        self.assertIn("RuntimeError", out["result"]["steps"][-1][2])

    def test_a_plus_sample_that_cannot_be_generated_stops_at_step_3(self):
        out = self.run_dry(self.study(plus_raises=True))
        self.assertEqual((out["result"]["stopped_at"], self.steps(out)[-1]), (3, (3, False)))
        self.assertIn("RuntimeError", out["result"]["steps"][-1][2])

    def test_a_sample_that_breaks_truth_gates_data_contract_stops_at_step_4(self):
        out = self.run_dry(self.study(bad_minus_contract=True))
        self.assertEqual(out["result"]["stopped_at"], 4)
        self.assertIn("world:minus", out["result"]["steps"][-1][2])
        self.assertIn("TypeError", out["result"]["steps"][-1][2])  # a list is not an ndarray: the contract is dict[str, ndarray]

    def test_a_paired_minus_sample_that_cannot_be_generated_stops_at_step_6(self):
        out = self.run_dry(self.study(paired_minus_raises=True))
        self.assertEqual(out["result"]["stopped_at"], 6)
        self.assertEqual(self.steps(out)[-1], (6, False))
        self.assertEqual(out["calls"], [])


class ForbiddenModulesTests(unittest.TestCase):
    def test_the_list_is_the_one_of_a50(self):
        self.assertEqual(DRY.FORBIDDEN, ("audit.v06.confirm.seal", "audit.v06.sealed_labels", "audit.v06.sealed_eligibility", "audit.v06.confirm.runner",
                                         "audit.v05.runner", "audit.v06.plasmode"))

    def test_a_forbidden_module_or_a_submodule_of_one_is_found_and_a_similar_name_is_not(self):
        fake = {"audit.v06.plasmode.banks": object(), "audit.v05.runner.arms": object(), "audit.v06.confirm.seal": object(),
                "audit.v06.sealed_labels": object(), "audit.v05.runnerx": object(), "audit.v06.confirm.sealing": object(), "audit.v06.confirm.access": object()}
        with mock.patch.dict(sys.modules, fake):
            found = set(DRY.forbidden_loaded())  # (other test modules of this process may have loaded some forbidden modules themselves: a subset test)
        self.assertTrue({"audit.v05.runner.arms", "audit.v06.confirm.seal", "audit.v06.plasmode.banks", "audit.v06.sealed_labels"} <= found)
        self.assertFalse({"audit.v05.runnerx", "audit.v06.confirm.sealing", "audit.v06.confirm.access"} & found)

    def test_a_forbidden_module_loaded_in_the_process_is_listed_in_the_result(self):
        # run() in this process: sys.modules here holds other tests' modules, so the check is exercised with an injected module and the lock stopped early
        with mock.patch.dict(sys.modules, {"audit.v06.plasmode.banks": object()}):
            result = DRY.run(Path(__file__), ROOT, LOCK.TAG, None)
        self.assertEqual(result["stopped_at"], 1)  # no expected identity (None): the run ends at the lock
        self.assertIn("audit.v06.plasmode.banks", result["forbidden"])


class CommandTests(unittest.TestCase):
    """The command itself is never run in a test: with the production identity it would load the real study and build the 30 real development worlds, which needs the
    author's separate approval. Its wiring is checked with the dry run replaced by a stand-in."""

    def test_the_command_runs_the_dry_run_on_the_real_study_with_the_production_lock_parameters(self):
        seen = []

        def fake(study_file, checkout, tag, expected):
            seen.append((study_file, checkout, tag, expected))
            return {"steps": [(1, True, "ok")], "stopped_at": None, "forbidden": [], "streams": {}}

        with mock.patch.object(DRY, "run", fake), mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            code = DRY.main([])
        self.assertEqual(code, 0)
        self.assertEqual(seen, [(DRY.certify.study_path("h1"), DRY.certify.checkout_root(), "v0.5.1", LOCK.EXPECTED_TAG_IDENTITY)])
        self.assertEqual(DRY.certify.study_path("h1"), ROOT / "audit" / "v06" / "gate" / "h1_study.py")
        self.assertIn("no HOLDS, no FAILS", out.getvalue())

    def test_a_stopped_run_gives_exit_status_3_and_prints_the_reason(self):
        stopped = {"steps": [(1, False, "the version lock refuses")], "stopped_at": 1, "forbidden": [], "streams": {}}
        with mock.patch.object(DRY, "run", return_value=stopped), mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            self.assertEqual(DRY.main([]), 3)
        self.assertIn("step 1: STOPPED: the version lock refuses", out.getvalue())


if __name__ == "__main__":
    unittest.main()
