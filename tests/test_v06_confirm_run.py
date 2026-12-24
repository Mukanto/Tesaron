"""A56, A57, A60 (PREREG_v0.6 section 8 steps 10.7, 11, 12, 14; Appendix A.7): the commands of the confirmatory runner, with a scripted fake runner
(no git, no world, no truth): the run log, the package and the canonical manifest, the failure package, the started marker, the receipt, `report`,
`reproduce`, the version lock and the development mode. Synthetic fixtures only; every expected value is written by hand or comes from an
external tool (`sha256sum` of the file contents below)."""

import ast
import contextlib
import hashlib
import io
import json
import os
import stat
import subprocess
import sys
import sysconfig
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

from audit import run_v02
from audit.v06.confirm import attempts as AT
from audit.v06.confirm import dev_v06 as DEV
from audit.v06.confirm import package as PKG
from audit.v06.confirm import run_v06 as RUN
from audit.v06.confirm import runlog as RUNLOG
from audit.v06.confirm import salt as SALT
from audit.v06.confirm import seeds as SEEDS
from audit.v06.confirm.failure import Failure
from audit.v06.allowlist import OutputRefused
from tesaron.worlds import WorldGenerationError

ROOT = Path(__file__).resolve().parent.parent


def setUpModule():
    """Part 3c-2 B: a successful run package gains the files of the post-run recomputation (`RUN._prr_files`), which are built from the real world records of the
    run. The scripted fake runner of this module returns hand-built results that carry no such records (no inputs, no labels of a vocabulary), so here the
    builder returns no file; the real builder is tested in `tests/test_v06_prr_b_package.py` on real development worlds."""
    patcher = mock.patch.object(RUN, "_prr_files", lambda result, table, crit: {})
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)


def real_repo_state():
    """What a confirmatory command would have left in the REAL repository: the run log, a run directory, the reproduce folder."""
    return (ROOT / "run/v06/RUN_LOG.jsonl").exists(), sorted(p.name for p in (ROOT / "run/v06").glob("run-*")), (ROOT / "run_repro").exists()


REAL_STATE_AT_IMPORT = real_repo_state()
SALT_HEX, CORE = "ab" * 32, "cd" * 32
DIGEST = SALT.digest(SALT_HEX)
TABLE = SEEDS.SeedTable.from_salt(CORE, SALT_HEX)
INFO = SimpleNamespace(core=CORE, salt_digest=DIGEST, freeze_commit="1" * 40, salt_commit="2" * 40, head="3" * 40, public_main="4" * 40, n_public_refs=2)
W_HASH, E_HASH = "aa" * 32, "bb" * 32
VALID_LINES = ["H1 is supported: fake report line", "second line of the report"]


def valid_result(lines=None):
    return SimpleNamespace(result=SimpleNamespace(outcome="supported", failure=None), lines=list(lines or VALID_LINES))


def invalid_result(code="F1", stage="attempt 1", attempt=1, fold=2):
    failure = Failure(code, stage, attempt, fold)
    return SimpleNamespace(result=SimpleNamespace(outcome="invalid", failure=failure),
                           lines=[f"No verdict: the prespecified validity check {code} failed at {stage}.", "Run-validity status: invalid."])


def standard(on_start, on_seeds, progress):
    on_start(INFO)
    on_seeds(TABLE)
    progress(0, "generation_failed", "", "")
    progress(1, "eligible", W_HASH, E_HASH)
    progress(2, "ineligible", W_HASH, E_HASH)
    return valid_result()


def runner_for(script, seen=None):
    def runner(repo, *, entry, mode, hooks, n_required, max_attempts, crit, on_start, on_seeds, progress):
        if seen is not None:
            seen.append(mode)
        return script(on_start, on_seeds, progress)

    return runner


def tree(root):
    """Every file under `root` except the run log (the one thing written before the end)."""
    return {p.relative_to(root).as_posix(): p.stat().st_size for p in Path(root).rglob("*")
            if p.is_file() and p.relative_to(root).as_posix() != RUNLOG.LOG_REL}


def writable(path):
    return bool(stat.S_IMODE(os.stat(path).st_mode) & stat.S_IWRITE)


RECEIVER = "Independent session, task 42"
RECEIVED_UTC = "2026-12-08T10:00:00Z"


def record_bytes(run_dir, digest=None, by=RECEIVER, utc=RECEIVED_UTC):
    """The five-field receipt record of a run directory for the run log beside it AS IT IS now (PREREG 8.12, "The run log at receipt"): the manifest
    hash (recomputed unless given), the SHA-256 and byte length of the whole log, the receiver and the time. Test code standing in for the receiving process."""
    run_dir = Path(run_dir)
    data = (run_dir.parent / RUNLOG.LOG_NAME).read_bytes()
    return PKG.canonical_bytes({"manifest_sha256": PKG.recompute_manifest(run_dir)[2] if digest is None else digest, "run_log_sha256": PKG.sha256_hex(data),
                                "run_log_byte_length": len(data), "received_by": by, "received_utc": utc})


def receive(run_dir, by=RECEIVER, utc=RECEIVED_UTC):
    """The helper of the receiving process (`package.write_receipt_files`): RECEIPT.json and RECEIPT_RECORD.json for the package as it is."""
    return PKG.write_receipt_files(run_dir, record_bytes(run_dir, by=by, utc=utc))


def put_record(run_dir, raw=None, **kw):
    """The record file written directly (read-only again), replacing any: for the cases where the helper would refuse."""
    target = Path(run_dir).parent / PKG.RECORD_NAME
    if target.exists():
        os.chmod(target, stat.S_IWRITE)
        target.unlink()
    target.write_bytes(record_bytes(run_dir, **kw) if raw is None else raw)
    return target


class Case(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name) / "repo"
        self.repo.mkdir()
        (Path(self._tmp.name) / "outside").mkdir()
        self.repro_log = RUNLOG.RunLog(Path(self._tmp.name) / "outside" / "RUN_LOG.jsonl")  # the reproduce log: outside the repository (F3)
        self.log = RUNLOG.RunLog(RUNLOG.default_log_path(self.repo))  # run/v06/RUN_LOG.jsonl of the temporary repository, never the real one
        self.ignore_calls = []

    def put_salt(self, salt=SALT_HEX):
        (self.repo / "run/v06").mkdir(parents=True, exist_ok=True)
        (self.repo / "run/v06/SALT.json").write_text(json.dumps({"salt": salt}), encoding="utf-8")

    def go(self, script=standard, **kw):
        seen = kw.pop("seen", None)
        kw.setdefault("gitignore", lambda repo, freeze_commit, mode: self.ignore_calls.append((freeze_commit, mode)))  # the git check has its own tests
        kw.setdefault("bytecode", (True, None))  # `py -B` and no cache prefix, injected: the tests need not run with -B
        kw.setdefault("python_path", ({}, [], None))  # no variable, no user site folder: the machine of the tests is not asked
        return RUN.run_test(self.repo, log=self.log, runner=runner_for(script, seen), **kw)

    def repro(self, runner=None, **kw):
        """`reproduce` with the git-dependent pieces injected (the real ones are tested on git repositories); its own log is the default one."""
        kw.setdefault("gitignore", lambda repo, freeze_commit, mode: self.ignore_calls.append((freeze_commit, mode)))
        kw.setdefault("is_tracked", lambda repo, rel: True)
        kw.setdefault("bytecode", (True, None))
        kw.setdefault("python_path", ({}, [], None))
        kw.setdefault("log", self.repro_log)
        return RUN.run_reproduce(self.repo, runner=runner, **kw)

    def repro_events(self):
        return self.repro_log.events()

    def run_dir(self):
        return self.repo / "run/v06" / PKG.run_dir_name(DIGEST)

    def events(self):
        return self.log.events()


# ======================================================================================================== the canonical manifest
class ManifestTests(unittest.TestCase):
    FILES = {"b.txt": b"hello\n", "a.txt": b"a\n"}  # in the wrong order on purpose; sha256sum: 5891b5b5... and 87428fc5...
    EXPECTED = """{
  "checks": [
    {
      "name": "versions",
      "passed": true
    }
  ],
  "code_commit": "1111111111111111111111111111111111111111",
  "configuration": {
    "n_required": 30,
    "note": "é"
  },
  "core_sha256": "cdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcdcd",
  "files": [
    {
      "bytes": 2,
      "path": "a.txt",
      "sha256": "87428fc522803d31065e7bce3cf03fe475096631e5e07bbd7a0fde60c4cf25c7"
    },
    {
      "bytes": 6,
      "path": "b.txt",
      "sha256": "5891b5b522d5df086d0ff0b110fbd9d21bb4fc7163af34d08286a2e846f6be03"
    }
  ],
  "package": "run",
  "salt_commit": "2222222222222222222222222222222222222222",
  "salt_digest": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
  "schema": "tesaron-v06-run-manifest/1",
  "seed_table": [
    {
      "index": 0,
      "k": 0,
      "role": "world",
      "seed": 2000000007
    },
    {
      "index": 3,
      "k": 1,
      "role": "perm",
      "seed": 2999999999
    }
  ]
}
"""

    def build(self, files=None, **kw):
        args = dict(code_commit="1" * 40, salt_commit="2" * 40, core="cd" * 32, salt_digest="dd" * 32,
                    seed_table=[SEEDS.SeedRecord("world", 0, 0, 2000000007), SEEDS.SeedRecord("perm", 3, 1, 2999999999)],
                    configuration={"note": "é", "n_required": 30}, checks=[{"passed": True, "name": "versions"}])
        args.update(kw)
        return PKG.build_manifest("run", self.FILES if files is None else files, **args)

    def test_the_canonical_form_is_pinned_against_a_hand_written_file(self):
        got = self.build()
        self.assertEqual(got, self.EXPECTED.encode("utf-8"))  # sorted keys, two spaces, LF, UTF-8 without escapes, one final line feed
        self.assertNotIn(b"\r", got)
        self.assertEqual([e["path"] for e in json.loads(got)["files"]], ["a.txt", "b.txt"])  # entries sorted by path
        self.assertEqual(hashlib.sha256(b"a\n").hexdigest(), "87428fc522803d31065e7bce3cf03fe475096631e5e07bbd7a0fde60c4cf25c7")

    def test_a_changed_byte_in_any_listed_file_changes_the_manifest_hash(self):
        base = PKG.sha256_hex(self.build())
        for name in self.FILES:
            changed = dict(self.FILES)
            changed[name] = bytes([changed[name][0] ^ 1]) + changed[name][1:]
            self.assertNotEqual(PKG.sha256_hex(self.build(changed)), base, name)
        extra = dict(self.FILES, **{"c.txt": b""})  # a further listed file changes it too
        self.assertNotEqual(PKG.sha256_hex(self.build(extra)), base)

    def test_every_other_field_is_in_the_hash(self):
        base = PKG.sha256_hex(self.build())
        for change in ({"code_commit": "3" * 40}, {"salt_commit": "3" * 40}, {"core": "ce" * 32}, {"salt_digest": "de" * 32},
                       {"seed_table": [SEEDS.SeedRecord("world", 0, 0, 2000000008)]}, {"configuration": {"note": "é", "n_required": 31}},
                       {"checks": [{"passed": False, "name": "versions"}]}):
            self.assertNotEqual(PKG.sha256_hex(self.build(**change)), base, change)

    def test_the_manifest_is_not_listed_in_itself_and_a_listed_name_is_checked(self):
        for bad in ("RUN_MANIFEST.json", "RECEIPT.json", "../x", "/x", "a\\b", ""):
            with self.assertRaises(ValueError):
                self.build({bad: b"x"})
        with self.assertRaises(TypeError):
            self.build({"a.txt": "text"})

    def test_a_failure_package_without_seeds_has_a_null_seed_table(self):
        self.assertIsNone(json.loads(self.build(seed_table=None))["seed_table"])


# ======================================================================================================== the run log
class RunLogTests(Case):
    def test_it_is_append_only_and_every_event_is_validated_against_the_allowlist(self):
        self.log.append({"event": "check", "check": "versions", "passed": True, "mode": "test"})
        first = self.log.path.read_bytes()
        self.log.append({"event": "attempt", "attempt": 0, "status": "eligible"})
        self.assertTrue(self.log.path.read_bytes().startswith(first))  # earlier bytes never change
        self.assertEqual([e["seq"] for e in self.events()], [1, 2])
        for bad in ({"event": "attempt", "attempt": 0, "status": "eligible", "auc": 0.7}, {"event": "check", "check": "x", "t": 1.0},
                    {"event": "failure", "code": "label_count", "p": 0.01}):
            with self.assertRaises(OutputRefused):  # an injected result key is refused
                self.log.append(bad)
        with self.assertRaises(RUNLOG.RunLogError):
            self.log.append({"event": "a_result", "attempt": 1})
        with self.assertRaises(RUNLOG.RunLogError):
            self.log.append({"event": "check", "seq": 7})
        self.assertEqual(len(self.events()), 2)  # a refused event is not written

    def test_a_corrupt_line_is_an_error_never_skipped(self):
        self.log.append({"event": "check", "check": "versions", "passed": True, "mode": "test"})
        with open(self.log.path, "ab") as fh:
            fh.write(b"not json\n")
        with self.assertRaises(RUNLOG.RunLogError):
            self.log.events()
        with self.assertRaises(RUNLOG.RunLogError):
            self.log.started(DIGEST)

    def test_started_is_keyed_by_the_salt_digest(self):
        self.assertFalse(self.log.started(DIGEST))
        self.log.append({"event": "started", "mode": "test", "salt_digest": "ee" * 32})
        self.assertFalse(self.log.started(DIGEST))
        self.log.append({"event": "started", "mode": "test", "salt_digest": DIGEST})
        self.assertTrue(self.log.started(DIGEST))

    def test_the_log_of_a_run_holds_structural_events_only(self):
        self.go()
        text = self.log.path.read_text(encoding="utf-8")
        for word in ("auc", "supported", "H1", "mean", "t_stat", "p_value", "correct"):
            self.assertNotIn(word, text.lower() if word != "H1" else text)
        for ev in self.events():
            self.assertLessEqual(set(ev), RUNLOG.LOG_KEYS)
            self.assertIn(ev["event"], RUNLOG.EVENTS)
        self.assertEqual([e["status"] for e in self.events() if e["event"] == "attempt"], ["generation_failed", "eligible", "ineligible"])

    def test_the_default_location_is_the_git_ignored_log_in_the_working_tree(self):
        self.assertEqual(RUNLOG.default_log_path(Path("somewhere")), Path("somewhere") / "run" / "v06" / "RUN_LOG.jsonl")  # 3a-1: no git call
        self.assertEqual(RUNLOG.LOG_REL, "run/v06/RUN_LOG.jsonl")


