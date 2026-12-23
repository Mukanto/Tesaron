"""PREREG_v0.6 section 9 and A59: `audit/v06/freeze.py`. Writing is tried on fixture repositories only; against the real repository the tests only read."""

from __future__ import annotations

import io
import os
import subprocess
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from audit import freeze as base
from audit.v06 import freeze as F
from tests.test_v06_prefreeze_fixture import ROOT, FixtureCase, commit_all, git, put, real_state, tree_state

MANIFEST = "prereg/v06/FREEZE_v0.6.json"


def authorized_write(repo: Path, readonly: bool = False) -> dict:
    return F.write(repo, authorized_freeze=True, readonly=readonly)


class ManifestFilesTests(FixtureCase):
    def test_the_walk_is_exactly_the_paths_of_section_9(self):
        repo = self.repo()
        files = F.manifest_files(repo)
        expected = {"prereg/PREREG_v0.6.md", "SPEC.md", "SPEC_v0.3.md", "SPEC_v0.5.md", "prereg/v06/PLAN_v0.6_A7b.md", "pyproject.toml",
                    "tesaron/__init__.py", "tesaron/mod.py", "audit/newmod.py", "audit/old.py", "tests/test_x.py",
                    "audit/__init__.py", "audit/freeze.py", "audit/prefreeze_check.py", "audit/v06/__init__.py", "audit/v06/freeze.py",
                    "prereg/v06/DENSITY_STUDY_omega.json", "prereg/v06/DENSITY_STUDY_omega_r2.json", "prereg/v06/DIAGNOSIS_blame.json", "prereg/v06/FOLD_STUDY_train.json",
                    "prereg/v06/PAIRS_SUPPORT_AUDIT.json", "prereg/v06/DEV_COUNTS_F4.json", "prereg/v06/DENSITY_STUDY_m_grid_void.json",
                    *(f"prereg/v06/{n}" for n in ("FOLD_STUDY_eval_sealed.json", "PLASMODE_sealed.json", "PLASMODE_sealed_run2.json", "PLASMODE_sealed_run3.json"))}
        self.assertEqual(set(files), expected)
        self.assertEqual(files, sorted(files))
        for outside in ("README.md", ".gitignore", "prereg/FREEZE_v0.2.json", "prereg/v05/FREEZE_v0.5.json"):
            self.assertNotIn(outside, files)

    def test_the_manifest_itself_and_nested_json_files_are_not_walked(self):
        repo = self.repo()
        put(repo, MANIFEST, "{}\n")
        put(repo, "prereg/v06/reviews/R1.json", "{}\n")
        put(repo, "prereg/v06/notes.md", "x\n")
        files = F.manifest_files(repo)
        self.assertNotIn(MANIFEST, files)
        self.assertNotIn("prereg/v06/reviews/R1.json", files)
        self.assertNotIn("prereg/v06/notes.md", files)

    def test_a_json_file_directly_in_the_study_folder_is_walked_whatever_its_name(self):
        repo = self.repo()
        put(repo, "prereg/v06/PROVENANCE_v0.6.json", "{}\n")
        put(repo, "prereg/v06/NEW_STUDY.json", "{}\n")
        files = F.manifest_files(repo)
        self.assertIn("prereg/v06/PROVENANCE_v0.6.json", files)
        self.assertIn("prereg/v06/NEW_STUDY.json", files)

    def test_byte_code_is_not_walked_and_a_missing_path_is_an_error(self):
        repo = self.repo()
        put(repo, "audit/__pycache__/x.cpython-314.pyc", "x")
        put(repo, "tests/y.pyc", "x")
        files = F.manifest_files(repo)
        self.assertEqual([f for f in files if f.endswith((".pyc", ".pyo")) or "__pycache__" in f], [])
        (repo / "SPEC.md").unlink()
        with self.assertRaises(FileNotFoundError):
            F.manifest_files(repo)

    def test_the_paths_of_the_module_are_the_ones_the_prereg_lists(self):
        text = (ROOT / "prereg" / "PREREG_v0.6.md").read_text(encoding="utf-8")
        start = text.index("- **Files in the manifest:**")
        block = text[start:text.index("- **Outside the manifest:**")]
        for rel in ("SPEC.md", "SPEC_v0.3.md", "SPEC_v0.5.md", "prereg/v06/PLAN_v0.6_A7b.md", "pyproject.toml", "tesaron/**", "audit/**", "tests/**"):
            self.assertIn(rel.replace("**", ""), block.replace("**", ""), rel)
        self.assertIn("this file", block)
        self.assertEqual(F.FROZEN_FILES, ("prereg/PREREG_v0.6.md", "SPEC.md", "SPEC_v0.3.md", "SPEC_v0.5.md", "prereg/v06/PLAN_v0.6_A7b.md", "pyproject.toml"))
        self.assertEqual(F.FROZEN_DIRS, ("tesaron", "audit", "tests"))

    def test_the_real_walk_reads_without_writing_and_includes_the_new_tools(self):
        before = real_state()
        files = F.manifest_files(ROOT)
        self.assertIn("audit/v06/freeze.py", files)
        self.assertIn("audit/v06/prefreeze_check.py", files)
        self.assertNotIn(MANIFEST, files)
        self.assertEqual(real_state(), before)


