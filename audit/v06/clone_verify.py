"""Verification of a fresh clone at an explicitly given commit (PREREG_v0.6 section 9, "Part 3c-1", and Appendix A, A59), part of audit/ and frozen with it.

    py -B -m audit.v06.clone_verify --commit SHA [--expect-core HEX] [--repo PATH]

It checks a clone, not the working tree a second time. The local repository (default: this one) is cloned, with no network (a path on this machine, protocol
`file` only, no hard links into the source), into a fresh temporary directory outside the repository; the clone is switched to the 40-character commit id
that was given (the freeze commit) and its HEAD must equal that id. In the clone, with the clone's own code and `-B`, it runs the verifiers: v0.6 with
coverage (`audit.v06.freeze verify --coverage`), then the plain verification of `audit.freeze` for the v0.5, v0.3 and v0.2 manifests. It prints the
`core_sha256` of the v0.6 manifest of the clone, the one it verified; with `--expect-core` that core must equal the given one (the freeze record's). It also
checks the freeze record in the given commit (PREREG 8 step 9, 2026-12-23): `prereg/v06/FREEZE_RECORD.md` is there, holds the core hash of the manifest and
has no addendum, and the given commit is the one that touches the manifest. Separate
checks that each pass are not enough unless they are shown to check the same version: the commit id and the core tie them to one.

It never writes into the repository and never uses the network. Exit codes: 0 every check holds, 1 something differs, 2 usage or I/O error (a commit that is
not a full lower-case hexadecimal id, a repository that is not a directory, a clone or checkout that fails).
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from audit import freeze as base
from audit.v06.freeze import MANIFEST_REL

REPO = Path(__file__).resolve().parent.parent.parent
EARLIER_MANIFESTS = ("prereg/v05/FREEZE_v0.5.json", "prereg/v03/FREEZE_v0.3.json", "prereg/FREEZE_v0.2.json")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
CORE = re.compile(r"^[0-9a-f]{64}$")
TIMEOUT = 1800
FREEZE_RECORD_REL = "prereg/v06/FREEZE_RECORD.md"
ADDENDUM_HEADING = "## Salt drawn (addendum)"


class CloneError(OSError):
    """The clone could not be made or switched (an I/O problem, not a finding)."""


def _git(*args: str, cwd=None) -> str:
    env = {**os.environ, "GIT_ALLOW_PROTOCOL": "file", "GIT_TERMINAL_PROMPT": "0"}
    res = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=env, timeout=TIMEOUT)
    if res.returncode != 0:
        raise CloneError(f"git {' '.join(args[:2])} failed: {res.stderr.strip()[-300:]}")
    return res.stdout


def _in_clone(clone: Path, *argv: str) -> tuple:
    """(exit code, output lines) of one verifier started in a fresh interpreter from the clone: `-B`, the clone as the only added import path."""
    env = {**os.environ, "PYTHONPATH": str(clone), "PYTHONDONTWRITEBYTECODE": "1"}
    res = subprocess.run([sys.executable, "-B", *argv], cwd=clone, env=env, capture_output=True, text=True, timeout=TIMEOUT)
    return res.returncode, [line for line in (res.stdout + res.stderr).splitlines() if line]


def _record_problems(clone: Path, commit: str, core: str) -> list:
    """The freeze record and the freeze commit, in the clone at `commit`: the record is present, names `core` and has no addendum, and `commit` is
    the one commit of its history that touches the manifest."""
    problems = []
    touching = _git("log", "--full-history", "--format=%H", "HEAD", "--", MANIFEST_REL, cwd=clone).split()
    if touching != [commit]:
        problems.append(f"the given commit is not the one commit that touches {MANIFEST_REL} ({len(touching)} commit(s) touch it)")
    try:
        text = (clone / FREEZE_RECORD_REL).read_text(encoding="utf-8")
    except (OSError, ValueError):
        return problems + [f"the freeze record {FREEZE_RECORD_REL} is not in the given commit (or is not readable)"]
    if core not in text:
        problems.append("the freeze record does not hold the core hash of the manifest")
    if any(line.rstrip() == ADDENDUM_HEADING for line in text.splitlines()):
        problems.append("the freeze record in the given commit already has the addendum")
    return problems


def verify_clone(repo: Path, commit: str, expect_core: str | None = None, tmp_root=None, log=print) -> tuple:
    """(problems, core) of a fresh clone of `repo` at `commit`: problems are strings (empty if every check holds), core the `core_sha256` of the clone's
    v0.6 manifest (None if it could not be read). CloneError (an OSError) for a clone or checkout that fails; ValueError for a malformed argument."""
    if not COMMIT.match(commit or ""):
        raise ValueError("--commit must be the full 40-character lower-case hexadecimal commit id")
    if expect_core is not None and not CORE.match(expect_core):
        raise ValueError("--expect-core must be 64 lower-case hexadecimal characters")
    source = Path(repo).resolve(strict=True)
    if not source.is_dir():
        raise ValueError(f"the repository is not a directory: {source}")
    problems, core = [], None
    with tempfile.TemporaryDirectory(prefix="clone_verify_", dir=tmp_root) as folder:
        clone = Path(folder).resolve() / "clone"
        if source in clone.parents:
            raise ValueError("the temporary directory lies inside the repository")
        _git("clone", "--quiet", "--no-checkout", "--no-hardlinks", str(source), str(clone))
        _git("checkout", "--quiet", "--detach", commit, cwd=clone)
        head = _git("rev-parse", "HEAD", cwd=clone).strip()
        log(f"clone HEAD {head}")
        if head != commit:
            problems.append(f"the clone's HEAD {head} is not the given commit {commit}")
            return problems, core
        steps = [("v0.6 with coverage", ("-m", "audit.v06.freeze", "verify", "--coverage"))]
        steps += [(rel, ("-m", "audit.freeze", "verify", rel)) for rel in EARLIER_MANIFESTS]
        for name, argv in steps:
            code, lines = _in_clone(clone, *argv)
            log(f"{name}: exit {code}")
            if code != 0:
                problems.append(f"{name} failed in the clone (exit {code}): {' | '.join(lines[-5:])}")
        try:
            manifest = base.load_manifest(str(clone / MANIFEST_REL))
            core = base.core_hash(manifest["files"])
            if core != manifest.get("core_sha256"):
                problems.append("the clone's manifest core_sha256 does not match its file table")
        except (OSError, ValueError) as exc:
            problems.append(f"cannot read the clone's {MANIFEST_REL}: {type(exc).__name__}")
        if core is not None:
            problems += _record_problems(clone, commit, core)
    if core is not None and expect_core is not None and core != expect_core:
        problems.append(f"the verified core_sha256 {core} is not the expected {expect_core}")
    return problems, core


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -B -m audit.v06.clone_verify", description=__doc__.split("\n\n")[0])
    ap.add_argument("--commit", required=True, help="the full commit id (the freeze commit)")
    ap.add_argument("--expect-core", default=None, help="the core_sha256 the verified manifest must have (the freeze record's)")
    ap.add_argument("--repo", default=str(REPO), help="the local repository to clone (default: this one)")
    args = ap.parse_args(argv)
    try:
        problems, core = verify_clone(Path(args.repo), args.commit, args.expect_core)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"cannot verify the clone: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    if core is not None:
        print(f"core_sha256 {core}")
    for line in problems:
        print(line)
    print("CLONE VERIFICATION FAILED" if problems else "CLONE VERIFICATION OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
