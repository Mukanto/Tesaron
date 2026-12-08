"""Freeze writer and verifier of Tesaron v0.6 (PREREG_v0.6 section 9, "Part 3c-1", and Appendix A, A59), part of audit/ and frozen with it.

    py -B -m audit.v06.freeze verify [--require-readonly] [--coverage] [--repo PATH]    # read-only
    py -B -m audit.v06.freeze write --authorized-freeze [--no-readonly] [--repo PATH]   # writes prereg/v06/FREEZE_v0.6.json (never overwrites)

The manifest uses the format and the algorithm of `audit.freeze` (v0.2's tool, imported, not copied), as v0.3's and v0.5's do: freeze_format 1, sha256, a
"files" table of POSIX paths relative to the manifest's folder (prereg/v06/) and core_sha256 over the sorted "path:hash" lines (the pattern of
`audit.v05.runner.freeze`, which this module does not import: v0.5's runner package is outside the boundary of part 3c-1).

The files in the manifest (PREREG section 9): prereg/PREREG_v0.6.md, SPEC.md, SPEC_v0.3.md, SPEC_v0.5.md, prereg/v06/PLAN_v0.6_A7b.md, tesaron/**, audit/**,
the .json files directly in prereg/v06/ except the manifest itself, pyproject.toml and tests/**. Not in it: README.md, LICENSE, .gitattributes, .gitignore,
LIMITATIONS.md, the reports, the freeze record, prereg/v06/reviews/, run/ and the records of earlier versions.

`verify` writes nothing. For every listed path it requires the three equal contents H(W) = H(I) = H(M) (W the working file, I the git index blob, M the
manifest's hash) and the git mode 100644; with `--coverage` also that the manifest, the walk (`manifest_files`) and the set that git tracks under these
paths are one and the same set. `write` is the controlled write of the manifest: it runs only with `--authorized-freeze` (the separate freeze
authorization, PREREG section 8 step 9) and never overwrites an existing manifest.

Exit codes: 0 all good, 1 verification failed, 2 usage or I/O error (the missing flag of `write` is a usage error).
"""

from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

from audit import freeze as base
from audit.prefreeze_check import staged_blobs

REPO = Path(__file__).resolve().parent.parent.parent
STUDY_FOLDER = "prereg/v06"
MANIFEST_NAME = "FREEZE_v0.6.json"
MANIFEST_REL = f"{STUDY_FOLDER}/{MANIFEST_NAME}"
FROZEN_FILES = ("prereg/PREREG_v0.6.md", "SPEC.md", "SPEC_v0.3.md", "SPEC_v0.5.md", "prereg/v06/PLAN_v0.6_A7b.md", "pyproject.toml")
FROZEN_DIRS = ("tesaron", "audit", "tests")
FROZEN_PATHS = FROZEN_FILES + FROZEN_DIRS
GIT_MODE = "100644"  # a regular file that is not executable
GIT_PLAIN = ("git", "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false")  # the caches off, as in PREREG section 8 step 10.5


class FreezeNotAuthorized(RuntimeError):
    """`write` without the separate freeze authorization."""


class IndexEntry(NamedTuple):
    mode: str
    sha: str
    stage: str
    path: str


def is_study_json(rel: str) -> bool:
    """A .json file directly in prereg/v06/ other than the manifest."""
    parent, _, name = rel.rpartition("/")
    return parent == STUDY_FOLDER and name.endswith(".json") and name != MANIFEST_NAME


def in_scope(rel: str) -> bool:
    """Whether the repository-relative POSIX path lies under the paths of PREREG section 9 (the manifest's own place excluded)."""
    return rel in FROZEN_FILES or rel.split("/", 1)[0] in FROZEN_DIRS or is_study_json(rel)


def manifest_files(repo: Path = REPO) -> list:
    """The repository-relative POSIX paths the freeze hashes: every file under the PREREG section 9 paths (the walk of `audit.freeze`: no __pycache__, no
    .pyc/.pyo) and the .json files directly in prereg/v06/ except the manifest. A missing path raises FileNotFoundError."""
    root = Path(repo).resolve()
    rels = []
    for rel in FROZEN_PATHS:
        for found in base._expand([str(root / rel)]):
            rels.append(Path(found).resolve().relative_to(root).as_posix())
    folder = root / STUDY_FOLDER
    if folder.is_dir():
        for path in sorted(folder.glob("*.json")):
            rel = path.resolve().relative_to(root).as_posix()
            if is_study_json(rel):
                rels.append(rel)
    return sorted(set(rels))


def git_bytes(repo: Path, *args: str) -> bytes:
    """The standard output of one git call with the caches off; OSError if git fails."""
    env = {**os.environ, "GIT_OPTIONAL_LOCKS": "0"}  # `git status` must not refresh (write) the index
    res = subprocess.run([*GIT_PLAIN, *args], cwd=repo, capture_output=True, env=env)
    if res.returncode != 0:
        raise OSError(f"git {' '.join(args[:2])} failed: {res.stderr.decode('utf-8', 'replace').strip()}")
    return res.stdout


def index_entries(repo: Path) -> list:
    """Every index entry (`git ls-files -s -z`, caches off) under the paths of PREREG section 9, as `IndexEntry` sorted by path and stage."""
    out = git_bytes(repo, "ls-files", "-s", "-z", "--", *FROZEN_DIRS, *FROZEN_FILES, STUDY_FOLDER)
    entries = []
    for item in out.split(b"\0"):
        if not item:
            continue
        meta, _, path = item.decode("utf-8").partition("\t")
        mode, sha, stage = meta.split(" ")
        if in_scope(path):
            entries.append(IndexEntry(mode, sha, stage, path))
    return sorted(entries, key=lambda e: (e.path, e.stage))