class WriteTests(FixtureCase):
    def test_write_without_the_authorization_is_refused_and_writes_nothing(self):
        repo = self.repo()
        before = tree_state(repo)
        for flag in (False, None, 1, "yes"):
            with self.assertRaises(F.FreezeNotAuthorized):
                F.write(repo, authorized_freeze=flag)
        with self.assertRaises(F.FreezeNotAuthorized):
            F.write(repo)
        self.assertFalse((repo / MANIFEST).exists())
        self.assertEqual(tree_state(repo), before)

    def test_the_command_without_the_flag_is_a_usage_error_and_writes_nothing(self):
        repo = self.repo()
        err = io.StringIO()
        with redirect_stderr(err), redirect_stdout(io.StringIO()):
            code = F.main(["write", "--repo", str(repo)])
        self.assertEqual(code, 2)
        self.assertIn("authorization", err.getvalue())
        self.assertFalse((repo / MANIFEST).exists())

    def test_the_command_without_the_flag_on_the_real_repository_writes_nothing(self):
        before, existed = real_state(), (ROOT / MANIFEST).exists()  # before the freeze and after it (PREREG 8 step 8, 2026-12-23)
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(F.main(["write"]), 2)
        self.assertEqual((ROOT / MANIFEST).exists(), existed)
        self.assertEqual(real_state(), before)

    def test_an_authorized_write_in_a_fixture_uses_the_format_of_the_frozen_tool(self):
        repo = self.repo()
        manifest = authorized_write(repo)
        on_disk = base.load_manifest(str(repo / MANIFEST))
        self.assertEqual(on_disk, manifest)
        self.assertEqual(on_disk["freeze_format"], 1)
        self.assertEqual(on_disk["algorithm"], "sha256")
        self.assertEqual(set(on_disk["files"]), {os.path.relpath(repo / rel, repo / "prereg" / "v06").replace(os.sep, "/") for rel in F.manifest_files(repo)})
        self.assertEqual(on_disk["core_sha256"], base.core_hash(on_disk["files"]))
        self.assertIn("../../audit/old.py", on_disk["files"])  # relative to the manifest's folder
        self.assertEqual(list(on_disk["files"]), sorted(on_disk["files"]))

    def test_it_never_overwrites_an_existing_manifest(self):
        repo = self.repo()
        authorized_write(repo)
        before = (repo / MANIFEST).read_bytes()
        with self.assertRaises(FileExistsError):
            authorized_write(repo)
        self.assertEqual((repo / MANIFEST).read_bytes(), before)
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(F.main(["write", "--authorized-freeze", "--repo", str(repo)]), 2)
        self.assertEqual((repo / MANIFEST).read_bytes(), before)

    def test_the_command_with_the_flag_writes_the_manifest_in_the_fixture_and_prints_the_core(self):
        repo = self.repo()
        out = io.StringIO()
        with redirect_stdout(out):
            code = F.main(["write", "--authorized-freeze", "--no-readonly", "--repo", str(repo)])
        self.assertEqual(code, 0)
        core = base.load_manifest(str(repo / MANIFEST))["core_sha256"]
        self.assertIn(f"core_sha256 {core}", out.getvalue())

    def test_readonly_is_the_default_of_a_write(self):
        repo = self.repo()
        authorized_write(repo, readonly=True)
        self.assertFalse(os.access(repo / "SPEC.md", os.W_OK))
        self.assertFalse(os.access(repo / MANIFEST, os.W_OK))
        problems, _ = F.verify(repo, require_readonly=True)
        self.assertEqual(problems, [])


