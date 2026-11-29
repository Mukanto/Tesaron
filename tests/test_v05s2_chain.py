"""v0.5 stage 2: the chain checks of the real runner, the freeze writer and verifier, the clone verifier and the pre-freeze check, on
scratch git repositories (nothing here touches the real repository's git state)."""

import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

from audit import freeze as base_freeze
from audit.run_v02 import Refused
from audit.prefreeze_check import gate_file_hashes
from audit.v05.runner import chain as CH
from audit.v05.runner import clone_verify as CV
from audit.v05.runner import freeze as FZ
from audit.v05.runner import prefreeze_check as PC

ROOT = Path(__file__).resolve().parent.parent
PREREG = (ROOT / "prereg" / "PREREG_v0.5.md").read_text(encoding="utf-8")
SKIP_GIT = os.environ.get("TESARON_SKIP_GIT_TESTS") == "1"
SALT = "ab" * 32
REAL_MANIFEST = ROOT / "prereg" / "v05" / "FREEZE_v0.5.json"


def snapshot(path: Path):
    """The bytes of a file, or None if it does not exist."""
    return path.read_bytes() if path.exists() else None


REAL_MANIFEST_AT_IMPORT = snapshot(REAL_MANIFEST)  # before any test of this module runs


def norm(text):
    return " ".join(text.split())


def rmtree(path):
    def onerror(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)

    shutil.rmtree(path, onerror=onerror)


def put(root: Path, rel: str, text: str = "x\n"):
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def mini_tree(root: Path):
    """A small tree with every kind of path PREREG section 9 lists, and the ones it leaves outside."""
    for rel in ("prereg/PREREG_v0.5.md", "SPEC.md", "SPEC_v0.3.md", "SPEC_v0.5.md", "prereg/v05/PLAN.md", "tesaron/__init__.py",
                "audit/__init__.py", "audit/v05/runner/run_v05.py", "audit/v05/gate/t2_study.py", "pyproject.toml",
                "tests/test_a.py", "prereg/v05/DENSITY_STUDY.json"):
        put(root, rel, f"{rel}\n")
    for rel in ("README.md", "LICENSE", ".gitignore", "prereg/v05/FREEZE_RECORD.md", "prereg/v05/reviews/r1/report.json",
                "prereg/v05/reviews/notes.json", "prereg/v04/PRESTUDY.json", "run/v05/PER_WORLD.json"):
        put(root, rel, f"{rel}\n")
    put(root, ".gitattributes", "* text=auto eol=lf\n")


class ConstantsTests(unittest.TestCase):
    def test_the_frozen_paths_are_the_prereg_section_9_list(self):
        self.assertEqual(CH.FROZEN_PATHS, ("prereg/PREREG_v0.5.md", "SPEC.md", "SPEC_v0.3.md", "SPEC_v0.5.md", "prereg/v05/PLAN.md",
                                           "tesaron", "audit", "pyproject.toml", "tests"))
        section = PREREG[PREREG.index("## 9. Freeze"):PREREG.index("## 10.")]
        for needle in ("this file, `SPEC.md`, `SPEC_v0.3.md` and `SPEC_v0.5.md`", "`prereg/v05/PLAN.md`", "`tesaron/**` and `audit/**`",
                       "the `.json` files directly in `prereg/v05/`, except the manifest", "`pyproject.toml` and `tests/**`",
                       "`prereg/v05/FREEZE_v0.5.json`"):
            self.assertIn(needle, section)
        self.assertEqual(CH.MANIFEST_REL, "prereg/v05/FREEZE_v0.5.json")
        self.assertEqual(CH.SALT_REL, "run/v05/SALT.json")

    def test_the_frozen_status_lines_are_the_text_of_section_8_step_6(self):
        self.assertIn(norm(PC.FROZEN_STATUS_LINE), norm(PREREG))
        self.assertIn(norm(PC.SPEC_FROZEN_STATUS_LINE), norm(PREREG))

    def test_the_real_paths_and_files(self):
        files = FZ.manifest_files(ROOT)
        for rel in ("prereg/PREREG_v0.5.md", "SPEC_v0.5.md", "prereg/v05/PLAN.md", "prereg/v05/DENSITY_STUDY.json",
                    "audit/v05/runner/run_v05.py", "audit/v05/f3/INSTRUCTIONS_F3.md", "audit/v05/gate/t2_study.py",
                    "tests/test_v05s2_run.py", "pyproject.toml"):
            self.assertIn(rel, files)
        for rel in ("README.md", "prereg/v05/FREEZE_v0.5.json", "prereg/v05/FREEZE_RECORD.md", "prereg/v04/PRESTUDY.json"):
            self.assertNotIn(rel, files)
        self.assertTrue(all(not f.startswith("run/") and "__pycache__" not in f for f in files))


class FreezeToolTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(rmtree, self.tmp)
        self.root = Path(self.tmp) / "repo"
        self.root.mkdir()
        mini_tree(self.root)

    def test_the_walk_is_the_prereg_section_9_list(self):
        self.assertEqual(FZ.manifest_files(self.root), sorted([
            "SPEC.md", "SPEC_v0.3.md", "SPEC_v0.5.md", "audit/__init__.py", "audit/v05/gate/t2_study.py", "audit/v05/runner/run_v05.py",
            "prereg/PREREG_v0.5.md", "prereg/v05/DENSITY_STUDY.json", "prereg/v05/PLAN.md", "pyproject.toml", "tesaron/__init__.py",
            "tests/test_a.py"]))

    def test_the_manifest_itself_and_other_prereg_files_are_not_listed(self):
        put(self.root, "prereg/v05/FREEZE_v0.5.json", "{}")
        put(self.root, "prereg/v05/EXTRA.json", "{}")
        put(self.root, "prereg/v05/sub/DEEP.json", "{}")
        put(self.root, "prereg/v05/NOTES.md", "n")
        files = FZ.manifest_files(self.root)
        self.assertIn("prereg/v05/EXTRA.json", files)
        for rel in ("prereg/v05/FREEZE_v0.5.json", "prereg/v05/sub/DEEP.json", "prereg/v05/NOTES.md", "prereg/v05/FREEZE_RECORD.md"):
            self.assertNotIn(rel, files)

    def test_a_missing_path_is_an_error(self):
        (self.root / "SPEC_v0.5.md").unlink()
        with self.assertRaises(FileNotFoundError):
            FZ.manifest_files(self.root)

    def test_write_and_verify_use_the_v02_algorithm_and_the_manifest_folder(self):
        manifest = FZ.write(self.root, readonly=False)
        self.assertEqual(manifest["freeze_format"], 1)
        self.assertEqual(manifest["algorithm"], "sha256")
        self.assertEqual(manifest["core_sha256"], base_freeze.core_hash(manifest["files"]))
        self.assertIn("../PREREG_v0.5.md", manifest["files"])  # relative to prereg/v05/
        self.assertIn("PLAN.md", manifest["files"])
        self.assertIn("DENSITY_STUDY.json", manifest["files"])
        self.assertEqual(FZ.verify(self.root, coverage=True)[0], [])
        with self.assertRaises(FileExistsError):
            FZ.write(self.root, readonly=False)

    def test_verify_finds_a_changed_missing_and_added_file(self):
        FZ.write(self.root, readonly=False)
        (self.root / "audit" / "__init__.py").write_text("changed\n")
        (self.root / "tests" / "test_a.py").unlink()
        put(self.root, "audit/new.py")
        problems, _ = FZ.verify(self.root, coverage=True)
        self.assertIn("MODIFIED: ../../audit/__init__.py", problems)
        self.assertIn("MISSING: ../../tests/test_a.py", problems)
        self.assertIn("NOT IN THE MANIFEST: audit/new.py", problems)
        plain, _ = FZ.verify(self.root)
        self.assertFalse(any("NOT IN THE MANIFEST" in p for p in plain))

    def test_the_default_writer_makes_the_files_read_only(self):
        FZ.write(self.root)
        self.assertFalse(os.stat(self.root / "SPEC.md").st_mode & stat.S_IWUSR)
        self.assertFalse(os.stat(self.root / "prereg" / "v05" / "FREEZE_v0.5.json").st_mode & stat.S_IWUSR)
        self.assertEqual(FZ.verify(self.root, require_readonly=True), ([], []))

    def test_the_command_line(self):
        self.assertEqual(FZ.main(["write", "--no-readonly", "--repo", str(self.root)]), 0)
        self.assertEqual(FZ.main(["write", "--no-readonly", "--repo", str(self.root)]), 2)  # never overwrites
        self.assertEqual(FZ.main(["verify", "--coverage", "--repo", str(self.root)]), 0)
        (self.root / "SPEC.md").write_text("changed\n")
        self.assertEqual(FZ.main(["verify", "--repo", str(self.root)]), 1)
        self.assertEqual(FZ.main(["verify", "--repo", str(Path(self.tmp) / "nowhere")]), 2)

    def test_the_real_repository_is_not_frozen_by_these_tests(self):
        # the tests write manifests only into scratch roots: the real manifest is as it was when this module was imported
        # (absent before the freeze, the frozen bytes after it)
        self.assertEqual(snapshot(REAL_MANIFEST), REAL_MANIFEST_AT_IMPORT)


