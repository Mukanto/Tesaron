"""A3 (PREREG_v0.6 section 8 steps 10 and 11): the chain checks and the publication order of the salt, on scratch git repositories with
a local bare repository standing for the public remote (nothing here touches the real repository's git state; the check cannot pass
on the real repository yet because it has no freeze and no salt)."""

import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from audit import freeze as base_freeze
from audit.run_v02 import Refused
from audit.v06.confirm import access as ACCESS
from audit.v06.confirm import chain as CH
from audit.v06.confirm import salt as SALT

ROOT = Path(__file__).resolve().parent.parent
PREREG = (ROOT / "prereg" / "PREREG_v0.6.md").read_text(encoding="utf-8")
SKIP_GIT = os.environ.get("TESARON_SKIP_GIT_TESTS") == "1"
SALT_HEX = "ab" * 32
REAL_MANIFEST = ROOT / "prereg" / "v06" / "FREEZE_v0.6.json"
REAL_SALT = ROOT / "run" / "v06" / "SALT.json"


def snapshot(path: Path):
    return path.read_bytes() if path.exists() else None


REAL_MANIFEST_AT_IMPORT = snapshot(REAL_MANIFEST)
REAL_SALT_AT_IMPORT = snapshot(REAL_SALT)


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
    for rel in ("prereg/PREREG_v0.6.md", "SPEC.md", "SPEC_v0.3.md", "SPEC_v0.5.md", "prereg/v06/PLAN_v0.6_A7b.md",
                "tesaron/__init__.py", "audit/__init__.py", "audit/v06/confirm/run_v06.py", "pyproject.toml", "tests/test_a.py",
                "prereg/v06/DENSITY_STUDY_omega.json", "prereg/v06/PROVENANCE_v0.6.json"):
        put(root, rel, f"{rel}\n")
    put(root, ".gitignore", "run/v06/RUN_LOG.jsonl" + chr(10))  # the freeze commit's .gitignore lists the run log (PREREG 8.12, 3a-1)
    for rel in ("README.md", "LICENSE", "prereg/v06/FREEZE_RECORD.md", "prereg/v06/reviews/r1/report.json",
                "prereg/v06/sub/deep.json", "prereg/v05/PLAN.md", "run/v05/PER_WORLD.json"):
        put(root, rel, f"{rel}\n")
    put(root, ".gitattributes", "* text=auto eol=lf\n")


def manifest_files(root: Path) -> list:
    out = []
    for rel in CH.FROZEN_PATHS:
        p = root / rel
        if p.is_dir():
            for folder, dirs, names in os.walk(p):
                dirs[:] = sorted(d for d in dirs if d != "__pycache__")
                out += [Path(folder, n).relative_to(root).as_posix() for n in sorted(names)]
        else:
            out.append(rel)
    for p in sorted((root / "prereg" / "v06").glob("*.json")):
        rel = p.relative_to(root).as_posix()
        if CH.is_study_json(rel):
            out.append(rel)
    return sorted(set(out))


def write_manifest(root: Path, files=None) -> dict:
    return base_freeze.write_manifest([str(root / r) for r in (files or manifest_files(root))], str(root / CH.MANIFEST_REL),
                                      readonly=False)


class ConstantsTests(unittest.TestCase):
    def test_the_paths_are_the_prereg_section_9_list(self):
        self.assertEqual(CH.FROZEN_PATHS, ("prereg/PREREG_v0.6.md", "SPEC.md", "SPEC_v0.3.md", "SPEC_v0.5.md",
                                           "prereg/v06/PLAN_v0.6_A7b.md", "tesaron", "audit", "pyproject.toml", "tests"))
        section = PREREG[PREREG.index("## 9. Freeze"):PREREG.index("## 10.")]
        for needle in ("this file; `SPEC.md`, `SPEC_v0.3.md`, `SPEC_v0.5.md`; `prereg/v06/PLAN_v0.6_A7b.md`", "`tesaron/**` and `audit/**`",
                       "the `.json` files directly in `prereg/v06/` except the manifest", "`pyproject.toml` and `tests/**`",
                       "`prereg/v06/FREEZE_v0.6.json`"):
            self.assertIn(needle, " ".join(section.split()))
        self.assertEqual(CH.MANIFEST_REL, "prereg/v06/FREEZE_v0.6.json")
        self.assertEqual(CH.SALT_REL, "run/v06/SALT.json")
        self.assertIn("`run/v06/SALT.json`", " ".join(PREREG.split()))

    def test_the_tracked_set_function(self):
        names = ["SPEC.md", "audit/a.py", "prereg/v06/PLAN_v0.6_A7b.md", "prereg/v06/DENSITY_STUDY_omega.json",
                 "prereg/v06/FREEZE_v0.6.json", "prereg/v06/FREEZE_RECORD.md", "prereg/v06/reviews/r1/report.json",
                 "prereg/v06/sub/x.json", "prereg/v06/PROVENANCE_v0.6.json"]
        self.assertEqual(CH.tracked_manifest_files(names), {"SPEC.md", "audit/a.py", "prereg/v06/PLAN_v0.6_A7b.md",
                                                            "prereg/v06/DENSITY_STUDY_omega.json", "prereg/v06/PROVENANCE_v0.6.json"})

    def test_the_real_repository_has_neither_a_manifest_nor_a_salt_so_the_check_cannot_pass_on_it(self):
        self.assertEqual(snapshot(REAL_MANIFEST), REAL_MANIFEST_AT_IMPORT)
        self.assertEqual(snapshot(REAL_SALT), REAL_SALT_AT_IMPORT)
        if REAL_MANIFEST_AT_IMPORT is None:
            with self.assertRaises(CH.ChainFailure) as cm:
                CH.check(ROOT, read_addendum_digest=lambda repo: "0" * 64)
            self.assertEqual(cm.exception.code, "CHAIN_MANIFEST")


