"""Pre-freeze check of Tesaron v0.6 (PREREG_v0.6 section 9, "Part 3c-1", and Appendix A, A58): refuses unless the candidate working tree is the tree that the gate
certified, that git tracks, that the status line describes, whose truth-free development JSONs reproduce and whose provenance table agrees with Appendix A.

    py -B -m audit.v06.prefreeze_check [--gate] [--tracked] [--status] [--reproduce [--only FILE ...]] [--earlier] [--provenance] [--repo PATH]
    py -B -m audit.v06.prefreeze_check provenance --write [--repo PATH]

Every check can be run alone; with no option all of them run (`--reproduce` is the long one, hours). It never commits, fetches or uses the network, and writes nothing
into the repository except through the explicit subcommand `provenance --write`, which writes `prereg/v06/PROVENANCE_v0.6.json` and nothing else. Exit codes, as in
v0.5: 0 every check that ran holds, 1 something differs, 2 a usage or I/O error.

1. `--gate`: the file table of `audit/v06/gate/GATE_TOOL.json` equals `audit.prefreeze_check.gate_file_hashes` of the tree (the frozen definition, no filter added);
   part 3b's `lock.check_checkout` (the truth-gate checkout and the tag identity), `lock.check_certificate_fields` on `audit/v06/gate/h1.cert.json` and
   `lock.check_gate_tool_fields` with that certificate (called, never written again). A missing GATE_TOOL.json or certificate is a problem.
2. `--tracked`: the files that git tracks (`git ls-files -s -z`, caches off) under the PREREG section 9 paths are exactly the files `audit.v06.freeze.manifest_files`
   would hash; for every path the working file and the index blob have one SHA-256; the git mode is 100644 only (120000, 160000 and 100755 are problems) and the
   working path is no link or reparse point (`lstat`); an untracked file under these paths is a problem whether git ignores it or not (`git status --porcelain=v1 -z
   --ignored=traditional --untracked-files=all`, caches off), except `__pycache__` contents and `.pyc`/`.pyo` files, which the frozen walk skips: they are listed
   separately, not as problems.
3. `--status`: line 3 of PREREG_v0.6.md is exactly the frozen status line (`STATUS_LINE`), line 4 is empty, and the first 12 lines contain neither "not frozen" (any
   case) nor "DRAFT" (capitals).
4. `--reproduce [--only FILE ...]`: the classification of the `.json` files directly in prereg/v06/ (REPRODUCED, SEALED, VOID; each file in exactly one list, a file
   in none or in two is a problem); the sealed files must exist and are never opened; the void file must exist with its pinned SHA-256 and is never reproduced; each
   selected reproduced file is rerun in a fresh interpreter (`-B`, `PYTHONDONTWRITEBYTECODE=1`, the repository as the only added import path, the working directory
   and the output in a temporary directory outside the repository) and compared recursively and type-exactly, with no tolerance, ignoring only the listed full paths.
5. `--earlier`: the v0.2, v0.3 and v0.5 manifests verify (the plain verification of `audit.freeze`).
6. `--provenance`: the table of `audit.v06.provenance` agrees exactly with the (row, status) markers of Appendix A; each function is defined exactly once in its file
   (the AST, no import); the committed PROVENANCE_v0.6.json equals a fresh generation byte for byte; every frozen record's file has the hash it has in the latest
   earlier manifest that lists it.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

from audit import freeze as base
from audit.prefreeze_check import gate_file_hashes
from audit.v03.prefreeze_check import first_difference
from audit.v06 import freeze as v06_freeze
from audit.v06 import provenance
from audit.v06.gate import lock

REPO = Path(__file__).resolve().parent.parent.parent
GATE_TOOL_REL = "audit/v06/gate/GATE_TOOL.json"
CERT_REL = "audit/v06/gate/h1.cert.json"
PREREG_REL = "prereg/PREREG_v0.6.md"
STUDY_FOLDER = v06_freeze.STUDY_FOLDER
EARLIER_MANIFESTS = provenance.EARLIER_MANIFESTS
STATUS_LINE = ("**Status: FROZEN.** The manifest is `prereg/v06/FREEZE_v0.6.json`; the freeze commit, its date and the core hash are in "
               "`prereg/v06/FREEZE_RECORD.md`. The drafts and their changes are listed in §10.")
STATUS_HEAD_LINES = 12
REPARSE_POINT = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
TIMEOUT = 6 * 3600  # as wide as v0.5's DENSITY_TIMEOUT: the real reruns take hours

IGNORED_RUNTIME = (("runtime_seconds",),)
# (file, module, arguments, ignored full paths): PREREG section 9, check 4
REPRODUCED = (
    ("DENSITY_STUDY_omega.json", "audit.v06.dev_runner", ("density", "--n", "100"), IGNORED_RUNTIME),
    ("DIAGNOSIS_blame.json", "audit.v06.dev_runner", ("diagnose", "--n", "100"), IGNORED_RUNTIME),
    ("FOLD_STUDY_train.json", "audit.v06.dev_runner", ("folds", "--n", "100"), IGNORED_RUNTIME),
    ("PAIRS_SUPPORT_AUDIT.json", "audit.v06.dev_runner", ("pairs", "--n", "100"), IGNORED_RUNTIME),
    ("DEV_COUNTS_F4.json", "audit.v06.devcounts", ("--n", "100"), IGNORED_RUNTIME),
)
SEALED = ("FOLD_STUDY_eval_sealed.json", "PLASMODE_sealed.json", "PLASMODE_sealed_run2.json", "PLASMODE_sealed_run3.json")
VOID = (("DENSITY_STUDY_m_grid_void.json", "f831c5610c05620d557cdd5e978c68ae52365cb4c1f7320de58fdbd27e49dc60"),)
UNLISTED_JSON = ("FREEZE_v0.6.json", "PROVENANCE_v0.6.json")  # directly in prereg/v06/, outside the three lists


# ------------------------------------------------------------------------------------------------ 1. the gate
def check_gate(repo: Path = REPO, checkout=None, expected=None) -> list:
    """Problems of the gate as strings (empty if it holds). `checkout` and `expected` default to the truth-gate checkout of `audit.v06.gate.certify` and
    `lock.EXPECTED_TAG_IDENTITY`; they are arguments for tests."""
    repo = Path(repo)
    problems = []
    expected = lock.EXPECTED_TAG_IDENTITY if expected is None else expected
    try:
        if checkout is None:
            from audit.v06.gate import certify  # heavy (Truth_Gate and the study): loaded only when this check runs

            checkout = certify.checkout_root()
        lock.check_checkout(checkout, lock.TAG, expected)
    except (ValueError, OSError, ImportError) as exc:
        problems.append(f"the version lock of the gate: {type(exc).__name__}: {exc}")
    try:
        doc = json.loads((repo / GATE_TOOL_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return problems + [f"cannot read {GATE_TOOL_REL}: {type(exc).__name__}"]
    try:
        cert = json.loads((repo / CERT_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        problems.append(f"cannot read {CERT_REL}: {type(exc).__name__}")
        cert = None
    if cert is not None:
        problems += [f"{CERT_REL}: {p}" for p in lock.check_certificate_fields(cert)]
    problems += [f"{GATE_TOOL_REL}: {p}" for p in lock.check_gate_tool_fields(doc, expected, cert=cert)]
    recorded = doc.get("files") if isinstance(doc, dict) else None
    if not isinstance(recorded, dict):
        return problems + [f"{GATE_TOOL_REL} has no file table"]
    current = gate_file_hashes(repo)
    for rel in sorted(set(recorded) | set(current)):
        if rel not in current:
            problems.append(f"GATE_TOOL lists a file that is gone: {rel}")
        elif rel not in recorded:
            problems.append(f"file not in GATE_TOOL: {rel}")
        elif recorded[rel] != current[rel]:
            problems.append(f"changed since the gate ran: {rel}")
    return problems


# ------------------------------------------------------------------------------------------------ 2. one file set and one version
def _link_problems(root: Path, rels) -> list:
    problems, seen = [], {}
    for rel in sorted(rels):
        current = root
        parts = rel.split("/")
        for i, part in enumerate(parts):
            current = current / part
            if current in seen:
                if seen[current]:
                    break
                continue
            try:
                info = os.lstat(current)
            except OSError:
                problems.append(f"WORKING PATH CANNOT BE READ: {rel}")
                seen[current] = True
                break
            link = stat.S_ISLNK(info.st_mode) or bool(getattr(info, "st_file_attributes", 0) & REPARSE_POINT)
            seen[current] = link
            if link:
                problems.append(f"WORKING PATH IS A LINK OR A REPARSE POINT: {'/'.join(parts[:i + 1])}")
                break
            if i == len(parts) - 1 and not stat.S_ISREG(info.st_mode):
                problems.append(f"WORKING PATH IS NOT A REGULAR FILE: {rel}")
    return problems


def _is_cache(path: str) -> bool:
    return "__pycache__" in path.split("/") or path.endswith((".pyc", ".pyo"))


def _untracked_in_scope(path: str) -> bool:
    if path.endswith("/"):  # an ignored folder that git shows as one entry
        top = path.split("/", 1)[0]
        return top in v06_freeze.FROZEN_DIRS
    return v06_freeze.in_scope(path)


def status_entries(repo: Path) -> list:
    """[(code, path)] of `git status --porcelain=v1 -z --ignored=traditional --untracked-files=all`, caches off."""
    out = v06_freeze.git_bytes(repo, "status", "--porcelain=v1", "-z", "--ignored=traditional", "--untracked-files=all").split(b"\0")
    entries, i = [], 0
    while i < len(out):
        item = out[i].decode("utf-8")
        i += 1
        if len(item) < 4:
            continue
        code, path = item[:2], item[3:]
        if code[0] in "RC" or code[1] in "RC":
            i += 1  # the original path of a rename or a copy
        entries.append((code, path))
    return entries


def check_tracked(repo: Path = REPO) -> tuple:
    """(problems, notes): problems of the one file set and one version; notes list the byte code that lies in the paths (outside the frozen bytes, not a problem)."""
    root = Path(repo)
    problems, notes = [], []
    try:
        walked = set(v06_freeze.manifest_files(root))
    except OSError as exc:
        problems.append(f"a listed path does not exist or cannot be walked: {exc}")
        walked = set()
    entries = v06_freeze.index_entries(root)
    tracked = v06_freeze.tracked_set(entries)
    problems += [f"would enter the manifest but is not tracked by git: {rel}" for rel in sorted(walked - tracked)]
    problems += [f"tracked by git but not hashed by the freeze walk: {rel}" for rel in sorted(tracked - walked)]
    problems += v06_freeze.index_problems(root, tracked, entries)
    problems += _link_problems(root, walked | tracked)
    for code, path in status_entries(root):
        if code not in ("??", "!!") or not _untracked_in_scope(path):
            continue
        if _is_cache(path):
            notes.append(f"byte code under the frozen paths (not a problem; the clean-tree checks of section 8 step 10.5 still refuse it at the run): {path}")
        else:
            problems.append(f"{'ignored' if code == '!!' else 'untracked'} file under the frozen paths: {path}")
    return problems, notes


# ------------------------------------------------------------------------------------------------ 3. the status line
def check_status(repo: Path = REPO) -> list:
    try:
        lines = (Path(repo) / PREREG_REL).read_bytes().decode("utf-8").split("\n")
    except (OSError, ValueError) as exc:
        return [f"cannot read {PREREG_REL}: {type(exc).__name__}"]
    problems = []
    if len(lines) < 4 or lines[2] != STATUS_LINE:
        problems.append(f"line 3 of {PREREG_REL} is not the frozen status line")
    if len(lines) < 4 or lines[3] != "":
        problems.append(f"line 4 of {PREREG_REL} is not empty")
    for number, line in enumerate(lines[:STATUS_HEAD_LINES], 1):
        if "not frozen" in line.lower():
            problems.append(f"line {number} of {PREREG_REL} says it is not frozen")
        if "DRAFT" in line:
            problems.append(f"line {number} of {PREREG_REL} says DRAFT")
    return problems


# ------------------------------------------------------------------------------------------------ 4. the reproduction
def strip_paths(doc, paths, here: tuple = ()):
    """A deep copy of `doc` without the values at exactly the full paths `paths` (tuples of keys from the root); no name pattern, no other key."""
    if isinstance(doc, dict):
        return {k: strip_paths(v, paths, here + (k,)) for k, v in doc.items() if here + (k,) not in paths}
    if isinstance(doc, list):
        return [strip_paths(v, paths, here) for v in doc]
    return doc


def compare_documents(produced, committed, ignored) -> str | None:
    """The path of the first difference of two parsed JSON documents (None if equal): recursive, type-exact (bool, int and float differ), equal key sets, equal
    list lengths, no tolerance; only the full paths in `ignored` are left out."""
    paths = set(ignored)
    return first_difference(strip_paths(produced, paths), strip_paths(committed, paths))


def run_in_fresh_interpreter(repo: Path, module: str, args, out: Path, cwd: Path) -> tuple:
    """(exit code, stderr) of `py -B -m module args --out out` in a new process: the repository is the only added import path, the working directory is `cwd`
    (outside the repository), no byte code is written."""
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONSTARTUP", "PYTHONHOME")}
    env.update({"PYTHONPATH": str(Path(repo).resolve()), "PYTHONDONTWRITEBYTECODE": "1"})
    res = subprocess.run([sys.executable, "-B", "-m", module, *args, "--out", str(out)], cwd=cwd, env=env, capture_output=True, text=True, timeout=TIMEOUT)
    return res.returncode, res.stderr


def classification_problems(repo: Path) -> list:
    """Every `.json` directly in prereg/v06/ (the manifest and PROVENANCE_v0.6.json apart) is in exactly one of REPRODUCED, SEALED and VOID."""
    lists = {"reproduced": [r[0] for r in REPRODUCED], "sealed": list(SEALED), "void": [v[0] for v in VOID]}
    problems = []
    names = [n for lst in lists.values() for n in lst]
    for name in sorted({n for n in names if names.count(n) > 1}):
        problems.append(f"{name} is in more than one list")
    folder = Path(repo) / STUDY_FOLDER
    present = sorted(p.name for p in folder.glob("*.json")) if folder.is_dir() else []
    for name in present:
        if name not in UNLISTED_JSON and name not in names:
            problems.append(f"{STUDY_FOLDER}/{name} is in none of the lists of the reproduction check")
    return problems


def check_reproduce(repo: Path = REPO, only=None, tmp_root=None, starter=run_in_fresh_interpreter) -> list:
    """Problems of the classification, the sealed and void files, and the reproduction of the selected reproduced files (all five if `only` is None). `starter(repo,
    module, args, out, cwd)` is for tests. A selected file that is not in prereg/v06/ is a problem; a name that is not a reproduced file is a ValueError."""
    root = Path(repo)
    known = [r[0] for r in REPRODUCED]
    selected = known if only is None else list(only)
    unknown = [n for n in selected if n not in known]
    if unknown:
        raise ValueError(f"not a reproduced file: {', '.join(unknown)}")
    problems = classification_problems(root)
    for name in SEALED:
        if not (root / STUDY_FOLDER / name).is_file():
            problems.append(f"the sealed file is missing: {STUDY_FOLDER}/{name}")  # present is all that is required: it is never opened
    for name, digest in VOID:
        path = root / STUDY_FOLDER / name
        if not path.is_file():
            problems.append(f"the void file is missing: {STUDY_FOLDER}/{name}")
        elif base.sha256_file(str(path)) != digest:
            problems.append(f"the void file's SHA-256 is not the pinned one: {STUDY_FOLDER}/{name}")
    for name, module, args, ignored in REPRODUCED:
        if name not in selected:
            continue
        committed_path = root / STUDY_FOLDER / name
        if not committed_path.is_file():
            problems.append(f"the selected file is missing: {STUDY_FOLDER}/{name}")
            continue
        with tempfile.TemporaryDirectory(prefix="prefreeze_repro_", dir=tmp_root) as folder:
            out = Path(folder) / "out.json"
            try:
                code, err = starter(root, module, args, out, Path(folder))
            except subprocess.TimeoutExpired:
                problems.append(f"{name}: the rerun did not finish within {TIMEOUT} s")
                continue
            if code != 0:
                problems.append(f"{name}: the rerun failed (exit {code}): {(err or '').strip()[-200:]}")
                continue
            try:
                produced = json.loads(out.read_text(encoding="utf-8"))
                committed = json.loads(committed_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                problems.append(f"{name}: cannot read the JSON ({type(exc).__name__})")
                continue
            diff = compare_documents(produced, committed, ignored)
            if diff is not None:
                problems.append(f"{name}: the rerun differs from the committed file (first difference at {diff})")
    return problems


# ------------------------------------------------------------------------------------------------ 5. the earlier manifests
def check_earlier(repo: Path = REPO) -> list:
    problems = []
    for rel in EARLIER_MANIFESTS:
        try:
            found, _ = base.verify_manifest(str(Path(repo) / rel))
        except (OSError, ValueError) as exc:
            problems.append(f"cannot verify {rel}: {type(exc).__name__}")
            continue
        problems += [f"{rel}: {p}" for p in found]
    return problems


# ------------------------------------------------------------------------------------------------ 6. the provenance
MARKER = re.compile(r"\((reuse|frozen)\b")
ROW_ID = re.compile(r"^A\d+b?$")


def appendix_markers(text: str) -> list:
    """[(row id, status)] of the parenthesised `(reuse...)` and `(frozen...)` markers in the function column of the tables of Appendix A, in document order (a row with
    two markers gives two pairs; a repeated marker gives a repeated pair)."""
    lines = text.split("\n")
    start = next((i for i, line in enumerate(lines) if line.startswith("## Appendix A")), None)
    if start is None:
        raise ValueError("Appendix A not found")
    column, pairs = None, []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] == "Id":
            column = next((j for j, c in enumerate(cells) if "unction" in c), None)
        elif column is not None and ROW_ID.match(cells[0]) and column < len(cells):
            pairs += [(cells[0], m.group(1)) for m in MARKER.finditer(cells[column])]
    return pairs


def defined_names(source: str) -> list:
    """The qualified names of the functions defined in `source` (the AST, no import): module-level `name` and `Class.method`, once per definition."""
    names = []
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.append(node.name)
        elif isinstance(node, ast.ClassDef):
            names += [f"{node.name}.{m.name}" for m in node.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return names


def check_provenance(repo: Path = REPO, table=None) -> list:
    """The four checks of PREREG section 9 (item 6) as problems. `table` replaces `provenance.TABLE` for tests."""
    root = Path(repo)
    table = provenance.TABLE if table is None else table
    problems = []
    # document consistency
    try:
        markers = appendix_markers((root / PREREG_REL).read_bytes().decode("utf-8"))
    except (OSError, ValueError) as exc:
        markers = None
        problems.append(f"cannot read the markers of Appendix A: {type(exc).__name__}: {exc}")
    if markers is not None:
        document = set(markers)
        problems += [f"a marker of Appendix A is given twice: {row} ({status})" for row, status in sorted({m for m in markers if markers.count(m) > 1})]
        tabulated = {(r.row_id, r.status) for r in table}
        problems += [f"Appendix A marks {row} ({status}) but the table has no record for it" for row, status in sorted(document - tabulated)]
        problems += [f"the table has records for {row} ({status}) but Appendix A has no such marker" for row, status in sorted(tabulated - document)]
    problems += [f"the table has a record with the status {r.status!r}: {r.row_id} {r.function}" for r in table if r.status not in ("reuse", "frozen")]
    pairs = [(r.row_id, r.function) for r in table]
    problems += [f"the table has the record twice: {row} {function}" for row, function in sorted({p for p in pairs if pairs.count(p) > 1})]
    # code presence
    parsed = {}
    for rec in table:
        if rec.file not in parsed:
            try:
                parsed[rec.file] = defined_names((root / rec.file).read_bytes().decode("utf-8"))
            except (OSError, ValueError, SyntaxError) as exc:
                parsed[rec.file] = None
                problems.append(f"{rec.file} cannot be read or parsed ({type(exc).__name__})")
        names = parsed[rec.file]
        if names is not None and names.count(rec.function) != 1:
            problems.append(f"{rec.row_id}: {rec.function} is defined {names.count(rec.function)} times in {rec.file}, not once")
    # regeneration
    try:
        fresh = provenance.generate(root) if table is provenance.TABLE else None
    except (OSError, ValueError, KeyError) as exc:
        fresh = None
        problems.append(f"the provenance cannot be generated: {type(exc).__name__}: {exc}")
    if table is provenance.TABLE:
        try:
            committed = (root / provenance.OUTPUT_REL).read_bytes()
        except OSError:
            committed = None
            problems.append(f"{provenance.OUTPUT_REL} does not exist (written only by `provenance --write`)")
        if committed is not None and fresh is not None and committed != fresh:
            problems.append(f"{provenance.OUTPUT_REL} differs from a fresh generation")
    # the frozen hashes
    manifests = []
    for rel in EARLIER_MANIFESTS:
        try:
            listed = base.load_manifest(str(root / rel))["files"]
            manifests.append((rel, {(root / rel).parent.joinpath(k).resolve().relative_to(root.resolve()).as_posix(): v for k, v in listed.items()}))
        except (OSError, ValueError) as exc:
            problems.append(f"cannot read {rel}: {type(exc).__name__}")
    for rec in table:
        if rec.status != "frozen":
            continue
        found = next(((rel, tab[rec.file]) for rel, tab in manifests if rec.file in tab), None)
        if found is None:
            problems.append(f"{rec.row_id}: no earlier manifest lists the frozen file {rec.file}")
            continue
        try:
            current = base.sha256_file(str(root / rec.file))
        except OSError:
            continue  # reported by the presence check
        if current != found[1]:
            problems.append(f"{rec.row_id}: the frozen file {rec.file} differs from its hash in {found[0]}")
    return problems


def write_provenance(repo: Path = REPO) -> Path:
    """The one write of this tool: `prereg/v06/PROVENANCE_v0.6.json` from `provenance.generate` (nothing is written if the generation fails; an existing regular file
    is replaced by the same deterministic bytes, a link is refused)."""
    root = Path(repo)
    data = provenance.generate(root)
    target = root / provenance.OUTPUT_REL
    if os.path.lexists(target):
        info = os.lstat(target)
        if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & REPARSE_POINT:
            raise OSError(f"{provenance.OUTPUT_REL} exists and is not a regular file")
    with open(target, "wb") as handle:
        handle.write(data)
    return target


# ------------------------------------------------------------------------------------------------ main
CHECKS = ("gate", "tracked", "status", "reproduce", "earlier", "provenance")


def run_checks(repo: Path, selected, only=None, tmp_root=None, starter=run_in_fresh_interpreter, log=print) -> list:
    problems = []
    for name in CHECKS:
        if name not in selected:
            continue
        if name == "gate":
            found = check_gate(repo)
        elif name == "tracked":
            found, notes = check_tracked(repo)
            for note in notes:
                log(f"note: {note}")
        elif name == "status":
            found = check_status(repo)
        elif name == "reproduce":
            found = check_reproduce(repo, only, tmp_root, starter)
        elif name == "earlier":
            found = check_earlier(repo)
        else:
            found = check_provenance(repo)
        log(f"{name}: {'ok' if not found else str(len(found)) + ' problem(s)'}")
        problems += [f"[{name}] {p}" for p in found]
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -B -m audit.v06.prefreeze_check", description=__doc__.split("\n\n")[0])
    for name in CHECKS:
        ap.add_argument(f"--{name}", action="store_true", help=f"run only the {name} check (several may be combined)")
    ap.add_argument("--only", nargs="+", metavar="FILE", help="with --reproduce: rerun only these reproduced files")
    ap.add_argument("--repo", default=str(REPO), help="the repository (default: this one)")
    sub = ap.add_subparsers(dest="command")
    pv = sub.add_parser("provenance", help="the one write of this tool")
    pv.add_argument("--write", action="store_true", help=f"write {provenance.OUTPUT_REL}")
    args = ap.parse_args(argv)
    repo = Path(args.repo)
    if args.command == "provenance":
        if not args.write:
            print("usage: provenance --write", file=sys.stderr)
            return 2
        try:
            target = write_provenance(repo)
        except (OSError, ValueError, KeyError) as exc:
            print(f"cannot write the provenance: {type(exc).__name__}: {exc}", file=sys.stderr)
            return 2
        print(f"wrote {target}")
        return 0
    selected = tuple(name for name in CHECKS if getattr(args, name)) or CHECKS
    if args.only is not None and "reproduce" not in selected:
        print("--only needs --reproduce", file=sys.stderr)
        return 2
    try:
        problems = run_checks(repo, selected, args.only)
    except (OSError, ValueError) as exc:
        print(f"cannot check: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    for p in problems:
        print(p)
    print("PRE-FREEZE CHECK FAILED" if problems else "PRE-FREEZE CHECK OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