@unittest.skipIf(SKIP_GIT, "TESARON_SKIP_GIT_TESTS=1")
class GitRepoCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(rmtree, self.tmp)
        self.count = 0
        self.fresh_repo()

    def fresh_repo(self):
        self.count += 1
        self.root = Path(self.tmp) / f"repo{self.count}"
        self.root.mkdir()
        mini_tree(self.root)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "commit.gpgsign", "false")

    def git(self, *args, check=True):
        res = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True)
        if check:
            self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout.strip()

    def commit(self, msg="c"):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)
        return self.git("rev-parse", "HEAD")

    def push(self):
        """Pretend the remote holds HEAD: set the local remote-tracking ref origin/main."""
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")


class ChainTests(GitRepoCase):
    def freeze_and_salt(self, push_freeze=True, push_salt=True, salt_doc=None):
        self.commit("tree")
        manifest = FZ.write(self.root, readonly=False)
        self.freeze_commit = self.commit("freeze")
        self.core = manifest["core_sha256"]
        if push_freeze:
            self.push()
        doc = {"freeze_commit": self.freeze_commit, "core_sha256": self.core, "salt": SALT}
        doc.update(salt_doc or {})
        put(self.root, CH.SALT_REL, json.dumps(doc))
        self.salt_commit = self.commit("salt")
        if push_salt:
            self.push()

    def check(self):
        return CH.check_freeze_and_salt_v05(self.root, self.core)

    def refused(self, fragment):
        with self.assertRaises(Refused) as cm:
            self.check()
        self.assertIn(fragment, str(cm.exception))

    def test_a_complete_chain_passes(self):
        self.freeze_and_salt()
        fc, sc, salt = self.check()
        self.assertEqual((fc, sc, salt), (self.freeze_commit, self.salt_commit, SALT))

    def test_the_real_preconditions_return_core_and_salt_and_need_the_entry_to_be_frozen(self):
        self.freeze_and_salt()
        entry = self.root / "audit" / "v05" / "runner" / "run_v05.py"
        self.assertEqual(CH.real_preconditions(entry, self.root), (self.core, SALT))
        with self.assertRaises(Refused) as cm:
            CH.real_preconditions(self.root / "audit" / "elsewhere.py", self.root)
        self.assertIn("ENTRY NOT FROZEN", str(cm.exception))

    def test_a_missing_manifest_is_refused(self):
        self.commit("tree")
        with self.assertRaises(Refused):
            CH.real_preconditions(self.root / "audit" / "__init__.py", self.root)

    def test_a_manifest_touched_by_two_commits_is_refused(self):
        self.freeze_and_salt()
        manifest = self.root / "prereg" / "v05" / "FREEZE_v0.5.json"
        manifest.write_text(manifest.read_text(encoding="utf-8") + " ", encoding="utf-8")
        self.commit("touch the manifest again")
        self.push()
        self.refused("2 commits touch")

    def test_a_freeze_commit_that_is_not_on_origin_main_is_refused(self):
        self.freeze_and_salt(push_freeze=False, push_salt=False)
        self.refused("remote-tracking ref")  # no origin/main at all
        self.push()
        self.check()  # pushing makes it pass
        # a remote-tracking ref that does not contain the freeze commit
        self.git("update-ref", "refs/remotes/origin/main", self.git("rev-list", "--max-parents=0", "HEAD"))
        self.refused("is not on origin/main")

    def test_a_frozen_file_modified_in_the_working_tree_is_refused(self):
        self.freeze_and_salt()
        (self.root / "audit" / "__init__.py").write_text("edited\n")
        self.refused("modified")

    def test_a_frozen_file_changed_after_the_freeze_commit_is_refused(self):
        self.freeze_and_salt()
        (self.root / "audit" / "__init__.py").write_text("edited\n")
        self.commit("edit after the freeze")
        self.push()
        self.refused("differs from its content in the freeze commit")

    def test_an_untracked_frozen_file_is_refused(self):
        self.freeze_and_salt()
        self.git("rm", "-q", "--cached", "tests/test_a.py")
        self.refused("not tracked")

    def test_a_tracked_file_the_manifest_does_not_list_is_refused(self):
        self.commit("tree")
        base_freeze.write_manifest([str(self.root / rel) for rel in FZ.manifest_files(self.root)[:-1]],
                                   str(self.root / CH.MANIFEST_REL), readonly=False)  # one file left out
        self.commit("freeze of a subset")
        self.push()
        with self.assertRaises(Refused) as cm:
            CH.check_manifest_coverage_v05(self.root, self.git("rev-parse", "HEAD"), self.root / CH.MANIFEST_REL)
        self.assertIn("tracked but not in the manifest", str(cm.exception))

    def test_a_stray_study_json_in_the_freeze_commit_is_refused_but_review_files_are_not_needed(self):
        put(self.root, "prereg/v05/STRAY.json", "{}")
        self.commit("tree")
        manifest = FZ.write(self.root, readonly=False)
        # the walk lists STRAY.json too: remove it from the manifest table by rewriting the manifest without it
        path = self.root / CH.MANIFEST_REL
        doc = json.loads(path.read_text(encoding="utf-8"))
        del doc["files"]["STRAY.json"]
        doc["core_sha256"] = base_freeze.core_hash(doc["files"])
        path.write_text(json.dumps(doc, indent=2), encoding="utf-8")
        head = self.commit("freeze")
        with self.assertRaises(Refused) as cm:
            CH.check_manifest_coverage_v05(self.root, head, path)
        self.assertIn("prereg/v05/STRAY.json", str(cm.exception))
        self.assertTrue(manifest)

    def test_a_manifest_that_lists_an_untracked_path_is_refused(self):
        self.commit("tree")
        put(self.root, "audit/ghost.py")  # in the manifest, never committed
        FZ.write(self.root, readonly=False)
        (self.root / "audit" / "ghost.py").unlink()
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "freeze")
        with self.assertRaises(Refused):
            CH.check_manifest_coverage_v05(self.root, self.git("rev-parse", "HEAD"), self.root / CH.MANIFEST_REL)

    def test_the_tracked_set_function(self):
        names = ["SPEC.md", "audit/a.py", "prereg/v05/PLAN.md", "prereg/v05/DENSITY_STUDY.json", "prereg/v05/FREEZE_v0.5.json",
                 "prereg/v05/FREEZE_RECORD.md", "prereg/v05/reviews/r1/report.json", "prereg/v05/sub/x.json"]
        self.assertEqual(CH.tracked_manifest_files(names), {"SPEC.md", "audit/a.py", "prereg/v05/PLAN.md", "prereg/v05/DENSITY_STUDY.json"})

    def test_a_salt_file_that_is_missing_or_untracked_is_refused(self):
        self.commit("tree")
        manifest = FZ.write(self.root, readonly=False)
        self.commit("freeze")
        self.push()
        self.core = manifest["core_sha256"]
        self.refused("is not tracked")

    def test_a_salt_file_modified_after_its_commit_is_refused(self):
        self.freeze_and_salt()
        (self.root / CH.SALT_REL).write_text("{}", encoding="utf-8")
        self.refused("modified or staged")

    def test_a_salt_file_touched_by_two_commits_is_refused(self):
        self.freeze_and_salt()
        put(self.root, CH.SALT_REL, json.dumps({"freeze_commit": self.freeze_commit, "core_sha256": self.core, "salt": "cd" * 32}))
        self.commit("a second salt")
        self.push()
        self.refused("2 commits touch run/v05/SALT.json")

    def test_a_salt_committed_before_the_freeze_is_refused(self):
        self.commit("tree")
        put(self.root, CH.SALT_REL, json.dumps({"freeze_commit": "x", "core_sha256": "x", "salt": SALT}))
        self.commit("salt first")
        manifest = FZ.write(self.root, readonly=False)
        self.freeze_commit = self.commit("freeze")
        self.push()
        self.core = manifest["core_sha256"]
        self.refused("not committed in a descendant of the freeze commit")

    def test_a_salt_in_the_freeze_commit_itself_is_refused(self):
        self.commit("tree")
        manifest = FZ.write(self.root, readonly=False)
        put(self.root, CH.SALT_REL, json.dumps({"freeze_commit": "x", "core_sha256": manifest["core_sha256"], "salt": SALT}))
        self.commit("freeze and salt together")
        self.push()
        self.core = manifest["core_sha256"]
        self.refused("not committed in a descendant")

    def test_a_salt_that_is_not_pushed_is_refused(self):
        self.freeze_and_salt(push_salt=False)
        self.refused("the salt commit")

    def test_a_salt_naming_another_freeze_commit_or_core_hash_is_refused(self):
        self.freeze_and_salt(salt_doc={"freeze_commit": "0" * 40})
        self.refused("does not name the freeze commit")

    def test_a_salt_with_another_core_hash_is_refused(self):
        self.freeze_and_salt()
        with self.assertRaises(Refused) as cm:
            CH.check_freeze_and_salt_v05(self.root, "f" * 64)
        self.assertIn("core_sha256 differs", str(cm.exception))

    def test_a_salt_that_is_not_64_hex_digits_is_refused(self):
        for bad in ("short", "AB" * 32, "zz" * 32, 12345, None):
            self.fresh_repo()
            self.freeze_and_salt(salt_doc={"salt": bad})
            with self.assertRaises(Refused) as cm:
                self.check()
            self.assertIn("salt of 32 random bytes", str(cm.exception), bad)

    def test_an_unreadable_salt_file_is_refused(self):
        self.commit("tree")
        manifest = FZ.write(self.root, readonly=False)
        self.freeze_commit = self.commit("freeze")
        self.push()
        put(self.root, CH.SALT_REL, "{not json")
        self.commit("salt")
        self.push()
        self.core = manifest["core_sha256"]
        self.refused("not readable JSON")


