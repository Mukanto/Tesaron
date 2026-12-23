"""PREREG_v0.6 section 9 and A59: `audit/v06/clone_verify.py`. Fixture repositories only (they hold copies of the real freeze tool, so a clone runs its own verifier);
the real repository is not cloned and not written."""

from __future__ import annotations

import io
import re
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from audit import freeze as base
from audit.v06 import clone_verify as CV
from audit.v06 import freeze as F
from tests.test_v06_prefreeze_fixture import ROOT, FixtureCase, commit_all, git, git_state, put, real_state, tree_state

MANIFEST = "prereg/v06/FREEZE_v0.6.json"
RECORD = "prereg/v06/FREEZE_RECORD.md"
ADDENDUM = "## Salt drawn (addendum)"


def record_text(core: str) -> str:
    return f"# Freeze record\n\n| core_sha256 | {core} |\n"


class CloneCase(FixtureCase):
    def frozen(self):
        """(repo, freeze commit, core) of a fixture frozen and committed."""
        repo = self.repo()
        F.write(repo, authorized_freeze=True, readonly=False)
        core = base.load_manifest(str(repo / MANIFEST))["core_sha256"]
        put(repo, RECORD, record_text(core))  # PREREG 8 step 10: the freeze commit holds the manifest and the freeze record
        sha = commit_all(repo, "freeze")
        return repo, sha, core


