"""Part 3c-2 B (B-K3, B-K6; PREREG_v0.6 section 8 steps 11 to 13): the run package with the files of the post-run recomputation.

A successful run package (outcomes 2, 3, 4) holds `RESULTS.json` and `F3_INPUTS/...`, all listed in the run manifest; a failure package and an invalid run (outcome
1) never hold them; an exception while they are built is a crash (exit status 8) that gives a failure package with none of them; `reproduce` builds them again
and the manifest is byte-identical. The runner is a fake that returns the shared fixture results (real development worlds, synthetic labels; see
`test_v06_prr_b_results`) after the callbacks the real runner makes; the chain, the seal and the labels are not involved, so no repository state, salt or truth
is touched. The synthetic repository is a temporary folder."""

import dataclasses
import hashlib
import json
import os
import shutil
import stat
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from audit.v06.confirm import f3_inputs as F3
from audit.v06.confirm import package as PKG
from audit.v06.confirm import primary as P
from audit.v06.confirm import results as RES
from audit.v06.confirm import run_v06 as RUN
from audit.v06.confirm import runlog as RUNLOG
from audit.v06.confirm.failure import Failure
from tests.test_v06_prr_b_results import CRIT_LOW, FixtureSeeds, prr_fixtures

RECEIVED = "2026-12-08T10:00:00Z"
ENV = {**{k: "x" for k in RUN.ENVIRONMENT_FIELDS}, "simd_dispatch": [], "cpu_features": {},
       "runtime_environment": {"variables": {n: None for n in RUN.RUNTIME_VARIABLES}, "openblas_corename": "c", "openblas_config": "c", "openblas_num_threads": 1,
                               "openblas_parallel": 0}}
START = SimpleNamespace(core="c" * 64, salt_digest="d" * 64, freeze_commit="e" * 40, salt_commit="f" * 40, head="f" * 40, public_main="e" * 40, n_public_refs=1)


def rmtree_force(path):
    def onexc(function, p, exc):
        os.chmod(p, stat.S_IWRITE)
        function(p)

    shutil.rmtree(path, onexc=onexc)


def fake_runner(result, lines=("the report",)):
    """The callbacks of the real runner (start, seeds, one progress call per attempt), then the given result."""

    def runner(repo, *, entry, mode, hooks, n_required, max_attempts, crit, on_start, on_seeds, progress):
        on_start(START)
        on_seeds(FixtureSeeds())
        if result.attempts is not None:
            for a in result.attempts.attempts:
                progress(a.attempt, a.status, "", "")
        return SimpleNamespace(result=result, lines=tuple(lines))

    return runner


class PackageCase(unittest.TestCase):
    def setUp(self):
        self.fx = prr_fixtures()
        self.repo = Path(tempfile.mkdtemp(prefix="prr_repo_"))
        self.outside = Path(tempfile.mkdtemp(prefix="prr_out_"))
        self.addCleanup(rmtree_force, self.repo)
        self.addCleanup(rmtree_force, self.outside)
        self.log = RUNLOG.RunLog(self.repo / "run" / "v06" / "RUN_LOG.jsonl")

    def kw(self, **extra):
        return {"hooks": None, "n_required": 2, "max_attempts": 64, "crit": CRIT_LOW, "bytecode": (True, None), "versions": ((3, 14, 2), "2.4.1"),
                "python_path": ({}, [], None),
                "current_environment": lambda: ENV, "gitignore": lambda *a, **k: None, **extra}

    def run_test(self, result, **extra):
        return RUN.run_test(self.repo, log=self.log, runner=fake_runner(result), **self.kw(**extra))

    def listing(self, out):
        return sorted(p.relative_to(out.run_dir).as_posix() for p in out.run_dir.rglob("*") if p.is_file() and p.name not in ("RUN_MANIFEST.json", "RECEIPT.json"))

    def manifest(self, out):
        return json.loads((out.run_dir / "RUN_MANIFEST.json").read_text(encoding="utf-8"))

    def listed(self, out):
        return [e["path"] for e in self.manifest(out)["files"]]