class CloneVerifyTests(GitRepoCase):
    def test_freeze_then_clone_verify_all_three_manifests(self):
        for rel in ("audit/__init__.py", "audit/freeze.py"):  # the clone runs its own `audit.freeze verify`
            shutil.copyfile(ROOT / rel, self.root / rel)
        put(self.root, "prereg/v03/placeholder.txt")
        for rel in ("prereg/FREEZE_v0.2.json", "prereg/v03/FREEZE_v0.3.json"):
            base_freeze.write_manifest([str(self.root / "SPEC.md")], str(self.root / rel), readonly=False)
        self.commit("tree")
        FZ.write(self.root, readonly=False)
        self.commit("freeze")
        results = CV.verify_all(self.root)
        self.assertEqual([rel for rel, _ in results], list(CV.CLONE_RELS))
        self.assertEqual(CV.CLONE_RELS, ("prereg/v05/FREEZE_v0.5.json", "prereg/v03/FREEZE_v0.3.json", "prereg/FREEZE_v0.2.json"))
        self.assertTrue(all(res["ok"] for _, res in results), results)
        self.assertEqual(CV.main(["--repo", str(self.root)]), 0)
        # a change after the freeze commit is committed: the clone no longer verifies
        (self.root / "audit" / "__init__.py").write_text("changed\n")
        self.commit("after the freeze")
        self.assertEqual(CV.main(["--repo", str(self.root)]), 1)

    def test_a_missing_manifest_is_an_error_of_the_tool(self):
        self.commit("tree")
        self.assertIn(CV.main(["--repo", str(self.root)]), (1, 2))