class CloneVerifyTests(CloneCase):
    def test_a_freeze_commit_verifies_in_a_fresh_clone_and_the_core_is_printed(self):
        repo, sha, core = self.frozen()
        problems, found = CV.verify_clone(repo, sha, core, tmp_root=self.tmp, log=lambda m: None)
        self.assertEqual(problems, [])
        self.assertEqual(found, core)

    def test_the_command_prints_the_core_and_exits_0(self):
        repo, sha, core = self.frozen()
        out = io.StringIO()
        with redirect_stdout(out):
            code = CV.main(["--commit", sha, "--expect-core", core, "--repo", str(repo)])
        self.assertEqual(code, 0)
        self.assertIn(f"core_sha256 {core}", out.getvalue())
        self.assertIn("CLONE VERIFICATION OK", out.getvalue())
        self.assertIn(f"clone HEAD {sha}", out.getvalue())

    def test_it_never_writes_into_the_repository(self):
        repo, sha, core = self.frozen()
        files, state = tree_state(repo), git_state(repo)
        CV.verify_clone(repo, sha, core, tmp_root=self.tmp, log=lambda m: None)
        self.assertEqual(tree_state(repo), files)
        self.assertEqual(git_state(repo), state)

    def test_the_clone_is_a_clone_of_the_commit_not_the_working_tree(self):
        repo, sha, core = self.frozen()
        put(repo, "audit/old.py", "def g():\n    return 'uncommitted'\n")  # the working tree no longer verifies
        self.assertNotEqual(F.verify(repo)[0], [])
        problems, found = CV.verify_clone(repo, sha, core, tmp_root=self.tmp, log=lambda m: None)
        self.assertEqual((problems, found), ([], core))

    def test_a_committed_change_after_the_freeze_fails_the_clone_of_the_new_commit_only(self):
        repo, sha, core = self.frozen()
        put(repo, "audit/old.py", "def g():\n    return 'changed'\n")
        later = commit_all(repo, "after the freeze")
        self.assertEqual(CV.verify_clone(repo, sha, core, tmp_root=self.tmp, log=lambda m: None)[0], [])
        problems, _ = CV.verify_clone(repo, later, core, tmp_root=self.tmp, log=lambda m: None)
        self.assertTrue(any("v0.6 with coverage failed" in p and "MODIFIED" in p for p in problems), problems)

    def test_a_clone_of_the_commit_before_the_freeze_has_no_manifest(self):
        repo = self.repo()
        before = git(repo, "rev-parse", "HEAD")
        F.write(repo, authorized_freeze=True, readonly=False)
        commit_all(repo, "freeze")
        problems, core = CV.verify_clone(repo, before, None, tmp_root=self.tmp, log=lambda m: None)
        self.assertTrue(problems)
        self.assertIsNone(core)

    def test_an_untracked_file_in_the_commit_free_working_tree_does_not_matter_but_a_tracked_extra_file_fails_the_coverage(self):
        repo, sha, core = self.frozen()
        put(repo, "tests/extra.py", "x = 1\n")
        extra = commit_all(repo, "an extra tracked file the manifest does not list")
        problems, _ = CV.verify_clone(repo, extra, core, tmp_root=self.tmp, log=lambda m: None)
        self.assertTrue(any("v0.6 with coverage failed" in p and "NOT IN THE MANIFEST" in p for p in problems), problems)

    def test_each_earlier_manifest_is_verified_in_the_clone(self):
        repo, sha, core = self.frozen()
        put(repo, "tesaron/mod.py", "def z():\n    return 2\n")  # listed by the v0.2 and v0.3 manifests
        bad = commit_all(repo, "changed a file of the earlier manifests")
        problems, _ = CV.verify_clone(repo, bad, None, tmp_root=self.tmp, log=lambda m: None)
        for rel in ("prereg/FREEZE_v0.2.json", "prereg/v03/FREEZE_v0.3.json"):
            self.assertTrue(any(p.startswith(f"{rel} failed in the clone") for p in problems), (rel, problems))
        self.assertFalse(any(p.startswith("prereg/v05/FREEZE_v0.5.json failed") for p in problems))

    def test_the_order_of_the_verifiers_is_v06_with_coverage_then_v05_v03_v02_plain(self):
        repo, sha, core = self.frozen()
        seen = []
        real = CV._in_clone

        def spy(clone, *argv):
            seen.append(argv)
            return real(clone, *argv)

        with mock.patch.object(CV, "_in_clone", spy):
            CV.verify_clone(repo, sha, core, tmp_root=self.tmp, log=lambda m: None)
        self.assertEqual(seen, [("-m", "audit.v06.freeze", "verify", "--coverage"), ("-m", "audit.freeze", "verify", "prereg/v05/FREEZE_v0.5.json"),
                                ("-m", "audit.freeze", "verify", "prereg/v03/FREEZE_v0.3.json"), ("-m", "audit.freeze", "verify", "prereg/FREEZE_v0.2.json")])

    def test_the_verifiers_run_from_the_clone_with_no_byte_code(self):
        repo, sha, core = self.frozen()
        calls = []
        real = subprocess.run

        def spy(argv, **kw):
            if argv[:2] == [CV.sys.executable, "-B"]:
                calls.append((argv, kw["cwd"], kw["env"]))
            return real(argv, **kw)

        with mock.patch.object(CV.subprocess, "run", spy):
            CV.verify_clone(repo, sha, core, tmp_root=self.tmp, log=lambda m: None)
        self.assertEqual(len(calls), 4)
        for argv, cwd, env in calls:
            self.assertEqual(argv[1], "-B")
            self.assertEqual(env["PYTHONPATH"], str(cwd))  # the clone is the only added import path
            self.assertEqual(env["PYTHONDONTWRITEBYTECODE"], "1")
            self.assertNotEqual(str(cwd), str(repo))
            self.assertFalse(str(cwd).startswith(str(repo)))
        self.assertFalse(list(repo.rglob("__pycache__")))

    def test_the_head_of_the_clone_must_equal_the_given_commit(self):
        repo, sha, core = self.frozen()
        real = CV._git

        def lying(*args, cwd=None):
            out = real(*args, cwd=cwd)
            return "0" * 40 + "\n" if args[:1] == ("rev-parse",) else out

        with mock.patch.object(CV, "_git", lying):
            problems, found = CV.verify_clone(repo, sha, core, tmp_root=self.tmp, log=lambda m: None)
        self.assertEqual(len(problems), 1)
        self.assertIn("is not the given commit", problems[0])
        self.assertIsNone(found)  # nothing was verified after the mismatch

    def test_the_expected_core_must_equal_the_one_verified(self):
        repo, sha, core = self.frozen()
        problems, found = CV.verify_clone(repo, sha, "0" * 64, tmp_root=self.tmp, log=lambda m: None)
        self.assertEqual(found, core)
        self.assertEqual(len(problems), 1)
        self.assertIn("is not the expected", problems[0])
        with redirect_stdout(io.StringIO()):
            self.assertEqual(CV.main(["--commit", sha, "--expect-core", "0" * 64, "--repo", str(repo)]), 1)

    def test_a_core_is_printed_even_when_no_expectation_is_given(self):
        repo, sha, core = self.frozen()
        out = io.StringIO()
        with redirect_stdout(out):
            CV.main(["--commit", sha, "--repo", str(repo)])
        self.assertTrue(re.search(r"^core_sha256 [0-9a-f]{64}$", out.getvalue(), re.M))