@unittest.skipIf(SKIP_GIT, "TESARON_SKIP_GIT_TESTS=1")
class GitRepoCase(unittest.TestCase):
    """A scratch repository whose `origin` is a local bare repository (the public remote of the tests)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(rmtree, self.tmp)
        self.count = 0
        self.fresh_repo()

    def fresh_repo(self):
        self.count += 1
        self.root = Path(self.tmp) / f"repo{self.count}"
        self.remote = Path(self.tmp) / f"remote{self.count}.git"
        self.root.mkdir()
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.remote)], check=True, capture_output=True)
        mini_tree(self.root)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "commit.gpgsign", "false")
        self.git("remote", "add", "origin", self.remote.as_posix())
        public = mock.patch.object(CH, "PUBLIC_URL", self.remote.as_posix())  # the local bare repository stands for the public one
        public.start()
        self.addCleanup(public.stop)

    def git(self, *args, check=True):
        res = subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True)
        if check:
            self.assertEqual(res.returncode, 0, res.stderr)
        return res.stdout.strip()

    def commit(self, msg="c"):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", msg)
        return self.git("rev-parse", "HEAD")

    def push(self, ref="HEAD", branch="main", force=False):
        """Publish `ref` as the branch `branch` of the public remote (origin/main follows when the branch is main)."""
        self.git("push", "-q", *(["-f"] if force else []), "origin", f"{ref}:refs/heads/{branch}")


def addendum_block(digest_text: str) -> str:
    return f"\n## Salt drawn (addendum)\n\n| Item | Value |\n|---|---|\n| Salt digest (SHA-256 of the decoded 32 bytes) | `{digest_text}` |\n"


class ChainBase(GitRepoCase):
    """The order of step 10: the freeze commit public, the digest addendum public in its own commit, the salt commit local."""

    def stage(self, push_freeze=True, push_addendum=True, push_salt=False, salt_doc=None, addendum="default", add_addendum=True,
              record=True, extra=(), ignore=()):
        if ignore:  # ignore rules of the FROZEN .gitignore: a later commit of it is refused by the chain (CHAIN_AFTER_FREEZE)
            gi = self.root / ".gitignore"
            gi.write_bytes(gi.read_bytes() + "".join(line + chr(10) for line in ignore).encode("utf-8"))
        self.commit("tree")
        manifest = write_manifest(self.root)
        self.freeze_commit = self.commit("freeze")
        self.core = manifest["core_sha256"]
        if push_freeze:
            self.push()
        self.addendum_commit = None
        if add_addendum:
            freeze_record = self.root / "prereg" / "v06" / "FREEZE_RECORD.md"
            digest_text = SALT.digest(SALT_HEX) if addendum == "default" else addendum
            freeze_record.write_bytes(freeze_record.read_bytes() + addendum_block(digest_text).encode("utf-8"))
            self.addendum_commit = self.commit("addendum")
            if push_addendum:
                self.push()
        doc = {"freeze_commit": self.freeze_commit, "core_sha256": self.core, "salt": SALT_HEX}
        doc.update(salt_doc or {})
        put(self.root, CH.SALT_REL, json.dumps(doc))
        if record:  # the Independent session's record is committed with SALT.json (step 10.4)
            put(self.root, SALT.RECORD_REL, "{}\n")
        for rel in extra:  # files that have no place after the freeze
            put(self.root, rel)
        self.salt_commit = self.commit("salt")
        if push_salt:
            self.push()

    def check(self, **kw):
        return CH.check(self.root, self.core, **kw)

    def refused(self, code, **kw):
        with self.assertRaises(CH.ChainFailure) as cm:
            self.check(**kw)
        self.assertEqual(cm.exception.code, code, str(cm.exception))
        self.assertIn(code, CH.CODES)



class ChainTests(ChainBase):
    # ------------------------------------------------------------------------------------------------ the common conditions
    def test_a_complete_chain_passes_in_mode_test_and_returns_the_proof(self):
        self.stage()
        res = self.check()
        self.assertEqual((res.core, res.salt, res.freeze_commit, res.salt_commit),
                         (self.core, SALT_HEX, self.freeze_commit, self.salt_commit))
        self.assertIs(CH.require_passed(res), res)
        self.assertEqual(CH.check(self.root).core, self.core)  # core optional
        self.assertEqual(self.git("rev-parse", "origin/main"), self.addendum_commit)  # the public main stops at the addendum

    def test_the_mode_must_be_test_or_reproduce(self):
        self.stage()
        for bad in ("", "dev", None, "Test"):
            with self.assertRaises(ValueError):
                CH.check(self.root, mode=bad)

    def test_the_entry_file_must_be_listed_in_the_manifest(self):
        self.stage()
        self.assertEqual(self.check(entry=self.root / "audit" / "v06" / "confirm" / "run_v06.py").core, self.core)
        self.refused("CHAIN_ENTRY", entry=self.root / "audit" / "elsewhere.py")

    def test_a_missing_manifest_is_refused(self):
        self.commit("tree")
        self.core = "0" * 64
        self.refused("CHAIN_MANIFEST")

    def test_a_core_hash_that_is_not_the_manifests_is_refused(self):
        self.stage()
        self.core = "f" * 64
        self.refused("CHAIN_CORE_MISMATCH")

    def test_a_manifest_touched_by_two_commits_is_refused(self):
        self.stage()
        manifest = self.root / "prereg" / "v06" / "FREEZE_v0.6.json"
        manifest.write_text(manifest.read_text(encoding="utf-8") + " ", encoding="utf-8")
        self.commit("touch the manifest again")
        self.push()
        self.refused("CHAIN_MANIFEST_COMMIT")

    def test_the_public_remote_is_fetched_afresh(self):
        self.stage()
        self.refused("CHAIN_REMOTE_REFS", remote="nowhere", public_url="nowhere")  # the listing is the first thing that fails
        # a local remote-tracking ref that is stale is refreshed by the fetch: the remote moved on with a commit the clone lacks
        other = Path(self.tmp) / "other"
        subprocess.run(["git", "clone", "-q", self.remote.as_posix(), str(other)], check=True, capture_output=True)
        before = self.git("rev-parse", "origin/main")
        self.assertEqual(before, self.addendum_commit)
        subprocess.run(["git", "-c", "user.email=t@e.invalid", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "x"],
                       cwd=other, check=True, capture_output=True)
        subprocess.run(["git", "push", "-q", "origin", "HEAD:main"], cwd=other, check=True, capture_output=True)
        self.check()  # fetches: origin/main is now ahead of the addendum commit
        self.assertNotEqual(self.git("rev-parse", "origin/main"), before)

    def test_a_freeze_commit_that_is_not_on_origin_main_is_refused(self):
        self.stage(push_freeze=False, push_addendum=False)
        self.refused("CHAIN_REMOTE_REFS")  # the public remote holds nothing: an empty inventory is refused
        self.push(ref=self.git("rev-list", "--max-parents=0", "HEAD"))  # it holds only the root commit
        self.refused("CHAIN_FREEZE_NOT_PUSHED")

    def test_a_frozen_file_modified_in_the_working_tree_is_refused(self):
        self.stage()
        (self.root / "audit" / "__init__.py").write_text("edited\n")
        self.refused("CHAIN_MANIFEST")  # the manifest's hash of the file no longer matches

    def test_a_frozen_file_changed_after_the_freeze_commit_is_refused(self):
        self.stage()
        (self.root / "tests" / "test_a.py").write_text("edited\n")
        self.commit("edit after the freeze")
        self.refused("CHAIN_MANIFEST")  # a committed edit changes the file's bytes, which the manifest hashes

    def test_an_untracked_frozen_file_is_refused(self):
        self.stage()
        self.git("rm", "-q", "--cached", "tests/test_a.py")
        self.refused("CHAIN_FROZEN_TREE")

    def test_a_tracked_file_the_manifest_does_not_list_is_refused(self):
        self.commit("tree")
        manifest = write_manifest(self.root, manifest_files(self.root)[:-1])  # one file left out
        self.commit("freeze of a subset")
        self.core = manifest["core_sha256"]
        self.push()
        self.refused("CHAIN_COVERAGE")

    def test_a_stray_study_json_in_the_freeze_commit_is_refused_but_review_files_are_not_needed(self):
        put(self.root, "prereg/v06/STRAY.json", "{}")
        self.commit("tree")
        manifest = write_manifest(self.root, [f for f in manifest_files(self.root) if f != "prereg/v06/STRAY.json"])
        self.commit("freeze")
        self.core = manifest["core_sha256"]
        self.push()
        with self.assertRaises(CH.ChainFailure) as cm:
            self.check()
        self.assertEqual(cm.exception.code, "CHAIN_COVERAGE")
        self.assertIn("prereg/v06/STRAY.json", str(cm.exception))

    def test_every_failure_has_its_own_code(self):
        self.assertEqual(len(set(CH.CODES)), len(CH.CODES))

    # ------------------------------------------------------------------------------------------------ the salt file
    def test_a_salt_file_that_is_missing_or_untracked_is_refused(self):
        self.stage()
        self.git("rm", "-q", "--cached", CH.SALT_REL)
        self.refused("CHAIN_SALT_FILE")

    def test_a_salt_file_modified_after_its_commit_is_refused(self):
        self.stage()
        (self.root / CH.SALT_REL).write_text("{}", encoding="utf-8")
        self.refused("CHAIN_SALT_FILE")

    def test_a_salt_file_touched_by_two_commits_is_refused(self):
        self.stage()
        put(self.root, CH.SALT_REL, json.dumps({"freeze_commit": self.freeze_commit, "core_sha256": self.core, "salt": "cd" * 32}))
        self.commit("a second salt")
        self.refused("CHAIN_SALT_COMMIT")

    def test_a_salt_naming_another_freeze_commit_or_core_hash_is_refused(self):
        for doc in ({"freeze_commit": "0" * 40}, {"core_sha256": "f" * 64}):
            self.fresh_repo()
            self.stage(salt_doc=doc)
            self.refused("CHAIN_SALT_CONTENT")

    def test_a_salt_that_is_not_64_lower_case_hex_digits_is_refused(self):
        for bad in ("short", "AB" * 32, "zz" * 32, 12345, None):
            self.fresh_repo()
            self.stage(salt_doc={"salt": bad})
            self.refused("CHAIN_SALT_CONTENT")

    def test_an_unreadable_salt_file_is_refused(self):
        self.stage()
        put(self.root, CH.SALT_REL, "{not json")
        self.git("add", "-A")
        self.git("commit", "-q", "--amend", "-m", "salt")  # still one commit that touches the file
        self.refused("CHAIN_SALT_CONTENT")

    # ------------------------------------------------------------------------------------------------ the addendum
    def test_the_addendum_commit_must_exist_exactly_once_and_be_public(self):
        self.stage(add_addendum=False)
        self.refused("CHAIN_ADDENDUM_COMMIT")  # no commit changed the freeze record after the freeze
        self.fresh_repo()
        self.stage(push_addendum=False)
        self.refused("CHAIN_ADDENDUM_NOT_PUBLIC")  # an addendum not yet on origin/main
        self.fresh_repo()
        self.stage()
        record = self.root / "prereg" / "v06" / "FREEZE_RECORD.md"
        record.write_bytes(record.read_bytes() + b"more\n")
        self.commit("a second change of the record")
        self.refused("CHAIN_ADDENDUM_COMMIT")

    def test_the_digest_must_be_the_addendums(self):
        self.stage(addendum="0" * 64)
        self.refused("CHAIN_ADDENDUM_MISMATCH")
        self.fresh_repo()
        self.stage()
        self.assertEqual(self.check(read_addendum_digest=lambda repo: SALT.digest(SALT_HEX)).salt, SALT_HEX)
        self.refused("CHAIN_ADDENDUM_MISMATCH", read_addendum_digest=lambda repo: hashlib.sha256(SALT_HEX.encode()).hexdigest())
        self.refused("CHAIN_ADDENDUM_MISMATCH", read_addendum_digest=lambda repo: None)

    def test_an_unreadable_addendum_is_refused(self):
        self.stage(addendum="not hex")
        self.refused("CHAIN_ADDENDUM_UNREADABLE")

    # ------------------------------------------------------------------------------------------------ mode test: the salt is not public
    def test_a_salt_commit_pushed_to_the_public_main_fails_mode_test(self):
        self.stage(push_salt=True)
        self.refused("CHAIN_SALT_PUBLIC")

    def test_a_salt_commit_pushed_to_a_side_branch_fails_mode_test(self):
        self.stage()
        self.push(branch="side")
        self.refused("CHAIN_SALT_PUBLIC")

    def test_a_salt_commit_tagged_on_the_remote_fails_mode_test(self):
        self.stage()
        self.git("tag", "light")
        self.git("push", "-q", "origin", "refs/tags/light")
        self.refused("CHAIN_SALT_PUBLIC")
        self.fresh_repo()
        self.stage()
        self.git("tag", "-a", "annotated", "-m", "t")
        self.git("push", "-q", "origin", "refs/tags/annotated")
        self.refused("CHAIN_SALT_PUBLIC")

    def test_a_remote_ref_that_contains_the_salt_commit_through_a_descendant_fails_mode_test(self):
        self.stage()
        self.git("commit", "-q", "--allow-empty", "-m", "after the salt")
        self.push(branch="elsewhere")  # the remote branch is a descendant of the salt commit
        self.refused("CHAIN_SALT_PUBLIC")

    def test_a_remote_ref_that_cannot_be_compared_is_refused(self):
        self.stage()
        with mock.patch.object(CH, "_ancestor_rc", return_value=128):  # git cannot decide
            self.refused("CHAIN_REMOTE_REFS")

        def broken(repo, remote):
            raise Refused("cannot list")

        self.refused("CHAIN_REMOTE_REFS", list_refs=broken)

    def test_the_inventory_is_the_refs_without_head_and_the_check_passes_with_branches_and_tags(self):
        self.stage()
        self.push(branch="side", ref=self.git("rev-list", "--max-parents=0", "HEAD"))
        self.git("tag", "-a", "t1", "-m", "t", self.freeze_commit)
        self.git("push", "-q", "origin", "refs/tags/t1")
        listing = CH.remote_refs(self.root, "origin")
        names = {ref for _, ref in listing}
        self.assertTrue({"refs/heads/main", "refs/heads/side", "refs/tags/t1"} <= names)
        self.assertNotIn("HEAD", names)
        self.assertFalse([n for n in names if n.endswith("^{}")])  # no peeled lines
        self.assertTrue(all(re.fullmatch("[0-9a-f]{40}", sha) for sha, _ in listing))
        self.assertTrue(self.check())  # none of them contains the salt commit

    def test_the_salt_commit_must_descend_from_the_addendum_commit(self):
        # F -> A (public main); the salt commit S is built on F, not on A; HEAD merges A into S
        self.commit("tree")
        manifest = write_manifest(self.root)
        self.freeze_commit = self.commit("freeze")
        self.core = manifest["core_sha256"]
        self.push()
        self.git("checkout", "-q", "-b", "addendum_line")
        record = self.root / "prereg" / "v06" / "FREEZE_RECORD.md"
        record.write_bytes(record.read_bytes() + addendum_block(SALT.digest(SALT_HEX)).encode("utf-8"))
        addendum = self.commit("addendum")
        self.push(branch="main")
        self.git("checkout", "-q", "main")
        self.git("checkout", "-q", "-b", "salt_line", self.freeze_commit)
        put(self.root, CH.SALT_REL, json.dumps({"freeze_commit": self.freeze_commit, "core_sha256": self.core, "salt": SALT_HEX}))
        salt = self.commit("salt")
        self.git("merge", "-q", "--no-edit", "addendum_line")
        for mode in CH.MODES:
            with self.assertRaises(CH.ChainFailure) as cm:
                CH.salt_commit_location_rule(self.root, self.freeze_commit, addendum, salt, mode)
            self.assertEqual(cm.exception.code, "CHAIN_SALT_ORDER")
        with self.assertRaises(CH.ChainFailure) as cm:  # a salt commit that is the addendum commit itself is no descendant either
            CH.salt_commit_location_rule(self.root, self.freeze_commit, addendum, addendum)
        self.assertEqual(cm.exception.code, "CHAIN_SALT_ORDER")
        # through the whole check the merge commit is a second commit that touches SALT.json, which is refused as well
        self.refused("CHAIN_SALT_COMMIT")

    def test_a_salt_commit_before_the_addendum_commit_is_an_order_failure_whatever_else_would_fail(self):
        """Discriminating: linear history freeze -> salt commit -> addendum commit, the addendum pushed to the public main (so the
        salt commit is public as well). Every earlier check passes: the manifest, the frozen tree, the single salt commit, the single
        addendum commit and its publication. Without the order check running first the next check would answer CHAIN_SALT_PUBLIC;
        the exact code CHAIN_SALT_ORDER therefore shows that the addendum-before-salt rule is evaluated before the remote checks."""
        self.commit("tree")
        manifest = write_manifest(self.root)
        self.freeze_commit = self.commit("freeze")
        self.core = manifest["core_sha256"]
        self.push()
        put(self.root, CH.SALT_REL, json.dumps({"freeze_commit": self.freeze_commit, "core_sha256": self.core, "salt": SALT_HEX}))
        self.salt_commit = self.commit("salt")
        record = self.root / "prereg" / "v06" / "FREEZE_RECORD.md"
        record.write_bytes(record.read_bytes() + addendum_block(SALT.digest(SALT_HEX)).encode("utf-8"))
        self.addendum_commit = self.commit("addendum")
        self.push()  # the public main now holds the addendum and, below it, the salt commit
        self.refused("CHAIN_SALT_ORDER")
        self.assertTrue(CH.is_ancestor(self.root, self.salt_commit, "origin/main"))

    def test_the_salt_commit_must_be_an_ancestor_of_head(self):
        self.stage()
        # on a detached HEAD at the addendum commit the salt commit is not an ancestor of HEAD
        self.git("checkout", "-q", "--detach", self.addendum_commit)
        with self.assertRaises(CH.ChainFailure) as cm:
            CH.salt_commit_location_rule(self.root, self.freeze_commit, self.addendum_commit, self.salt_commit)
        self.assertEqual(cm.exception.code, "CHAIN_SALT_NOT_IN_HEAD")
        self.git("checkout", "-q", "main")
        CH.salt_commit_location_rule(self.root, self.freeze_commit, self.addendum_commit, self.salt_commit)  # holds on main

    def test_a_dirty_working_tree_is_refused(self):
        self.stage()
        (self.root / "README.md").write_text("changed\n")  # tracked, not frozen
        self.refused("CHAIN_TREE_DIRTY")
        self.git("checkout", "--", "README.md")
        self.check()
        put(self.root, "scratch.txt", "x\n")  # untracked
        self.refused("CHAIN_TREE_DIRTY")

    def test_an_untracked_file_is_refused_even_if_git_is_configured_to_hide_untracked_files(self):
        """N2: `status.showUntrackedFiles no` would hide the file from a plain `git status --porcelain`."""
        self.stage()
        self.git("config", "status.showUntrackedFiles", "no")
        self.check()
        put(self.root, "scratch.txt", "x\n")
        self.refused("CHAIN_TREE_DIRTY")
        (self.root / "scratch.txt").unlink()
        self.check()
        put(self.root, "newdir/deeper/scratch.txt", "x\n")  # an untracked file in a new directory
        self.refused("CHAIN_TREE_DIRTY")

    def test_a_failing_status_command_is_refused(self):
        self.stage()
        real = subprocess.run

        def failing(cmd, *a, **kw):
            if "status" in cmd and "--untracked-files=all" in cmd:  # the chain's own status call
                return subprocess.CompletedProcess(cmd, 128, "", "fatal")
            return real(cmd, *a, **kw)

        with mock.patch.object(CH.subprocess, "run", failing):
            self.refused("CHAIN_TREE_DIRTY")

    def test_a_failing_status_with_empty_output_in_the_frozen_tree_check_gives_its_own_code(self):
        """The frozen `check_frozen_tree` indexes the first line of an empty status output (IndexError). The chain gives every
        failure its own code, so the uncoded exception becomes CHAIN_FROZEN_TREE."""
        self.stage()
        real = subprocess.run

        def failing(cmd, *a, **kw):
            c = list(cmd)
            if c[:3] == ["git", "status", "--porcelain"] and "--untracked-files=all" not in c:  # the frozen helper's call
                return subprocess.CompletedProcess(cmd, 128, "", "")
            return real(cmd, *a, **kw)

        with mock.patch.object(CH.subprocess, "run", failing):
            with self.assertRaises(CH.ChainFailure) as cm:
                self.check()
        self.assertEqual(cm.exception.code, "CHAIN_FROZEN_TREE")
        self.assertIn("IndexError in check_frozen_tree", str(cm.exception))

    def test_step_passes_a_chain_failure_and_converts_every_other_exception_but_not_a_base_exception(self):
        own = CH.ChainFailure("CHAIN_TREE_DIRTY", "x")

        def raises(exc):
            def fn():
                raise exc
            return fn

        with self.assertRaises(CH.ChainFailure) as cm:
            CH._step("CHAIN_MANIFEST", raises(own))
        self.assertIs(cm.exception, own)  # unchanged
        for exc, text in ((Refused("r"), "r"), (IndexError("i"), "IndexError in fn"), (KeyError("k"), "KeyError in fn"),
                          (OSError("o"), "OSError in fn")):
            with self.assertRaises(CH.ChainFailure) as cm:
                CH._step("CHAIN_COVERAGE", raises(exc))
            self.assertEqual(cm.exception.code, "CHAIN_COVERAGE")
            self.assertIn(text, str(cm.exception))
        with self.assertRaises(KeyboardInterrupt):
            CH._step("CHAIN_COVERAGE", raises(KeyboardInterrupt()))
        self.assertEqual(CH._step("CHAIN_COVERAGE", lambda a, b=2: a + b, 1), 3)

    def test_an_uncoded_exception_of_any_frozen_helper_step_gives_that_steps_code(self):
        self.stage()
        for name, code in (("verify_freeze", "CHAIN_MANIFEST"), ("unique_commit", "CHAIN_MANIFEST_COMMIT"),
                           ("check_pushed", "CHAIN_FREEZE_NOT_PUSHED"), ("check_coverage", "CHAIN_COVERAGE"),
                           ("check_committed_clean", "CHAIN_SALT_FILE")):
            with mock.patch.object(CH, name, side_effect=RuntimeError("boom")):
                self.refused(code)
        with mock.patch.object(CH, "is_ancestor", side_effect=RuntimeError("boom")):
            self.refused("CHAIN_SALT_ORDER")
        with mock.patch.object(CH, "_ancestor_rc", side_effect=RuntimeError("boom")):
            self.refused("CHAIN_REMOTE_REFS")

    # ------------------------------------------------------------------------------------------------ mode reproduce
    def test_mode_reproduce_needs_the_salt_commit_on_the_public_main(self):
        self.stage()
        self.refused("CHAIN_SALT_NOT_PUBLIC", mode="reproduce")  # still local
        self.push()
        res = self.check(mode="reproduce")
        self.assertEqual(res.salt_commit, self.salt_commit)
        self.refused("CHAIN_SALT_PUBLIC")  # once published, mode test refuses

    def test_mode_reproduce_keeps_the_other_conditions(self):
        self.stage(push_addendum=False)  # the remote main stops before the addendum
        self.refused("CHAIN_ADDENDUM_NOT_PUBLIC", mode="reproduce")
        self.fresh_repo()
        self.stage(push_salt=True)
        (self.root / "README.md").write_text("changed\n")
        self.refused("CHAIN_TREE_DIRTY", mode="reproduce")
        self.fresh_repo()
        self.stage(push_salt=True, addendum="0" * 64)
        self.refused("CHAIN_ADDENDUM_MISMATCH", mode="reproduce")

    def test_the_location_rule_is_one_named_function_that_takes_the_mode(self):
        import inspect

        params = list(inspect.signature(CH.salt_commit_location_rule).parameters)
        self.assertEqual(params[:5], ["repo", "freeze_commit", "addendum_commit", "salt_commit", "mode"])
        self.assertEqual(CH.MODES, ("test", "reproduce"))


def bare(remote: Path, *args) -> str:
    res = subprocess.run(["git", *args], cwd=remote, capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    return res.stdout.strip()


class RemoteInventoryTests(ChainBase):
    """The inventory, the private namespace and the real comparison of every advertised ref (Q18 (a))."""

    def other_clone(self):
        other = Path(self.tmp) / f"other{self.count}"
        subprocess.run(["git", "clone", "-q", self.remote.as_posix(), str(other)], check=True, capture_output=True)
        return other

    def remote_only_commit(self, ref):
        """A commit that exists only on the remote (made in another clone, on top of the addendum commit) under `ref`."""
        other = self.other_clone()
        env = ["-c", "user.email=t@e.invalid", "-c", "user.name=t"]
        subprocess.run(["git", *env, "commit", "-q", "--allow-empty", "-m", "remote only"], cwd=other, check=True, capture_output=True)
        sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=other, capture_output=True, text=True).stdout.strip()
        subprocess.run(["git", "push", "-q", "origin", f"{sha}:{ref}"], cwd=other, check=True, capture_output=True)
        return sha

    def has_object(self, sha):
        return subprocess.run(["git", "cat-file", "-e", sha + "^{commit}"], cwd=self.root, capture_output=True).returncode == 0

    def test_heads_tags_and_pull_refs_that_do_not_contain_the_salt_commit_pass(self):
        self.stage()
        self.push(branch="side", ref=self.freeze_commit)
        self.git("tag", "light", self.freeze_commit)
        self.git("tag", "-a", "annotated", "-m", "t", self.addendum_commit)
        self.git("push", "-q", "origin", "refs/tags/light", "refs/tags/annotated")
        self.git("push", "-q", "origin", f"{self.addendum_commit}:refs/pull/1/merge")
        only_remote = self.remote_only_commit("refs/pull/1/head")
        self.assertFalse(self.has_object(only_remote))  # not local before the check
        self.assertTrue(self.check())
        self.assertTrue(self.has_object(only_remote))  # the namespace fetch made it comparable
        self.assertEqual(self.git("rev-parse", "refs/audit-v06/remote/refs/pull/1/head"), only_remote)

    def test_the_salt_commit_or_a_descendant_under_a_pull_ref_fails(self):
        self.stage()
        self.git("push", "-q", "origin", f"{self.salt_commit}:refs/pull/1/head")
        self.refused("CHAIN_SALT_PUBLIC")
        self.fresh_repo()
        self.stage()
        self.git("commit", "-q", "--allow-empty", "-m", "after the salt")
        self.git("push", "-q", "origin", "HEAD:refs/pull/1/head")  # a descendant
        self.refused("CHAIN_SALT_PUBLIC")

    def test_a_merge_commit_under_refs_pull_merge_that_contains_the_salt_commit_fails(self):
        self.stage()
        self.git("checkout", "-q", "-b", "side", self.freeze_commit)
        self.git("commit", "-q", "--allow-empty", "-m", "side work")
        self.git("merge", "-q", "--no-edit", self.salt_commit)
        merge = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", "main")
        self.git("push", "-q", "origin", f"{merge}:refs/pull/1/merge")
        self.refused("CHAIN_SALT_PUBLIC")

    def test_an_annotated_tag_on_the_salt_commit_fails_through_peeling(self):
        self.stage()
        self.git("tag", "-a", "annotated", "-m", "t", self.salt_commit)
        self.git("push", "-q", "origin", "refs/tags/annotated")
        tag_object = self.git("rev-parse", "annotated")
        self.assertNotEqual(tag_object, self.salt_commit)  # the advertised id is the tag object, not the commit
        with self.assertRaises(CH.ChainFailure) as cm:
            self.check()
        self.assertEqual(cm.exception.code, "CHAIN_SALT_PUBLIC")
        self.assertIn("refs/tags/annotated", str(cm.exception))

    def test_a_tag_that_points_at_a_tree_or_a_blob_is_unresolved(self):
        self.stage()
        self.git("tag", "treetag", self.git("rev-parse", "HEAD^{tree}"))
        self.git("push", "-q", "origin", "refs/tags/treetag")
        self.refused("CHAIN_REMOTE_UNRESOLVED")
        self.fresh_repo()
        self.stage()
        blob = self.git("hash-object", "-w", "README.md")
        self.git("tag", "blobtag", blob)
        self.git("push", "-q", "origin", "refs/tags/blobtag")
        self.refused("CHAIN_REMOTE_UNRESOLVED")

    def test_an_inventory_that_changes_between_the_two_listings_is_refused(self):
        self.stage()
        calls = []

        def listing(repo, remote):
            calls.append(1)
            real = CH.remote_refs(repo, remote)
            return real if len(calls) == 1 else real + [("1" * 40, "refs/heads/appeared")]

        self.refused("CHAIN_REMOTE_CHANGED", list_refs=listing)
        self.assertEqual(len(calls), 2)
        calls.clear()

        def vanishing(repo, remote):
            calls.append(1)
            real = CH.remote_refs(repo, remote)
            return real if len(calls) == 1 else real[:-1]

        self.push(branch="side", ref=self.freeze_commit)
        self.refused("CHAIN_REMOTE_CHANGED", list_refs=vanishing)

    def test_a_ref_deleted_on_the_remote_between_the_listing_and_the_fetch_is_a_fetch_failure(self):
        self.stage()
        self.push(branch="side", ref=self.freeze_commit)
        calls = []

        def listing(repo, remote):
            calls.append(1)
            real = CH.remote_refs(repo, remote)
            if len(calls) == 1:
                bare(self.remote, "update-ref", "-d", "refs/heads/side")  # gone after the listing
            return real

        self.refused("CHAIN_REMOTE_FETCH", list_refs=listing)
        self.assertEqual(len(calls), 1)

    def test_a_listing_of_a_ref_that_cannot_be_fetched_is_a_fetch_failure(self):
        self.stage()
        self.refused("CHAIN_REMOTE_FETCH", list_refs=lambda repo, remote: CH.remote_refs(repo, remote) + [("1" * 40, "refs/heads/ghost")])

    def test_a_remote_that_cannot_be_listed_gives_the_listing_refusal_first(self):
        self.stage()
        self.refused("CHAIN_REMOTE_REFS", remote="nowhere", public_url="nowhere")  # the address is the expected one: the listing is what fails

    def test_a_namespace_copy_or_origin_main_that_differs_from_the_advertised_id_is_a_mismatch(self):
        self.stage()
        elsewhere = self.freeze_commit

        def corrupt_namespace(repo, remote):
            self.git("update-ref", "refs/audit-v06/remote/refs/heads/main", elsewhere)

        self.refused("CHAIN_REMOTE_MISMATCH", after_fetch=corrupt_namespace)

        def corrupt_origin_main(repo, remote):
            self.git("update-ref", "refs/remotes/origin/main", elsewhere)

        self.refused("CHAIN_REMOTE_MISMATCH", after_fetch=corrupt_origin_main)
        self.refused("CHAIN_REMOTE_MISMATCH", mode="reproduce", after_fetch=corrupt_origin_main)

    def test_an_inventory_without_refs_heads_main_is_refused(self):
        self.stage()
        self.push(branch="side", ref=self.freeze_commit)
        self.refused("CHAIN_REMOTE_MISMATCH", list_refs=lambda repo, remote: [e for e in CH.remote_refs(repo, remote)
                                                                              if e[1] != "refs/heads/main"])

    def test_a_stale_namespace_ref_from_an_earlier_call_is_cleared(self):
        self.stage()
        self.git("update-ref", "refs/audit-v06/remote/refs/heads/stale", self.salt_commit)  # points at the salt commit
        self.assertTrue(self.check())  # the remote does not hold the salt commit: the stale copy never counts
        self.assertEqual(self.git("for-each-ref", "refs/audit-v06/remote/refs/heads/stale"), "")

    def test_the_decision_uses_the_advertised_inventory_only_never_the_local_namespace(self):
        self.stage()

        def plant(repo, remote):  # a namespace ref that is not advertised and points at the salt commit
            self.git("update-ref", "refs/audit-v06/remote/refs/heads/planted", self.salt_commit)

        self.assertTrue(self.check(after_fetch=plant))
        self.git("update-ref", "-d", "refs/audit-v06/remote/refs/heads/planted")

    def test_no_tag_is_fetched_into_the_local_tags(self):
        self.stage()
        self.git("tag", "-a", "published", "-m", "t", self.addendum_commit)
        self.git("push", "-q", "origin", "refs/tags/published")
        self.git("tag", "-d", "published")
        self.git("tag", "published", self.salt_commit)  # a local tag of the same name on a different commit: no clobber failure
        self.assertTrue(self.check())
        self.assertEqual(self.git("rev-parse", "refs/tags/published^{commit}"), self.salt_commit)

    def test_mode_reproduce_on_the_verified_main(self):
        self.stage()
        self.push()
        self.assertEqual(self.check(mode="reproduce").salt_commit, self.salt_commit)
        self.fresh_repo()
        self.stage()
        self.refused("CHAIN_SALT_NOT_PUBLIC", mode="reproduce")

    def test_the_second_listing_also_runs_in_mode_reproduce(self):
        self.stage()
        self.push()
        calls = []

        def listing(repo, remote):
            calls.append(1)
            real = CH.remote_refs(repo, remote)
            return real if len(calls) == 1 else real + [("2" * 40, "refs/heads/appeared")]

        self.refused("CHAIN_REMOTE_CHANGED", mode="reproduce", list_refs=listing)


class TreeCleanTests(ChainBase):
    """PREREG 8.10.5, "Ignored paths" (author, N2 extended on 2026-12-07): the clean tree counts ignored paths, file by file, in both modes; the only
    permitted entry is `!! run/v06/RUN_LOG.jsonl`. Every case runs on a hand-built temporary repository."""

    STATUS = ["git", "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false", "status", "--porcelain=v1", "-z", "--ignored=traditional",
              "--untracked-files=all"]

    def ignore(self, *lines):
        gi = self.root / ".gitignore"
        gi.write_bytes(gi.read_bytes() + "".join(line + chr(10) for line in lines).encode("utf-8"))
        self.commit("ignore")

    def status(self):
        res = subprocess.run(self.STATUS, cwd=self.root, capture_output=True)
        self.assertEqual(res.returncode, 0)
        return CH.parse_status_z(res.stdout)

    def dirty(self, mode="test"):
        self.refused("CHAIN_TREE_DIRTY", mode=mode)

    def test_the_command_is_exactly_the_one_of_the_prereg(self):
        self.assertEqual(list(CH.STATUS_COMMAND), self.STATUS)
        self.assertEqual(CH.ALLOWED_ENTRY, ("!!", "run/v06/RUN_LOG.jsonl"))

    def test_an_empty_status_and_the_ignored_run_log_alone_are_accepted_in_both_modes(self):
        self.stage(push_salt=True)
        self.check(mode="reproduce")
        put(self.root, "run/v06/RUN_LOG.jsonl", "{}" + chr(10))
        self.assertEqual(self.status(), [("!!", "run/v06/RUN_LOG.jsonl")])
        self.check(mode="reproduce")

    def test_an_ignored_run_log_is_accepted_in_mode_test(self):
        self.stage()
        self.check()
        put(self.root, "run/v06/RUN_LOG.jsonl", "{}" + chr(10))
        self.check()

    def test_an_ignored_pycache_file_is_refused_with_no_exemption(self):
        self.stage(ignore=("__pycache__/", "*.py[cod]"))
        self.check()
        put(self.root, "audit/__pycache__/x.cpython-314.pyc", "bytecode")
        self.assertIn(("!!", "audit/__pycache__/x.cpython-314.pyc"), self.status())
        self.dirty()

    def test_an_ignored_pycache_file_is_refused_in_mode_reproduce_too(self):
        self.stage(push_salt=True, ignore=("__pycache__/",))
        self.check(mode="reproduce")
        put(self.root, "tests/__pycache__/y.cpython-314.pyc", "bytecode")
        self.dirty("reproduce")

    def test_a_file_inside_an_ignored_directory_is_listed_one_by_one_and_refused(self):
        self.stage(ignore=("build/", ".venv/", "run_dev/"))
        self.check()
        for rel in ("build/sub/lib.txt", ".venv/Lib/x.txt", "run_dev/out.json"):
            put(self.root, rel)
            self.assertIn(("!!", rel), self.status())  # the file itself is listed, not only its directory
            self.dirty()
            rmtree(self.root / rel.split("/")[0])  # the whole directory: an emptied directory is refused by the file-system audit
            self.check()

    def test_a_file_hidden_by_the_git_info_exclude_file_is_refused(self):
        self.stage()
        with open(self.root / ".git" / "info" / "exclude", "ab") as fh:
            fh.write(b"hidden.txt\n")
        put(self.root, "hidden.txt")
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all"), "")  # an ordinary status does not show it
        self.assertEqual(self.status(), [("!!", "hidden.txt")])
        self.dirty()

    def test_a_file_hidden_by_core_excludesfile_is_refused(self):
        self.stage()
        excludes = Path(self.tmp) / "global_excludes"
        excludes.write_bytes(b"hidden2.txt\n")
        self.git("config", "core.excludesFile", excludes.as_posix())
        put(self.root, "hidden2.txt")
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all"), "")
        self.assertEqual(self.status(), [("!!", "hidden2.txt")])
        self.dirty()

    def test_a_file_whose_name_holds_a_space_is_refused_untracked_and_ignored(self):
        self.stage()
        put(self.root, "my file.txt")
        self.assertEqual(self.status(), [("??", "my file.txt")])
        self.dirty()
        (self.root / "my file.txt").unlink()
        self.ignore("*.cache")
        put(self.root, "a dir/with space.cache")
        self.assertEqual(self.status(), [("!!", "a dir/with space.cache")])
        self.dirty()

    def test_a_file_whose_name_holds_a_line_end_is_refused(self):
        self.stage()
        name = "line" + chr(10) + "end.txt"
        try:
            (self.root / name).write_bytes(b"x")
        except OSError:
            self.skipTest("this file system cannot hold a line end in a file name (Windows): the -z parsing is covered by the synthetic output tests")
        self.assertEqual(self.status(), [("??", name)])
        self.dirty()

    def test_the_run_log_that_is_not_ignored_is_an_untracked_entry_and_refused(self):
        self.stage()
        gi = self.root / ".gitignore"
        gi.write_bytes(b"# the entry is gone" + chr(10).encode())
        self.commit("no ignore line")
        put(self.root, "run/v06/RUN_LOG.jsonl", "{}" + chr(10))
        self.assertEqual(self.status(), [("??", "run/v06/RUN_LOG.jsonl")])
        self.dirty()

    def test_every_other_state_is_refused_untracked_modified_staged_deleted_renamed(self):
        self.stage()
        put(self.root, "scratch.txt")
        self.dirty()  # ??
        (self.root / "scratch.txt").unlink()
        (self.root / "README.md").write_bytes(b"changed" + chr(10).encode())
        self.assertEqual(self.status(), [(" M", "README.md")])
        self.dirty()  # M
        self.git("checkout", "--", "README.md")
        put(self.root, "new_tracked.txt")
        self.git("add", "new_tracked.txt")
        self.assertEqual(self.status(), [("A ", "new_tracked.txt")])
        self.dirty()  # A
        self.git("reset", "-q")
        (self.root / "new_tracked.txt").unlink()
        self.git("rm", "-q", "LICENSE")
        self.assertEqual(self.status(), [("D ", "LICENSE")])
        self.dirty()  # D
        self.git("reset", "-q", "--hard")
        self.git("mv", "LICENSE", "LICENSE2")
        self.assertEqual([x for x, _ in self.status()], ["R "])
        self.dirty()  # R

    def test_a_status_that_fails_or_cannot_be_parsed_is_refused_fail_closed(self):
        self.stage()
        real = subprocess.run

        def fake(stdout, code=0):
            def run(cmd, *a, **kw):
                if list(cmd) == self.STATUS:
                    return subprocess.CompletedProcess(cmd, code, stdout, b"")
                return real(cmd, *a, **kw)

            return run

        for stdout, code in ((b"", 128), (b"!! run/v06/RUN_LOG.jsonl", 0), (b"??x" + bytes(1), 0), (b"!!" + bytes(1), 0),
                             (b"R  new" + bytes(1), 0), (b"!! run/v06/RUN_LOG.jsonl" + bytes(1) + b"junk", 0)):
            with mock.patch.object(CH.subprocess, "run", fake(stdout, code)):
                self.dirty()
        with mock.patch.object(CH.subprocess, "run", fake(b"!! run/v06/RUN_LOG.jsonl" + bytes(1))):
            self.check()  # the one permitted entry, as NUL-terminated output
        with mock.patch.object(CH.subprocess, "run", fake(b"")):
            self.check()

    def test_a_second_ignored_entry_next_to_the_run_log_is_refused(self):
        self.stage()
        self.ignore("*.tmp")
        put(self.root, "run/v06/RUN_LOG.jsonl", "{}" + chr(10))
        put(self.root, "x.tmp")
        self.assertEqual(sorted(self.status()), [("!!", "run/v06/RUN_LOG.jsonl"), ("!!", "x.tmp")])
        self.dirty()
        put(self.root, "run/v06/RUN_LOG.jsonl.bak")  # a different path is not the exempt one (and is untracked)
        (self.root / "x.tmp").unlink()
        self.dirty()

    def test_the_parser_consumes_the_second_path_of_a_rename_or_a_copy_and_rejects_nonsense(self):
        nul = bytes(1)
        out = b"R  new name" + nul + b"old name" + nul + b"!! run/v06/RUN_LOG.jsonl" + nul + b"C  c1" + nul + b"c0" + nul + b"?? z" + nul
        self.assertEqual(CH.parse_status_z(out), [("R ", "new name"), ("!!", "run/v06/RUN_LOG.jsonl"), ("C ", "c1"), ("??", "z")])
        self.assertEqual(CH.parse_status_z(b""), [])
        self.assertEqual(CH.parse_status_z(b"?? a" + nul + b"?? b" + nul), [("??", "a"), ("??", "b")])
        for bad in (b"?? a", b"??a" + nul, b"?" + nul, b"R  only" + nul, b"?? a" + nul + b"x" + nul):
            with self.assertRaises(ValueError):
                CH.parse_status_z(bad)


class IndexFlagTests(ChainBase):
    """PREREG 8.10.5, "Index flags and caches" (author, 2026-12-07): every tracked path carries the tag `H` in `git ls-files -v`, read with the
    file-system monitor and the untracked cache switched off; any other tag is a pre-run failure (CHAIN_INDEX_FLAGS), in both modes. Flags are not removed."""

    COMMAND = ["git", "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false", "ls-files", "-v", "--full-name", "-z"]

    def tags(self):
        res = subprocess.run(self.COMMAND, cwd=self.root, capture_output=True)
        self.assertEqual(res.returncode, 0)
        return CH.parse_index_flags(res.stdout)

    def test_the_command_is_exactly_the_one_of_the_prereg_and_the_code_is_registered(self):
        self.assertEqual(list(CH.INDEX_COMMAND), self.COMMAND)
        self.assertIn("CHAIN_INDEX_FLAGS", CH.CODES)
        self.assertIn("CHAIN_FS_AUDIT", CH.CODES)

    def staged(self, mode):
        """A fresh repository staged for `mode` (reproduce needs the salt commit public, test needs it local)."""
        self.fresh_repo()
        self.stage(push_salt=(mode == "reproduce"))

    def test_a_clean_index_passes_in_both_modes(self):
        for mode in ("test", "reproduce"):
            self.staged(mode)
            self.assertEqual({tag for tag, _ in self.tags()}, {"H"})
            self.check(mode=mode)

    def test_the_order_is_index_flags_then_clean_tree_then_file_system(self):
        self.stage()
        self.git("update-index", "--assume-unchanged", "README.md")
        put(self.root, "scratch.txt")  # untracked too: the earlier check names the failure
        self.refused("CHAIN_INDEX_FLAGS")

    def test_assume_unchanged_is_refused_naming_the_first_path_and_the_tag_in_both_modes(self):
        for mode in ("test", "reproduce"):
            self.staged(mode)
            self.git("update-index", "--assume-unchanged", "README.md")
            self.assertIn(("h", "README.md"), self.tags())
            with self.assertRaises(CH.ChainFailure) as cm:
                self.check(mode=mode)
            self.assertEqual(cm.exception.code, "CHAIN_INDEX_FLAGS")
            self.assertIn("README.md", str(cm.exception))
            self.assertIn("`h`", str(cm.exception))
            self.assertIn(("h", "README.md"), self.tags())  # the flag is never removed automatically

    def test_assume_unchanged_hides_a_change_from_the_default_status_and_is_still_refused(self):
        self.stage()
        self.git("update-index", "--assume-unchanged", "README.md")
        (self.root / "README.md").write_bytes(b"changed" + chr(10).encode())
        self.assertEqual(self.git("status", "--porcelain"), "")  # the hidden change
        self.refused("CHAIN_INDEX_FLAGS")

    def test_skip_worktree_is_refused(self):
        self.stage()
        self.git("update-index", "--skip-worktree", "LICENSE")
        self.assertIn(("S", "LICENSE"), self.tags())
        with self.assertRaises(CH.ChainFailure) as cm:
            self.check()
        self.assertEqual(cm.exception.code, "CHAIN_INDEX_FLAGS")
        self.assertIn("`S`", str(cm.exception))
        self.assertIn("LICENSE", str(cm.exception))

    def test_an_unmerged_entry_from_a_conflicting_merge_is_refused(self):
        self.stage()
        self.git("checkout", "-q", "-b", "side")
        put(self.root, "README.md", "side" + chr(10))
        self.commit("side")
        self.git("checkout", "-q", "main")
        put(self.root, "README.md", "main" + chr(10))
        self.commit("main")
        merge = subprocess.run(["git", "merge", "side"], cwd=self.root, capture_output=True, text=True)
        self.assertNotEqual(merge.returncode, 0)  # a conflict
        self.assertIn(("M", "README.md"), self.tags())
        with self.assertRaises(CH.Refused) as only:
            CH._index_flags(self.root)
        self.assertIn("`M`", str(only.exception))
        self.assertIn("README.md", str(only.exception))
        self.refused("CHAIN_INDEX_FLAGS")

    def test_a_failing_or_unreadable_listing_is_refused_fail_closed(self):
        self.stage()
        real = subprocess.run

        def fake(stdout, code=0):
            def run(cmd, *a, **kw):
                if list(cmd) == self.COMMAND:
                    return subprocess.CompletedProcess(cmd, code, stdout, b"")
                return real(cmd, *a, **kw)

            return run

        nul = bytes(1)
        for stdout, code in ((b"", 128), (b"H a" + nul, 1), (b"H a", 0), (b"Ha" + nul, 0), (b"H" + nul, 0), (b"H a" + nul + b"h b" + nul, 0)):
            with mock.patch.object(CH.subprocess, "run", fake(stdout, code)):
                self.refused("CHAIN_INDEX_FLAGS")
        with mock.patch.object(CH.subprocess, "run", fake(b"H a" + nul + b"H b c" + nul)):  # every tag H: the step passes (a later step may still refuse)
            CH._index_flags(self.root)

    def test_the_parser_reads_tag_space_path_entries(self):
        nul = bytes(1)
        self.assertEqual(CH.parse_index_flags(b"H a b.txt" + nul + b"h x" + nul + b"S y/z" + nul), [("H", "a b.txt"), ("h", "x"), ("S", "y/z")])
        self.assertEqual(CH.parse_index_flags(b""), [])
        for bad in (b"H a", b"Ha" + nul, b"H " + nul, b"" + nul, b"H a" + nul + b"junk"):
            with self.assertRaises(ValueError):
                CH.parse_index_flags(bad)


class FsMonitorTests(ChainBase):
    """The author's mandatory test (2026-12-07, "Index flags and caches"): a file-system monitor that reports no changes marks the tracked files
    "valid" in the index; a plain `git status` then misses a real change, while the chain's status (monitor and untracked cache switched off) sees it."""

    def hook_repo(self, mode="test"):
        self.stage(push_salt=(mode == "reproduce"))
        hook = Path(self.tmp) / "fsmonitor-hook.sh"  # outside the repository; protocol version 2: a token, no path (nothing changed)
        hook.write_bytes(b"#!/bin/sh" + chr(10).encode() + b"printf 'tok1\\0'" + chr(10).encode())
        os.chmod(hook, 0o755)  # git on Linux runs a hook only when it is executable
        self.git("config", "core.fsmonitor", hook.as_posix())
        self.git("status", "--porcelain")  # fills the index with the monitor's token and the valid bits
        self.git("status", "--porcelain")
        listing = self.git("ls-files", "-f")
        self.assertTrue(any(line.startswith("h ") for line in listing.splitlines()), listing)  # the precondition: lower-case tags (fsmonitor-valid)

    def test_a_change_hidden_by_a_monitor_is_missed_by_the_default_status_and_caught_by_the_chain(self):
        self.hook_repo()
        (self.root / "README.md").write_bytes(b"a real change, longer than the original" + chr(10).encode())
        self.assertEqual(self.git("status", "--porcelain"), "")  # the default status is blind: for documentation
        res = subprocess.run(["git", "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false", "status", "--porcelain"], cwd=self.root,
                             capture_output=True, text=True)
        self.assertEqual(res.stdout, " M README.md" + chr(10))  # without the monitor the change is there
        with self.assertRaises(CH.Refused):
            CH._tree_clean(self.root)
        self.refused("CHAIN_TREE_DIRTY")

    def test_the_same_change_is_caught_in_mode_reproduce(self):
        self.fresh_repo()
        self.hook_repo("reproduce")
        (self.root / "README.md").write_bytes(b"a real change, longer than the original" + chr(10).encode())
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.refused("CHAIN_TREE_DIRTY", mode="reproduce")

    def test_the_flags_listing_with_the_monitor_off_shows_the_tag_h_so_the_status_is_what_finds_the_change(self):
        self.hook_repo()
        CH._index_flags(self.root)  # the monitor is switched off for the listing: the tags are `H` again


