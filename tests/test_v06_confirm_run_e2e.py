"""A56, A60 (PREREG_v0.6 section 8 steps 10.5, 11, 12): the commands of the confirmatory runner through the REAL chain check, SALT pre-check, seal and
runner, on hand-built git repositories (a local bare remote) with synthetic truth: the truth readers are spies and the worlds are the phase-1
fake worlds; no real world, label or AUC is touched. The run log is the real one (in the git directory of the synthetic repository)."""

import dataclasses
import hashlib
import json
import os
import stat
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from audit.v06.confirm import package as PKG
from audit.v06.confirm import run_v06 as RUN
from audit.v06.confirm import runlog as RUNLOG
from audit.v06.confirm import salt as S
from audit.v06.confirm import seeds as SEEDS
from audit.v06.ttest import t_crit_95
from tests.test_v06_confirm_chain import SKIP_GIT
from tests.test_v06_confirm_common import hand_built_records
from tests.test_v06_confirm_salt import SALT_HEX, PrecheckCase
from tests.test_v06_confirm_seal import FakeWorlds, Spies

RECEIVED = "2026-12-08T10:00:00Z"


def setUpModule():
    """Part 3c-2 B: a successful run package gains the files of the post-run recomputation (`RUN._prr_files`), which are built from the real world records of the
    run. The phase-1 fake worlds of this module returns hand-built results that carry no such records (no inputs, no labels of a vocabulary), so here the
    builder returns no file; the real builder is tested in `tests/test_v06_prr_b_package.py` on real development worlds."""
    patcher = mock.patch.object(RUN, "_prr_files", lambda result, table, crit: {})
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)