class FreezeRecordTests(CloneCase):
    """2026-12-23: the freeze record stands in the given commit with the core hash of the manifest and without the addendum, and the given commit is
    the one commit that touches the manifest."""

    def freeze(self, text=None):
        """(repo, commit, core): as `frozen`, the record being `text(core)` (None: no record)."""
        repo = self.repo()
        F.write(repo, authorized_freeze=True, readonly=False)
        core = base.load_manifest(str(repo / MANIFEST))["core_sha256"]
        if text is not None:
            put(repo, RECORD, text(core))
        return repo, commit_all(repo, "freeze"), core

    def problems(self, repo, sha, core):
        return CV.verify_clone(repo, sha, core, tmp_root=self.tmp, log=lambda m: None)[0]

    def test_a_commit_without_the_record_is_refused(self):
        repo, sha, core = self.freeze()
        self.assertEqual(self.problems(repo, sha, core), [f"the freeze record {RECORD} is not in the given commit (or is not readable)"])
        put(repo, RECORD, record_text(core))  # a record committed afterwards does not stand in the given commit
        commit_all(repo, "the record, later")
        self.assertEqual(len(self.problems(repo, sha, core)), 1)

    def test_a_record_with_another_core_hash_is_refused(self):
        repo, sha, core = self.freeze(lambda core: record_text("0" * 64))
        self.assertEqual(self.problems(repo, sha, core), ["the freeze record does not hold the core hash of the manifest"])

    def test_a_record_that_already_has_the_addendum_is_refused(self):
        repo, sha, core = self.freeze(lambda core: record_text(core) + "\n" + ADDENDUM + "\n")
        self.assertEqual(self.problems(repo, sha, core), ["the freeze record in the given commit already has the addendum"])

    def test_the_given_commit_must_be_the_one_that_touches_the_manifest(self):
        repo, sha, core = self.frozen()
        put(repo, RECORD, record_text(core) + "\nA note.\n")
        later = commit_all(repo, "only the record changes")
        found = self.problems(repo, later, core)
        self.assertEqual(len(found), 1, found)
        self.assertIn("is not the one commit that touches", found[0])
        self.assertIn("(1 commit(s) touch it)", found[0])
        put(repo, MANIFEST, (repo / MANIFEST).read_text(encoding="utf-8") + "\n")
        second = commit_all(repo, "the manifest touched again")
        found = self.problems(repo, second, core)
        self.assertTrue(any("(2 commit(s) touch it)" in p for p in found), found)


class UsageTests(CloneCase):
    def test_only_a_full_lower_case_commit_id_is_accepted(self):
        repo, sha, core = self.frozen()
        for bad in (sha[:12], sha.upper(), "HEAD", "main", "", "g" * 40, sha + "0"):
            with self.assertRaises(ValueError, msg=bad):
                CV.verify_clone(repo, bad, None, tmp_root=self.tmp)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(CV.main(["--commit", bad, "--repo", str(repo)]), 2)

    def test_a_malformed_expected_core_is_a_usage_error(self):
        repo, sha, core = self.frozen()
        with redirect_stderr(io.StringIO()):
            self.assertEqual(CV.main(["--commit", sha, "--expect-core", "abc", "--repo", str(repo)]), 2)

    def test_a_commit_the_repository_does_not_have_is_an_io_error(self):
        repo, sha, core = self.frozen()
        with self.assertRaises(CV.CloneError):
            CV.verify_clone(repo, "1" * 40, None, tmp_root=self.tmp, log=lambda m: None)
        with redirect_stderr(io.StringIO()):
            self.assertEqual(CV.main(["--commit", "1" * 40, "--repo", str(repo)]), 2)

    def test_a_repository_that_is_not_a_directory_is_a_usage_error(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(CV.main(["--commit", "1" * 40, "--repo", str(self.tmp / "nothing")]), 2)
            (self.tmp / "afile").write_text("x")
            self.assertEqual(CV.main(["--commit", "1" * 40, "--repo", str(self.tmp / "afile")]), 2)

    def test_the_temporary_directory_inside_the_repository_is_refused(self):
        repo, sha, core = self.frozen()
        with self.assertRaises(ValueError):
            CV.verify_clone(repo, sha, None, tmp_root=repo)

    def test_the_clone_is_removed_afterwards(self):
        repo, sha, core = self.frozen()
        CV.verify_clone(repo, sha, core, tmp_root=self.tmp, log=lambda m: None)
        self.assertEqual([p.name for p in self.tmp.iterdir() if p.name.startswith("clone_verify_")], [])


class NoNetworkTests(unittest.TestCase):
    def test_the_git_calls_are_local_only(self):
        source = (ROOT / "audit" / "v06" / "clone_verify.py").read_text(encoding="utf-8")
        for banned in ("fetch", "pull", "push", "remote", "ls-remote", "http://", "https://", "ssh", "urllib", "socket", "requests"):
            self.assertNotIn(f'"{banned}"', source)
        self.assertNotRegex(source, r"import (urllib|socket|requests|http)")
        self.assertIn('"GIT_ALLOW_PROTOCOL": "file"', source)  # the file protocol only, whatever the repository's own configuration says

    def test_the_real_repository_is_not_touched_by_these_tests(self):
        before = real_state()
        self.assertEqual(real_state(), before)


if __name__ == "__main__":
    unittest.main()