# ======================================================================================================== test: the start, the package, the failure package
class StartAndPackageTests(Case):
    def test_a_complete_run_writes_the_package_once_at_the_end_and_prints_only_paths_and_the_digest(self):
        self.put_salt()
        before = tree(self.repo)
        order = []
        real_write = PKG.write_package

        def spy(run_dir, files, manifest, **kw):
            order.append(("write", sorted(tree(self.repo))))
            return real_write(run_dir, files, manifest, **kw)

        def script(on_start, on_seeds, progress):
            on_start(INFO)
            on_seeds(TABLE)
            for i, status in enumerate(("generation_failed", "eligible", "ineligible", "eligible")):
                progress(i, status, "" if i == 0 else W_HASH, "" if i == 0 else E_HASH)
                self.assertEqual(tree(self.repo), before)  # nothing but the log is written during the run (the log is outside the tree here)
            order.append(("returned",))
            return valid_result()

        with mock.patch.object(RUN.PKG, "write_package", spy):
            out = self.go(script)
        self.assertEqual([o[0] for o in order], ["returned", "write"])  # the writer is called once, after the runner returned
        self.assertEqual(out.exit_status, 0)
        d = self.run_dir()
        self.assertEqual(sorted(p.name for p in d.iterdir()), ["ENVIRONMENT.json", "REPORT.txt", "RUN_MANIFEST.json", "RUN_STATUS.json", "WORLDS.json"])
        # what the command prints: the paths, then the manifest line with its SHA-256, nothing else
        digest = hashlib.sha256((d / "RUN_MANIFEST.json").read_bytes()).hexdigest()
        self.assertEqual(out.lines, [str(d / n) for n in ("ENVIRONMENT.json", "REPORT.txt", "RUN_STATUS.json", "WORLDS.json")]
                         + [f"{d / 'RUN_MANIFEST.json'}  sha256 {digest}"])
        self.assertEqual(out.manifest_sha256, digest)
        for line in out.lines:
            self.assertNotIn("supported", line)
        self.assertTrue(all(not writable(p) for p in d.iterdir()))  # read-only

    def test_the_package_holds_the_report_the_counters_the_seeds_the_hashes_and_the_platform(self):
        out = self.go()
        d = out.run_dir
        self.assertEqual((d / "REPORT.txt").read_bytes(), ("\n".join(VALID_LINES) + "\n").encode("utf-8"))
        status = json.loads((d / "RUN_STATUS.json").read_text(encoding="utf-8"))
        self.assertEqual(status["counters"], {"attempts": 3, "eligible": 1, "generation_failed": 1, "ineligible": 1, "invalid": 0, "run_invalid": 0})
        self.assertEqual((status["package"], status["outcome"], status["exit_status"], status["failure"]), ("run", "supported", 0, None))
        worlds = json.loads((d / "WORLDS.json").read_text(encoding="utf-8"))
        self.assertEqual([w["status"] for w in worlds], ["generation_failed", "eligible", "ineligible"])
        self.assertEqual(worlds[1], {"attempt": 1, "encoding_sha256": E_HASH, "encoding_seed": TABLE.encoding(1), "split_seed": TABLE.split(1),
                                     "status": "eligible", "world_sha256": W_HASH, "world_seed": TABLE.world(1)})
        self.assertIsNone(worlds[0]["world_sha256"])
        env = json.loads((d / "ENVIRONMENT.json").read_text(encoding="utf-8"))
        self.assertEqual((env["python"], env["numpy"]), ("3.14.2", "2.4.1"))
        self.assertEqual(env, RUN.environment())
        self.assertEqual(sorted(env), sorted(RUN.ENVIRONMENT_KEYS))  # the eleven fields and runtime_environment
        manifest = json.loads((d / "RUN_MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual((manifest["code_commit"], manifest["salt_commit"], manifest["core_sha256"], manifest["salt_digest"]),
                         (INFO.freeze_commit, INFO.salt_commit, CORE, DIGEST))
        self.assertEqual(len(manifest["seed_table"]), 1473)
        first = int.from_bytes(hashlib.sha256(f"{CORE}|{SALT_HEX}|world|0".encode()).digest()[:8], "big") % 10**9 + 2 * 10**9  # by hand: k = 0
        self.assertEqual(manifest["seed_table"][0], {"index": 0, "k": 0, "role": "world", "seed": first})
        self.assertEqual([e["path"] for e in manifest["files"]], ["ENVIRONMENT.json", "REPORT.txt", "RUN_STATUS.json", "WORLDS.json"])
        self.assertNotIn(SALT_HEX, json.dumps(manifest))  # the digest, never the salt
        self.assertEqual(PKG.verify_package(d)[1], out.manifest_sha256)

    def test_the_start_is_recorded_before_the_seeds_and_the_checks_before_the_start(self):
        order = []

        def script(on_start, on_seeds, progress):
            on_start(INFO)
            order.append(("after start", [e["event"] for e in self.events()]))
            on_seeds(TABLE)
            return valid_result()

        self.go(script)
        self.assertEqual(order, [("after start", ["check"] * 6 + ["started"])])  # module path, versions, bytecode, environment, chain, salt pre-check, start
        self.assertEqual([e.get("check") for e in self.events()[:6]], ["python_path", "versions", "bytecode", "environment", "chain", "salt_precheck"])
        self.assertEqual(self.events()[6]["salt_digest"], DIGEST)
        chain = {k: v for k, v in self.events()[4].items() if k not in ("seq", "utc")}  # 2026-12-23: the chain line says what the check saw
        self.assertEqual(chain, {"event": "check", "check": "chain", "passed": True, "mode": "test", "head": "3" * 40, "public_main": "4" * 40,
                                 "n_public_refs": 2})

    def test_a_failure_after_the_start_leaves_a_read_only_failure_package_and_a_second_test_refuses(self):
        self.put_salt()  # SALT.json readable: the second test is refused before the runner (and so before any chain check) is called

        def script(on_start, on_seeds, progress):
            on_start(INFO)
            on_seeds(TABLE)
            progress(0, "eligible", W_HASH, E_HASH)
            progress(1, "run_invalid", W_HASH, E_HASH)
            return invalid_result("F1", "attempt 1", 1, 2)

        out = self.go(script)
        self.assertEqual(out.exit_status, RUN.EXIT_INVALID)
        d = self.run_dir()
        self.assertEqual(sorted(p.name for p in d.iterdir()),
                         ["ENVIRONMENT.json", "REPORT.txt", "RUN_LOG.jsonl", "RUN_MANIFEST.json", "RUN_STATUS.json", "WORLDS.json"])
        self.assertTrue(all(not writable(p) for p in d.iterdir()))
        status = json.loads((d / "RUN_STATUS.json").read_text(encoding="utf-8"))
        self.assertEqual((status["package"], status["exit_status"], status["outcome"]), ("failure", 5, None))
        self.assertEqual(status["failure"], {"attempt": 1, "code": "F1", "fold": 2, "location": None, "stage": "attempt 1"})
        self.assertEqual(status["counters"]["attempts"], 2)
        self.assertIn("No verdict: the prespecified validity check F1 failed at attempt 1.", (d / "REPORT.txt").read_text(encoding="utf-8"))
        manifest = json.loads((d / "RUN_MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["package"], "failure")
        self.assertIn("RUN_LOG.jsonl", [e["path"] for e in manifest["files"]])  # the failure package keeps the run log
        entry = next(e for e in manifest["files"] if e["path"] == "RUN_LOG.jsonl")  # listed with its hash and size (3a-1, item 6)
        copy = (d / "RUN_LOG.jsonl").read_bytes()
        self.assertEqual((entry["sha256"], entry["bytes"]), (PKG.sha256_hex(copy), len(copy)))
        self.assertTrue(self.log.path.read_bytes().startswith(copy))  # a snapshot of the log, which stays where it is
        self.assertEqual(out.lines[-1].split("  sha256 ")[1], PKG.sha256_hex((d / "RUN_MANIFEST.json").read_bytes()))
        # nothing continues, restarts or retries it
        called = []
        again = self.go(marker_script(called))
        self.assertEqual((again.exit_status, called), (3, []))
        self.assertTrue(any("RUN_STARTED" in line for line in again.lines))
        self.assertEqual(sorted(p.name for p in d.iterdir()), sorted(["ENVIRONMENT.json", "REPORT.txt", "RUN_LOG.jsonl", "RUN_MANIFEST.json",
                                                                       "RUN_STATUS.json", "WORLDS.json"]))  # the package is untouched

    def test_a_crash_after_the_start_leaves_a_failure_package_without_the_message(self):
        def script(on_start, on_seeds, progress):
            on_start(INFO)
            on_seeds(TABLE)
            progress(0, "eligible", W_HASH, E_HASH)
            raise ValueError("secret 0.8312 mean AUC")

        out = self.go(script)
        self.assertEqual(out.exit_status, RUN.EXIT_CRASH)
        d = self.run_dir()
        status = json.loads((d / "RUN_STATUS.json").read_text(encoding="utf-8"))
        self.assertEqual((status["failure"]["code"], status["failure"]["stage"], status["exit_status"]), ("CRASH_ValueError", "execution", 8))
        self.assertTrue(status["failure"]["location"].startswith(f"{__name__}:script:"))  # module, function, line
        for p in d.iterdir():
            self.assertNotIn(b"secret", p.read_bytes(), p.name)
            self.assertNotIn(b"0.8312", p.read_bytes(), p.name)
        self.assertEqual(status["counters"]["attempts"], 1)
        self.assertEqual(self.go(marker_script([])).exit_status, 3)

    def test_a_keyboard_interrupt_after_the_start_leaves_a_failure_package(self):
        def script(on_start, on_seeds, progress):
            on_start(INFO)
            on_seeds(TABLE)
            progress(0, "eligible", W_HASH, E_HASH)
            raise KeyboardInterrupt

        out = self.go(script)
        self.assertEqual(out.exit_status, RUN.EXIT_INTERRUPT)
        status = json.loads((self.run_dir() / "RUN_STATUS.json").read_text(encoding="utf-8"))
        self.assertEqual((status["failure"]["code"], status["exit_status"]), ("INTERRUPT", 130))
        self.assertEqual(json.loads((self.run_dir() / "RUN_MANIFEST.json").read_text(encoding="utf-8"))["package"], "failure")
        self.assertEqual(self.go(marker_script([])).exit_status, 3)  # and the interrupted attempt is never continued

    def test_an_interrupt_before_the_start_leaves_no_package_and_the_checks_may_be_repeated(self):
        def script(on_start, on_seeds, progress):
            raise KeyboardInterrupt

        out = self.go(script)
        self.assertEqual((out.exit_status, out.run_dir), (130, None))
        self.assertEqual(list((self.repo / "run/v06").glob("run-*")), [])
        self.assertEqual(self.events()[-1]["event"], "interrupted_before_start")
        self.assertEqual(self.go().exit_status, 0)  # not started: the run may go

    def test_a_started_marker_in_the_log_or_a_run_directory_refuses_with_or_without_a_salt_file(self):
        # (a) the marker is in the log only; SALT.json is readable, so the refusal comes before the chain check
        self.put_salt()
        self.log.append({"event": "started", "mode": "test", "salt_digest": DIGEST})
        called = []
        out = self.go(marker_script(called))
        self.assertEqual((out.exit_status, called), (3, []))
        # (b) a run directory of this salt, no log event, no SALT.json: the refusal comes from the verified digest inside the start callback
        self.setUp()
        self.run_dir().mkdir(parents=True)
        seen = []
        out = self.go(standard, seen=seen)
        self.assertEqual(out.exit_status, 3)
        self.assertTrue(any("RUN_STARTED" in line for line in out.lines))
        self.assertFalse(any(e["event"] == "started" for e in self.events()))  # the refused attempt records no start
        # (c) another salt's marker does not block this one
        self.setUp()
        self.log.append({"event": "started", "mode": "test", "salt_digest": "ee" * 32})
        self.assertEqual(self.go().exit_status, 0)

    def test_a_log_failure_after_the_start_still_leaves_the_failure_package(self):
        real = self.log.append

        def flaky(event):
            if event["event"] in ("attempt", "failure"):
                raise RUNLOG.RunLogError("the log is full")
            return real(event)

        self.log.append = flaky
        out = self.go()
        self.assertEqual(out.exit_status, RUN.EXIT_CRASH)
        status = json.loads((self.run_dir() / "RUN_STATUS.json").read_text(encoding="utf-8"))
        self.assertEqual((status["package"], status["failure"]["code"]), ("failure", "CRASH_RunLogError"))
        self.assertTrue((self.run_dir() / "RUN_LOG.jsonl").is_file())

    def test_the_log_keeps_the_failed_pre_run_checks_the_start_and_the_attempt_counters_in_order(self):
        """Condition 4 of the decision 3a-1: all three stay in the one append-only log, with consecutive sequence numbers."""
        self.go(lambda s, e, p: invalid_result("CHAIN_TREE_DIRTY", "chain", None, None))  # a failed pre-run check
        self.go(standard)  # then the run
        events = self.events()
        self.assertEqual([e["seq"] for e in events], list(range(1, len(events) + 1)))
        kinds = [e["event"] for e in events]
        self.assertEqual(kinds[:6], ["check"] * 5 + ["pre_run_failure"])  # module path, versions, bytecode and environment passed, the chain check failed
        self.assertEqual(kinds.count("started"), 1)
        self.assertLess(kinds.index("pre_run_failure"), kinds.index("started"))
        attempts = [(e["attempt"], e["status"]) for e in events if e["event"] == "attempt"]
        self.assertEqual(attempts, [(0, "generation_failed"), (1, "eligible"), (2, "ineligible")])
        self.assertGreater(kinds.index("written"), kinds.index("started"))

    def test_a_package_that_cannot_be_written_is_reported_and_logged(self):
        with mock.patch.object(RUN.PKG, "write_package", side_effect=OSError("disk")):
            out = self.go()
        self.assertEqual((out.exit_status, out.lines), (RUN.EXIT_CRASH, []))
        self.assertEqual(self.events()[-1]["code"], "PACKAGE_WRITE")

    def test_an_unusable_run_log_means_nothing_starts(self):
        bad = self.log
        bad.path.parent.mkdir(parents=True)
        bad.path.write_bytes(b"garbage\n")
        called = []
        out = RUN.run_test(self.repo, log=bad, runner=runner_for_marker(called), bytecode=(True, None), python_path=({}, [], None))
        self.assertEqual((out.exit_status, called), (3, []))
        self.assertIn("No verdict: the prespecified validity check RUN_LOG failed at run log.", out.lines)  # this reason and no earlier check


def marker_script(called):
    def script(on_start, on_seeds, progress):
        called.append(1)
        return standard(on_start, on_seeds, progress)

    return script


def runner_for_marker(called):
    return runner_for(marker_script(called))


# ======================================================================================================== pre-run failures
class PreRunTests(Case):
    def test_a_failed_pre_run_check_prints_the_invalid_report_computes_nothing_is_logged_and_may_be_repeated(self):
        results = []

        def fails(on_start, on_seeds, progress):  # the chain check failed: the runner returns without calling any callback
            return invalid_result("CHAIN_TREE_DIRTY", "chain", None, None)

        out = self.go(fails)
        self.assertEqual(out.exit_status, 3)
        self.assertIsNone(out.run_dir)
        self.assertEqual(list((self.repo / "run/v06").glob("run-*")), [])  # nothing written but the log
        text = "\n".join(out.lines)
        self.assertIn("No verdict: the prespecified validity check CHAIN_TREE_DIRTY failed at chain.", text)
        for counter in ("Attempts made", "Generation failures", "Validity rejections", "Ineligible worlds", "Eligible worlds"):
            self.assertIn(f"{counter}: not yet evaluated.", text)
        self.assertEqual(out.lines[-1], "Run-validity status: invalid.")
        kinds = [(e["event"], e.get("check"), e.get("passed")) for e in self.events()]
        self.assertIn(("check", "chain", False), kinds)
        self.assertEqual(self.events()[-1]["event"], "pre_run_failure")
        self.assertEqual(self.events()[-1]["code"], "CHAIN_TREE_DIRTY")
        self.assertFalse(any(e["event"] == "started" for e in self.events()))
        # the same freeze and salt, the state fixed: the checks run again and the run proceeds
        again = self.go(standard)
        self.assertEqual(again.exit_status, 0)
        self.assertTrue(self.run_dir().is_dir())
        self.assertEqual(len([e for e in self.events() if e["event"] == "pre_run_failure"]), 1)  # the earlier failure stays in the log

    def test_a_salt_precheck_failure_is_logged_with_its_stage(self):
        out = self.go(lambda s, e, p: invalid_result("SALT_METHOD", "salt pre-check", None, None))
        self.assertEqual(out.exit_status, 3)
        self.assertIn(("check", "salt_pre_check", False), [(e["event"], e.get("check"), e.get("passed")) for e in self.events()])


# ======================================================================================================== A60
class VersionTests(Case):
    def test_the_pinned_versions_are_those_of_the_text_and_of_the_frozen_runner(self):
        self.assertEqual((RUN.REQUIRED_PYTHON, RUN.REQUIRED_NUMPY), ((3, 14, 2), "2.4.1"))
        self.assertEqual((RUN.REQUIRED_PYTHON, RUN.REQUIRED_NUMPY), (run_v02.REQUIRED_PYTHON, run_v02.REQUIRED_NUMPY))
        self.assertIsNone(RUN.versions_problem())  # this interpreter is the pinned one

    def test_another_python_or_numpy_is_refused_by_injection_in_every_mode(self):
        for versions in (((3, 14, 3), None), ((3, 13, 5), None), (None, "2.4.2"), (None, "2.3.0")):
            self.assertIsNotNone(RUN.versions_problem(*versions), versions)
            called = []
            out = self.go(marker_script(called), versions=versions)
            self.assertEqual((out.exit_status, called), (3, []))
            self.assertTrue(any("VERSIONS" in line for line in out.lines))
            self.assertEqual(list((self.repo / "run/v06").glob("run-*")), [])
            self.assertEqual(self.events()[-1]["code"], "VERSIONS")
            out = self.repro(runner=runner_for_marker(called), versions=versions)
            self.assertEqual((out.exit_status, called), (3, []))
            out = RUN.run_dev(1, versions=versions, hooks=None)
            self.assertEqual(out.exit_status, 3)
            self.assertIn("needs Python 3.14.2 and NumPy 2.4.1", out.messages[0])
        with mock.patch.object(sys, "version_info", (3, 14, 1, "final", 0)):
            self.assertIsNotNone(RUN.versions_problem())
        with mock.patch.object(np, "__version__", "2.4.0"):
            self.assertIsNotNone(RUN.versions_problem())


class BytecodeTests(Case):
    """PREREG 8.10.5, "Ignored paths", bytecode: `test` and `reproduce` need `sys.dont_write_bytecode` true and `sys.pycache_prefix` unset."""

    BAD = ((False, None), (True, "somewhere"), (False, "somewhere"), (None, None), (1, None), (True, ""), (False, ""))

    def test_the_problem_function_by_injection(self):
        self.assertIsNone(RUN.bytecode_problem(True, None))
        for dont, prefix in self.BAD:
            self.assertIsNotNone(RUN.bytecode_problem(dont, prefix), (dont, prefix))
        with mock.patch.object(sys, "dont_write_bytecode", False):
            self.assertIsNotNone(RUN.bytecode_problem())
        with mock.patch.object(sys, "dont_write_bytecode", True), mock.patch.object(sys, "pycache_prefix", "x"):
            self.assertIsNotNone(RUN.bytecode_problem())
        with mock.patch.object(sys, "dont_write_bytecode", True), mock.patch.object(sys, "pycache_prefix", None):
            self.assertIsNone(RUN.bytecode_problem())

    def test_a_failed_bytecode_check_is_a_pre_run_failure_in_test_logged_with_no_start(self):
        for bad in self.BAD:
            called = []
            out = self.go(marker_script(called), bytecode=bad)
            self.assertEqual((out.exit_status, called), (3, []), bad)
            self.assertTrue(any("BYTECODE" in line for line in out.lines))
            self.assertIn("Attempts made: not yet evaluated.", out.lines)
            self.assertEqual(self.events()[-1]["code"], "BYTECODE")
            self.assertFalse(any(e["event"] == "started" for e in self.events()))
            self.assertEqual(list((self.repo / "run/v06").glob("run-*")), [])
        self.assertEqual(self.go(bytecode=(True, None)).exit_status, 0)  # repeatable under the same freeze and salt

    def test_the_same_check_stops_reproduce_before_any_recomputation(self):
        out = self.go()
        receive(out.run_dir)
        for bad in self.BAD:
            called = []
            res = self.repro(runner_for_marker(called), bytecode=bad)
            self.assertEqual((res.exit_status, called), (3, []), bad)
            self.assertTrue(any("BYTECODE" in line for line in res.lines))
            self.assertEqual(self.repro_events()[-1]["code"], "BYTECODE")
        self.assertEqual(self.repro(runner_for(standard)).exit_status, 0)

    def test_an_empty_cache_prefix_is_refused_because_the_condition_is_is_none(self):
        self.assertIsNotNone(RUN.bytecode_problem(True, ""))  # "" is not None
        self.assertIsNone(RUN.bytecode_problem(True, None))
        with mock.patch.object(sys, "dont_write_bytecode", True), mock.patch.object(sys, "pycache_prefix", ""):
            self.assertIsNotNone(RUN.bytecode_problem())
        called = []
        out = self.go(marker_script(called), bytecode=(True, ""))
        self.assertEqual((out.exit_status, called), (3, []))
        self.assertEqual(self.events()[-1]["code"], "BYTECODE")

    def test_the_documentation_states_that_b_does_not_stop_reading_existing_bytecode(self):
        doc = RUN.bytecode_problem.__doc__ + RUN.__doc__
        self.assertIn("does NOT stop existing `.pyc` files from being read", doc)
        self.assertIn("__pycache__", doc)

    def test_a_real_interpreter_with_and_without_the_b_flag(self):
        code = "import audit.v06.confirm.run_v06 as R; print(R.bytecode_problem())"
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")}
        with_b = subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, capture_output=True, text=True, env=env)
        without = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, env=env)
        self.assertEqual(with_b.stdout.strip(), "None")
        self.assertIn("needs bytecode writing disabled", without.stdout)

    def test_the_usage_line_of_the_command_names_the_b_flag(self):
        self.assertIn("py -B -s -m audit.v06.confirm.run_v06 test", RUN.__doc__)  # 2026-12-23: -s, no user site folder


# ======================================================================================================== report (3a-2)
def tamper(path):
    """Change one byte of a (read-only) package file."""
    os.chmod(path, stat.S_IREAD | stat.S_IWRITE)
    data = path.read_bytes()
    path.write_bytes(bytes([data[0] ^ 1]) + data[1:])


def report_main(d):
    """(exit status, stdout, stderr) of `main(["report", "--run-dir", d])`."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        status = RUN.main(["report", "--run-dir", str(d)])
    return status, out.getvalue(), err.getvalue()


def failure_script(on_start, on_seeds, progress):
    on_start(INFO)
    on_seeds(TABLE)
    progress(0, "eligible", W_HASH, E_HASH)
    return invalid_result("F2", "attempt 0", 0, None)


class ReportTests(Case):
    def finished(self, script=standard):
        out = self.go(script)
        put_record(out.run_dir, digest=out.manifest_sha256)  # the record exists from the start; RECEIPT.json is what a case adds or alters
        return out.run_dir, out.manifest_sha256

    def receipt(self, d, digest):
        receipt = PKG.write_receipt(d, digest, RECEIVER, RECEIVED_UTC)  # a receipt for `digest`, which a test may choose freely, and its record
        put_record(d, digest=digest)
        return receipt

    def put_receipt(self, d, raw):
        target = d / "RECEIPT.json"
        if target.exists():
            os.chmod(target, stat.S_IWRITE)
            target.unlink()
        target.write_bytes(raw)

    def assert_refused(self, d, message=None):
        status, out, err = report_main(d)
        self.assertEqual((status, out), (3, ""))  # no report output at all, a failing exit status
        self.assertTrue(err.startswith("refusing: "), err)
        if message:
            self.assertIn(message, err)

    def test_report_prints_the_report_with_a_matching_receipt_through_main(self):
        d, digest = self.finished()
        self.receipt(d, digest)
        status, out, err = report_main(d)
        self.assertEqual((status, out.splitlines(), err), (0, VALID_LINES, ""))
        self.assertEqual(RUN.run_report(self.repo).lines, VALID_LINES)  # the default run directory
        self.assertEqual(RUN.run_report(self.repo, run_dir=d).lines, VALID_LINES)

    def test_report_refuses_without_a_receipt(self):
        d, _ = self.finished()
        self.assert_refused(d, "receipt")

    def test_report_refuses_a_receipt_that_the_manifest_lists(self):
        d, _ = self.finished()
        doc = json.loads((d / "RUN_MANIFEST.json").read_text(encoding="utf-8"))
        receipt = PKG.canonical_bytes({"manifest_sha256": "0" * 64, "received_by": "Independent", "received_utc": "2026-12-08T10:00:00Z"})
        doc["files"].append({"bytes": len(receipt), "path": "RECEIPT.json", "sha256": PKG.sha256_hex(receipt)})
        doc["files"].sort(key=lambda e: e["path"])
        os.chmod(d / "RUN_MANIFEST.json", stat.S_IREAD | stat.S_IWRITE)
        (d / "RUN_MANIFEST.json").write_bytes(PKG.canonical_bytes(doc))
        self.put_receipt(d, receipt)
        self.assert_refused(d, "lists the receipt")

    def test_report_refuses_a_receipt_with_a_missing_or_an_additional_field(self):
        d, digest = self.finished()
        good = {"manifest_sha256": digest, "received_by": "Independent session, task 42", "received_utc": "2026-12-08T10:00:00Z"}
        for name in good:  # a missing field, one at a time
            self.put_receipt(d, PKG.canonical_bytes({k: v for k, v in good.items() if k != name}))
            self.assert_refused(d, "exactly")
        self.put_receipt(d, PKG.canonical_bytes({**good, "note": "x"}))  # an additional field
        self.assert_refused(d, "exactly")
        self.put_receipt(d, PKG.canonical_bytes(good))  # control: the good one passes
        self.assertEqual(report_main(d)[0], 0)

    def test_report_refuses_a_receipt_with_a_duplicated_key_or_a_non_canonical_form(self):
        d, digest = self.finished()
        good = PKG.canonical_bytes({"manifest_sha256": digest, "received_by": RECEIVER, "received_utc": RECEIVED_UTC})
        duplicated = good.replace(b"{\n", b'{\n  "received_by": "someone else",\n', 1)  # the later value wins in json.loads: the fields look right
        self.assertEqual(len(json.loads(duplicated)), 3)
        self.put_receipt(d, duplicated)
        self.assert_refused(d, "canonical")
        self.put_receipt(d, good.replace(b'": "', b'":  "', 1))  # a different spacing
        self.assert_refused(d, "canonical")
        self.put_receipt(d, good.rstrip(b"\n"))  # no final line feed
        self.assert_refused(d, "canonical")
        self.put_receipt(d, good.replace(b"\n", b"\r\n"))
        self.assert_refused(d, "canonical")
        self.put_receipt(d, good)
        self.assertEqual(report_main(d)[0], 0)

    def test_report_refuses_a_wrong_or_malformed_digest_or_time(self):
        d, digest = self.finished()
        base = {"manifest_sha256": digest, "received_by": "Independent", "received_utc": "2026-12-08T10:00:00Z"}
        for change in ({"manifest_sha256": "0" * 64}, {"manifest_sha256": digest.upper()}, {"manifest_sha256": digest[:-1]},
                       {"received_utc": "8 December"}, {"received_by": "  "}, {"manifest_sha256": 7}):
            self.put_receipt(d, PKG.canonical_bytes({**base, **change}))
            self.assert_refused(d)
        self.put_receipt(d, b"not json")
        self.assert_refused(d)

    def test_report_refuses_a_single_changed_byte_in_every_package_file(self):
        for script, names in ((standard, ("REPORT.txt", "RUN_STATUS.json", "WORLDS.json", "ENVIRONMENT.json")),
                              (failure_script, ("REPORT.txt", "RUN_STATUS.json", "WORLDS.json", "ENVIRONMENT.json", "RUN_LOG.jsonl"))):
            for name in names:
                self.setUp()
                d, digest = self.finished(script)
                self.receipt(d, digest)
                self.assertEqual(report_main(d)[0], 0, name)
                tamper(d / name)
                self.assert_refused(d, name)

    def test_report_refuses_an_unlisted_extra_file_and_a_deleted_listed_file(self):
        d, digest = self.finished()
        self.receipt(d, digest)
        (d / "EXTRA.txt").write_bytes(b"x")
        self.assert_refused(d, "EXTRA.txt")
        (d / "EXTRA.txt").unlink()
        (d / "sub").mkdir()
        (d / "sub" / "deep.txt").write_bytes(b"x")  # in a subdirectory too
        self.assert_refused(d, "deep.txt")
        (d / "sub" / "deep.txt").unlink()
        (d / "sub").rmdir()
        self.assertEqual(report_main(d)[0], 0)
        os.chmod(d / "WORLDS.json", stat.S_IWRITE)
        (d / "WORLDS.json").unlink()
        self.assert_refused(d, "WORLDS.json")

    def test_report_refuses_a_manifest_that_is_indented_again_or_otherwise_not_canonical(self):
        for form in ("reindented", "crlf", "no final newline", "unsorted keys", "compact"):
            self.setUp()
            d, digest = self.finished()
            manifest = d / "RUN_MANIFEST.json"
            doc = json.loads(manifest.read_text(encoding="utf-8"))
            raw = {"reindented": json.dumps(doc, sort_keys=True, indent=4, ensure_ascii=False).encode() + b"\n",
                   "crlf": manifest.read_bytes().replace(b"\n", b"\r\n"),
                   "no final newline": manifest.read_bytes().rstrip(b"\n"),
                   "unsorted keys": json.dumps(dict(reversed(list(doc.items()))), indent=2, ensure_ascii=False).encode() + b"\n",
                   "compact": json.dumps(doc, sort_keys=True, separators=(",", ":")).encode() + b"\n"}[form]
            os.chmod(manifest, stat.S_IREAD | stat.S_IWRITE)
            manifest.write_bytes(raw)
            self.receipt(d, PKG.sha256_hex(raw))  # even a receipt for the changed bytes does not help
            self.assert_refused(d, "canonical")

    def test_the_hash_is_recomputed_from_the_files_and_equals_the_recorded_manifest_and_the_receipt(self):
        d, digest = self.finished()
        doc, rebuilt, recomputed = PKG.recompute_manifest(d)
        self.assertEqual((rebuilt, recomputed), ((d / "RUN_MANIFEST.json").read_bytes(), digest))
        self.assertEqual(doc, json.loads(rebuilt))
        # a manifest whose non-file fields were edited stays canonical and its file table honest: it is the receipt (a digest of the original) that refuses
        self.receipt(d, digest)
        os.chmod(d / "RUN_MANIFEST.json", stat.S_IREAD | stat.S_IWRITE)
        (d / "RUN_MANIFEST.json").write_bytes(PKG.canonical_bytes(dict(doc, salt_commit="9" * 40)))
        self.assert_refused(d, "receipt")

    def test_the_report_of_a_failure_package_is_printed_after_its_receipt_too(self):
        d, digest = self.finished(failure_script)
        self.assert_refused(d)
        self.receipt(d, digest)
        self.assertEqual(report_main(d)[1].splitlines()[0], "No verdict: the prespecified validity check F2 failed at attempt 0.")

    def test_two_run_directories_are_ambiguous_without_a_run_dir(self):
        d, digest = self.finished()
        (self.repo / "run/v06/run-0000000000000000").mkdir()
        out = RUN.run_report(self.repo)
        self.assertEqual((out.exit_status, out.lines), (3, []))
        self.assertIn("exactly one run directory", out.messages[0])

    def test_the_four_commands_are_unchanged_and_there_is_no_receipt_command(self):
        action = next(a for a in RUN.build_parser()._actions if a.dest == "mode")
        self.assertEqual(list(action.choices), ["test", "report", "reproduce", "dev"])
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                RUN.main(["receipt"])


# ======================================================================================================== reproduce
class ReproduceTests(Case):
    def finished(self, script=standard):
        out = self.go(script)
        receive(out.run_dir)
        return out.run_dir

    def published(self):
        return self.log.path.read_bytes()

    def test_an_identical_recomputation_reproduces_the_manifest_byte_for_byte_and_writes_no_run_log(self):
        d = self.finished()
        before, published = tree(self.repo), self.published()
        modes = []
        out = self.repro(runner_for(standard, modes))
        self.assertEqual((out.exit_status, modes), (0, ["reproduce"]))
        self.assertEqual(out.lines[-1], "REPRODUCED: byte-identical")
        self.assertEqual(tree(self.repo), before)  # nothing written inside the repository at all
        self.assertFalse((self.repo / "run_repro").exists())
        self.assertEqual(self.published(), published)  # the published log is only read
        recorded = PKG.sha256_hex((d / "RUN_MANIFEST.json").read_bytes())
        self.assertEqual(out.lines[0].split("  sha256 ")[1], recorded)
        self.assertEqual(out.lines[1].split("  sha256 ")[1], recorded)
        events = self.repro_events()
        self.assertEqual([e["event"] for e in events if e["event"] == "reproduce"], ["reproduce"])  # its own events: the log outside the repository
        self.assertTrue(self.repro_log.path.is_file() and self.repo not in self.repro_log.path.parents)
        self.assertEqual(self.ignore_calls[-1][1], "reproduce")  # GITIGNORE (i) and (ii) only

    def test_a_reproduce_log_inside_the_repository_or_without_a_folder_is_a_usage_error_and_nothing_is_written(self):
        """EXIT_USAGE, not EXIT_REFUSED: the path is an invalid argument checked before any state of the repository is looked at, so there is no log yet
        in which a refusal could be recorded; a refusal (3) is for a failed pre-run check, which is recorded."""
        self.finished()
        published, before = self.published(), tree(self.repo)
        called = []
        for bad in (self.log, RUNLOG.RunLog(self.repo / "RUN_LOG.jsonl"), RUNLOG.RunLog(self.repo / "sub" / "x.jsonl"),
                    RUNLOG.RunLog(self.repo.parent / "missing_folder" / "RUN_LOG.jsonl"), RUNLOG.RunLog(self.repo / ".." / "repo" / "z.jsonl")):
            out = RUN.run_reproduce(self.repo, log=bad, runner=runner_for_marker(called), is_tracked=lambda r, rel: True, bytecode=(True, None),
                                    python_path=({}, [], None))
            self.assertEqual((out.exit_status, called), (2, []), bad.path)
            self.assertTrue(out.messages[0].startswith("usage: "), out.messages)
            self.assertEqual((self.published(), tree(self.repo)), (published, before))
        out = RUN.run_reproduce(self.repo, runner=runner_for_marker(called), bytecode=(True, None), python_path=({}, [], None))  # no log at all
        self.assertEqual((out.exit_status, called), (2, []))
        self.assertTrue(out.messages[0].startswith("usage: "), out.messages)
        self.assertIsNone(RUN.repro_log_problem(self.repo, self.repro_log.path))

    def test_the_repro_log_option_is_for_reproduce_only_and_required_there(self):
        for argv in (["test", "--repro-log", "x.jsonl"], ["report", "--repro-log", "x.jsonl"], ["dev", "--repro-log", "x.jsonl"]):
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(RUN.main(argv), 2, argv)
        for argv in (["reproduce"], ["reproduce", "--repro-log", str(ROOT / "run" / "RUN_LOG.jsonl")],
                     ["reproduce", "--repro-log", str(ROOT / "nonexistent_folder_xyz" / "RUN_LOG.jsonl")]):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(RUN.main(argv), 2, argv)  # all refused before anything is read, in the real repository too
            self.assertIn("usage:", err.getvalue())
        self.assertEqual(real_repo_state(), REAL_STATE_AT_IMPORT)
        self.assertEqual([a.dest for a in RUN.build_parser()._actions if a.dest == "mode"], ["mode"])

    def test_a_different_recomputed_hash_is_not_reproduced(self):
        self.finished()

        def different(on_start, on_seeds, progress):
            on_start(INFO)
            on_seeds(TABLE)
            progress(0, "generation_failed", "", "")
            progress(1, "eligible", "cc" * 32, E_HASH)  # one world hash differs
            progress(2, "ineligible", W_HASH, E_HASH)
            return valid_result()

        out = self.repro(runner_for(different))
        self.assertEqual((out.exit_status, out.lines[-1]), (7, "NOT REPRODUCED: the manifests differ"))
        out = self.repro(runner_for(lambda s, e, p: standard(s, e, p) and valid_result(["another report"])))
        self.assertEqual((out.exit_status, out.lines[-1]), (7, "NOT REPRODUCED: the manifests differ"))

    def test_a_recomputation_that_is_not_a_valid_run_is_not_reproduced(self):
        self.finished()

        def fails(on_start, on_seeds, progress):
            on_start(INFO)
            on_seeds(TABLE)
            return invalid_result()

        out = self.repro(runner_for(fails))
        self.assertEqual(out.exit_status, 7)
        self.assertIn("NOT REPRODUCED", out.lines[-1])

    def test_a_pre_run_failure_of_the_reproduce_chain_is_a_refusal_for_example_the_salt_commit_not_public(self):
        self.finished()
        out = self.repro(runner_for(lambda s, e, p: invalid_result("CHAIN_SALT_NOT_PUBLIC", "chain", None, None)))
        self.assertEqual(out.exit_status, 3)
        self.assertTrue(any("CHAIN_SALT_NOT_PUBLIC" in line for line in out.lines))
        self.assertEqual(self.repro_events()[-1]["mode"], "reproduce")

    def test_the_recorded_package_must_verify_and_must_be_a_run_package(self):
        called = []
        d = self.finished()
        tamper(d / "REPORT.txt")
        out = self.repro(runner_for_marker(called))
        self.assertEqual((out.exit_status, called), (3, []))
        self.setUp()
        self.finished(failure_script)
        out = self.repro(runner_for_marker(called))
        self.assertEqual((out.exit_status, called), (3, []))
        self.assertIn("failure package", out.messages[0])

    def test_the_receipt_is_required_and_the_same_equalities_are_checked(self):
        called = []
        out = self.go()
        res = self.repro(runner_for_marker(called))  # no receipt at all
        self.assertEqual((res.exit_status, called), (3, []))
        self.assertIn("receipt", res.messages[0])
        digest = out.manifest_sha256
        good = PKG.canonical_bytes({"manifest_sha256": digest, "received_by": "I", "received_utc": "2026-12-08T10:00:00Z"})
        for raw in (PKG.canonical_bytes({"manifest_sha256": "0" * 64, "received_by": "I", "received_utc": "2026-12-08T10:00:00Z"}),
                    PKG.canonical_bytes({"manifest_sha256": digest, "received_by": "I"}), good.replace(b'": "', b'":  "', 1)):
            target = out.run_dir / "RECEIPT.json"
            if target.exists():
                os.chmod(target, stat.S_IWRITE)
                target.unlink()
            target.write_bytes(raw)
            res = self.repro(runner_for_marker(called))
            self.assertEqual((res.exit_status, called), (3, []))
        os.chmod(out.run_dir / "RECEIPT.json", stat.S_IREAD | stat.S_IWRITE)
        (out.run_dir / "RECEIPT.json").write_bytes(good)
        self.assertEqual(self.repro(runner_for_marker(called)).exit_status, 3)  # no record yet
        put_record(out.run_dir, by="I")
        self.assertEqual(self.repro(runner_for(standard)).exit_status, 0)

    def test_a_different_platform_is_refused_before_any_recomputation_naming_the_fields_and_both_values(self):
        self.finished()
        called = []

        def runner_that_must_not_run(repo, **kw):
            called.append(1)
            raise AssertionError("the runner was called")

        current = RUN.environment()

        def changed(field):
            value = current[field]
            if isinstance(value, dict):
                key = next(iter(value))
                return {**value, key: (not value[key]) if isinstance(value[key], bool) else str(value[key]) + "-other"}, f"{field}.{key}"
            return (["X"] if isinstance(value, list) else value + "-other"), field

        for field in RUN.ENVIRONMENT_FIELDS:
            new, path = changed(field)
            other = {**current, field: new}
            out = self.repro(runner_that_must_not_run, current_environment=lambda other=other: other)
            self.assertEqual((out.exit_status, called), (3, []), field)
            self.assertTrue(any("PLATFORM" in line for line in out.lines))
            self.assertTrue(any(m.startswith(f"  {path}: recorded ") for m in out.messages), (field, out.messages))
        # type-exact (N1): a tuple is not the recorded list, an int is not a string, an extra or a missing field differs
        flag = next(iter(current["cpu_features"]))
        for other in ({**current, "simd_dispatch": tuple(current["simd_dispatch"])}, {**current, "cpu_features": {**current["cpu_features"], flag: 1}},
                      {**current, "numpy": 241}, {**current, "extra": "x"}, {k: v for k, v in current.items() if k != "blas"},
                      {**current, "runtime_environment": {**current["runtime_environment"], "openblas_num_threads": "12"}}):
            out = self.repro(runner_that_must_not_run, current_environment=lambda other=other: other)
            self.assertEqual((out.exit_status, called), (3, []))
        self.assertEqual(self.repro_events()[-1]["code"], "PLATFORM")

    def test_the_order_is_package_and_receipt_then_platform_then_published_log(self):
        d = self.finished()
        called = []
        other = dict(RUN.environment(), blas="elsewhere 1")
        genuine = self.published()
        os.chmod(d / "RECEIPT.json", stat.S_IWRITE)  # a missing receipt is found before the platform difference
        (d / "RECEIPT.json").unlink()
        out = self.repro(runner_for_marker(called), current_environment=lambda: other)
        self.assertIn("receipt", out.messages[0])
        PKG.write_receipt(d, PKG.sha256_hex((d / "RUN_MANIFEST.json").read_bytes()), RECEIVER, RECEIVED_UTC)
        self.log.path.write_bytes(b"garbage" + chr(10).encode())  # a run log that differs from the record's prefix is found before the platform difference
        out = self.repro(runner_for_marker(called), current_environment=lambda: other)
        self.assertTrue(any("RECEIPT_RECORD" in line for line in out.lines))
        self.log.path.write_bytes(genuine)
        out = self.repro(runner_for_marker(called), current_environment=lambda: other)  # the record passes: now the platform difference
        self.assertTrue(any("PLATFORM" in line for line in out.lines))
        n = len(self.log.events())  # a well-formed addition after the prefix (a second start): the record passes, the published log does not
        self.log.path.write_bytes(genuine + json.dumps({"event": "started", "seq": n + 1, "salt_digest": DIGEST}, sort_keys=True).encode() + chr(10).encode())
        out = self.repro(runner_for_marker(called))
        self.assertTrue(any("RUN_LOG_PUBLISHED" in line for line in out.lines))
        self.assertEqual(called, [])

    def rewrite_log(self, events):
        """Write `events` (dicts, already with seq) as the published log: test code writing a fixture file."""
        self.log.path.write_bytes(b"".join(json.dumps(e, sort_keys=True, separators=(",", ":")).encode() + b"\n" for e in events))

    def test_the_published_log_must_be_tracked_readable_consecutive_started_once_and_written_with_the_recorded_hash(self):
        d = self.finished()
        events = self.log.events()
        written = next(i for i, e in enumerate(events) if e["event"] == "written")
        started = next(i for i, e in enumerate(events) if e["event"] == "started")
        self.assertLess(started, written)
        renumber = lambda evs: [{**e, "seq": i + 1} for i, e in enumerate(evs)]
        record_codes = {"not tracked", "a sequence gap"}  # found by the receipt record check (tracked files, sequence of the prefix) before the published log
        cases = {
            "not tracked": (events, {"is_tracked": lambda r, rel: False}),
            "a sequence gap": ([e for i, e in enumerate(events) if i != 1], {}),
            "no started event": (renumber([e for e in events if e["event"] != "started"]), {}),
            "two started events": (renumber(events[:started + 1] + [events[started]] + events[started + 1:]), {}),
            "no written event": (renumber([e for e in events if e["event"] != "written"]), {}),
            "written before started": (renumber([events[written]] + [e for i, e in enumerate(events) if i != written]), {}),
            "written of another hash": (renumber([{**e, "manifest_sha256": "0" * 64} if e["event"] == "written" else e for e in events]), {}),
            "written of a failure package": (renumber([{**e, "outcome_kind": "failure"} if e["event"] == "written" else e for e in events]), {}),
            "started of another salt": (renumber([{**e, "salt_digest": "ee" * 32} if e["event"] == "started" else e for e in events]), {}),
        }
        for name, (evs, kw) in cases.items():
            self.rewrite_log(evs)
            put_record(d)  # the record of the log as rewritten: its prefix is the whole file
            called = []
            before = self.published()
            out = self.repro(runner_for_marker(called), **kw)
            self.assertEqual((out.exit_status, called), (3, []), name)
            code = "RECEIPT_RECORD" if name in record_codes else "RUN_LOG_PUBLISHED"
            self.assertTrue(any(code in line for line in out.lines), name)
            self.assertEqual(self.published(), before)  # read only
        self.log.path.write_bytes(b"garbage" + chr(10).encode())
        called = []
        self.assertEqual(self.repro(runner_for_marker(called)).exit_status, 3)
        self.rewrite_log(events)  # the genuine log passes
        put_record(d)
        self.assertEqual(self.repro(runner_for(standard)).exit_status, 0)

    def test_no_recorded_package_is_a_refusal(self):
        self.assertEqual(self.repro(runner_for(standard)).exit_status, 3)


# ======================================================================================================== 3a-1: GITIGNORE wiring and the log
class GitignoreWiringTests(Case):
    def test_the_check_runs_in_the_start_callback_before_the_start_event_with_the_freeze_commit_and_the_mode(self):
        seen = []

        def check(repo, freeze_commit, mode):
            seen.append((freeze_commit, mode, [e["event"] for e in self.events()]))

        out = self.go(gitignore=check)
        self.assertEqual(out.exit_status, 0)
        self.assertEqual(seen, [(INFO.freeze_commit, "test", ["check"] * 4)])  # only the four first checks are logged: before the chain and start records

    def test_a_refused_check_is_a_pre_run_failure_with_no_start_and_no_package_and_may_be_repeated(self):
        def refuse(repo, freeze_commit, mode):
            raise RUN._Refusal("GITIGNORE", "chain")

        out = self.go(gitignore=refuse)
        self.assertEqual(out.exit_status, 3)
        self.assertTrue(any("GITIGNORE" in line for line in out.lines))
        self.assertIn("Attempts made: not yet evaluated.", out.lines)
        self.assertFalse(any(e["event"] == "started" for e in self.events()))
        self.assertFalse((self.repo / "run/v06" / PKG.run_dir_name(DIGEST)).exists())
        self.assertEqual((self.events()[-1]["event"], self.events()[-1]["code"]), ("pre_run_failure", "GITIGNORE"))
        self.assertEqual(self.go().exit_status, 0)  # the same freeze and salt: allowed once the state is fixed

    def test_the_gitignore_line_is_the_one_of_the_prereg(self):
        self.assertEqual(RUNLOG.LOG_REL, "run/v06/RUN_LOG.jsonl")
        lines = (ROOT / ".gitignore").read_text(encoding="utf-8").split(chr(10))
        self.assertIn("run/v06/RUN_LOG.jsonl", lines)  # the real .gitignore lists it


class AppendOnlyTests(unittest.TestCase):
    """The run log is written only by `RunLog.append`, which opens it with "ab" (3a-1, item 2)."""

    WRITERS = {"unlink", "truncate", "write_text", "write_bytes", "rename", "touch", "rmdir"}

    @staticmethod
    def parse(name):
        return ast.parse((ROOT / "audit" / "v06" / "confirm" / name).read_text(encoding="utf-8"))

    def test_runlog_opens_the_log_once_in_append_binary_mode_and_does_nothing_else_to_it(self):
        tree_ = self.parse("runlog.py")
        opens = [(fn.name, node) for fn in ast.walk(tree_) if isinstance(fn, ast.FunctionDef) for node in ast.walk(fn)
                 if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "open"]
        self.assertEqual([(name, n.args[1].value) for name, n in opens], [("append", "ab")])
        attrs = {n.attr for n in ast.walk(tree_) if isinstance(n, ast.Attribute)}
        self.assertEqual(attrs & self.WRITERS, set())

    def test_the_command_module_and_the_other_modules_never_write_the_log_path(self):
        run_tree = self.parse("run_v06.py")
        self.assertEqual({n.attr for n in ast.walk(run_tree) if isinstance(n, ast.Attribute)} & self.WRITERS, set())
        self.assertEqual([n for n in ast.walk(run_tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open"], [])
        # the literal name of the log appears only in runlog.py (the name and the paths) and run_v06.py (the failure package's copy in its own folder)
        holders = set()
        for path in sorted((ROOT / "audit" / "v06").rglob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and "RUN_LOG" in node.value and len(node.value) < 60:
                    holders.add(path.relative_to(ROOT).as_posix())
        # (chain.py names the path only as the one permitted ignored entry of its clean-tree check: it reads git status and writes nothing)
        self.assertEqual(holders, {"audit/v06/confirm/runlog.py", "audit/v06/confirm/run_v06.py", "audit/v06/confirm/chain.py"})

    def test_dynamically_an_earlier_log_is_always_a_byte_prefix_of_a_later_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = RUNLOG.RunLog(RUNLOG.default_log_path(Path(tmp)))
            previous = b""
            for i in range(6):
                log.append({"event": "attempt", "attempt": i, "status": "eligible"})
                now = log.path.read_bytes()
                self.assertTrue(now.startswith(previous) and len(now) > len(previous))
                previous = now
            log2 = RUNLOG.RunLog(log.path)  # a new object over the same file appends too and truncates nothing
            log2.append({"event": "check", "check": "versions", "passed": True, "mode": "test"})
            self.assertTrue(log.path.read_bytes().startswith(previous))
            self.assertEqual([e["seq"] for e in log.events()], list(range(1, 8)))


# ======================================================================================================== 3a-3: the platform
class EnvironmentTests(unittest.TestCase):
    NAMES = ["os", "os_version", "architecture", "byteorder", "simd_dispatch", "cpu_features", "python_implementation", "python", "python_build",
             "numpy", "blas"]

    def test_exactly_the_eleven_fields_and_the_runtime_environment_with_their_definitions(self):
        env = RUN.environment()
        self.assertEqual(len(env), 12)
        self.assertEqual(sorted(env), sorted(self.NAMES + ["runtime_environment"]))
        self.assertEqual(list(RUN.ENVIRONMENT_FIELDS), self.NAMES)
        self.assertEqual(list(RUN.ENVIRONMENT_KEYS), self.NAMES + ["runtime_environment"])
        self.assertEqual((env["os"], env["byteorder"], env["python_implementation"]), (sys.platform, sys.byteorder, sys.implementation.name))
        self.assertEqual((env["python"], env["python_build"], env["numpy"]), ("3.14.2", sys.version, np.__version__))
        self.assertEqual(env["architecture"], sysconfig.get_platform())
        config = np.show_config(mode="dicts")
        self.assertEqual(env["simd_dispatch"], list(config["SIMD Extensions"]["found"]))  # NumPy's order
        blas = config["Build Dependencies"]["blas"]
        self.assertEqual(env["blas"], f"{blas['name']} {blas['version']}")
        if sys.platform == "win32":
            v = sys.getwindowsversion()
            self.assertEqual(env["os_version"], ".".join(str(x) for x in (v.major, v.minor, v.build)))
        else:
            self.assertEqual(env["os_version"], os.uname().release)

    def test_cpu_features_is_the_whole_mapping_of_names_and_booleans_in_sorted_key_order(self):
        features = np._core._multiarray_umath.__cpu_features__
        got = RUN.environment()["cpu_features"]
        self.assertIs(type(got), dict)
        self.assertEqual(got, features)  # every name, true or false
        self.assertEqual(list(got), sorted(features))
        self.assertTrue(any(v is False for v in got.values()) or all(v is True for v in got.values()))  # not filtered to the true ones
        self.assertEqual(len(got), len(features))
        self.assertTrue(all(type(k) is str and type(v) is bool for k, v in got.items()))
        raw = PKG.canonical_bytes({"cpu_features": got})  # the canonical serialization lists the keys in sorted order
        self.assertEqual(json.loads(raw)["cpu_features"], got)
        self.assertEqual(list(json.loads(raw)["cpu_features"]), sorted(got))

    def test_a_changed_structure_or_a_missing_attribute_is_an_error_with_no_fallback(self):
        good = np._core._multiarray_umath.__cpu_features__
        for bad in ({}, [("AVX", True)], {"AVX": 1}, {"AVX": "yes"}, {1: True}, {"AVX": None}, "text", None, {"AVX": True, "SSE": 0}):
            with mock.patch.object(np._core._multiarray_umath, "__cpu_features__", bad):
                with self.assertRaises(RUN.EnvironmentProblem, msg=repr(bad)):
                    RUN.environment()
        with mock.patch.object(np._core._multiarray_umath, "__cpu_features__", dict(good)):
            self.assertEqual(RUN.environment()["cpu_features"], good)  # control
        saved = np._core._multiarray_umath.__cpu_features__
        del np._core._multiarray_umath.__cpu_features__  # the attribute is gone
        try:
            with self.assertRaises(RUN.EnvironmentProblem):
                RUN.environment()
        finally:
            np._core._multiarray_umath.__cpu_features__ = saved

    def test_another_numpy_version_is_an_error_before_the_private_attribute_is_read(self):
        reads = []

        class Spy(dict):
            def items(self):
                reads.append(1)
                return super().items()

        with mock.patch.object(np, "__version__", "2.4.2"), mock.patch.object(np._core._multiarray_umath, "__cpu_features__", Spy(AVX=True)):
            with self.assertRaises(RUN.EnvironmentProblem) as cm:
                RUN._read_cpu_features()
        self.assertIn("2.4.2", str(cm.exception))
        self.assertEqual(reads, [])

    def test_the_runtime_environment_holds_the_five_variables_and_the_four_openblas_values(self):
        runtime = RUN.environment()["runtime_environment"]
        self.assertEqual(sorted(runtime), sorted(RUN.RUNTIME_KEYS))  # exactly these five keys
        self.assertEqual(sorted(runtime["variables"]), sorted(["OPENBLAS_NUM_THREADS", "OPENBLAS_DEFAULT_NUM_THREADS", "GOTO_NUM_THREADS",
                                                               "OMP_NUM_THREADS", "OPENBLAS_CORETYPE"]))
        for name, value in runtime["variables"].items():
            self.assertEqual(value, os.environ.get(name))
        for key in ("openblas_corename", "openblas_config"):
            self.assertIs(type(runtime[key]), str)
            self.assertTrue(runtime[key])
        for key in ("openblas_num_threads", "openblas_parallel"):
            self.assertIs(type(runtime[key]), int)
        self.assertGreaterEqual(runtime["openblas_num_threads"], 1)
        self.assertIn("OpenBLAS", runtime["openblas_config"])

    def test_the_variables_are_strings_including_empty_or_null_and_only_the_five_are_read(self):
        env = {"OMP_NUM_THREADS": "", "OPENBLAS_NUM_THREADS": "4", "UNRELATED": "x"}
        variables = RUN.runtime_environment(environ=env)["variables"]
        self.assertEqual(variables, {"OPENBLAS_NUM_THREADS": "4", "OPENBLAS_DEFAULT_NUM_THREADS": None, "GOTO_NUM_THREADS": None,
                                     "OMP_NUM_THREADS": "", "OPENBLAS_CORETYPE": None})  # an empty string is not null
        self.assertEqual(len(variables), 5)

    def library_directory(self, *names):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for name in names:
            (Path(tmp.name) / name).write_bytes(b"x")
        return Path(tmp.name)

    def test_no_library_or_two_libraries_or_a_missing_function_is_an_error_with_no_fallback(self):
        values = {"scipy_openblas_get_corename64_": b"Core", "scipy_openblas_get_config64_": b"Config", "scipy_openblas_get_num_threads64_": 3,
                  "scipy_openblas_get_parallel64_": 1}

        class Lib:
            def __init__(self, missing=None):
                self.missing = missing

            def __getattr__(self, name):
                if name == self.missing or name not in values:
                    raise AttributeError(name)
                return lambda: values[name]

        opened = []
        loader = lambda path: opened.append(path) or Lib()
        with self.assertRaises(RUN.EnvironmentProblem):  # none
            RUN.runtime_environment(environ={}, libs_dir=self.library_directory("msvcp140.dll"), loader=loader)
        with self.assertRaises(RUN.EnvironmentProblem):  # two
            RUN.runtime_environment(environ={}, libs_dir=self.library_directory("libscipy_openblas64_-aaa.dll", "libscipy_openblas64_-bbb.dll"), loader=loader)
        with self.assertRaises(RUN.EnvironmentProblem):  # no folder
            RUN.runtime_environment(environ={}, libs_dir=Path(tempfile.gettempdir()) / "no_such_numpy_libs_folder_xyz", loader=loader)
        self.assertEqual(opened, [])  # nothing was opened in any of the three cases
        one = self.library_directory("libscipy_openblas64_-aaa.dll", "msvcp140-x.dll")
        self.assertEqual(RUN.runtime_environment(environ={}, libs_dir=one, loader=lambda path: Lib()),  # control: the fake library gives its values
                         {"variables": {k: None for k in RUN.RUNTIME_VARIABLES}, "openblas_corename": "Core", "openblas_config": "Config",
                          "openblas_num_threads": 3, "openblas_parallel": 1})
        for name in ("scipy_openblas_get_corename64_", "scipy_openblas_get_config64_", "scipy_openblas_get_num_threads64_", "scipy_openblas_get_parallel64_"):
            with self.assertRaises(RUN.EnvironmentProblem, msg=name):
                RUN.runtime_environment(environ={}, libs_dir=one, loader=lambda path, name=name: Lib(missing=name))

    def test_the_real_library_is_the_single_file_beside_numpy_and_gives_the_values_of_the_development_machine_family(self):
        libs = Path(np.__file__).resolve().parent.parent / "numpy.libs"
        self.assertEqual(len(list(libs.glob("libscipy_openblas64_-*"))), 1)
        runtime = RUN.runtime_environment(environ={})
        self.assertEqual(runtime["variables"], {k: None for k in RUN.RUNTIME_VARIABLES})
        self.assertTrue(runtime["openblas_config"].startswith("OpenBLAS "))

    def test_it_is_deterministic_type_exact_and_canonical(self):
        a, b = RUN.environment(), RUN.environment()
        self.assertTrue(SALT.strict_equal(a, b))
        self.assertEqual(PKG.canonical_bytes(a), PKG.canonical_bytes(b))
        for key in ("os", "os_version", "architecture", "byteorder", "python_implementation", "python", "python_build", "numpy", "blas"):
            self.assertIs(type(a[key]), str, key)
        self.assertIs(type(a["simd_dispatch"]), list)
        self.assertTrue(a["simd_dispatch"] and all(type(x) is str for x in a["simd_dispatch"]))
        self.assertFalse(SALT.strict_equal(a, {**a, "simd_dispatch": tuple(a["simd_dispatch"])}))  # N1: the type must be identical too
        self.assertFalse(SALT.strict_equal(a, {**a, "cpu_features": {**a["cpu_features"], "AVX": 1}}))
        self.assertEqual(json.loads(PKG.canonical_bytes(a)), a)

    def test_the_functions_use_none_of_the_forbidden_sources_and_only_the_runtime_environment_reads_the_environment(self):
        tree_ = ast.parse((ROOT / "audit" / "v06" / "confirm" / "run_v06.py").read_text(encoding="utf-8"))
        forbidden_attrs = {"machine", "processor", "platform_version", "getenv", "node", "system"}
        fns = {n.name: n for n in ast.walk(tree_) if isinstance(n, ast.FunctionDef)}
        platform_fns = ("environment", "_os_version", "_read_cpu_features")
        for name in platform_fns:  # the platform fields: no environment variable at all
            for node in ast.walk(fns[name]):
                if isinstance(node, ast.Attribute):
                    self.assertNotIn(node.attr, forbidden_attrs | {"environ"}, (name, node.lineno))
                    if node.attr == "platform":  # sys.platform is the field `os`; platform.platform() is forbidden
                        self.assertEqual(getattr(node.value, "id", None), "sys")
                if isinstance(node, ast.Name):
                    self.assertNotIn(node.id, ("platform", "environ", "getenv"), (name, node.lineno))
        readers = sorted(name for name, fn in fns.items() if any(isinstance(n, ast.Attribute) and n.attr == "environ" for n in ast.walk(fn)))
        self.assertEqual(readers, ["python_path_problem", "runtime_environment"])  # 2026-12-23: the module-path check asks for two names only
        asked = [n.value for n in ast.walk(fns["python_path_problem"]) if isinstance(n, ast.Constant) and n.value in ("PYTHONPATH", "PYTHONHOME")]
        self.assertEqual(sorted(asked), ["PYTHONHOME", "PYTHONPATH"])
        self.assertFalse([n for n in ast.walk(tree_) if isinstance(n, ast.Attribute) and n.attr in forbidden_attrs and n.attr != "system"])
        for node in ast.walk(tree_):  # and the module does not import the platform module or threadpoolctl at all
            if isinstance(node, ast.Import):
                self.assertFalse({"platform", "threadpoolctl"} & {a.name.split(".")[0] for a in node.names})
            if isinstance(node, ast.ImportFrom):
                self.assertNotIn((node.module or "").split(".")[0], ("platform", "threadpoolctl"))

    def test_the_manifest_protects_the_platform_file_and_keeps_the_code_commit_apart_from_the_salt_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            got = RUN.run_test(repo, log=RUNLOG.RunLog(RUNLOG.default_log_path(repo)), runner=runner_for(standard), gitignore=lambda *a: None,
                               bytecode=(True, None), python_path=({}, [], None))
            manifest = json.loads((got.run_dir / "RUN_MANIFEST.json").read_text(encoding="utf-8"))
            self.assertIn("ENVIRONMENT.json", [e["path"] for e in manifest["files"]])
            self.assertEqual(json.loads((got.run_dir / "ENVIRONMENT.json").read_text(encoding="utf-8")), RUN.environment())
            self.assertEqual(manifest["code_commit"], INFO.freeze_commit)  # Q3: the freeze commit is the code commit, the salt commit its own field
            self.assertEqual(manifest["salt_commit"], INFO.salt_commit)
            self.assertNotEqual(manifest["code_commit"], manifest["salt_commit"])


class EnvironmentPreRunTests(Case):
    """3a-3 and G5: the whole document is computed and validated once among the pre-run checks, before the start."""

    def test_it_is_computed_once_before_the_start_and_the_package_records_exactly_that_document(self):
        calls, seen = [], []
        document = {**RUN.environment()}

        def now():
            calls.append(1)
            return document

        def script(on_start, on_seeds, progress):
            seen.append([e["event"] for e in self.events()])  # inside the run: the document is already there and logged
            return standard(on_start, on_seeds, progress)

        out = self.go(script, current_environment=now)
        self.assertEqual(out.exit_status, 0)
        self.assertEqual(len(calls), 1)  # not recomputed at the end
        self.assertEqual(json.loads((out.run_dir / "ENVIRONMENT.json").read_bytes()), document)
        self.assertEqual(seen[0][:4], ["check"] * 4)
        self.assertEqual([e["check"] for e in self.events()[:6]], ["python_path", "versions", "bytecode", "environment", "chain", "salt_precheck"])

    def test_the_package_keeps_the_document_computed_before_the_start_even_if_the_platform_changes_later(self):
        first = RUN.environment()
        changed = {**first, "blas": "changed after the start"}
        answers = iter([first, changed])
        out = self.go(current_environment=lambda: next(answers))
        self.assertEqual(json.loads((out.run_dir / "ENVIRONMENT.json").read_bytes())["blas"], first["blas"])

    def test_an_error_in_the_document_is_a_pre_run_failure_environment_with_no_start_and_no_package(self):
        def boom():
            raise RUN.EnvironmentProblem("no library")

        def other_error():
            raise KeyError("x")

        called = []
        for now in (boom, other_error, lambda: {"os": "x"}, lambda: {**RUN.environment(), "extra": "x"},
                    lambda: {**RUN.environment(), "runtime_environment": {"variables": {}}}):
            out = self.go(marker_script(called), current_environment=now)
            self.assertEqual((out.exit_status, called), (3, []))
            self.assertTrue(any("ENVIRONMENT" in line for line in out.lines))
            self.assertEqual(self.events()[-1]["code"], "ENVIRONMENT")
            self.assertFalse(any(e["event"] == "started" for e in self.events()))
            self.assertEqual(list((self.repo / "run/v06").glob("run-*")), [])
        self.assertEqual(self.go().exit_status, 0)  # repeatable once the platform can be read

    def test_the_real_documents_environment_errors_arrive_as_the_same_failure(self):
        with mock.patch.object(np._core._multiarray_umath, "__cpu_features__", {"AVX": 1}):
            called = []
            out = self.go(marker_script(called))
        self.assertEqual((out.exit_status, called), (3, []))
        self.assertEqual(self.events()[-1]["code"], "ENVIRONMENT")

    def test_reproduce_computes_the_document_once_and_refuses_a_failure_before_any_recomputation(self):
        out = self.go()
        receive(out.run_dir)
        called = []

        def boom():
            raise RUN.EnvironmentProblem("no library")

        res = self.repro(runner_for_marker(called), current_environment=boom)
        self.assertEqual((res.exit_status, called), (3, []))
        self.assertEqual(self.repro_events()[-1]["code"], "ENVIRONMENT")
        count = []
        res = self.repro(runner_for(standard), current_environment=lambda: count.append(1) or RUN.environment())
        self.assertEqual((res.exit_status, len(count)), (0, 1))

    def test_a_difference_in_one_environment_variable_alone_refuses_reproduce_before_the_runner_is_called(self):
        out = self.go()
        receive(out.run_dir)
        base = RUN.environment()
        other = {**base, "runtime_environment": {**base["runtime_environment"],
                                                  "variables": {**base["runtime_environment"]["variables"], "OMP_NUM_THREADS": "1"}}}
        self.assertEqual(base["runtime_environment"]["variables"]["OMP_NUM_THREADS"], os.environ.get("OMP_NUM_THREADS"))

        def runner_that_must_not_run(repo, **kw):
            raise AssertionError("the runner was called")

        res = self.repro(runner_that_must_not_run, current_environment=lambda: other)
        self.assertEqual(res.exit_status, 3)
        self.assertTrue(any("PLATFORM" in line for line in res.lines))
        self.assertEqual([m for m in res.messages if "OMP_NUM_THREADS" in m],
                         [f"  runtime_environment.variables.OMP_NUM_THREADS: recorded {base['runtime_environment']['variables']['OMP_NUM_THREADS']!r}, current '1'"])
        self.assertEqual(len([m for m in res.messages if m.startswith("  ")]), 1)  # that key path alone differs
        # a difference inside cpu_features, one feature flipped, is named by its path too
        name = next(iter(base["cpu_features"]))
        flipped = {**base, "cpu_features": {**base["cpu_features"], name: not base["cpu_features"][name]}}
        res = self.repro(runner_that_must_not_run, current_environment=lambda: flipped)
        self.assertTrue(any(f"cpu_features.{name}:" in m for m in res.messages))


class ReproLogPathTests(Case):
    """PREREG 8.10.5, "Scope": the author's additions and the designer's mechanics for `--repro-log`. Every case in temporary folders."""

    def setUp(self):
        super().setUp()
        self.outside = Path(self._tmp.name) / "outside"
        (self.repo / "sub").mkdir()
        self.finished()

    def finished(self):
        out = self.go()
        receive(out.run_dir)
        return out

    def problem(self, path):
        return RUN.repro_log_problem(self.repo, path)

    def refused(self, path, fragment=None):
        message = self.problem(path)
        self.assertIsNotNone(message, str(path))
        if fragment:
            self.assertIn(fragment, message)
        return message

    def test_a_good_path_outside_the_repository_is_accepted_new_or_existing(self):
        self.assertIsNone(self.problem(self.outside / "log.jsonl"))
        (self.outside / "old.jsonl").write_bytes(b"earlier events" + chr(10).encode())
        self.assertIsNone(self.problem(self.outside / "old.jsonl"))
        self.assertIsNone(self.problem(str(self.outside) + os.sep + "log.jsonl"))

    def test_a_path_inside_the_repository_absolute_or_relative_is_refused(self):
        self.refused(self.repo / "x.jsonl", "outside the repository")
        self.refused(self.repo / "sub" / "x.jsonl", "outside the repository")
        self.refused(self.repo / "run" / "v06" / "x.jsonl", "outside the repository")
        old = os.getcwd()
        try:
            os.chdir(self.repo.parent)  # a relative path that leads into the repository
            self.refused(os.path.join("repo", "rel.jsonl"), "outside the repository")
            self.refused(os.path.join("repo", "sub", "..", "rel.jsonl"), "outside the repository")
            os.chdir(self.repo)
            self.refused("rel.jsonl", "outside the repository")  # the parent is the working folder, which is the repository
            self.refused(os.path.join("sub", "rel.jsonl"), "outside the repository")
            os.chdir(self.outside)
            self.assertIsNone(self.problem("rel.jsonl"))  # and one that leads outside
            self.assertIsNone(self.problem(os.path.join("..", "outside", "rel.jsonl")))
        finally:
            os.chdir(old)

    def test_a_junction_that_returns_into_the_repository_is_refused(self):
        try:
            import _winapi
        except ImportError:
            self.skipTest("no Windows junctions on this platform")
        link = self.outside / "junction"
        try:
            _winapi.CreateJunction(str(self.repo / "sub"), str(link))
        except OSError as exc:
            self.skipTest(f"a junction cannot be created here: {exc}")
        self.assertTrue(link.is_dir())
        self.refused(link / "log.jsonl", "outside the repository")
        self.refused(link / "deeper" / "log.jsonl")  # the folder does not exist: also refused
        self.assertFalse((self.repo / "sub" / "log.jsonl").exists())  # nothing was written through it
        os.rmdir(link)  # removes only the junction

    def test_a_symbolic_link_that_returns_into_the_repository_is_refused(self):
        link = self.outside / "symlink"
        try:
            os.symlink(self.repo / "sub", link, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"a symbolic link cannot be created without the privilege (Windows developer mode or administrator): {exc}")
        self.refused(link / "log.jsonl", "outside the repository")

    def test_an_existing_log_that_is_a_symbolic_link_is_refused(self):
        target = self.outside / "real.jsonl"
        target.write_bytes(b"x")
        link = self.outside / "linked.jsonl"
        try:
            os.symlink(target, link)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"a symbolic link cannot be created without the privilege: {exc}")
        self.refused(link, "not a regular file")

    def test_a_hard_link_to_a_protected_file_is_refused_for_every_protected_kind(self):
        for protected in (self.repo / "run" / "v06" / "RUN_LOG.jsonl", self.repo / "run" / "v06" / "SALT.json",
                          self.finished_dir() / "RUN_MANIFEST.json", self.finished_dir() / "RECEIPT.json"):
            if not protected.exists():
                protected.write_bytes(b"{}")
            alias = self.outside / f"alias_{protected.name}"
            try:
                os.link(protected, alias)
            except OSError as exc:
                self.skipTest(f"a hard link cannot be created here: {exc}")
            self.refused(alias)
            os.chmod(alias, stat.S_IWRITE)  # a hard link shares the attributes of the file; the temporary folder is removed anyway
            os.unlink(alias)

    def finished_dir(self):
        return next((self.repo / "run" / "v06").glob("run-*"))

    def test_an_existing_file_with_two_hard_links_is_refused_even_if_it_is_not_protected(self):
        first = self.outside / "first.jsonl"
        first.write_bytes(b"x")
        second = self.outside / "second.jsonl"
        try:
            os.link(first, second)
        except OSError as exc:
            self.skipTest(f"a hard link cannot be created here: {exc}")
        self.assertEqual(os.stat(first).st_nlink, 2)
        self.refused(first, "hard link")
        self.refused(second, "hard link")
        os.unlink(second)
        self.assertIsNone(self.problem(first))  # one link again

    def test_a_directory_in_place_of_the_file_is_refused(self):
        (self.outside / "dir.jsonl").mkdir()
        self.refused(self.outside / "dir.jsonl", "not a regular file")

    def test_a_name_that_is_dot_or_dot_dot_or_empty_or_holds_a_separator_is_refused(self):
        for raw in (str(self.outside) + os.sep + "..", str(self.outside) + os.sep + ".", str(self.outside) + os.sep, str(self.outside / "sub" / ".."), ""):
            self.refused(raw, "not a file name")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(RUN.main(["reproduce", "--repro-log", str(self.outside) + os.sep + ".."]), 2)  # through the command line too (raw string)

    def test_a_path_outside_the_repository_without_a_parent_folder_is_refused(self):
        self.refused(self.outside / "missing" / "log.jsonl", "cannot be checked")
        self.refused(self.outside / "missing" / "deeper" / "log.jsonl")
        self.refused(Path(self._tmp.name) / "nonexistent_drive_folder" / "x.jsonl")

    def test_an_ancestor_that_is_the_repository_is_found_by_samefile_not_by_text(self):
        deep = self.repo / "sub" / "deeper"
        deep.mkdir()
        self.refused(deep / "log.jsonl", "outside the repository")
        calls = []
        real = os.path.samefile

        def spy(a, b):
            calls.append((a, b))
            return real(a, b)

        with mock.patch.object(os.path, "samefile", spy):
            self.assertIsNone(self.problem(self.outside / "log.jsonl"))
        self.assertTrue(calls and all(b == self.repo for _, b in calls))  # each ancestor against the repository, as file identities
        alias_text = str(self.repo).upper() if os.name == "nt" else str(self.repo)  # an alias that a text comparison would miss on a case-folding disk
        self.refused(Path(alias_text) / "sub" / "log.jsonl", "outside the repository")

    def test_through_run_reproduce_an_invalid_path_is_a_usage_refusal_before_anything_is_computed(self):
        called = []
        for bad in (RUNLOG.RunLog(self.repo / "x.jsonl"), RUNLOG.RunLog(self.repo / "sub" / "x.jsonl")):
            out = RUN.run_reproduce(self.repo, log=bad, runner=runner_for_marker(called), bytecode=(True, None), is_tracked=lambda r, rel: True,
                                    python_path=({}, [], None))
            self.assertEqual((out.exit_status, called, out.lines), (2, [], []))
            self.assertTrue(out.messages[0].startswith("usage: "))
        self.assertFalse((self.repo / "x.jsonl").exists() or (self.repo / "sub" / "x.jsonl").exists())

    def test_the_reproduce_log_is_appended_to_never_truncated_and_nothing_is_written_inside_the_repository(self):
        old = self.outside / "kept.jsonl"
        old.write_bytes(b"")
        self.repro_log = RUNLOG.RunLog(old)
        self.repro_log.append({"event": "check", "check": "versions", "passed": True, "mode": "reproduce"})
        before = old.read_bytes()
        tree_before, published = tree(self.repo), (self.repo / "run" / "v06" / "RUN_LOG.jsonl").read_bytes()
        out = self.repro(runner_for(standard))
        self.assertEqual(out.exit_status, 0)
        self.assertTrue(old.read_bytes().startswith(before) and len(old.read_bytes()) > len(before))
        self.assertEqual((tree(self.repo), (self.repo / "run" / "v06" / "RUN_LOG.jsonl").read_bytes()), (tree_before, published))
        self.assertEqual(list(self.repo.rglob("*.jsonl")), [self.repo / "run" / "v06" / "RUN_LOG.jsonl"])


# ======================================================================================================== 3a follow-up: the receipt record and the run log at receipt
class ReceiptRecordTests(Case):
    """PREREG 8.12, "The run log at receipt" and "The mechanics" (author, 2026-12-07). The record `RECEIPT_RECORD.json` (exactly five fields) lies beside
    the run directories; RECEIPT.json keeps its three. `report` and `reproduce` check the record and the run log prefix and additions; the helper of the
    receiving process is `package.write_receipt_files` (a library function). Every case runs in temporary folders; the log is written by the runner itself."""

    def setUp(self):
        super().setUp()
        self.out = self.go()
        self.d = self.out.run_dir
        self.log_path = self.d.parent / RUNLOG.LOG_NAME
        self.record_path = self.d.parent / PKG.RECORD_NAME
        self.genuine = self.log_path.read_bytes()

    def assert_refused(self, message=None):
        status, out, err = report_main(self.d)
        self.assertEqual((status, out), (3, ""))  # nothing at all on stdout, a failing exit status
        self.assertTrue(err.startswith("refusing: "), err)
        if message:
            self.assertIn(message, err)

    def raw_record(self, **changes):
        base = json.loads(record_bytes(self.d).decode("utf-8"))
        base.update(changes)
        return PKG.canonical_bytes(base)

    def line(self, **event):
        return json.dumps(event, sort_keys=True, separators=(",", ":")).encode() + chr(10).encode()

    def next_seq(self):
        return len(self.genuine.splitlines()) + 1

    # ---------------------------------------------------------------------------------------------- the helper of the receiving process
    def test_the_helper_writes_both_files_read_only_the_record_byte_for_byte(self):
        raw = record_bytes(self.d)
        receipt_path, record_path = PKG.write_receipt_files(self.d, raw)
        self.assertEqual((receipt_path, record_path), (self.d / "RECEIPT.json", self.record_path))
        self.assertEqual(self.record_path.read_bytes(), raw)  # byte for byte
        doc = json.loads(raw)
        self.assertEqual(self.d.joinpath("RECEIPT.json").read_bytes(), PKG.canonical_bytes(
            {"manifest_sha256": doc["manifest_sha256"], "received_by": RECEIVER, "received_utc": RECEIVED_UTC}))  # exactly its three fields
        self.assertEqual(sorted(doc), sorted(PKG.RECORD_FIELDS))
        self.assertFalse(writable(self.record_path))
        self.assertFalse(writable(self.d / "RECEIPT.json"))
        self.assertEqual(self.record_path.parent, self.d.parent)  # beside the run directories, not inside the package
        status, out, err = report_main(self.d)
        self.assertEqual((status, out.splitlines(), err), (0, VALID_LINES, ""))

    def test_the_helper_refuses_when_either_file_exists_already_and_writes_nothing(self):
        raw = record_bytes(self.d)
        PKG.write_receipt_files(self.d, raw)
        with self.assertRaises(PKG.PackageProblem):
            PKG.write_receipt_files(self.d, raw)  # both exist
        os.chmod(self.d / "RECEIPT.json", stat.S_IWRITE)
        (self.d / "RECEIPT.json").unlink()
        with self.assertRaises(PKG.PackageProblem):
            PKG.write_receipt_files(self.d, raw)  # the record only
        self.assertFalse((self.d / "RECEIPT.json").exists())  # the receipt was not written beside an existing record
        os.chmod(self.record_path, stat.S_IWRITE)
        self.record_path.unlink()
        PKG.write_receipt(self.d, json.loads(raw)["manifest_sha256"], RECEIVER, RECEIVED_UTC)
        with self.assertRaises(PKG.PackageProblem):
            PKG.write_receipt_files(self.d, raw)  # the receipt only
        self.assertFalse(self.record_path.exists())

    def test_the_helper_refuses_a_record_whose_manifest_hash_is_not_the_recomputed_one(self):
        with self.assertRaises(PKG.PackageProblem) as cm:
            PKG.write_receipt_files(self.d, self.raw_record(manifest_sha256="0" * 64))
        self.assertIn("manifest", str(cm.exception))
        self.assertFalse((self.d / "RECEIPT.json").exists() or self.record_path.exists())

    def test_the_helper_refuses_every_invalid_record_and_writes_nothing(self):
        good = json.loads(record_bytes(self.d))
        cases = {"not JSON": b"not json", "not an object": PKG.canonical_bytes([1]),
                 "a different spacing": record_bytes(self.d).replace(b'": "', b'":  "', 1),
                 "no final line feed": record_bytes(self.d).rstrip(b"\n"), "crlf": record_bytes(self.d).replace(b"\n", b"\r\n")}
        for name in good:
            cases[f"missing {name}"] = PKG.canonical_bytes({k: v for k, v in good.items() if k != name})
        cases["an additional field"] = PKG.canonical_bytes({**good, "note": "x"})
        for value in (True, False, 0, -5, "7", 7.0, None):
            cases[f"run_log_byte_length {value!r}"] = PKG.canonical_bytes({**good, "run_log_byte_length": value})
        for key in ("manifest_sha256", "run_log_sha256"):
            for bad in (good[key].upper(), good[key][:-1], good[key] + "0", "g" * 64, 7, None):
                cases[f"{key} {bad!r}"] = PKG.canonical_bytes({**good, key: bad})
        for bad in ("", "  ", 5, None):
            cases[f"received_by {bad!r}"] = PKG.canonical_bytes({**good, "received_by": bad})
        for bad in ("8 December", "2026-12-08 10:00:00", "2026-12-08T10:00:00+01:00", 5, None):
            cases[f"received_utc {bad!r}"] = PKG.canonical_bytes({**good, "received_utc": bad})
        duplicated = record_bytes(self.d).replace(b"{\n", b'{\n  "received_by": "someone else",\n', 1)
        self.assertEqual(len(json.loads(duplicated)), 5)  # a duplicated key: the later value wins in json.loads, the bytes are not canonical
        cases["a duplicated key"] = duplicated
        for name, raw in cases.items():
            with self.assertRaises(PKG.PackageProblem, msg=name):
                PKG.write_receipt_files(self.d, raw)
            self.assertFalse((self.d / "RECEIPT.json").exists() or self.record_path.exists(), name)

    # ---------------------------------------------------------------------------------------------- report
    def test_report_prints_after_a_valid_record_and_a_valid_log_and_accepts_complete_additions(self):
        receive(self.d)
        self.assertEqual(report_main(self.d)[0], 0)
        n = self.next_seq()
        with open(self.log_path, "ab") as fh:  # additional records after the prefix: complete lines of known events with the sequence continuing
            fh.write(self.line(event="reproduce", seq=n, mode="reproduce"))
            fh.write(self.line(event="check", seq=n + 1, check="chain", passed=True, mode="reproduce"))
        self.assertEqual(RUNLOG.check_receipt_prefix(self.log_path, PKG.sha256_hex(self.genuine), len(self.genuine)), [n, n + 1])
        status, out, err = report_main(self.d)
        self.assertEqual((status, out.splitlines(), err), (0, VALID_LINES, ""))

    def test_report_refuses_a_missing_record_and_the_receipt_is_checked_first(self):
        PKG.write_receipt(self.d, self.out.manifest_sha256, RECEIVER, RECEIVED_UTC)
        self.assert_refused("receipt record")
        os.chmod(self.d / "RECEIPT.json", stat.S_IWRITE)
        (self.d / "RECEIPT.json").unlink()
        self.assert_refused("receipt")  # neither exists: the receipt is the first thing missing
        self.assertNotIn("receipt record", report_main(self.d)[2])

    def test_report_refuses_a_record_that_is_not_canonical_or_not_valid(self):
        receive(self.d)
        good = self.record_path.read_bytes()
        bad = {"a different spacing": good.replace(b'": "', b'":  "', 1), "no final line feed": good.rstrip(b"\n"),
               "crlf": good.replace(b"\n", b"\r\n"), "not JSON": b"{", "an additional field": self.raw_record(note="x"),
               "length is a bool": self.raw_record(run_log_byte_length=True), "length is zero": self.raw_record(run_log_byte_length=0),
               "length is text": self.raw_record(run_log_byte_length=str(len(self.genuine))), "hex in capitals": self.raw_record(run_log_sha256=PKG.sha256_hex(self.genuine).upper()),
               "a short hex": self.raw_record(run_log_sha256="ab" * 31)}
        for name, raw in bad.items():
            put_record(self.d, raw)
            self.assert_refused()
            self.assertEqual(report_main(self.d)[1], "", name)
        put_record(self.d, good)
        self.assertEqual(report_main(self.d)[0], 0)

    def test_report_refuses_a_record_that_differs_from_the_receipt_in_a_shared_field(self):
        receive(self.d)
        good = self.record_path.read_bytes()
        for change in ({"received_by": "someone else"}, {"received_utc": "2026-12-09T10:00:00Z"}, {"manifest_sha256": "0" * 64}):
            put_record(self.d, self.raw_record(**change))
            self.assert_refused("differ")
        put_record(self.d, good)
        self.assertEqual(report_main(self.d)[0], 0)

    def test_report_refuses_a_log_whose_prefix_hash_differs_or_that_is_shorter(self):
        receive(self.d)
        for name, data in (("one byte changed in the prefix", self.genuine.replace(b'"event"', b'"evenT"', 1)),
                           ("the log is shorter than the prefix", self.genuine[:-3]), ("no log at all", None)):
            if data is None:
                self.log_path.unlink()
            else:
                self.log_path.write_bytes(data)
            self.assert_refused()
            self.assertEqual(report_main(self.d)[1], "", name)
        self.log_path.write_bytes(self.genuine)
        self.assertEqual(report_main(self.d)[0], 0)

    def test_report_refuses_a_prefix_that_does_not_end_at_a_line_end_even_with_the_right_hash(self):
        cut = self.genuine.index(b"\n") - 3  # inside the first line
        raw = PKG.canonical_bytes({"manifest_sha256": self.out.manifest_sha256, "run_log_sha256": PKG.sha256_hex(self.genuine[:cut]), "run_log_byte_length": cut,
                                   "received_by": RECEIVER, "received_utc": RECEIVED_UTC})
        with self.assertRaises(PKG.PackageProblem) as cm:  # 2026-12-23: the helper makes the run-log checks of `report` before it creates a file
            PKG.write_receipt_files(self.d, raw)
        self.assertIn("complete line", str(cm.exception))
        self.assertFalse((self.d / "RECEIPT.json").exists() or self.record_path.exists())
        PKG.write_receipt(self.d, self.out.manifest_sha256, RECEIVER, RECEIVED_UTC)  # both written without the helper: `report` refuses too
        put_record(self.d, raw)
        self.assert_refused("complete line")

    def test_report_refuses_a_prefix_whose_events_are_unreadable_or_not_numbered_one_to_n(self):
        receive(self.d)
        events = self.log_path.read_bytes().split(b"\n")[:-1]
        variants = {"not JSON": [b"garbage"] + events[1:], "not an object": [b"[1]"] + events[1:],
                    "an unknown event": [self.line(event="mystery", seq=1).rstrip(b"\n")] + events[1:], "a key outside the list": [events[0][:-1] + b',"extra":1}'] + events[1:],
                    "a sequence gap": events[:1] + events[2:], "the wrong order": [events[1], events[0]] + events[2:],
                    "an empty line": events[:1] + [b""] + events[1:]}
        for name, lines in variants.items():
            data = b"\n".join(lines) + b"\n"
            self.log_path.write_bytes(data)
            put_record(self.d)  # the record of this very file: hash and length match, the content does not
            self.assert_refused()
            self.assertEqual(report_main(self.d)[1], "", name)

    def test_report_refuses_bad_additions_after_the_prefix(self):
        receive(self.d)
        n = self.next_seq()
        bad = {"an unknown event": self.line(event="mystery", seq=n), "a sequence gap": self.line(event="reproduce", seq=n + 1),
               "a repeated number": self.line(event="reproduce", seq=n - 1), "a key outside the list": self.line(event="reproduce", seq=n, mode="x", stray=1),
               "not JSON": b"garbage" + chr(10).encode(), "not an object": b"[1]" + chr(10).encode(),
               "a half last line": self.line(event="reproduce", seq=n)[:-1], "text without a line end": b"x",
               "a seq that is a bool": self.line(event="reproduce", seq=True), "a seq as text": self.line(event="reproduce", seq=str(n)),
               "a good line then a half line": self.line(event="reproduce", seq=n) + self.line(event="reproduce", seq=n + 1)[:-1],
               "a good line then an unknown event": self.line(event="reproduce", seq=n) + self.line(event="mystery", seq=n + 1)}
        for name, add in bad.items():
            self.log_path.write_bytes(self.genuine + add)
            self.assert_refused()
            self.assertEqual(report_main(self.d)[1], "", name)
        self.log_path.write_bytes(self.genuine + self.line(event="reproduce", seq=n))
        self.assertEqual(report_main(self.d)[0], 0)

    def test_the_log_may_be_longer_but_the_prefix_is_not_the_whole_file_for_a_record_of_a_shorter_length(self):
        first = self.genuine.index(b"\n") + 1  # a record for the first complete line only: everything after it is an addition and is checked as one
        raw = PKG.canonical_bytes({"manifest_sha256": self.out.manifest_sha256, "run_log_sha256": PKG.sha256_hex(self.genuine[:first]),
                                   "run_log_byte_length": first, "received_by": RECEIVER, "received_utc": RECEIVED_UTC})
        PKG.write_receipt_files(self.d, raw)
        self.assertEqual(report_main(self.d)[0], 0)  # the rest are the genuine lines 2 to n of the same log
        self.log_path.write_bytes(self.genuine[:first] + self.line(event="mystery", seq=2))
        self.assert_refused()

    def test_the_record_and_the_receipt_are_outside_the_manifest(self):
        receive(self.d)
        names = [e["path"] for e in json.loads((self.d / "RUN_MANIFEST.json").read_text(encoding="utf-8"))["files"]]
        self.assertNotIn(PKG.RECORD_NAME, names)
        self.assertNotIn("RECEIPT.json", names)
        self.assertEqual(PKG.RECORD_NAME, "RECEIPT_RECORD.json")

    # ---------------------------------------------------------------------------------------------- reproduce
    def refused_by_reproduce(self, message_code="RECEIPT_RECORD", **kw):
        called = []
        out = self.repro(runner_for_marker(called), **kw)
        self.assertEqual((out.exit_status, called), (3, []))  # before any recomputation
        self.assertTrue(any(message_code in line for line in out.lines), out.lines)
        self.assertEqual(self.repro_events()[-1]["code"], message_code)
        return out

    def test_reproduce_accepts_a_valid_record_a_valid_log_and_complete_additions(self):
        receive(self.d)
        self.assertEqual(self.repro(runner_for(standard)).exit_status, 0)
        n = self.next_seq()
        with open(self.log_path, "ab") as fh:
            fh.write(self.line(event="reproduce", seq=n, mode="reproduce"))
        self.assertEqual(self.repro(runner_for(standard)).exit_status, 0)

    def test_reproduce_refuses_a_missing_or_invalid_record_with_the_code_receipt_record(self):
        PKG.write_receipt(self.d, self.out.manifest_sha256, RECEIVER, RECEIVED_UTC)
        self.refused_by_reproduce()  # no record
        put_record(self.d, self.raw_record(received_by="someone else"))
        self.refused_by_reproduce()  # a shared field differs
        put_record(self.d, self.raw_record(run_log_byte_length=True))
        self.refused_by_reproduce()
        put_record(self.d)
        self.assertEqual(self.repro(runner_for(standard)).exit_status, 0)

    def test_reproduce_refuses_a_log_that_differs_from_the_records_prefix_or_has_bad_additions(self):
        receive(self.d)
        n = self.next_seq()
        for data in (self.genuine.replace(b'"event"', b'"evenT"', 1), self.genuine[:-3], self.genuine + self.line(event="mystery", seq=n),
                     self.genuine + self.line(event="reproduce", seq=n + 2), self.genuine + self.line(event="reproduce", seq=n)[:-1]):
            self.log_path.write_bytes(data)
            self.refused_by_reproduce()
        self.log_path.write_bytes(self.genuine)
        self.assertEqual(self.repro(runner_for(standard)).exit_status, 0)

    def test_reproduce_requires_the_record_and_the_log_to_be_tracked_by_git(self):
        receive(self.d)
        asked = []

        def tracked_except(missing):
            def is_tracked(repo, rel):
                asked.append(rel)
                return rel != missing

            return is_tracked

        self.refused_by_reproduce(is_tracked=tracked_except("run/v06/RECEIPT_RECORD.json"))
        self.assertIn("run/v06/RECEIPT_RECORD.json", asked)
        self.refused_by_reproduce(is_tracked=tracked_except("run/v06/RUN_LOG.jsonl"))
        self.assertIn("run/v06/RUN_LOG.jsonl", asked)
        self.assertEqual(self.repro(runner_for(standard)).exit_status, 0)

    def test_reproduce_orders_the_record_before_the_platform_and_the_published_log(self):
        receive(self.d)
        os.chmod(self.record_path, stat.S_IWRITE)
        self.record_path.unlink()
        other = dict(RUN.environment(), blas="elsewhere 1")
        called = []
        out = self.repro(runner_for_marker(called), current_environment=lambda: other)
        self.assertTrue(any("RECEIPT_RECORD" in line for line in out.lines))  # not PLATFORM
        self.assertEqual(called, [])


# ======================================================================================================== 2026-12-23: the repairs after the final blind review
class PythonPathTests(Case):
    """PREREG 8.10.5, "The module path": `PYTHONPATH` and `PYTHONHOME` not set, no user site folder on `sys.path`; the first pre-run check of `test` and
    `reproduce`."""

    TOP = os.path.join(os.path.abspath(os.sep), "home", "u", "site-packages")
    OWN = os.path.join(os.path.abspath(os.sep), "python", "Lib", "site-packages")

    def test_the_problem_function_by_injection(self):
        self.assertIsNone(RUN.python_path_problem({}, [self.OWN], self.TOP))  # the interpreter's own site-packages stay
        self.assertIsNone(RUN.python_path_problem({}, [self.TOP + "x"], self.TOP))  # not a folder below it
        self.assertIsNone(RUN.python_path_problem({"PATH": "x"}, [self.OWN], None))
        for environ, path in (({"PYTHONPATH": "d"}, []), ({"PYTHONPATH": ""}, []), ({"PYTHONHOME": "d"}, []), ({}, [self.OWN, self.TOP]),
                              ({}, [os.path.join(self.TOP, "win32")])):
            self.assertIsInstance(RUN.python_path_problem(environ, path, self.TOP), str, (environ, path))

    def test_it_stops_test_before_every_other_check_with_no_start_and_may_be_repeated(self):
        called = []
        out = self.go(marker_script(called), python_path=({"PYTHONPATH": "d"}, [], None), versions=("3.13.0", None), bytecode=(False, None))
        self.assertEqual((out.exit_status, out.run_dir, called), (RUN.EXIT_REFUSED, None, []))
        self.assertIn("No verdict: the prespecified validity check PYTHON_PATH failed at python path.", out.lines)
        self.assertEqual([(e["event"], e.get("check"), e.get("code")) for e in self.events()],
                         [("check", "python_path", "PYTHON_PATH"), ("pre_run_failure", None, "PYTHON_PATH")])
        self.assertEqual(self.go().exit_status, 0)

    def test_the_default_asks_the_real_environment(self):
        called = []
        with mock.patch.dict(os.environ, {"PYTHONHOME": ""}):
            out = self.go(marker_script(called), python_path=None)
        self.assertEqual((out.exit_status, called, self.events()[-1]["code"]), (3, [], "PYTHON_PATH"))

    def test_it_stops_reproduce_before_any_recomputation(self):
        out = self.go()
        receive(out.run_dir)
        called = []
        res = self.repro(runner_for_marker(called), python_path=({"PYTHONHOME": "d"}, [], None), versions=("3.13.0", None))
        self.assertEqual((res.exit_status, called), (RUN.EXIT_REFUSED, []))
        self.assertEqual(self.repro_events()[-1]["code"], "PYTHON_PATH")


class EdgeOfStartTests(Case):
    """PREREG 8 step 12, "The edge of the start": if the write of `started` fails or is interrupted, the log decides."""

    def fail_start(self, exc, written: bool):
        real = self.log.append

        def flaky(event):
            if event["event"] != "started":
                return real(event)
            if written:
                real(event)
            raise exc

        self.log.append = flaky
        try:
            return self.go()
        finally:
            self.log.append = real

    def test_without_the_line_it_is_a_failed_pre_run_check_and_the_command_may_be_repeated(self):
        for exc, status, code in ((RUNLOG.RunLogError("full"), 3, "PRERUN_RunLogError"), (KeyboardInterrupt(), 130, "PRERUN_KeyboardInterrupt")):
            self.setUp()
            out = self.fail_start(exc, written=False)
            self.assertEqual((out.exit_status, out.run_dir), (status, None), code)
            self.assertEqual(list((self.repo / "run/v06").glob("run-*")), [])
            last = self.events()[-1]
            self.assertEqual((last["event"], last["code"], last["stage"], last["exit_status"]), ("pre_run_failure", code, "pre-run checks", status))
            self.assertFalse(self.log.started(DIGEST))
            self.assertEqual(self.go().exit_status, 0)

    def test_with_the_line_standing_the_attempt_has_started_and_leaves_its_failure_package(self):
        for exc, status, code in ((OSError("sync"), RUN.EXIT_CRASH, "CRASH_OSError"), (KeyboardInterrupt(), 130, "INTERRUPT")):
            self.setUp()
            self.put_salt()
            out = self.fail_start(exc, written=True)
            self.assertEqual(out.exit_status, status, code)
            doc = json.loads((self.run_dir() / "RUN_STATUS.json").read_text(encoding="utf-8"))
            self.assertEqual((doc["package"], doc["failure"]["code"]), ("failure", code))
            self.assertEqual(sum(1 for e in self.events() if e["event"] == "started"), 1)
            self.assertEqual(self.go(marker_script([])).exit_status, 3)


class FailedWriteTests(unittest.TestCase):
    """PREREG 8 step 12: a failed write of a line is tried three further times within about 10 seconds; a line is never written twice and never repaired."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pauses = []
        self.log = RUNLOG.RunLog(Path(tmp.name) / "RUN_LOG.jsonl", pause=self.pauses.append)

    EVENT = {"event": "started", "mode": "test", "salt_digest": "ee" * 32}

    def failing_open(self, failures, partial=0):
        left = [failures]

        def fake(path, mode="r", *a, **kw):
            if left[0]:
                left[0] -= 1
                if partial:
                    with open(path, "ab") as fh:
                        fh.write(b'{"event":"sta'[:partial])
                raise OSError("busy")
            return open(path, mode, *a, **kw)

        return mock.patch.object(RUNLOG, "open", fake, create=True)

    def test_two_failures_and_a_success_give_one_line(self):
        with self.failing_open(2):
            self.log.append(self.EVENT)
        self.assertEqual(self.pauses, [2.0, 3.0])
        self.assertEqual([e["seq"] for e in self.log.events()], [1])

    def test_there_are_three_further_tries_in_about_ten_seconds_and_no_more(self):
        with self.failing_open(4), self.assertRaises(RUNLOG.RunLogError):
            self.log.append(self.EVENT)
        self.assertEqual((self.pauses, sum(self.pauses)), ([2.0, 3.0, 5.0], 10.0))
        self.assertFalse(self.log.path.exists())
        self.pauses.clear()
        with self.failing_open(3):  # the fourth try is the last one and succeeds
            self.log.append(self.EVENT)
        self.assertEqual(len(self.log.events()), 1)

    def test_a_line_that_stands_after_a_failed_sync_is_not_written_again(self):
        calls, real = [], os.fsync

        def once(fd):
            calls.append(1)
            if len(calls) == 1:
                raise OSError("sync")
            real(fd)

        with mock.patch.object(RUNLOG.os, "fsync", once):
            self.log.append(self.EVENT)
        self.assertEqual((len(calls), self.pauses, len(self.log.events())), (2, [2.0], 1))

    def test_a_line_written_in_part_is_left_as_it_is(self):
        with self.failing_open(1, partial=8), self.assertRaises(RUNLOG.RunLogError):
            self.log.append(self.EVENT)
        self.assertEqual(self.log.path.read_bytes(), b'{"event"')
        self.assertEqual(self.pauses, [2.0])  # found at the next try: no third one

    def test_holds_start_reads_complete_lines_only(self):
        self.assertFalse(self.log.holds_start("ee" * 32))  # no file
        self.log.append(self.EVENT)
        self.assertTrue(self.log.holds_start("ee" * 32))
        self.assertFalse(self.log.holds_start("dd" * 32))
        whole = self.log.path.read_bytes()
        self.log.path.write_bytes(whole + b'{"half')  # a later line in part does not hide the start
        self.assertTrue(self.log.holds_start("ee" * 32))
        self.log.path.write_bytes(whole[:-1])  # the start line itself without its line feed does not stand
        self.assertFalse(self.log.holds_start("ee" * 32))
        self.log.path.write_bytes(whole)
        self.pauses.clear()
        with mock.patch.object(Path, "read_bytes", side_effect=OSError("locked")):
            self.assertFalse(self.log.holds_start("ee" * 32))
        self.assertEqual(self.pauses, [2.0, 3.0, 5.0])


class ReceiptHelperLogTests(Case):
    """PREREG 8 step 12: the receipt helper makes the run-log checks of `report` before it creates a file."""

    def setUp(self):
        super().setUp()
        self.out = self.go()
        self.d = self.out.run_dir
        self.log_path = self.d.parent / RUNLOG.LOG_NAME

    def assert_nothing_written(self, raw, message):
        with self.assertRaises(PKG.PackageProblem) as cm:
            PKG.write_receipt_files(self.d, raw)
        self.assertIn("the run log does not pass the checks of `report`", str(cm.exception))
        self.assertIn(message, str(cm.exception))
        self.assertFalse((self.d / "RECEIPT.json").exists() or (self.d.parent / PKG.RECORD_NAME).exists())

    def test_a_log_without_the_written_event_is_refused_before_a_file_exists(self):
        lines = self.log_path.read_bytes().split(b"\n")[:-1]
        self.log_path.write_bytes(b"".join(x + b"\n" for x in lines if b'"event":"written"' not in x))
        self.assert_nothing_written(record_bytes(self.d), "written")

    def test_a_record_that_does_not_fit_the_log_is_refused_before_a_file_exists(self):
        doc = json.loads(record_bytes(self.d))
        self.assert_nothing_written(PKG.canonical_bytes({**doc, "run_log_sha256": "0" * 64}), "prefix")
        raw = record_bytes(self.d)
        with open(self.log_path, "ab") as fh:
            fh.write(b"half a line")
        self.assert_nothing_written(raw, "half line")


class FurtherErrorStatusTests(Case):
    def test_the_status_file_names_the_type_of_the_error_or_null(self):
        out = self.go()
        self.assertIsNone(json.loads((out.run_dir / "RUN_STATUS.json").read_bytes())["further_error"])

        def script(on_start, on_seeds, progress):
            run = standard(on_start, on_seeds, progress)
            run.further_error = "ZeroDivisionError"
            return run

        self.setUp()
        out = self.go(script)
        self.assertEqual(out.exit_status, 0)  # the run is valid: the analyses are descriptive
        self.assertEqual(json.loads((out.run_dir / "RUN_STATUS.json").read_bytes())["further_error"], "ZeroDivisionError")


class RealRepositoryTests(unittest.TestCase):
    def test_no_test_of_this_module_leaves_a_run_log_a_run_directory_or_a_reproduce_folder_in_the_real_repository(self):
        self.assertEqual(real_repo_state(), REAL_STATE_AT_IMPORT)
        self.assertFalse((ROOT / ".git" / "tesaron-v06").exists())  # the earlier location of the log


class CommandLineTests(unittest.TestCase):
    def test_usage_errors(self):
        for argv in (["dev", "--run-dir", "x"], ["report", "--n", "3"], ["test", "--out", "x.json"], ["dev", "--n", "0"]):
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(RUN.main(argv), 2, argv)

    def test_the_modes_are_exactly_the_four_of_the_text(self):
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                RUN.main(["receipt"])


# ======================================================================================================== dev (A57)
def fake_dev_hooks():
    """Development hooks with no world: draw 0 fails to generate, draw 1 is invalid, draws 2, 3 and 4 are valid (draw 4 has no D claim)."""
    def folds(sizes):
        return SimpleNamespace(folds=tuple(SimpleNamespace(groups={f"c{g}{k}": g for g, n in zip(("OC", "OR", "D"), size) for k in range(n)})
                                           for size in sizes))

    def generate(seed):
        if seed == 700000:
            raise WorldGenerationError("planned")
        return SimpleNamespace(seed=seed)

    def build(inputs, split_seed, true_support):
        assert true_support is None  # the development mode never builds the true-reliability arm
        if inputs.seed == 700004:
            return folds([(1, 2, 0)] * 4)  # D empty: not defined
        return folds([(2, 3, 4)] * 4)

    def fidelity(record):
        return [SimpleNamespace(code=c, ok=True) for c in ("F1", "F2", "F3", "F4")]

    return AT.Hooks(generate=generate, encode=lambda w, s: ("ctx", "enc"), validate=lambda w, c, e: (w.seed != 700001, "x", 0),
                    inputs_of=lambda w, c, e: SimpleNamespace(seed=w.seed), build_record=build, fidelity=fidelity)


class DevTests(unittest.TestCase):
    def test_the_document_counts_draws_controls_definedness_and_timing_by_hand(self):
        ticks = iter(range(0, 1000, 2))
        doc = DEV.dev_document(3, hooks=fake_dev_hooks(), clock=lambda: next(ticks))
        # draws: 0 generation failure, 1 validity rejection, 2, 3, 4 valid -> three valid worlds after five draws
        self.assertEqual((doc["n_valid"], doc["n_drawn"], doc["n_generation_failures"], doc["n_validity_rejections"]), (3, 5, 1, 1))
        self.assertEqual(doc["controls"]["F1"], {"passed": 3, "failed": 0, "not_run": 0})
        self.assertEqual(doc["definedness"]["worlds_all_folds_defined"], 2)  # draw 4 has no D claim: its four folds are not defined
        self.assertEqual(doc["definedness"]["folds_all_groups_nonempty"], {"min": 0, "median": 4, "max": 4})
        self.assertEqual(doc["claims"]["OC"], {"min": 1, "median": 2.0, "max": 2})  # 8 world-folds with 2 and 4 with 1: median of 12 values
        lines = DEV.dev_lines(doc)
        self.assertEqual(lines[0], "dev: 3 valid development worlds at m = 4 (5 draws; 1 generation failures, 1 validity rejections, 0 score-invariant failures)")
        self.assertIn("  control F1: 3 pass, 0 fail, 0 not run (fail-fast)", lines)

    def test_a_failed_control_stops_the_later_controls_for_that_world(self):
        hooks = fake_dev_hooks()
        failing = AT.Hooks(**{**hooks.__dict__, "fidelity": lambda record: [SimpleNamespace(code="F1", ok=True), SimpleNamespace(code="F2", ok=False)]})
        doc = DEV.dev_document(1, hooks=failing)
        self.assertEqual((doc["controls"]["F1"], doc["controls"]["F2"], doc["controls"]["F3"]),
                         ({"passed": 1, "failed": 0, "not_run": 0}, {"passed": 0, "failed": 1, "not_run": 0}, {"passed": 0, "failed": 0, "not_run": 1}))

    def test_every_key_passes_the_allowlist_and_an_injected_auc_key_is_refused(self):
        doc = DEV.dev_document(2, hooks=fake_dev_hooks())
        DEV.validate_document(doc)
        DEV.dev_lines(doc)
        for inject in ({"auc": 0.8}, {"controls": {"F1": {"passed": 1, "auc_macro": 0.9}}}, {"per_world": {"0": {"draw": 0, "AUC": 0.7}}},
                       {"definedness": {"worlds_all_folds_defined": 1, "mean_auc": 0.5}}):
            bad = {**doc, **inject}
            if "controls" in inject:
                bad["controls"] = {**doc["controls"], **inject["controls"]}
            elif "per_world" in inject:
                bad["per_world"] = {**doc["per_world"], **inject["per_world"]}
            elif "definedness" in inject:
                bad["definedness"] = {**doc["definedness"], **inject["definedness"]}
            with self.assertRaises(OutputRefused, msg=inject):
                DEV.validate_document(bad)
            with self.assertRaises(OutputRefused):
                DEV.dev_lines(bad)  # nothing is printed from an unvalidated document

    def test_the_output_file_goes_outside_prereg_and_run_and_is_never_overwritten(self):
        doc = DEV.dev_document(1, hooks=fake_dev_hooks())
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            for forbidden in ("prereg", "run"):
                with self.assertRaises(OutputRefused):
                    DEV.write_document(doc, root / forbidden / "dev.json", root)
            target = DEV.write_document(doc, Path(tmp) / "out" / "dev.json", root)
            self.assertEqual(json.loads(target.read_text(encoding="utf-8"))["n_valid"], 1)
            with self.assertRaises(FileExistsError):
                DEV.write_document(doc, target, root)

    def test_development_mode_never_writes_a_run_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = RUN.run_dev(2, hooks=fake_dev_hooks(), root=Path(tmp))
            self.assertEqual(out.exit_status, 0)
            self.assertEqual(sorted(p.name for p in Path(tmp).rglob("*")), [])  # nothing at all: no run/v06/RUN_LOG.jsonl
            self.assertFalse((Path(tmp) / "run").exists())
        names = {n.id for node in ast.walk(ast.parse((ROOT / "audit/v06/confirm/run_v06.py").read_text(encoding="utf-8")))
                 if isinstance(node, ast.FunctionDef) and node.name == "run_dev" for n in ast.walk(node) if isinstance(n, ast.Name)}
        self.assertFalse(names & {"RUNLOG", "RunLog", "PKG", "log_path"})  # run_dev has no way to reach the log or the package writer
        self.assertNotIn("runlog", ast.dump(ast.parse((ROOT / "audit/v06/confirm/dev_v06.py").read_text(encoding="utf-8"))))

    def test_run_dev_prints_only_the_validated_lines(self):
        out = RUN.run_dev(2, hooks=fake_dev_hooks())
        self.assertEqual(out.exit_status, 0)
        text = "\n".join(out.lines).lower()
        for word in ("auc", "label", "correct", "verdict"):
            self.assertNotIn(word, text)

    def test_a_real_development_run_loads_no_truth_path(self):
        """Runtime: a fresh interpreter runs `dev` on one real development world and lists its modules afterwards."""
        code = ("import sys, json\n"
                "from audit.v06.confirm import run_v06 as R\n"
                "before = sorted(m for m in sys.modules if m.startswith('audit.v06'))\n"
                "assert R.main(['dev', '--n', '1']) == 0\n"
                "bad = ('audit.v06.confirm.seal', 'audit.v06.confirm.runner', 'audit.v06.sealed_labels', 'audit.v06.sealed_eligibility',\n"
                "       'audit.v06.plasmode')\n"
                "print(json.dumps([m for m in sys.modules if m.startswith(bad)]))\n")
        res = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=600)
        self.assertEqual(res.returncode, 0, res.stderr[-2000:])
        self.assertEqual(json.loads(res.stdout.strip().splitlines()[-1]), [])
        self.assertIn("control F4: 1 pass, 0 fail, 0 not run (fail-fast)", res.stdout)

    def test_importing_the_command_module_alone_loads_no_truth_path(self):
        code = "import sys; import audit.v06.confirm.run_v06; print([m for m in sys.modules if 'seal' in m or m.endswith('confirm.runner')])"
        res = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=300)
        self.assertEqual(res.stdout.strip(), "[]")


if __name__ == "__main__":
    unittest.main()