class FsAuditTests(ChainBase):
    """PREREG 8.10.5, "The file-system audit" (author, 2026-12-07): the working tree is walked on the file system itself, links never followed.
    Every case runs on a temporary repository; no test scans the real repository (it is deliberately not clean)."""

    def ignore(self, *lines):
        gi = self.root / ".gitignore"
        gi.write_bytes(gi.read_bytes() + "".join(line + chr(10) for line in lines).encode("utf-8"))
        self.commit("ignore")

    def refuses(self, *parts, root=None):
        with self.assertRaises(CH.Refused) as cm:
            CH.fs_audit(self.root if root is None else root)
        for part in parts:
            self.assertIn(part, str(cm.exception))

    def junction(self, link: Path, target: Path):
        if os.name != "nt":
            self.skipTest("a junction exists on Windows only (a symbolic link is tested separately)")
        res = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.addCleanup(lambda: os.path.lexists(link) and os.rmdir(link))  # removes the link only; runs before the temporary tree is deleted

    def test_the_command_is_the_one_of_the_prereg(self):
        self.assertEqual(list(CH.TRACKED_COMMAND), ["git", "-c", "core.fsmonitor=false", "ls-files", "-z", "--full-name"])

    def test_a_clean_repository_passes_in_both_modes_and_through_the_chain(self):
        self.stage()
        CH.fs_audit(self.root)
        self.check()
        self.fresh_repo()
        self.stage(push_salt=True)
        self.check(mode="reproduce")

    def test_the_ignored_run_log_alone_passes_and_another_untracked_file_does_not(self):
        self.stage()
        put(self.root, "run/v06/RUN_LOG.jsonl", "{}" + chr(10))
        CH.fs_audit(self.root)
        self.check()
        put(self.root, "run/v06/RUN_LOG.jsonl.bak")
        self.refuses("unexpected file", "RUN_LOG.jsonl.bak")

    def test_an_untracked_file_is_refused_naming_it_and_its_kind(self):
        self.stage()
        put(self.root, "scratch.txt")
        self.refuses("unexpected file", "scratch.txt")

    def test_a_tracked_file_in_another_case_is_not_the_tracked_path(self):
        self.stage()
        os.rename(self.root / "README.md", self.root / "readme.md")  # a case-only rename: exact path comparison, on a case-insensitive file system too
        self.refuses("readme.md")

    def test_a_nested_git_directory_in_an_ignored_directory_is_refused_although_the_git_status_is_clean(self):
        self.stage()
        self.ignore("run_dev/")
        put(self.root, "run_dev/tmpX/.git/objects/ab/cdef", "blob")
        status = subprocess.run(list(CH.STATUS_COMMAND), cwd=self.root, capture_output=True)
        self.assertEqual((status.returncode, CH.parse_status_z(status.stdout)), (0, []))  # git never lists a path that has a `.git` component
        CH._tree_clean(self.root)  # the clean-tree check passes
        self.refuses("unexpected directory", "run_dev")  # the ignored directory is no ancestor of a permitted file: it is refused as it is met
        self.refused("CHAIN_FS_AUDIT")
        self.fresh_repo()
        self.stage(push_salt=True)
        self.ignore("run_dev/")
        put(self.root, "run_dev/tmpX/.git/objects/ab/cdef", "blob")
        self.refused("CHAIN_FS_AUDIT", mode="reproduce")

    def test_a_git_file_in_a_subdirectory_is_refused(self):
        self.stage()
        put(self.root, "audit/v06/.git", "gitdir: ../elsewhere" + chr(10))
        status = subprocess.run(list(CH.STATUS_COMMAND), cwd=self.root, capture_output=True)
        self.assertEqual(CH.parse_status_z(status.stdout), [])  # git never lists it: the status is clean
        self.refuses("unexpected entry named `.git` below the root", "audit/v06/.git")

    def test_a_git_directory_below_the_root_is_refused_and_not_entered(self):
        self.stage()
        put(self.root, "audit/.git/objects/ab/cdef", "blob")
        seen = []
        real = os.scandir

        def spy(path="."):
            seen.append(os.path.normcase(os.fspath(path)))
            return real(path)

        with mock.patch.object(CH.os, "scandir", spy):
            self.refuses("unexpected entry named `.git` below the root", "audit/.git")
        self.assertFalse(any(entry.endswith(os.path.normcase(os.path.join("audit", ".git"))) for entry in seen))

    def test_a_git_file_at_the_root_of_a_worktree_is_refused(self):
        self.stage()
        wt = Path(self.tmp) / "worktree"
        self.git("worktree", "add", "-q", "-b", "wt", wt.as_posix())
        self.assertTrue((wt / ".git").is_file())
        self.refuses("unexpected `.git` at the root", root=wt)

    def test_a_missing_root_git_is_refused(self):
        self.stage()
        bare_dir = Path(self.tmp) / "nogit"
        bare_dir.mkdir()
        put(bare_dir, "a.txt")
        with mock.patch.object(CH, "tracked_paths", lambda repo: {"a.txt"}):
            self.refuses("root `.git`", root=bare_dir)

    def test_an_empty_untracked_directory_is_refused_although_git_does_not_list_it(self):
        self.stage()
        (self.root / "emptydir").mkdir()
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all", "--ignored=traditional"), "")
        self.refuses("emptydir")

    def test_an_empty_pycache_directory_is_refused(self):
        self.stage()
        (self.root / "audit" / "__pycache__").mkdir()
        self.assertEqual(self.git("status", "--porcelain", "--untracked-files=all", "--ignored=traditional"), "")
        self.refuses("__pycache__")

    def test_a_directory_that_is_not_the_ancestor_of_a_permitted_file_is_refused(self):
        self.stage()
        put(self.root, "newdir/deeper/scratch.txt")
        self.refuses("newdir")

    def test_a_junction_to_the_outside_is_refused_and_its_target_is_never_scanned(self):
        self.stage()
        outside = Path(self.tmp) / "outside"
        put(outside, "secret.txt", "secret" + chr(10))
        self.junction(self.root / "link", outside)
        seen = []
        real = os.scandir

        def spy(path="."):
            seen.append(os.path.normcase(os.fspath(path)))
            return real(path)

        with mock.patch.object(CH.os, "scandir", spy):
            self.refuses("link")
        self.assertNotIn(os.path.normcase(str(outside)), seen)
        self.assertFalse(any(entry.endswith("link") for entry in seen))  # the link itself was not entered

    def test_a_symbolic_link_is_refused(self):
        self.stage()
        target = Path(self.tmp) / "linktarget"
        target.mkdir()
        try:
            os.symlink(target, self.root / "symlink", target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"this account cannot create a symbolic link ({type(exc).__name__}: no privilege on this Windows machine)")
        self.refuses("symlink")

    def test_an_oserror_of_the_walk_and_a_failing_git_are_a_failure_of_the_audit(self):
        self.stage()
        with mock.patch.object(CH.os, "scandir", side_effect=PermissionError("denied")):
            self.refuses("cannot be audited")
        real = subprocess.run

        def failing(cmd, *a, **kw):
            if list(cmd) == list(CH.TRACKED_COMMAND):
                return subprocess.CompletedProcess(cmd, 128, b"", b"fatal")
            return real(cmd, *a, **kw)

        with mock.patch.object(CH.subprocess, "run", failing):
            self.refuses("tracked paths")

    def test_a_tracked_path_that_is_not_utf8_or_not_nul_terminated_is_refused(self):
        self.stage()
        real = subprocess.run

        def fake(stdout):
            def run(cmd, *a, **kw):
                if list(cmd) == list(CH.TRACKED_COMMAND):
                    return subprocess.CompletedProcess(cmd, 0, stdout, b"")
                return real(cmd, *a, **kw)

            return run

        for stdout in (b"\xff\xfe" + bytes(1), b"a.txt"):
            with mock.patch.object(CH.subprocess, "run", fake(stdout)):
                self.refuses("tracked path")

    def test_the_repository_tracks_no_symbolic_link_entry(self):
        res = subprocess.run(["git", "ls-files", "-s", "-z"], cwd=ROOT, capture_output=True)  # the index only: nothing on the file system is scanned
        self.assertEqual(res.returncode, 0)
        modes = [entry.split(b" ", 1)[0] for entry in res.stdout.split(bytes(1)) if entry]
        self.assertTrue(modes)
        self.assertNotIn(b"120000", modes)