class VerifyTests(FixtureCase):
    def frozen(self):
        repo = self.repo()
        authorized_write(repo)
        commit_all(repo, "freeze")
        return repo

    def test_a_clean_frozen_fixture_verifies_with_coverage(self):
        repo = self.frozen()
        self.assertEqual(F.verify(repo, False, True)[0], [])
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(F.main(["verify", "--coverage", "--repo", str(repo)]), 0)
        self.assertIn("FREEZE OK", out.getvalue())

    def test_verify_writes_nothing(self):
        repo = self.frozen()
        before, state = tree_state(repo), subprocess.run(["git", "-C", str(repo), "status", "--porcelain=v1", "-z", "--ignored=traditional",
                                                           "--untracked-files=all"], capture_output=True).stdout
        F.verify(repo, True, True)
        self.assertEqual(tree_state(repo), before)
        self.assertEqual(subprocess.run(["git", "-C", str(repo), "status", "--porcelain=v1", "-z", "--ignored=traditional", "--untracked-files=all"],
                                        capture_output=True).stdout, state)

    def test_a_changed_working_file_breaks_all_three_equalities(self):
        repo = self.frozen()
        put(repo, "audit/old.py", "def g():\n    return 9\n")
        problems = F.verify(repo)[0]
        self.assertIn("MODIFIED: ../../audit/old.py", problems)
        self.assertTrue(any("WORKING FILE DIFFERS FROM THE INDEX BLOB" in p and "audit/old.py" in p for p in problems), problems)

    def test_a_staged_change_with_the_working_file_equal_to_it_differs_from_the_manifest(self):
        repo = self.frozen()
        put(repo, "audit/old.py", "def g():\n    return 9\n")
        git(repo, "add", "audit/old.py")
        problems = F.verify(repo)[0]
        self.assertTrue(any("INDEX BLOB DIFFERS FROM THE MANIFEST" in p and "audit/old.py" in p for p in problems), problems)
        self.assertIn("MODIFIED: ../../audit/old.py", problems)

    def test_a_working_file_that_differs_only_in_line_endings_is_found(self):
        repo = self.frozen()
        data = (repo / "SPEC.md").read_bytes()
        (repo / "SPEC.md").write_bytes(data.replace(b"\n", b"\r\n"))
        problems = F.verify(repo)[0]
        self.assertTrue(any("WORKING FILE DIFFERS FROM THE INDEX BLOB" in p and "SPEC.md" in p for p in problems), problems)

    def test_a_working_file_equal_to_the_manifest_but_not_to_the_index_is_found(self):
        repo = self.frozen()
        old = (repo / "SPEC.md").read_bytes()
        put(repo, "SPEC.md", "other\n")
        git(repo, "add", "SPEC.md")  # the index now holds other bytes
        (repo / "SPEC.md").write_bytes(old)  # the working file is the frozen one again
        problems = F.verify(repo)[0]
        self.assertTrue(any("WORKING FILE DIFFERS FROM THE INDEX BLOB" in p and "SPEC.md" in p for p in problems), problems)
        self.assertTrue(any("INDEX BLOB DIFFERS FROM THE MANIFEST" in p and "SPEC.md" in p for p in problems), problems)

    def test_a_missing_file_and_an_edited_manifest_are_found(self):
        repo = self.frozen()
        (repo / "tests" / "test_x.py").unlink()
        self.assertIn("MISSING: ../../tests/test_x.py", F.verify(repo)[0])
        repo2 = self.frozen()
        path = repo2 / MANIFEST
        path.write_bytes(path.read_bytes().replace(b'"core_sha256": "', b'"core_sha256": "0'))
        self.assertTrue(any("MANIFEST EDITED" in p for p in F.verify(repo2)[0]))

    def test_every_mode_but_100644_is_a_problem_for_each_path(self):
        repo = self.frozen()
        git(repo, "update-index", "--chmod=+x", "audit/newmod.py")
        blob = git(repo, "hash-object", "-w", "SPEC.md")
        git(repo, "update-index", "--cacheinfo", f"120000,{blob},SPEC_v0.3.md")
        problems = F.verify(repo)[0]
        self.assertTrue(any("MODE 100755" in p and "audit/newmod.py" in p for p in problems), problems)
        self.assertTrue(any("MODE 120000" in p and "SPEC_v0.3.md" in p for p in problems), problems)

    def test_a_gitlink_entry_is_a_mode_problem(self):
        repo = self.frozen()
        head = git(repo, "rev-parse", "HEAD")
        git(repo, "update-index", "--cacheinfo", f"160000,{head},pyproject.toml")
        self.assertTrue(any("MODE 160000" in p and "pyproject.toml" in p for p in F.verify(repo)[0]))

    def test_a_listed_path_that_git_does_not_track_is_a_problem(self):
        repo = self.frozen()
        git(repo, "rm", "-q", "--cached", "tests/test_x.py")
        self.assertIn("NOT TRACKED BY GIT: tests/test_x.py", F.verify(repo)[0])

    def test_require_readonly_turns_a_writable_file_into_a_problem(self):
        repo = self.frozen()
        problems, warnings = F.verify(repo)
        self.assertEqual(problems, [])
        self.assertTrue(any(w.startswith("WRITABLE") for w in warnings))
        self.assertTrue(any(p.startswith("WRITABLE") for p in F.verify(repo, True)[0]))

    def test_coverage_finds_an_extra_walked_file_an_extra_tracked_file_and_a_removed_one(self):
        repo = self.frozen()
        put(repo, "audit/extra.py", "x = 1\n")
        problems = F.verify(repo, False, True)[0]
        self.assertIn("NOT IN THE MANIFEST (walked): audit/extra.py", problems)
        self.assertEqual(F.verify(repo, False, False)[0], [])  # without coverage the extra file is not looked for
        git(repo, "add", "audit/extra.py")
        self.assertIn("NOT IN THE MANIFEST (tracked by git): audit/extra.py", F.verify(repo, False, True)[0])
        repo2 = self.frozen()
        put(repo2, "tests/test_x.py", "def test():\n    pass\n")  # unchanged bytes
        git(repo2, "rm", "-q", "--cached", "audit/newmod.py")
        problems = F.verify(repo2, False, True)[0]
        self.assertIn("IN THE MANIFEST BUT NOT TRACKED BY GIT: audit/newmod.py", problems)

    def test_coverage_finds_a_file_the_manifest_lists_but_the_walk_does_not_find(self):
        repo = self.repo()
        import json
        authorized_write(repo)
        path = repo / MANIFEST
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["files"]["../../audit/phantom.py"] = "0" * 64
        doc["core_sha256"] = base.core_hash(doc["files"])
        path.write_bytes((json.dumps(doc, indent=2) + "\n").encode("utf-8"))
        problems = F.verify(repo, False, True)[0]
        self.assertIn("IN THE MANIFEST BUT NOT FOUND BY THE WALK: audit/phantom.py", problems)

    def test_a_manifest_path_that_leaves_the_repository_is_a_problem(self):
        repo = self.repo()
        import json
        authorized_write(repo)
        path = repo / MANIFEST
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["files"]["../../../outside.py"] = "0" * 64
        doc["core_sha256"] = base.core_hash(doc["files"])
        path.write_bytes((json.dumps(doc, indent=2) + "\n").encode("utf-8"))
        self.assertTrue(any(p.startswith("OUTSIDE THE REPOSITORY") for p in F.verify(repo)[0]))

    def test_a_missing_manifest_is_an_io_error_with_exit_code_2(self):
        repo = self.repo()
        with self.assertRaises(OSError):
            F.verify(repo)
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(F.main(["verify", "--repo", str(repo)]), 2)

    def test_a_broken_freeze_exits_1_and_says_so(self):
        repo = self.frozen()
        put(repo, "SPEC.md", "changed\n")
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(F.main(["verify", "--repo", str(repo)]), 1)
        self.assertIn("FREEZE BROKEN", out.getvalue())

    def test_verify_on_the_real_repository_reads_only(self):
        before = real_state()
        if (ROOT / MANIFEST).exists():  # after the freeze (PREREG 8 step 8, 2026-12-23): the frozen tree verifies, with coverage
            self.assertEqual(F.verify(ROOT, coverage=True)[0], [])
            expected = 0
        else:
            with self.assertRaises(OSError):  # there is no manifest yet
                F.verify(ROOT)
            expected = 2
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(F.main(["verify", "--coverage"]), expected)
        self.assertEqual(real_state(), before)


class IndexTests(FixtureCase):
    def test_the_tracked_set_is_the_set_under_the_paths_of_section_9(self):
        repo = self.repo()
        entries = F.index_entries(repo)
        tracked = F.tracked_set(entries)
        self.assertEqual(tracked, set(F.manifest_files(repo)))
        self.assertNotIn("README.md", tracked)  # tracked, but outside the paths
        self.assertTrue(all(e.mode == "100644" and e.stage == "0" for e in entries))

    def test_a_tracked_byte_code_file_is_in_the_tracked_set_but_not_in_the_walk(self):
        repo = self.repo()
        put(repo, "tests/cached.pyc", "x")
        git(repo, "add", "-f", "tests/cached.pyc")
        self.assertIn("tests/cached.pyc", F.tracked_set(F.index_entries(repo)))
        self.assertNotIn("tests/cached.pyc", F.manifest_files(repo))

    def test_the_git_calls_have_the_caches_off(self):
        self.assertEqual(F.GIT_PLAIN, ("git", "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false"))


if __name__ == "__main__":
    unittest.main()
