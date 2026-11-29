"""The chain checks of the real runner of v0.5 (PREREG_v0.5 section 8 step 9), built from v0.2's primitives (audit.run_v02).

`real_preconditions(entry)` returns (core, salt) only if all of this holds:
  - Python 3.14.2 and NumPy 2.4.1;
  - the manifest prereg/v05/FREEZE_v0.5.json verifies (audit.freeze) and the entry file (the runner) is listed in it;
  - exactly one commit (full history) touches the manifest; it is an ancestor of origin/main (the local remote-tracking ref: the
    runner does no fetch and uses no network, so run `git fetch origin` first); the manifest lists exactly the files that the
    freeze commit tracks under the manifest paths of PREREG section 9; the manifest and every frozen file are tracked,
    unmodified and identical to their content in the freeze commit;
  - run/v05/SALT.json is tracked, committed and unmodified, touched by exactly one commit, a strict descendant of the freeze
    commit and an ancestor of origin/main; it names the freeze commit, carries the manifest's core hash, and holds a salt of 32
    random bytes (64 hex digits).
Every refusal raises `audit.run_v02.Refused`.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from audit.run_v02 import (
    Refused, _batches, check_committed_clean, check_frozen_tree, check_pushed, check_versions, is_ancestor,
    manifest_repo_paths, unique_commit, verify_freeze,
)

ROOT = Path(__file__).resolve().parent.parent.parent.parent
MANIFEST_REL = "prereg/v05/FREEZE_v0.5.json"
SALT_REL = "run/v05/SALT.json"
STUDY_FOLDER = "prereg/v05"
PLAN_REL = "prereg/v05/PLAN.md"
# PREREG section 9, files in the manifest, in the order of the list there (the .json files directly in prereg/v05/ are added)
FROZEN_PATHS = ("prereg/PREREG_v0.5.md", "SPEC.md", "SPEC_v0.3.md", "SPEC_v0.5.md", PLAN_REL, "tesaron", "audit",
                "pyproject.toml", "tests")
STUDY_JSON = re.compile(r"prereg/v05/[^/]+\.json")  # "the .json files directly in prereg/v05/"


def is_study_json(rel: str, manifest_rel: str = MANIFEST_REL) -> bool:
    """A file of prereg/v05 that the manifest lists besides PLAN.md: a .json directly in the folder, not the manifest itself."""
    return bool(STUDY_JSON.fullmatch(rel)) and rel != manifest_rel


def tracked_manifest_files(tracked: list, manifest_rel: str = MANIFEST_REL) -> set:
    """From the names `git ls-tree -r` gives under the manifest paths, the files the manifest must list: everything under
    the frozen paths, and under prereg/v05 only PLAN.md and the .json files directly in the folder except the manifest (not
    the freeze record, not reviews/)."""
    out = set()
    for name in tracked:
        if name.startswith(STUDY_FOLDER + "/"):
            if name == PLAN_REL or is_study_json(name, manifest_rel):
                out.add(name)
        else:
            out.add(name)
    return out


def check_manifest_coverage_v05(repo: Path, freeze_commit: str, manifest_path: Path) -> None:
    """The manifest lists exactly the files that the freeze commit tracks under the manifest paths of PREREG section 9."""
    tracked = []
    for batch in _batches([*FROZEN_PATHS, STUDY_FOLDER]):
        res = subprocess.run(["git", "ls-tree", "-r", "--name-only", freeze_commit, "--", *batch], cwd=repo,
                             capture_output=True, text=True)
        if res.returncode != 0:
            raise Refused("cannot list the files of the freeze commit")
        tracked += [line for line in res.stdout.splitlines() if line]
    manifest_rel = manifest_path.resolve().relative_to(repo.resolve()).as_posix()
    wanted = tracked_manifest_files(sorted(set(tracked)), manifest_rel)
    listed = set(manifest_repo_paths(repo, manifest_path)) - {manifest_rel}
    missing, extra = sorted(wanted - listed), sorted(listed - wanted)
    if missing or extra:
        what = [f"tracked but not in the manifest: {missing[0]}"] if missing else []
        what += [f"in the manifest but not tracked under the manifest paths: {extra[0]}"] if extra else []
        raise Refused("the manifest does not cover the frozen tree (" + "; ".join(what) + ")")


def check_freeze_and_salt_v05(repo: Path, core: str, manifest_rel: str = MANIFEST_REL, salt_rel: str = SALT_REL):
    """(freeze commit, salt commit, salt); PREREG section 8 step 9."""
    manifest_path = repo / manifest_rel
    freeze_commit = unique_commit(repo, manifest_rel)
    check_pushed(repo, freeze_commit)
    check_frozen_tree(repo, freeze_commit, manifest_path)
    check_manifest_coverage_v05(repo, freeze_commit, manifest_path)
    check_committed_clean(repo, salt_rel)
    salt_commit = unique_commit(repo, salt_rel)
    if salt_commit == freeze_commit or not is_ancestor(repo, freeze_commit, salt_commit):
        raise Refused(f"{salt_rel} is not committed in a descendant of the freeze commit")
    check_pushed(repo, salt_commit, "the salt commit")
    try:
        doc = json.loads((repo / salt_rel).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise Refused(f"{salt_rel} is not readable JSON") from exc
    if not isinstance(doc, dict) or doc.get("freeze_commit") != freeze_commit:
        raise Refused(f"{salt_rel} does not name the freeze commit")
    if doc.get("core_sha256") != core:
        raise Refused(f"{salt_rel} core_sha256 differs from the core hash of the verified manifest")
    salt = doc.get("salt")
    if not isinstance(salt, str) or not re.fullmatch(r"[0-9a-f]{64}", salt):
        raise Refused(f"{salt_rel} has no salt of 32 random bytes (64 hex digits)")
    return freeze_commit, salt_commit, salt


def real_preconditions(entry: Path, repo: Path = ROOT) -> tuple:
    """(core, salt) after every real-mode check of PREREG section 8 step 9."""
    check_versions()
    core = verify_freeze(repo / MANIFEST_REL, entry)
    _, _, salt = check_freeze_and_salt_v05(repo, core)
    return core, salt