class RemoteUrlTests(ChainBase):
    """PREREG 8.10, "The public repository" (2026-12-23): the effective URL of `origin` is exactly the public address."""

    def test_the_constant_is_the_address_of_the_prereg(self):
        CH_PUBLIC = re.search(r"\*\*The public repository \(2026-12-23, after the blind review\)\*\* is `([^`]+)`", " ".join(PREREG.split()))
        self.assertIsNotNone(CH_PUBLIC)
        source = (ROOT / "audit" / "v06" / "confirm" / "chain.py").read_text(encoding="utf-8")
        self.assertIn(f'PUBLIC_URL = "{CH_PUBLIC.group(1)}"', source)  # (the module's value is patched in the repository tests)

    def never(self, *args, **kwargs):
        raise AssertionError("another address is refused before anything is listed or fetched")

    def test_another_address_is_refused_before_anything_is_listed(self):
        self.stage()
        self.check()  # the control: the address matches
        self.refused("CHAIN_REMOTE_URL", public_url="https://github.com/Mukanto/Tesaron.git", list_refs=self.never)
        self.refused("CHAIN_REMOTE_URL", public_url=self.remote.as_posix() + "/", list_refs=self.never)  # exactly this text
        other = Path(self.tmp) / "elsewhere.git"
        shutil.copytree(self.remote, other)  # a remote of another address with the same refs cannot stand for it
        self.git("remote", "set-url", "origin", other.as_posix())
        self.refused("CHAIN_REMOTE_URL", list_refs=self.never)

    def test_the_effective_address_counts_not_the_configured_one(self):
        self.stage()
        other = Path(self.tmp) / "rewritten.git"
        shutil.copytree(self.remote, other)
        self.git("config", f"url.{other.as_posix()}.insteadOf", self.remote.as_posix())
        self.assertEqual(self.git("config", "remote.origin.url"), self.remote.as_posix())
        self.refused("CHAIN_REMOTE_URL", list_refs=self.never)