F3_NAMES = ["F3_INPUTS/MANIFEST.json", "F3_INPUTS/RUN.json"] + [f"F3_INPUTS/attempt_{k:02d}.json" for k in range(5)]
BASE_NAMES = ["ENVIRONMENT.json", "REPORT.txt", "RUN_STATUS.json", "WORLDS.json"]


class SuccessfulPackageTests(PackageCase):
    def test_a_successful_run_package_holds_results_json_and_the_inputs_and_lists_them_in_the_manifest(self):
        res = self.fx.res[("o3", True)]
        out = self.run_test(res)
        self.assertEqual(out.exit_status, 0)
        expected = sorted(BASE_NAMES + ["RESULTS.json", "F3_INPUTS/BOOTSTRAP.json"] + F3_NAMES)
        self.assertEqual(self.listing(out), expected)
        self.assertEqual(self.listed(out), expected)  # every file is in the run manifest, sorted by path
        self.assertEqual(self.manifest(out)["package"], "run")
        self.assertEqual(PKG.verify_package(out.run_dir)[1], out.manifest_sha256)
        # the bytes on disk are what the builders return
        inputs = F3.build_inputs(res, FixtureSeeds(), CRIT_LOW, True)
        for path, data in inputs.items():
            self.assertEqual((out.run_dir / path).read_bytes(), data, path)
        digest = hashlib.sha256(inputs["F3_INPUTS/MANIFEST.json"]).hexdigest()
        results = json.loads((out.run_dir / "RESULTS.json").read_bytes().decode("utf-8"))
        self.assertEqual(results, RES.build_results(res, CRIT_LOW, digest))
        self.assertEqual(results["inputs_manifest_sha256"], digest)  # built after the inputs, with the digest of their manifest
        # the manifest of F3_INPUTS lists the others with the digests of the files in the package
        inner = json.loads((out.run_dir / "F3_INPUTS" / "MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(inner["files"]), sorted(p.split("/", 1)[1] for p in expected if p.startswith("F3_INPUTS/") and not p.endswith("/MANIFEST.json")))
        for name, sha in inner["files"].items():
            self.assertEqual(sha, hashlib.sha256((out.run_dir / "F3_INPUTS" / name).read_bytes()).hexdigest())
        self.assertEqual(self.manifest(out)["files"][0]["path"], "ENVIRONMENT.json")
        for p in out.run_dir.rglob("*"):
            if p.is_file():
                self.assertFalse(os.stat(p).st_mode & stat.S_IWRITE, p.name)  # read-only like every package file
        self.assertIn(b'"event":"written"', self.log.path.read_bytes())

    def test_outcome_2_has_no_bootstrap_file_and_outcome_4_has_it(self):
        out2 = self.run_test(self.fx.res[("o2", True)], n_required=3, max_attempts=5)
        self.assertEqual(out2.exit_status, 0)
        self.assertNotIn("F3_INPUTS/BOOTSTRAP.json", self.listing(out2))
        self.assertIn("RESULTS.json", self.listing(out2))
        self.assertEqual(json.loads((out2.run_dir / "RESULTS.json").read_text(encoding="utf-8"))["outcome"], "not_enough_eligible_worlds")

    def test_the_f6_result_is_carried_into_both_files(self):
        out = self.run_test(self.fx.res[("o4", False)], crit=1e9)
        self.assertEqual(out.exit_status, 0)
        self.assertFalse(json.loads((out.run_dir / "F3_INPUTS" / "RUN.json").read_text(encoding="utf-8"))["f6_ok"])
        results = json.loads((out.run_dir / "RESULTS.json").read_text(encoding="utf-8"))
        self.assertEqual((results["f6_ok"], results["h3"], results["outcome"]), (False, None, "not_supported"))

    def test_the_pinned_critical_value_is_used_when_the_command_is_given_none(self):
        res = self.fx.res[("o3", True)]
        with mock.patch.object(RUN.RESULTS, "build_results", wraps=RUN.RESULTS.build_results) as spy:
            self.run_test(dataclasses.replace(res, h1=dataclasses.replace(res.h1, crit=1.6991270265334948)), crit=None)
        self.assertEqual(spy.call_args.args[1], 1.6991270265334948)  # `h1.T_CRIT_29`, never a literal of this module


class FailurePackageTests(PackageCase):
    def test_an_invalid_run_has_no_results_and_no_inputs(self):
        invalid = P.invalid_result(self.fx.ar, Failure("F2", "attempt 2", 2, 1))
        out = RUN.run_test(self.repo, log=self.log, runner=fake_runner(invalid, ["No verdict: ..."]), **self.kw())
        self.assertEqual(out.exit_status, RUN.EXIT_INVALID)
        self.assertEqual(self.manifest(out)["package"], "failure")
        self.assertEqual(self.listing(out), sorted(BASE_NAMES + ["RUN_LOG.jsonl"]))  # neither RESULTS.json nor a file of F3_INPUTS/
        self.assertFalse((out.run_dir / "F3_INPUTS").exists())
        status = json.loads((out.run_dir / "RUN_STATUS.json").read_text(encoding="utf-8"))
        self.assertEqual((status["package"], status["failure"]["code"]), ("failure", "F2"))

    def test_a_building_exception_ends_in_the_failure_package_with_exit_status_8_and_no_partial_files(self):
        res = self.fx.res[("o3", True)]
        for target, exc in (("build_results", RES.PrrMismatch("a consistency mismatch")), ("build_inputs", F3.InputsRefused("a refused input"))):
            with self.subTest(target):
                repo = Path(tempfile.mkdtemp(prefix="prr_repo_"))
                self.addCleanup(rmtree_force, repo)
                log = RUNLOG.RunLog(repo / "run" / "v06" / "RUN_LOG.jsonl")
                module = RUN.RESULTS if target == "build_results" else RUN.F3
                with mock.patch.object(module, target, side_effect=exc):
                    out = RUN.run_test(repo, log=log, runner=fake_runner(res), **self.kw())
                self.assertEqual(out.exit_status, RUN.EXIT_CRASH)
                files = sorted(p.relative_to(out.run_dir).as_posix() for p in out.run_dir.rglob("*") if p.is_file() and p.name != "RUN_MANIFEST.json")
                self.assertEqual(files, sorted(BASE_NAMES + ["RUN_LOG.jsonl"]))  # no partial package: not a single new file
                status = json.loads((out.run_dir / "RUN_STATUS.json").read_text(encoding="utf-8"))
                self.assertEqual((status["package"], status["exit_status"], status["failure"]["code"]), ("failure", 8, f"CRASH_{type(exc).__name__}"))
                self.assertIsInstance(status["failure"]["location"], str)  # the location of the exception is recorded
                self.assertEqual(PKG.verify_package(out.run_dir)[1], out.manifest_sha256)
                self.assertEqual(json.loads((out.run_dir / "RUN_MANIFEST.json").read_text(encoding="utf-8"))["package"], "failure")
                # the attempt is preserved: no second `test` for this salt
                again = RUN.run_test(repo, log=log, runner=fake_runner(res), **self.kw())
                self.assertEqual(again.exit_status, RUN.EXIT_REFUSED)

    def test_a_consistency_mismatch_in_the_kept_values_is_a_crash_with_the_existing_failure_package(self):
        res = self.fx.res[("o3", True)]
        corrupt = dataclasses.replace(res, world_values=(res.world_values[0] + 1, res.world_values[1]))
        out = self.run_test(corrupt)
        self.assertEqual(out.exit_status, RUN.EXIT_CRASH)
        status = json.loads((out.run_dir / "RUN_STATUS.json").read_text(encoding="utf-8"))
        self.assertEqual(status["failure"]["code"], "CRASH_PrrMismatch")  # no new failure code: the code of any crash
        self.assertEqual(status["failure"]["stage"], "execution")
        self.assertEqual(self.listing(out), sorted(BASE_NAMES + ["RUN_LOG.jsonl"]))

    def test_an_interrupt_while_building_is_also_a_failure_package(self):
        with mock.patch.object(RUN.RESULTS, "build_results", side_effect=KeyboardInterrupt):
            out = self.run_test(self.fx.res[("o3", True)])
        self.assertEqual(out.exit_status, RUN.EXIT_INTERRUPT)
        self.assertEqual(self.listing(out), sorted(BASE_NAMES + ["RUN_LOG.jsonl"]))

    def test_a_failure_package_function_refuses_the_files(self):
        state = RUN._State(environment=ENV)
        with self.assertRaises(ValueError):
            RUN._package_files("failure", state, [], None, None, 8, 2, 64, b"", {"RESULTS.json": b"{}"})


class ReproduceTests(PackageCase):
    def receipt(self, out):
        log_bytes = (out.run_dir.parent / RUNLOG.LOG_NAME).read_bytes()
        PKG.write_receipt_files(out.run_dir, PKG.canonical_bytes({
            "manifest_sha256": out.manifest_sha256, "run_log_sha256": hashlib.sha256(log_bytes).hexdigest(), "run_log_byte_length": len(log_bytes),
            "received_by": "Independent session, task 7", "received_utc": RECEIVED}))

    def reproduce(self, result, **extra):
        repro = RUNLOG.RunLog(self.outside / "repro_log.jsonl")
        return RUN.run_reproduce(self.repo, log=repro, runner=fake_runner(result), is_tracked=lambda repo, rel: True,
                                 **{k: v for k, v in self.kw().items() if k not in ("hooks",)}, **extra)

    def test_reproduce_builds_the_new_files_again_and_the_package_is_byte_identical(self):
        res = self.fx.res[("o3", True)]
        out = self.run_test(res)
        self.assertEqual(out.exit_status, 0)
        recorded = {p: (out.run_dir / p).read_bytes() for p in self.listing(out)}
        self.receipt(out)
        again = self.reproduce(res)
        self.assertEqual((again.exit_status, again.lines[-1]), (0, "REPRODUCED: byte-identical"))
        self.assertEqual(again.manifest_sha256, out.manifest_sha256)
        self.assertEqual({p: (out.run_dir / p).read_bytes() for p in self.listing(out)}, recorded)  # nothing was written
        self.assertIn("RESULTS.json", recorded)
        self.assertIn("F3_INPUTS/BOOTSTRAP.json", recorded)

    def test_a_recomputation_whose_new_files_differ_is_not_reproduced(self):
        out = self.run_test(self.fx.res[("o3", True)])
        self.receipt(out)
        other = self.reproduce(self.fx.res[("o3", False)])  # F6 false: another RESULTS.json and RUN.json
        self.assertEqual((other.exit_status, other.lines[-1]), (RUN.EXIT_REPRO, "NOT REPRODUCED: the manifests differ"))

    def test_a_recomputation_that_cannot_build_the_files_is_not_reproduced(self):
        res = self.fx.res[("o3", True)]
        out = self.run_test(res)
        self.receipt(out)
        corrupt = dataclasses.replace(res, world_values=(res.world_values[0] + 1, res.world_values[1]))
        other = self.reproduce(corrupt)
        self.assertEqual(other.exit_status, RUN.EXIT_REPRO)
        self.assertIn("NOT REPRODUCED", other.lines[-1])
        self.assertIn("PrrMismatch", other.lines[-1])


if __name__ == "__main__":
    unittest.main()