def tracked_set(entries) -> set:
    return {e.path for e in entries}


def index_problems(repo: Path, rels, entries=None, manifest: dict | None = None) -> list:
    """Problems of the paths `rels`: not tracked, a mode other than 100644 (or a conflict stage), the working file differing from its index blob, and, with
    `manifest` ({path: hash}), the index blob differing from the manifest's hash. The three equalities H(W) = H(I) = H(M) and the mode."""
    root = Path(repo)
    entries = index_entries(root) if entries is None else entries
    by_path = {}
    for e in entries:
        by_path.setdefault(e.path, []).append(e)
    problems, both = [], []
    for rel in sorted(rels):
        found = by_path.get(rel)
        if not found:
            problems.append(f"NOT TRACKED BY GIT: {rel}")
            continue
        for e in found:
            if e.stage != "0":
                problems.append(f"CONFLICT STAGE {e.stage}: {rel}")
            elif e.mode != GIT_MODE:
                problems.append(f"MODE {e.mode} (only {GIT_MODE} is allowed): {rel}")
        if len(found) == 1 and found[0].stage == "0":
            both.append(rel)
    blobs = staged_blobs(root, both) if both else {}
    for rel in both:
        blob = blobs[rel]
        index_hash = None if blob is None else hashlib.sha256(blob).hexdigest()
        try:
            working_hash = base.sha256_file(str(root / rel))
        except OSError:
            problems.append(f"WORKING FILE MISSING: {rel}")
            continue
        if index_hash is None:
            problems.append(f"NO INDEX BLOB: {rel}")
            continue
        if working_hash != index_hash:
            problems.append(f"WORKING FILE DIFFERS FROM THE INDEX BLOB (line endings or an uncommitted edit): {rel}")
        if manifest is not None and rel in manifest and manifest[rel] != index_hash:
            problems.append(f"INDEX BLOB DIFFERS FROM THE MANIFEST: {rel}")
    return problems


def write(repo: Path = REPO, *, authorized_freeze: bool = False, readonly: bool = True) -> dict:
    """Write prereg/v06/FREEZE_v0.6.json over `manifest_files`; refuses without `authorized_freeze` (FreezeNotAuthorized) and refuses to overwrite an
    existing manifest (FileExistsError). With readonly (the default, as in v0.2, v0.3 and v0.5) every frozen file and the manifest are made read-only."""
    if authorized_freeze is not True:
        raise FreezeNotAuthorized("the manifest is written only under the separate freeze authorization (--authorized-freeze)")
    root = Path(repo).resolve()
    return base.write_manifest([str(root / rel) for rel in manifest_files(root)], str(root / MANIFEST_REL), readonly=readonly)


def verify(repo: Path = REPO, require_readonly: bool = False, coverage: bool = False) -> tuple:
    """(problems, warnings) of the manifest of `repo`; reads, writes nothing. The bytes of every listed file against the manifest (`audit.freeze.verify_manifest`:
    H(W) = H(M), the core hash), then for every listed path H(I) = H(W) = H(M) and the mode 100644; with `coverage` also that the manifest lists exactly the files
    that `manifest_files` finds and exactly the files that git tracks under the paths of PREREG section 9."""
    root = Path(repo).resolve()
    path = root / MANIFEST_REL
    problems, warnings = base.verify_manifest(str(path), require_readonly)
    manifest = base.load_manifest(str(path))
    listed = {}
    for rel, value in manifest["files"].items():
        try:
            listed[(path.parent / rel).resolve().relative_to(root).as_posix()] = value
        except ValueError:
            problems.append(f"OUTSIDE THE REPOSITORY: {rel}")
    entries = index_entries(root)
    problems += index_problems(root, listed, entries, listed)
    if coverage:
        walked = set(manifest_files(root))
        tracked = tracked_set(entries)
        problems += [f"NOT IN THE MANIFEST (walked): {rel}" for rel in sorted(walked - set(listed))]
        problems += [f"IN THE MANIFEST BUT NOT FOUND BY THE WALK: {rel}" for rel in sorted(set(listed) - walked)]
        problems += [f"NOT IN THE MANIFEST (tracked by git): {rel}" for rel in sorted(tracked - set(listed))]
        problems += [f"IN THE MANIFEST BUT NOT TRACKED BY GIT: {rel}" for rel in sorted(set(listed) - tracked)]
    return problems, warnings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -B -m audit.v06.freeze", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    w = sub.add_parser("write")
    w.add_argument("--authorized-freeze", action="store_true", help="the separate freeze authorization (PREREG section 8 step 9); without it nothing is written")
    w.add_argument("--no-readonly", action="store_true")
    w.add_argument("--repo", default=str(REPO), help="the repository (default: this one; for trial runs on a copy)")
    v = sub.add_parser("verify")
    v.add_argument("--require-readonly", action="store_true")
    v.add_argument("--coverage", action="store_true")
    v.add_argument("--repo", default=str(REPO))
    args = ap.parse_args(argv)
    repo = Path(args.repo)
    if args.command == "write":
        try:
            manifest = write(repo, authorized_freeze=args.authorized_freeze, readonly=not args.no_readonly)
        except (OSError, ValueError, FreezeNotAuthorized) as exc:
            print(f"cannot write the manifest: {exc}", file=sys.stderr)
            return 2
        print(f"froze {len(manifest['files'])} file(s) -> {repo / MANIFEST_REL}")
        print(f"core_sha256 {manifest['core_sha256']}")
        return 0
    try:
        problems, warnings = verify(repo, args.require_readonly, args.coverage)
    except (OSError, ValueError) as exc:
        print(f"cannot read manifest: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    for line in warnings:
        print("warning: " + line)
    for line in problems:
        print(line)
    if problems:
        print("FREEZE BROKEN")
        return 1
    print("FREEZE OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