class AfterFreezeTests(ChainBase):
    """PREREG 8.10.5, "Nothing else after the freeze" (2026-12-23; `CHAIN_AFTER_FREEZE`)."""

    def test_a_clean_chain_records_head_the_public_main_and_the_number_of_refs(self):
        self.stage()
        res = self.check()
        self.assertEqual((res.head, res.public_main, res.n_public_refs), (self.salt_commit, self.addendum_commit, 1))
        self.git("push", "-q", "origin", f"{self.freeze_commit}:refs/heads/side")
        self.assertEqual(self.check().n_public_refs, 2)

    def test_in_mode_test_a_new_file_of_any_kind_is_refused(self):
        for rel in ("audit/v06/auc/__init__.py", "bisect.py", "notes.md", "run/v06/PER_WORLD.json", "prereg/v06/reviews/r2/report.json"):
            self.fresh_repo()
            self.stage(extra=(rel,))
            self.refused("CHAIN_AFTER_FREEZE")

    def test_in_mode_test_the_three_files_must_all_differ_and_head_is_the_salt_commit(self):
        self.stage(record=False)
        self.refused("CHAIN_AFTER_FREEZE")
        self.fresh_repo()
        self.stage()
        self.git("commit", "-q", "--allow-empty", "-m", "a commit after the salt commit")
        self.refused("CHAIN_AFTER_FREEZE")

    def test_in_mode_reproduce_a_published_run_and_documents_are_allowed(self):
        self.stage(push_salt=True)
        for rel in ("notes.md", "audit/v06/README.md", "run/v06/run-0123/RESULTS.json", "run/v06/RECEIPT_RECORD.json",
                    "prereg/v06/reviews/r2/report.json"):
            put(self.root, rel)
        self.commit("the published run")
        self.assertEqual(self.check(mode="reproduce").head, self.git("rev-parse", "HEAD"))

    def test_in_mode_reproduce_code_and_other_files_are_refused(self):
        for rel in ("audit/v06/auc/__init__.py", "bisect.py", "run/v06/tool.py", "run/v06/x.PYD", "prereg/v06/reviews/r2/a.pyc", "run/v06/a.pth",
                    "prereg/v06/reviews/a.zip", "extra.txt", "run/v07/x.json", "audit/v06/data.json"):
            self.fresh_repo()
            self.stage(push_salt=True)
            put(self.root, rel)
            self.git("add", "-f", "-A")
            self.commit("added after the freeze")
            self.refused("CHAIN_AFTER_FREEZE", mode="reproduce")

    def test_in_mode_reproduce_a_renamed_file_counts_at_both_places(self):
        self.stage(push_salt=True)
        self.git("mv", "README.md", "run/v06/README.json")  # README.md lies outside the manifest: only this check sees it go
        self.commit("moved")
        self.check(mode="reproduce")  # README.md ends in .md and the new place lies under run/v06/
        self.git("mv", "LICENSE", "run/v06/LICENSE.json")
        self.commit("moved another")
        self.refused("CHAIN_AFTER_FREEZE", mode="reproduce")  # LICENSE itself is gone: a rename is not collapsed into its new place


class ProofTests(GitRepoCase):
    def test_a_chain_result_cannot_be_forged(self):
        for args in (("c", "s", "f", "g"), ("c", "s", "f", "g", object())):
            with self.assertRaises(TypeError):
                CH.ChainResult(*args)
        for bad in (None, "passed", object(), {"core": "c"}):
            with self.assertRaises(TypeError):
                CH.require_passed(bad)

    def test_the_truth_access_is_granted_only_for_a_passed_chain(self):
        labels, support = (lambda world: None), (lambda world: None)
        with self.assertRaises(TypeError):
            ACCESS.grant(None, labels, support)
        with self.assertRaises(TypeError):
            ACCESS.grant("passed", labels, support)
        helper = ChainTests("test_a_complete_chain_passes_in_mode_test_and_returns_the_proof")
        helper.tmp, helper.count = self.tmp, 100
        self.addCleanup(helper.doCleanups)  # the helper's patches end with this test
        helper.fresh_repo()
        helper.stage()
        token = CH.check(helper.root)
        access = ACCESS.grant(token, labels, support)
        self.assertIs(access.labels, labels)
        self.assertIs(ACCESS.require_access(access), access)


if __name__ == "__main__":
    unittest.main()