class PreFreezeTests(GitRepoCase):
    def test_status_lines(self):
        put(self.root, PC.PREREG_REL, "\n".join(["# t", "", PC.FROZEN_STATUS_LINE, ""]) + "\n")
        put(self.root, PC.SPEC_REL, "\n".join(["# t", "", PC.SPEC_FROZEN_STATUS_LINE, ""]) + "\n")
        self.assertEqual(PC.check_status_line(self.root), [])
        # each file needs its own line, on line 3, exactly
        put(self.root, PC.SPEC_REL, "\n".join(["# t", "", PC.FROZEN_STATUS_LINE, ""]) + "\n")
        self.assertEqual(len(PC.check_status_line(self.root)), 1)
        put(self.root, PC.SPEC_REL, "\n".join(["# t", PC.SPEC_FROZEN_STATUS_LINE, "", ""]) + "\n")
        self.assertTrue(PC.check_status_line(self.root))

    def test_line_four_must_be_empty_in_both_files(self):
        # R1-15: the status block is one line, followed by an empty line
        ok_prereg = ["# t", "", PC.FROZEN_STATUS_LINE, ""]
        ok_spec = ["# t", "", PC.SPEC_FROZEN_STATUS_LINE, ""]
        put(self.root, PC.PREREG_REL, "\n".join(ok_prereg) + "\n")
        put(self.root, PC.SPEC_REL, "\n".join(ok_spec) + "\n")
        self.assertEqual(PC.check_status_line(self.root), [])
        self.assertEqual(PC.EMPTY_LINE_NO, 4)
        # a second status line (the draft-2 layout) in either file
        put(self.root, PC.SPEC_REL, "\n".join(["# t", "", PC.SPEC_FROZEN_STATUS_LINE, "- the next line", ""]) + "\n")
        problems = PC.check_status_line(self.root)
        self.assertEqual(len(problems), 1)
        self.assertIn(f"line 4 of {PC.SPEC_REL} is not empty", problems[0])
        put(self.root, PC.SPEC_REL, "\n".join(ok_spec) + "\n")
        put(self.root, PC.PREREG_REL, "\n".join(["# t", "", PC.FROZEN_STATUS_LINE, "  ", "text"]) + "\n")  # blanks are not empty
        problems = PC.check_status_line(self.root)
        self.assertEqual(len(problems), 1)
        self.assertIn(f"line 4 of {PC.PREREG_REL} is not empty", problems[0])
        # a file that ends on the status line has no line 4 at all
        put(self.root, PC.PREREG_REL, "\n".join(["# t", "", PC.FROZEN_STATUS_LINE]))
        self.assertTrue(any("is not empty" in p and "<no such line>" in p for p in PC.check_status_line(self.root)))
        # the command line refuses it too
        put(self.root, PC.SPEC_REL, "\n".join(["# t", "", PC.SPEC_FROZEN_STATUS_LINE, "x", ""]) + "\n")
        put(self.root, PC.PREREG_REL, "\n".join(ok_prereg) + "\n")
        self.assertEqual(PC.main(["--status", "--repo", str(self.root)]), 1)

    def test_the_real_files_have_an_empty_fourth_line(self):
        # one status line, then an empty line (R1-15)
        problems = PC.check_status_line(ROOT)
        self.assertFalse([p for p in problems if "is not empty" in p], problems)

    def test_the_draft_headers_are_refused(self):
        draft = "**Status: DRAFT 1, not frozen.** Written today."
        put(self.root, PC.PREREG_REL, "\n".join(["# t", "", draft, ""]) + "\n")
        put(self.root, PC.SPEC_REL, "\n".join(["# t", "", PC.SPEC_FROZEN_STATUS_LINE, ""]) + "\n")
        problems = PC.check_status_line(self.root)
        self.assertTrue(any("not the frozen status line" in p for p in problems))
        self.assertTrue(any('contains "not frozen"' in p for p in problems))
        self.assertTrue(any('contains "DRAFT"' in p for p in problems))

    def test_the_banned_words_and_their_casing_and_window(self):
        for text, banned in (("Not Frozen yet", True), ("a draft is fine", False), ("DRAFT", True)):
            put(self.root, PC.PREREG_REL, "\n".join(["# t", "", PC.FROZEN_STATUS_LINE, "", text, ""]) + "\n")  # line 4 stays empty
            put(self.root, PC.SPEC_REL, "\n".join(["# t", "", PC.SPEC_FROZEN_STATUS_LINE, ""]) + "\n")
            self.assertEqual(bool(PC.check_status_line(self.root)), banned, text)
        lines = ["# t", "", PC.FROZEN_STATUS_LINE, ""] + ["ok"] * 8 + ["DRAFT"]  # line 13 is outside the 12-line window
        put(self.root, PC.PREREG_REL, "\n".join(lines) + "\n")
        self.assertEqual(PC.check_status_line(self.root), [])
        put(self.root, PC.PREREG_REL, "\n".join(lines[:11] + ["DRAFT"]) + "\n")  # line 12 is inside
        self.assertTrue(PC.check_status_line(self.root))

    def test_the_real_files_carry_their_frozen_status_lines(self):
        # from the freeze preparation on (section 8 step 6) the tree carries the frozen lines; drafts are refused (tests above)
        self.assertEqual(PC.check_status_line(ROOT), [])

    def test_a_missing_status_file_is_a_problem(self):
        self.assertTrue(any("cannot read" in p for p in PC.check_status_line(self.root / "nowhere")))

    def test_the_tracked_set_is_exactly_the_walk(self):
        self.commit()
        self.assertEqual(PC.check_tracked_set(self.root), [])
        self.assertEqual(PC.tracked_manifest_set(self.root), set(FZ.manifest_files(self.root)))

    def test_an_untracked_file_a_stray_json_an_edit_and_a_missing_path_are_found(self):
        self.commit()
        put(self.root, "audit/scratch.py")
        put(self.root, "prereg/v05/NEW_STUDY.json")
        (self.root / "SPEC.md").write_text("edited\n")
        problems = PC.check_tracked_set(self.root)
        self.assertIn("would enter the manifest but is not tracked by git: audit/scratch.py", problems)
        self.assertIn("would enter the manifest but is not tracked by git: prereg/v05/NEW_STUDY.json", problems)
        self.assertIn("the working file differs from its staged blob (line endings or an edit): SPEC.md", problems)
        (self.root / "SPEC_v0.5.md").unlink()
        self.assertTrue(any("listed path does not exist" in p or "SPEC_v0.5.md" in p for p in PC.check_tracked_set(self.root)))

    def test_a_tracked_file_the_walk_would_not_hash_is_found(self):
        put(self.root, "tests/__pycache__/x.pyc", "x")
        self.git("add", "-f", "tests/__pycache__/x.pyc")
        self.commit()
        self.assertIn("tracked by git but not hashed by the freeze walk: tests/__pycache__/x.pyc", PC.check_tracked_set(self.root))

    def test_the_review_folder_and_freeze_record_are_outside(self):
        self.commit()
        tracked = PC.tracked_manifest_set(self.root)
        for rel in ("prereg/v05/reviews/r1/report.json", "prereg/v05/FREEZE_RECORD.md", "prereg/v04/PRESTUDY.json", "README.md"):
            self.assertNotIn(rel, tracked)

    def test_line_endings_in_the_working_tree_are_found(self):
        self.commit()
        (self.root / "audit" / "c.py").write_bytes(b"x\r\n")
        put(self.root, "audit/d.py")
        self.commit()
        (self.root / "audit" / "d.py").write_bytes(b"audit/d.py\r\n")
        self.assertTrue(any("audit/d.py" in p for p in PC.check_tracked_set(self.root)))

    # ---- the gate tool
    def certs(self, **override):
        entry = {"verdict": "FALSIFIABLE", "body_sha256": "abc", "flags": [], "verify_exit": 0, **override}
        return {"t2": entry}

    def write_gate(self, tag="v0.5.1", certs=None, cert_hash="abc", files=None):
        doc = {"tag": tag, "certificates": certs if certs is not None else self.certs(),
               "files": files if files is not None else gate_file_hashes(self.root)}
        put(self.root, PC.GATE_TOOL_REL, json.dumps(doc))
        if cert_hash is not None:
            put(self.root, "audit/v05/gate/t2.cert.json", json.dumps({"body_sha256": cert_hash}))
        return doc

    def test_the_gate_tool_holds_when_the_hashes_are_the_current_ones(self):
        put(self.root, "audit/v05/gate/t2.cert.json", json.dumps({"body_sha256": "abc"}))
        self.write_gate()
        self.assertEqual(PC.check_gate_tool(self.root), [])

    def test_a_changed_added_or_removed_file_is_listed(self):
        put(self.root, "audit/v05/gate/t2.cert.json", json.dumps({"body_sha256": "abc"}))
        doc = self.write_gate()
        (self.root / "audit" / "__init__.py").write_text("changed\n")
        put(self.root, "tesaron/new.py")
        (self.root / "tesaron" / "__init__.py").unlink()
        problems = PC.check_gate_tool(self.root)
        self.assertIn("changed since the gate ran: audit/__init__.py", problems)
        self.assertIn("file not in GATE_TOOL: tesaron/new.py", problems)
        self.assertIn("GATE_TOOL lists a file that is gone: tesaron/__init__.py", problems)
        self.assertTrue(doc)

    def test_certificate_problems(self):
        put(self.root, "audit/v05/gate/t2.cert.json", json.dumps({"body_sha256": "abc"}))
        cases = (
            ({"certs": self.certs(verdict="WEAK")}, "verdict is 'WEAK'"),
            ({"certs": self.certs(verdict="NOT_FALSIFIABLE")}, "NOT_FALSIFIABLE"),
            ({"certs": self.certs(verify_exit=1)}, "verify_exit is 1"),
            ({"certs": self.certs(verify_exit=None)}, "verify_exit is None"),
            ({"certs": self.certs(verify_exit=True)}, "verify_exit is True"),
            ({"certs": self.certs(body_sha256="zzz")}, "differs from audit/v05/gate/t2.cert.json"),
            ({"certs": {}}, "no certificate for t2"),
            ({"certs": {**self.certs(), "g1": {}}}, "unknown study id: g1"),
            ({"tag": "v0.5.0"}, "tag is 'v0.5.0'"),
        )
        for kwargs, fragment in cases:
            self.write_gate(**kwargs)
            self.assertTrue(any(fragment in p for p in PC.check_gate_tool(self.root)), (fragment, PC.check_gate_tool(self.root)))

    def test_a_missing_certificate_file_or_gate_tool_is_refused(self):
        self.write_gate(cert_hash=None)
        self.assertTrue(any("cannot read audit/v05/gate/t2.cert.json" in p for p in PC.check_gate_tool(self.root)))
        (self.root / PC.GATE_TOOL_REL).write_text("{}", encoding="utf-8")
        self.assertEqual(PC.check_gate_tool(self.root), [f"{PC.GATE_TOOL_REL} has no file table"])
        (self.root / PC.GATE_TOOL_REL).unlink()
        self.assertTrue(PC.check_gate_tool(self.root)[0].startswith("cannot read"))

    def test_a_quick_certificate_and_gate_tool_files_are_not_hashed(self):
        put(self.root, "audit/v05/gate/t2.quick.cert.json")
        put(self.root, "audit/v03/gate/GATE_TOOL.json")
        put(self.root, PC.GATE_TOOL_REL)
        hashes = gate_file_hashes(self.root)
        self.assertFalse([k for k in hashes if k.endswith("GATE_TOOL.json") or k.endswith(".quick.cert.json")])

    # ---- the density study
    def density_starter(self, doc):
        def starter(repo, out):
            out.write_text(json.dumps(doc), encoding="utf-8")
            return 0, ""
        return starter

    committed = {"runtime_seconds": 12.5, "chosen_m": 4, "per_m": {"4": {"summary": {"median_seconds_per_world": 1.0, "n_valid": 100},
                                                                       "worlds": [{"seconds": 1.1, "x": 1}, {"seconds": 1.2, "x": 2}]}}}

    def test_the_density_study_reproduces_up_to_timing(self):
        put(self.root, PC.DENSITY_REL, json.dumps(self.committed))
        rerun = json.loads(json.dumps(self.committed))
        rerun["runtime_seconds"] = 99.0
        rerun["per_m"]["4"]["summary"]["median_seconds_per_world"] = 7.7
        for w in rerun["per_m"]["4"]["worlds"]:
            w["seconds"] = 5.5
        self.assertEqual(PC.check_density(self.root, starter=self.density_starter(rerun)), [])

    def test_a_different_density_study_is_found(self):
        put(self.root, PC.DENSITY_REL, json.dumps(self.committed))
        rerun = json.loads(json.dumps(self.committed))
        rerun["per_m"]["4"]["worlds"][1]["x"] = 3
        problems = PC.check_density(self.root, starter=self.density_starter(rerun))
        self.assertEqual(len(problems), 1)
        self.assertIn("first difference at /per_m/4/worlds[1]/x", problems[0])
        rerun = json.loads(json.dumps(self.committed))
        rerun["chosen_m"] = 5
        self.assertIn("/chosen_m", PC.check_density(self.root, starter=self.density_starter(rerun))[0])
        rerun = json.loads(json.dumps(self.committed))
        rerun["extra"] = 1
        self.assertTrue(PC.check_density(self.root, starter=self.density_starter(rerun)))

    def test_a_failing_or_missing_density_rerun(self):
        put(self.root, PC.DENSITY_REL, json.dumps(self.committed))
        self.assertIn("exit 3", PC.check_density(self.root, starter=lambda repo, out: (3, "boom"))[0])
        self.assertIn("boom", PC.check_density(self.root, starter=lambda repo, out: (3, "boom"))[0])
        self.assertTrue(PC.check_density(self.root, starter=lambda repo, out: (0, ""))[0].startswith("density study: cannot read"))
        (self.root / PC.DENSITY_REL).unlink()
        self.assertIn("does not exist", PC.check_density(self.root, starter=self.density_starter({}))[0])

    def test_the_timing_keys_stripped_are_exactly_the_three_of_prereg_section_6_3(self):
        self.assertEqual(PC.IGNORED_KEYS, ("runtime_seconds", "seconds", "median_seconds_per_world"))
        self.assertIn("apart from `runtime_seconds`, every `seconds` and every `median_seconds_per_world`", norm(PREREG))
        self.assertEqual(PC.strip_timing({"a": [{"seconds": 1, "b": 2}], "median_seconds_per_world": 3, "runtime_seconds": 4, "c": 5}),
                         {"a": [{"b": 2}], "c": 5})

    def test_the_real_density_study_is_what_the_check_would_compare(self):
        self.assertEqual(PC.DENSITY_REL, "prereg/v05/DENSITY_STUDY.json")
        self.assertTrue((ROOT / PC.DENSITY_REL).is_file())
        self.assertEqual(PC.DENSITY_MODULE, "audit.v05.density")

    # ---- the earlier manifests
    def test_the_earlier_manifests_must_still_verify(self):
        put(self.root, "SPEC.md", "a\n")
        for rel in ("prereg/FREEZE_v0.2.json", "prereg/v03/FREEZE_v0.3.json"):
            (self.root / Path(rel).parent).mkdir(parents=True, exist_ok=True)
            base_freeze.write_manifest([str(self.root / "SPEC.md")], str(self.root / rel), readonly=False)
        self.assertEqual(PC.check_earlier_manifests(self.root), [])
        (self.root / "SPEC.md").write_text("b\n")
        problems = PC.check_earlier_manifests(self.root)
        self.assertEqual(problems, ["prereg/FREEZE_v0.2.json: MODIFIED: ../SPEC.md", "prereg/v03/FREEZE_v0.3.json: MODIFIED: ../../SPEC.md"])
        self.assertTrue(PC.check_earlier_manifests(self.root / "nowhere")[0].startswith("cannot verify"))

    def test_the_real_earlier_manifests_verify_today(self):
        self.assertEqual(PC.check_earlier_manifests(ROOT), [])

    # ---- the whole check and the command line
    def test_run_checks_selects_checks_and_the_command_line_exit_codes(self):
        put(self.root, PC.PREREG_REL, "\n".join(["# t", "", PC.FROZEN_STATUS_LINE, ""]) + "\n")
        put(self.root, PC.SPEC_REL, "\n".join(["# t", "", PC.SPEC_FROZEN_STATUS_LINE, ""]) + "\n")
        self.assertEqual(PC.run_checks(self.root, ("status",)), [])
        self.assertEqual(PC.main(["--status", "--repo", str(self.root)]), 0)
        put(self.root, PC.SPEC_REL, "# t\n\n**Status: draft.**\n")
        self.assertEqual(PC.main(["--status", "--repo", str(self.root)]), 1)
        self.assertEqual(PC.CHECKS, ("gate-tool", "tracked", "status", "density", "earlier"))
        self.assertTrue(PC.run_checks(self.root, ("gate-tool",)))  # no GATE_TOOL.json in the scratch repo


if __name__ == "__main__":
    unittest.main()
