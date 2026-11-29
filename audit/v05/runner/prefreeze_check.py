"""Pre-freeze check of Tesaron v0.5 (PREREG_v0.5 sections 6.3 and 8 step 6): refuses the freeze unless the tree about to be frozen
is the tree the gate certified, git tracks exactly what the freeze would hash, the pre-registration and the spec carry their
frozen status line, the density study reproduces, and the manifests of v0.2 and v0.3 still verify.

    py -m audit.v05.runner.prefreeze_check [--gate-tool] [--tracked] [--status] [--density] [--earlier] [--repo PATH]

With no option every check runs. Each prints its problems; the exit code is 0 only if all that ran are clean.

1. GATE_TOOL.json (`audit/v05/gate/GATE_TOOL.json`): its "files" table equals the current SHA-256 of every file in audit/ and
   tesaron/ (the table `audit.v05.gate.certify` writes; any file added, removed or changed since `certify t2 --verify` is listed),
   it lists the study id t2 with `verify_exit` 0, verdict FALSIFIABLE (no waiver exists in v0.5) and a body hash equal to that of
   the committed `audit/v05/gate/t2.cert.json`, and its tag is v0.5.1.
2. Tracked files: the files the freeze verifier would hash (`audit.v05.runner.freeze.manifest_files`) are exactly the git-tracked
   files under the PREREG section 9 manifest paths (under prereg/v05/ only PLAN.md and the .json files directly in it, except the
   manifest). And every such file's working bytes equal its staged blob (`git cat-file blob :<path>`), so a fresh clone
   reproduces them.
3. Status: the third line of prereg/PREREG_v0.5.md and of SPEC_v0.5.md is the frozen status line of section 8 step 6 (each file its
   own), the fourth line of each is empty (R1-15: the status block is one line), and neither "not frozen" (in any case) nor "DRAFT"
   (in capitals) occurs in the first 12 lines of either.
4. Density study: `py -m audit.v05.density` is rerun with the tree to be frozen, into a temporary folder, in a fresh interpreter
   started from the repository, and its JSON equals the committed prereg/v05/DENSITY_STUDY.json apart from `runtime_seconds`,
   every `seconds` and every `median_seconds_per_world`.
5. The manifests of v0.2 (prereg/FREEZE_v0.2.json) and v0.3 (prereg/v03/FREEZE_v0.3.json) still verify (plain verify).
It never writes into the repository, commits or fetches (the density study writes only into a temporary folder). Exit codes: 0 all
hold, 1 something differs, 2 usage or I/O error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from audit import freeze as base_freeze
from audit.prefreeze_check import _git_lines, gate_file_hashes, staged_blobs
from audit.v03.prefreeze_check import first_difference
from audit.v05.runner import freeze as v05_freeze
from audit.v05.runner.chain import FROZEN_PATHS, STUDY_FOLDER, is_study_json

REPO = Path(__file__).resolve().parent.parent.parent.parent
GATE_TOOL_REL = "audit/v05/gate/GATE_TOOL.json"
GATE_IDS = ("t2",)
GATE_TAG = "v0.5.1"
GATE_VERDICT = "FALSIFIABLE"
PREREG_REL = "prereg/PREREG_v0.5.md"
SPEC_REL = "SPEC_v0.5.md"
DENSITY_REL = "prereg/v05/DENSITY_STUDY.json"
DENSITY_MODULE = "audit.v05.density"
EARLIER_MANIFESTS = ("prereg/FREEZE_v0.2.json", "prereg/v03/FREEZE_v0.3.json")
# PREREG section 8 step 6, exactly: the frozen status line of each file
FROZEN_STATUS_LINE = (
    "**Status: FROZEN.** The manifest is `prereg/v05/FREEZE_v0.5.json`; the freeze commit, its date and the core hash are in "
    "`prereg/v05/FREEZE_RECORD.md`. The drafts and their changes are listed in §10."
)
SPEC_FROZEN_STATUS_LINE = (
    "**Status: FROZEN** with `prereg/PREREG_v0.5.md`, by the manifest `prereg/v05/FREEZE_v0.5.json`; see "
    "`prereg/v05/FREEZE_RECORD.md`."
)
STATUS_FILES = ((PREREG_REL, FROZEN_STATUS_LINE), (SPEC_REL, SPEC_FROZEN_STATUS_LINE))
STATUS_LINE_NO = 3
EMPTY_LINE_NO = 4  # the line after the status line is empty (R1-15)
STATUS_WINDOW = 12
BANNED_PHRASES = (("not frozen", False), ("DRAFT", True))  # (phrase, case-sensitive)
IGNORED_KEYS = ("runtime_seconds", "seconds", "median_seconds_per_world")
DENSITY_TIMEOUT = 6 * 3600


# ------------------------------------------------------------------------------------------------ 1. GATE_TOOL
def check_certificates(doc: dict, repo: Path = REPO) -> list:
    """Problems of the certificate part of a parsed GATE_TOOL.json: the tag, the study id t2 and nothing else, verify_exit 0,
    verdict FALSIFIABLE, a body hash equal to that of the committed certificate."""
    problems = []
    if doc.get("tag") != GATE_TAG:
        problems.append(f"GATE_TOOL tag is {doc.get('tag')!r}, not {GATE_TAG}")
    certs = doc.get("certificates")
    if not isinstance(certs, dict):
        return problems + ["GATE_TOOL has no certificates"]
    for gid in GATE_IDS:
        entry = certs.get(gid)
        if not isinstance(entry, dict):
            problems.append(f"GATE_TOOL has no certificate for {gid}")
            continue
        exit_code = entry.get("verify_exit")
        if not isinstance(exit_code, int) or isinstance(exit_code, bool) or exit_code != 0:
            problems.append(f"certificate {gid}: verify_exit is {exit_code!r}, not 0")
        if entry.get("verdict") != GATE_VERDICT:
            problems.append(f"certificate {gid}: verdict is {entry.get('verdict')!r}, not {GATE_VERDICT}")
        cert_rel = f"audit/v05/gate/{gid}.cert.json"
        try:
            committed = json.loads((repo / cert_rel).read_text(encoding="utf-8")).get("body_sha256")
        except (OSError, ValueError):
            problems.append(f"cannot read {cert_rel}")
            continue
        if entry.get("body_sha256") != committed:
            problems.append(f"certificate {gid}: the body hash in GATE_TOOL differs from {cert_rel}")
    for gid in sorted(set(certs) - set(GATE_IDS)):
        problems.append(f"GATE_TOOL lists an unknown study id: {gid}")
    return problems


def check_gate_tool(repo: Path = REPO) -> list:
    """Problems of audit/v05/gate/GATE_TOOL.json against the current files and the certificate, as strings."""
    path = repo / GATE_TOOL_REL
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        recorded = doc.get("files")
    except (OSError, ValueError, AttributeError) as exc:
        return [f"cannot read {GATE_TOOL_REL}: {type(exc).__name__}"]
    if not isinstance(recorded, dict):
        return [f"{GATE_TOOL_REL} has no file table"]
    current = gate_file_hashes(repo)
    problems = check_certificates(doc, repo)
    for rel in sorted(set(recorded) | set(current)):
        if rel not in current:
            problems.append(f"GATE_TOOL lists a file that is gone: {rel}")
        elif rel not in recorded:
            problems.append(f"file not in GATE_TOOL: {rel}")
        elif recorded[rel] != current[rel]:
            problems.append(f"changed since the gate ran: {rel}")
    return problems


# ------------------------------------------------------------------------------------------------ 2. tracked files
def tracked_manifest_set(repo: Path) -> set:
    """The git-tracked files under the PREREG section 9 manifest paths that the manifest must list."""
    tracked = []
    for rel in (*FROZEN_PATHS, STUDY_FOLDER):
        if (repo / rel).exists():
            tracked += _git_lines(repo, "ls-files", "--", rel)
    return {rel for rel in tracked
            if not rel.startswith(STUDY_FOLDER + "/") or rel == "prereg/v05/PLAN.md" or is_study_json(rel)}


def check_tracked_set(repo: Path = REPO) -> list:
    """Problems of the frozen file set against git's tracked files (empty if they are equal and every working file equals its
    staged blob)."""
    missing = [rel for rel in FROZEN_PATHS if not (repo / rel).exists()]
    problems = [f"listed path does not exist: {rel}" for rel in missing]
    walked = set(v05_freeze.manifest_files(repo)) if not missing else set()
    tracked = tracked_manifest_set(repo)
    for rel in sorted(walked - tracked):
        problems.append(f"would enter the manifest but is not tracked by git: {rel}")
    for rel in sorted(tracked - walked):
        problems.append(f"tracked by git but not hashed by the freeze walk: {rel}")
    both = sorted(walked & tracked)
    blobs = staged_blobs(repo, both) if both else {}
    for rel in both:
        blob = blobs[rel]
        if blob is None or hashlib.sha256((repo / rel).read_bytes()).digest() != hashlib.sha256(blob).digest():
            problems.append(f"the working file differs from its staged blob (line endings or an edit): {rel}")
    return problems


# ------------------------------------------------------------------------------------------------ 3. status line
def check_status_line(repo: Path = REPO) -> list:
    """Problems with the header of the pre-registration and of the spec: line 3 of each must be its own frozen status line
    (section 8 step 6), line 4 must be empty, and "not frozen" (any case) and "DRAFT" (capitals) must not occur in the first 12
    lines of either."""
    problems = []
    for rel, frozen in STATUS_FILES:
        try:
            text = (repo / rel).read_text(encoding="utf-8")
        except OSError as exc:
            problems.append(f"cannot read {rel}: {type(exc).__name__}")
            continue
        lines = text.split("\n")
        if len(lines) < STATUS_LINE_NO or lines[STATUS_LINE_NO - 1] != frozen:
            got = lines[STATUS_LINE_NO - 1] if len(lines) >= STATUS_LINE_NO else "<no such line>"
            problems.append(f"line {STATUS_LINE_NO} of {rel} is not the frozen status line: {got[:80]!r}")
        if len(lines) < EMPTY_LINE_NO or lines[EMPTY_LINE_NO - 1] != "":
            got = lines[EMPTY_LINE_NO - 1] if len(lines) >= EMPTY_LINE_NO else "<no such line>"
            problems.append(f"line {EMPTY_LINE_NO} of {rel} is not empty: {got[:80]!r}")
        for n, line in enumerate(lines[:STATUS_WINDOW], 1):
            for phrase, case_sensitive in BANNED_PHRASES:
                if (phrase in line) if case_sensitive else (phrase.lower() in line.lower()):
                    problems.append(f'line {n} of {rel} contains "{phrase}"')
    return problems


# ------------------------------------------------------------------------------------------------ 4. density study
def strip_timing(obj):
    """A deep copy of a parsed study JSON without `runtime_seconds`, `seconds` and `median_seconds_per_world` at any depth."""
    if isinstance(obj, dict):
        return {k: strip_timing(v) for k, v in obj.items() if k not in IGNORED_KEYS}
    if isinstance(obj, list):
        return [strip_timing(v) for v in obj]
    return obj


def run_density(repo: Path, out: Path) -> tuple:
    """Run the density study in a fresh interpreter started from the repository, writing its JSON to `out`: (returncode, stderr)."""
    env = {**os.environ, "PYTHONPATH": str(repo), "PYTHONDONTWRITEBYTECODE": "1"}
    res = subprocess.run([sys.executable, "-B", "-m", DENSITY_MODULE, "--out", str(out)], cwd=repo, env=env,
                         capture_output=True, text=True, timeout=DENSITY_TIMEOUT)
    return res.returncode, res.stderr


def check_density(repo: Path = REPO, tmp_root=None, starter=run_density) -> list:
    """Rerun the density study into a temporary folder and compare its JSON with the committed one, ignoring only the timing
    fields. Returns the problems as strings. `starter(repo, out)` is for tests."""
    committed_path = repo / DENSITY_REL
    if not committed_path.is_file():
        return [f"the committed {DENSITY_REL} does not exist"]
    with tempfile.TemporaryDirectory(prefix="prefreeze_density_", dir=tmp_root) as folder:
        out = Path(folder) / "DENSITY_STUDY.json"
        try:
            code, err = starter(repo, out)
        except subprocess.TimeoutExpired:
            return [f"density study: the rerun did not finish within {DENSITY_TIMEOUT} s"]
        if code != 0:
            return [f"density study: the rerun failed (exit {code}): {(err or '').strip()[-200:]}"]
        try:
            rerun = strip_timing(json.loads(out.read_text(encoding="utf-8")))
            committed = strip_timing(json.loads(committed_path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as exc:
            return [f"density study: cannot read the JSON ({type(exc).__name__})"]
        diff = first_difference(rerun, committed)
        if diff is not None:
            return [f"density study: the rerun differs from the committed {DENSITY_REL} (first difference at {diff})"]
    return []


# ------------------------------------------------------------------------------------------------ 5. earlier manifests
def check_earlier_manifests(repo: Path = REPO) -> list:
    problems = []
    for rel in EARLIER_MANIFESTS:
        try:
            found, _ = base_freeze.verify_manifest(str(repo / rel))
        except (OSError, ValueError) as exc:
            problems.append(f"cannot verify {rel}: {type(exc).__name__}")
            continue
        problems += [f"{rel}: {p}" for p in found]
    return problems


# ------------------------------------------------------------------------------------------------ main
CHECKS = ("gate-tool", "tracked", "status", "density", "earlier")


def run_checks(repo: Path, selected: tuple, tmp_root=None, density_starter=run_density) -> list:
    problems = []
    if "gate-tool" in selected:
        problems += check_gate_tool(repo)
    if "tracked" in selected:
        problems += check_tracked_set(repo)
    if "status" in selected:
        problems += check_status_line(repo)
    if "earlier" in selected:
        problems += check_earlier_manifests(repo)
    if "density" in selected:
        problems += check_density(repo, tmp_root, density_starter)
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -m audit.v05.runner.prefreeze_check", description=__doc__.split("\n\n")[0])
    for name in CHECKS:
        ap.add_argument(f"--{name}", action="store_true", help=f"run the {name} check")
    ap.add_argument("--repo", default=str(REPO), help="the repository (default: this one; for trial runs on a copy)")
    ap.add_argument("--tmp-root", default=None, help="folder for the temporary density output")
    args = ap.parse_args(argv)
    selected = tuple(n for n in CHECKS if getattr(args, n.replace("-", "_"))) or CHECKS
    try:
        problems = run_checks(Path(args.repo), selected, args.tmp_root)
    except OSError as exc:
        print(f"cannot check: {exc}", file=sys.stderr)
        return 2
    for p in problems:
        print(p)
    print("PRE-FREEZE CHECK FAILED" if problems else "PRE-FREEZE CHECK OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
