"""Fixture repositories and helpers of the part 3c-1 tests (`test_v06_{prefreeze,freeze,provenance,devcounts}_*.py`).

Everything here builds small temporary git repositories in the system's temporary folder. A test that writes (a manifest, PROVENANCE, a clone) does it in one of these and
never in the real repository; the real repository is only read, and `real_state` records what must not change. The fixture holds a copy of the real tool files
(`audit/freeze.py`, `audit/prefreeze_check.py`, `audit/v06/{__init__,freeze}.py`) so that a clone of it can run its own verifier.
"""

from __future__ import annotations

import atexit
import hashlib
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

from audit import freeze as base

ROOT = Path(__file__).resolve().parent.parent
COPIED = ("audit/__init__.py", "audit/freeze.py", "audit/prefreeze_check.py", "audit/v06/__init__.py", "audit/v06/freeze.py")
FROZEN_STATUS = ("**Status: FROZEN.** The manifest is `prereg/v06/FREEZE_v0.6.json`; the freeze commit, its date and the core hash are in "
                 "`prereg/v06/FREEZE_RECORD.md`. The drafts and their changes are listed in §10.")
DRAFT_STATUS = "**Status: DRAFT 3 (2026-12-06), not frozen; design accepted.**"
APPENDIX = """## Appendix A. Text–code mapping table

### A.1 One table

| Id | § | Item | Function (status) | Inputs → outputs | Verification test |
|---|---|---|---|---|---|
| A1 | §1 | a new function | `audit/newmod.py` `f` (reuse) | a → b | t |
| A2 | §1 | old ones | `old.g`, `old.h`, `K.m` (frozen) | a → b | t |
| A3 | §1 | a new row | `x.y` (new) | a → b | t |
| A4 | §1 | an old module | `mod.z` (frozen) | a → b | t |
"""
SEALED = ("FOLD_STUDY_eval_sealed.json", "PLASMODE_sealed.json", "PLASMODE_sealed_run2.json", "PLASMODE_sealed_run3.json")
REPRODUCED = ("DENSITY_STUDY_omega_r2.json", "DIAGNOSIS_blame.json", "FOLD_STUDY_train.json", "PAIRS_SUPPORT_AUDIT.json", "DEV_COUNTS_F4.json")
VOID_NAME = "DENSITY_STUDY_m_grid_void.json"
VOID_TEXT = '{"void": 1}\n'
VOID_SHA = hashlib.sha256(VOID_TEXT.encode("utf-8")).hexdigest()
PINNED_NAME = "DENSITY_STUDY_omega.json"  # the pinned file (PREREG section 9, check 4): kept with its bytes, never reproduced; its successor is the first REPRODUCED name
PINNED_TEXT = '{"pinned": 1}\n'
PINNED_SHA = hashlib.sha256(PINNED_TEXT.encode("utf-8")).hexdigest()
PINNED_ROW = ((PINNED_NAME, PINNED_SHA, REPRODUCED[0]),)


def rmtree(path) -> None:
    def onerror(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)

    shutil.rmtree(path, onerror=onerror)


def git(repo, *args, check: bool = True) -> str:
    res = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if check:
        assert res.returncode == 0, (args, res.stderr)
    return res.stdout.strip()