@unittest.skipIf(SKIP_GIT, "TESARON_SKIP_GIT_TESTS=1")
class RealChainRunTests(PrecheckCase):
    def setUp(self):
        super().setUp()
        self.crit1 = t_crit_95(1)
        self.repro_log = RUNLOG.RunLog(Path(self.tmp) / "outside_repro_log.jsonl")  # outside every repository of the fixture

    def prepare(self, **kw):
        self.build(**kw)
        self.core = json.loads((self.root / "prereg/v06/FREEZE_v0.6.json").read_text(encoding="utf-8"))["core_sha256"]

    def worlds(self, tweak=None):
        """A fresh FakeWorlds (and the spies it needs) with hash hooks; `tweak(hooks)` returns changed hooks."""
        table = SEEDS.SeedTable.from_salt(self.core, SALT_HEX)
        labels = {}
        fake = FakeWorlds(table, labels)
        spies = Spies()
        spies.labels_for = lambda claim: labels[claim]
        hooks = dataclasses.replace(fake.hooks, world_hash=lambda w: hashlib.sha256(f"world {w.i}".encode()).hexdigest(),
                                    encoding_hash=lambda e: hashlib.sha256(b"encoding").hexdigest())
        return (tweak(hooks) if tweak else hooks), fake, spies

    def command(self, fn, hooks, spies, **kw):
        extra = {"log": self.repro_log} if fn is RUN.run_reproduce else {}  # the reproduce log lives outside the repository (--repro-log)
        with spies, hand_built_records():
            return fn(self.root, hooks=hooks, n_required=2, max_attempts=4, crit=self.crit1, bytecode=(True, None), python_path=({}, [], None), **extra,
                      entry=self.root / "audit" / "v06" / "confirm" / "run_v06.py", **kw)

    def run_test(self, hooks_tweak=None):
        hooks, fake, spies = self.worlds(hooks_tweak)
        return self.command(RUN.run_test, hooks, spies), fake, spies

    def log_events(self):
        return RUNLOG.RunLog(RUNLOG.default_log_path(self.root)).events()

    # ---------------------------------------------------------------------------------------------------------------- pre-run failure
    def test_a_pre_run_chain_failure_computes_nothing_is_logged_and_the_rerun_after_the_fix_runs(self):
        self.prepare()
        (self.root / "stray.txt").write_text("untracked", encoding="utf-8")  # the working tree is not clean
        out, fake, spies = self.run_test()
        self.assertEqual(out.exit_status, 3)
        self.assertIn("No verdict: the prespecified validity check CHAIN_TREE_DIRTY failed at chain.", out.lines)
        self.assertIn("Attempts made: not yet evaluated.", out.lines)
        self.assertEqual((fake.calls, spies.reads), ([], 0))  # not a world generated, not a label read
        self.assertFalse((self.root / "run" / "v06" / PKG.run_dir_name(S.digest(SALT_HEX))).exists())
        events = self.log_events()
        self.assertEqual([e["event"] for e in events], ["check"] * 5 + ["pre_run_failure"])  # module path, versions, bytecode, environment, the failed chain, the failure
        self.assertEqual((events[4]["check"], events[4]["passed"], events[5]["code"]), ("chain", False, "CHAIN_TREE_DIRTY"))
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all"), "?? stray.txt")  # the log is not in the working tree
        (self.root / "stray.txt").unlink()  # the repository state is fixed; the same freeze and salt
        out, fake, spies = self.run_test()
        self.assertEqual(out.exit_status, 0)
        self.assertTrue(fake.calls)
        self.assertEqual([e["event"] for e in self.log_events()].count("pre_run_failure"), 1)

    # ---------------------------------------------------------------------------------------------------------------- the complete flow
    def test_the_start_comes_before_the_first_seed_and_the_whole_flow_through_report_and_reproduce(self):
        self.prepare()
        seen = {}
        real = SEEDS.SeedTable.from_salt.__func__

        def from_salt(cls, core, salt):
            seen["started_when_deriving"] = RUNLOG.RunLog(RUNLOG.default_log_path(self.root)).started(S.digest(salt))
            return real(cls, core, salt)

        with mock.patch.object(SEEDS.SeedTable, "from_salt", classmethod(from_salt)):
            out, fake, spies = self.run_test()
        self.assertTrue(seen["started_when_deriving"])  # the start is recorded in the run log, then the first seed is derived
        self.assertEqual(out.exit_status, 0)
        events = self.log_events()
        self.assertEqual([e["event"] for e in events[:8]], ["check"] * 6 + ["started", "seeds"])
        self.assertEqual([e["check"] for e in events[:6]], ["python_path", "versions", "bytecode", "environment", "chain", "salt_precheck"])
        d = self.root / "run" / "v06" / PKG.run_dir_name(S.digest(SALT_HEX))
        self.assertEqual(out.run_dir, d)
        manifest = json.loads((d / "RUN_MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual((manifest["code_commit"], manifest["salt_commit"], manifest["core_sha256"]), (self.freeze_commit, self.salt_commit, self.core))
        self.assertNotEqual(manifest["code_commit"], manifest["salt_commit"])  # Q3: two fields, two commits
        self.assertEqual((manifest["package"], manifest["salt_digest"], len(manifest["seed_table"])), ("run", S.digest(SALT_HEX), 1473))
        worlds = json.loads((d / "WORLDS.json").read_text(encoding="utf-8"))
        self.assertEqual([w["status"] for w in worlds], ["generation_failed", "eligible", "eligible"])
        self.assertEqual(worlds[1]["world_sha256"], hashlib.sha256(b"world 1").hexdigest())  # hand: the hash hook of the fixture
        self.assertEqual(out.lines[-1].split("  sha256 ")[1], hashlib.sha256((d / "RUN_MANIFEST.json").read_bytes()).hexdigest())
        # a second `test` for this salt refuses, with no world generated and no label read
        before = len(spies.labeler_calls)
        again, fake2, spies2 = self.run_test()
        self.assertEqual((again.exit_status, fake2.calls, spies2.reads), (3, [], 0))
        self.assertTrue(any("RUN_STARTED" in line for line in again.lines))
        self.assertEqual(before, 2)
        # report: refused without a receipt, printed with it
        self.assertEqual(RUN.run_report(self.root).exit_status, 3)
        log_bytes = (d.parent / RUNLOG.LOG_NAME).read_bytes()  # the receiving process: the five-field record of the log as it is, then both files
        PKG.write_receipt_files(d, PKG.canonical_bytes({
            "manifest_sha256": out.manifest_sha256, "run_log_sha256": hashlib.sha256(log_bytes).hexdigest(), "run_log_byte_length": len(log_bytes),
            "received_by": "Independent session, task 7", "received_utc": RECEIVED}))
        report = RUN.run_report(self.root)
        self.assertEqual(report.exit_status, 0)
        self.assertEqual((report.lines[1], report.lines[2].split(":")[0]), ("", "H1 is supported"))  # 2026-12-23: the first line says whose report it is
        # the package is committed; the salt commit is not on the public main yet: reproduce refuses
        log_path = self.root / "run" / "v06" / "RUN_LOG.jsonl"
        self.assertEqual(self.git("check-ignore", "run/v06/RUN_LOG.jsonl"), "run/v06/RUN_LOG.jsonl")  # ignored: absent from every status above
        self.git("add", "-f", "run/v06/RUN_LOG.jsonl")  # the publication adds the log by name (3a-1, item 5)
        self.commit_at("results", "2026-12-08T00:00:00Z")
        published = log_path.read_bytes()
        hooks, fake3, spies3 = self.worlds()
        out3 = self.command(RUN.run_reproduce, hooks, spies3)
        self.assertEqual(out3.exit_status, 3)
        self.assertTrue(any("CHAIN_SALT_NOT_PUBLIC" in line for line in out3.lines))
        self.assertEqual((fake3.calls, spies3.reads), ([], 0))
        # after the publication of the salt commit: byte for byte
        self.push()
        hooks, fake4, spies4 = self.worlds()
        out4 = self.command(RUN.run_reproduce, hooks, spies4)
        self.assertEqual((out4.exit_status, out4.lines[-1]), (0, "REPRODUCED: byte-identical"))
        self.assertEqual(out4.lines[0].split("  sha256 ")[1], out.manifest_sha256)
        # a recomputation that gives a different world hash is not reproduced
        hooks, _, spies5 = self.worlds(lambda h: dataclasses.replace(h, world_hash=lambda w: hashlib.sha256(f"other {w.i}".encode()).hexdigest()))
        out5 = self.command(RUN.run_reproduce, hooks, spies5)
        self.assertEqual((out5.exit_status, out5.lines[-1]), (7, "NOT REPRODUCED: the manifests differ"))
        self.assertEqual(self.git("status", "--porcelain=v1", "--ignored=traditional", "--untracked-files=all"), "")  # reproduce wrote nothing in the repository
        self.assertEqual(log_path.read_bytes(), published)  # the published log was only read
        self.assertFalse((self.root / "run_repro").exists())
        self.assertTrue(any(e["event"] == "reproduce" for e in self.repro_log.events()))  # its own events are in the log outside the repository

    # ---------------------------------------------------------------------------------------------------------------- the failure packages
    def test_nothing_is_written_to_the_working_tree_before_the_end_and_an_interrupt_leaves_a_failure_package(self):
        self.prepare()
        snapshots = []

        def tweak(hooks):
            real = hooks.generate

            def generate(seed):
                snapshots.append(self.git("status", "--porcelain=v1", "--ignored=traditional", "--untracked-files=all"))
                if len(snapshots) == 3:
                    raise KeyboardInterrupt
                return real(seed)

            return dataclasses.replace(hooks, generate=generate)

        out, fake, spies = self.run_test(tweak)
        self.assertEqual(snapshots, ["!! run/v06/RUN_LOG.jsonl"] * 3)  # during the run the log is the only thing in the working tree, and it is ignored
        self.assertEqual(out.exit_status, RUN.EXIT_INTERRUPT)
        d = out.run_dir
        status = json.loads((d / "RUN_STATUS.json").read_text(encoding="utf-8"))
        self.assertEqual((status["package"], status["failure"]["code"], status["exit_status"]), ("failure", "INTERRUPT", 130))
        self.assertEqual(status["counters"]["attempts"], 2)  # attempts 0 (generation failure) and 1 were complete; the third was in flight
        for p in d.iterdir():
            self.assertFalse(os.stat(p).st_mode & stat.S_IWRITE, p.name)
        self.assertIn(b'"event":"started"', (d / "RUN_LOG.jsonl").read_bytes())
        again, fake2, spies2 = self.run_test()
        self.assertEqual((again.exit_status, fake2.calls), (3, []))  # an interrupted attempt is never continued, restarted or retried

    def test_a_failed_fidelity_control_after_the_start_is_a_failure_package_with_its_location(self):
        self.prepare()

        def tweak(hooks):
            from audit.v06.confirm import fidelity as FID

            return dataclasses.replace(hooks, fidelity=lambda record: [FID.FidelityResult("F1", True), FID.FidelityResult("F2", False, fold=1)])

        out, fake, spies = self.run_test(tweak)
        self.assertEqual(out.exit_status, RUN.EXIT_INVALID)
        d = out.run_dir
        status = json.loads((d / "RUN_STATUS.json").read_text(encoding="utf-8"))
        self.assertEqual((status["package"], status["failure"]["code"], status["failure"]["attempt"], status["failure"]["fold"]),
                         ("failure", "F2", 1, 1))
        self.assertEqual(spies.labeler_calls, [])  # F1 to F4 failed before any label of the world was read (the true-reliability arm reads the support only)
        report = (d / "REPORT.txt").read_text(encoding="utf-8")
        self.assertIn("No verdict: the prespecified validity check F2 failed at attempt 1.", report)
        self.assertEqual(PKG.verify_package(d)[1], out.manifest_sha256)
        self.assertEqual(self.run_test()[0].exit_status, 3)

    def test_a_crash_inside_the_run_is_a_failure_package_and_leaks_no_message(self):
        self.prepare()

        def tweak(hooks):
            def validate(world, ctx, enc):
                raise RuntimeError("0.9137 secret")

            return dataclasses.replace(hooks, validate=validate)

        out, fake, spies = self.run_test(tweak)
        self.assertEqual(out.exit_status, RUN.EXIT_CRASH)
        for p in out.run_dir.iterdir():
            self.assertNotIn(b"0.9137", p.read_bytes())
        status = json.loads((out.run_dir / "RUN_STATUS.json").read_text(encoding="utf-8"))
        self.assertEqual(status["failure"]["code"], "CRASH_RuntimeError")


@unittest.skipIf(SKIP_GIT, "TESARON_SKIP_GIT_TESTS=1")
class GitignoreCheckTests(PrecheckCase):
    """The GITIGNORE pre-run check (PREREG 8.12, 3a-1) against real hand-built repositories and, for what git cannot easily be made to do, a fake git."""

    LINE = b"run/v06/RUN_LOG.jsonl"

    def fake_git(self, show=(0, b"run_repro/\n" + LINE + b"\n"), diff=0, ignore=0, fail=None):
        calls = []

        def run(cmd, **kw):
            calls.append(cmd[1])
            if fail == cmd[1]:
                raise OSError("git cannot run")
            code = {"show": show[0], "diff": diff, "check-ignore": ignore}[cmd[1]]
            return subprocess.CompletedProcess(cmd, code, show[1] if cmd[1] == "show" else b"", b"")

        return run, calls

    def refused(self, mode="test", **kw):
        run, calls = self.fake_git(**kw)
        with self.assertRaises(RUN._Refusal) as cm:
            RUN.check_gitignore(self.root, "f" * 40, mode, run_git=run)
        self.assertEqual((cm.exception.failure.code, cm.exception.failure.stage), ("GITIGNORE", "chain"))
        return calls

    def test_a_repository_that_satisfies_the_three_conditions_passes_in_both_modes(self):
        self.build()
        RUN.check_gitignore(self.root, self.freeze_commit, "test")
        RUN.check_gitignore(self.root, self.freeze_commit, "reproduce")

    def test_condition_i_the_freeze_commits_gitignore_must_hold_the_exact_line(self):
        for stdout in (b"run_repro/\n", b"", b"/run/v06/RUN_LOG.jsonl\n", b"run/v06/RUN_LOG.jsonl \n", b"run/v06/RUN_LOG.jsonl\r\n",
                       b"# run/v06/RUN_LOG.jsonl\n", b"run/v06/*.jsonl\n", b"run/v06/RUN_LOG.jsonl.bak\n"):
            self.assertEqual(self.refused(show=(0, stdout)), ["show"], stdout)  # nothing later is consulted
        self.refused(show=(128, b""))  # no .gitignore in the freeze commit, or an unknown commit
        self.refused("reproduce", show=(0, b"run_repro/\n"))  # the same in mode reproduce

    def test_condition_i_on_a_real_repository_whose_freeze_commit_has_no_such_line(self):
        from unittest import mock

        import tests.test_v06_confirm_chain as C

        real = C.mini_tree

        def mini(root):
            real(root)
            C.put(root, ".gitignore", "run_repro/\n")

        with mock.patch.object(C, "mini_tree", mini):
            self.build()
        for mode in ("test", "reproduce"):
            with self.assertRaises(RUN._Refusal):
                RUN.check_gitignore(self.root, self.freeze_commit, mode)

    def test_condition_ii_a_changed_gitignore_since_the_freeze_commit_is_refused(self):
        self.build()
        (self.root / ".gitignore").write_bytes((self.root / ".gitignore").read_bytes() + b"# a later note\n")
        self.commit_at("gitignore changed", "2026-12-09T00:00:00Z")
        for mode in ("test", "reproduce"):
            with self.assertRaises(RUN._Refusal):
                RUN.check_gitignore(self.root, self.freeze_commit, mode)
        self.refused(diff=1)
        self.refused("reproduce", diff=1)

    def test_condition_iii_a_log_path_that_git_does_not_report_as_ignored_is_refused_in_test_only(self):
        self.build()
        (self.root / "run" / "v06" / ".gitignore").write_bytes(b"!RUN_LOG.jsonl\n")  # a nearer rule that un-ignores the log
        self.commit_at("un-ignore", "2026-12-09T00:00:00Z")
        with self.assertRaises(RUN._Refusal):
            RUN.check_gitignore(self.root, self.freeze_commit, "test")
        RUN.check_gitignore(self.root, self.freeze_commit, "reproduce")  # (i) and (ii) only: the log is a tracked file there
        self.refused(ignore=1)
        run, _ = self.fake_git(ignore=1)
        RUN.check_gitignore(self.root, "f" * 40, "reproduce", run_git=run)

    def test_a_git_that_cannot_run_or_any_unexpected_exit_status_is_a_refusal_fail_closed(self):
        for command in ("show", "diff", "check-ignore"):
            self.refused(fail=command)
        self.refused(diff=2)  # an error of git, not a difference
        self.refused(ignore=128)

    def through_the_command(self):
        table = SEEDS.SeedTable.from_salt(json.loads((self.root / "prereg/v06/FREEZE_v0.6.json").read_text(encoding="utf-8"))["core_sha256"], SALT_HEX)
        fake = FakeWorlds(table, {})
        spies = Spies()
        with spies, hand_built_records():
            out = RUN.run_test(self.root, hooks=fake.hooks, n_required=2, max_attempts=4, crit=t_crit_95(1), bytecode=(True, None), python_path=({}, [], None),
                               entry=self.root / "audit" / "v06" / "confirm" / "run_v06.py")
        self.assertEqual(out.exit_status, 3)
        self.assertEqual((fake.calls, spies.reads), ([], 0))
        events = RUNLOG.RunLog(RUNLOG.default_log_path(self.root)).events()
        self.assertFalse(any(e["event"] == "started" for e in events))  # no start record, so a repaired repository may run
        self.assertEqual(self.git("status", "--porcelain=v1", "--ignored=traditional", "--untracked-files=all"), "!! run/v06/RUN_LOG.jsonl")  # only the log
        return out, events[-1]["code"]

    def test_through_the_command_a_refusal_is_a_pre_run_failure_before_the_start(self):
        from unittest import mock

        import tests.test_v06_confirm_chain as C

        real = C.mini_tree

        def mini(root):
            real(root)
            C.put(root, ".gitignore", "run_repro/\n")

        with mock.patch.object(C, "mini_tree", mini):
            self.build()
        with open(self.root / ".git" / "info" / "exclude", "ab") as fh:  # the log is ignored for the chain check, but not by the freeze commit's file
            fh.write(b"\nrun/v06/RUN_LOG.jsonl\n")
        out, code = self.through_the_command()
        self.assertTrue(any("GITIGNORE" in line for line in out.lines))
        self.assertEqual(code, "GITIGNORE")

    def test_a_gitignore_changed_by_a_later_commit_is_refused_by_the_chain_before_that(self):
        self.build()
        (self.root / ".gitignore").write_bytes((self.root / ".gitignore").read_bytes() + b"# later\n")
        self.commit_at("gitignore changed", "2026-12-09T00:00:00Z")
        out, code = self.through_the_command()
        self.assertEqual(code, "CHAIN_AFTER_FREEZE")


class ProductionHashTests(unittest.TestCase):
    """A60: the production hooks record the canonical hashes of every generated world and of its encoding (real development worlds; no label)."""

    def test_the_production_hooks_hash_the_world_and_the_encoding_deterministically(self):
        import re

        from audit.hashing import encoding_hash
        from audit.v06.confirm import attempts as AT
        from tesaron.serialize import canonical_hash

        hooks = AT.production_hooks()
        self.assertIs(hooks.world_hash, canonical_hash)
        self.assertIs(hooks.encoding_hash, encoding_hash)
        self.assertIsNone(AT.Hooks().world_hash)  # a hand-built hook set records none
        world = hooks.generate(700000)
        _, enc = hooks.encode(world, 710000)
        w1, e1 = hooks.world_hash(world), hooks.encoding_hash(enc)
        self.assertTrue(re.fullmatch(r"[0-9a-f]{64}", w1) and re.fullmatch(r"[0-9a-f]{64}", e1))
        self.assertEqual((hooks.world_hash(hooks.generate(700000)), hooks.encoding_hash(hooks.encode(world, 710000)[1])), (w1, e1))
        self.assertNotEqual(hooks.world_hash(hooks.generate(700001)), w1)


if __name__ == "__main__":
    unittest.main()