def put(repo: Path, rel: str, text: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def commit_all(repo, message: str = "c") -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def prereg_text(status: str = DRAFT_STATUS) -> str:
    return f"# Pre-registration: fixture\n\n{status}\n\n- **Author:** nobody.\n\n## 1. Body\n\ntext\n\n{APPENDIX}"


def build_repo(base_dir: Path, name: str = "fx", status: str = DRAFT_STATUS, with_earlier: bool = True) -> Path:
    """A committed fixture repository: the PREREG section 9 paths, three earlier manifests and the nine fixture studies."""
    repo = base_dir / name
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    for key, value in (("user.email", "t@example.invalid"), ("user.name", "t"), ("commit.gpgsign", "false"), ("core.autocrlf", "false")):
        git(repo, "config", key, value)
    put(repo, "prereg/PREREG_v0.6.md", prereg_text(status))
    for rel in ("SPEC.md", "SPEC_v0.3.md", "SPEC_v0.5.md", "prereg/v06/PLAN_v0.6_A7b.md", "pyproject.toml", "README.md"):
        put(repo, rel, f"{rel}\n")
    for rel in COPIED:
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, repo / rel)
    put(repo, "tesaron/__init__.py", "")
    put(repo, "tesaron/mod.py", "def z():\n    return 1\n")
    put(repo, "audit/newmod.py", "def f():\n    return 1\n")
    put(repo, "audit/old.py", "def g():\n    return 1\n\n\ndef h():\n    return 2\n\n\nclass K:\n    def m(self):\n        return 3\n")
    put(repo, "tests/test_x.py", "def test():\n    pass\n")
    put(repo, ".gitignore", "*.log\n")
    put(repo, ".gitattributes", "* text=auto eol=lf\n")  # as the real repository: a clone reproduces the frozen bytes on any machine
    for name_ in REPRODUCED:
        put(repo, f"prereg/v06/{name_}", '{"a": 1, "runtime_seconds": 1.5}\n')
    for name_ in SEALED:
        put(repo, f"prereg/v06/{name_}", '{"sealed": 1}\n')
    put(repo, f"prereg/v06/{VOID_NAME}", VOID_TEXT)
    put(repo, f"prereg/v06/{PINNED_NAME}", PINNED_TEXT)
    if with_earlier:
        for rel, files in (("prereg/FREEZE_v0.2.json", ("tesaron/mod.py",)), ("prereg/v03/FREEZE_v0.3.json", ("tesaron/mod.py",)),
                           ("prereg/v05/FREEZE_v0.5.json", ("audit/old.py", "audit/freeze.py"))):
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            base.write_manifest([str(repo / f) for f in files], str(repo / rel), readonly=False)
    commit_all(repo, "fixture")
    return repo


_TEMPLATE: dict = {}


def template(status: str = DRAFT_STATUS) -> Path:
    """A committed fixture built once per process and status; tests copy it (`copy_repo`)."""
    if status not in _TEMPLATE:
        folder = Path(tempfile.mkdtemp(prefix="tpl_fixture_"))
        atexit.register(rmtree, folder)
        _TEMPLATE[status] = build_repo(folder, "tpl", status)
    return _TEMPLATE[status]


def copy_repo(dest_base: Path, name: str = "fx", status: str = DRAFT_STATUS) -> Path:
    dest = dest_base / name
    shutil.copytree(template(status), dest)
    return dest


def tree_state(repo: Path) -> dict:
    """{relative path: SHA-256} of every file of the working tree outside .git, and the sorted names of the directories."""
    out = {}
    for folder, dirs, names in os.walk(repo):
        dirs[:] = [d for d in dirs if d != ".git"]
        for n in names:
            p = Path(folder) / n
            out[p.relative_to(repo).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def git_state(repo: Path) -> tuple:
    """(the status with ignored files and every untracked file, the index listing, HEAD) of a repository, byte for byte, caches off."""
    def run(*args):
        return subprocess.run(["git", "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false", "-C", str(repo), *args], capture_output=True).stdout

    return (run("status", "--porcelain=v1", "-z", "--ignored=traditional", "--untracked-files=all"), run("ls-files", "-s", "-z"),
            run("rev-parse", "HEAD"))


def real_state() -> tuple:
    """What the tests must leave as it was in the real repository: its git state and a fingerprint of the files outside caches that the tests could touch."""
    paths = ("prereg/v06", "audit/v06", "tests")
    files = {}
    for rel in paths:
        for folder, dirs, names in os.walk(ROOT / rel):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for n in names:
                p = Path(folder) / n
                files[p.relative_to(ROOT).as_posix()] = (p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest())
    return git_state(ROOT), files


class FixtureCase(unittest.TestCase):
    """A case with a temporary folder removed afterwards and `repo()` for a fresh copy of the committed fixture."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="fx_case_"))
        self.addCleanup(rmtree, self.tmp)
        self._n = 0

    def repo(self, status: str = DRAFT_STATUS) -> Path:
        self._n += 1
        return copy_repo(self.tmp, f"fx{self._n}", status)


class TestHelperModule:  # keeps unittest discovery from treating the helpers as an empty test module
    pass
