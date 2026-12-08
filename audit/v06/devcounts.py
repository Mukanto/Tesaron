"""The truth-free development counts of Tesaron v0.6 (PREREG_v0.6 section 9, "The development counts (S5 (a), technical condition 8.6)"; sections 3.3, 8 step 4
and 6.3), part of audit/ and frozen with it.

    py -B -m audit.v06.devcounts --n 100 --out OUTSIDE_PATH

The draws i = 0 to 99 of `audit.v06.seeds.dev_seeds`, at omega 1.00. Each world comes from `audit.v06.gate.common.world_record(i)`, the one composition of the
development world path (draws 0 to 29 are the gate's worlds by construction), and from nothing else; a draw that cannot be produced stops the tool with an error,
never a silent fall back to fewer worlds. For every draw the seed triple is recorded, and for every fold `audit.v06.confirm.structure.fold_report` (reused, nothing
is computed anew) gives the claims of OC, OR and D and the contested atoms of D|OC and D|OR: only these integers are taken from the report. Per draw the contested
atoms are pooled over the four folds as section 3.3 pools them; over the draws the minimum, the median and the maximum are given with the number of draws with no
contested atom of each type. The gate summary over draws 0 to 29 is the check before the freeze that section 6.3 asks for: the smallest number of claims of any
component-fold per draw and overall, the number of component-folds with fewer than two claims, and whether every component-fold holds at least two (a finding
with fewer than two is blocking for the author). No world hash is compared: the canonical world hash covers the world's truth, and this tool stays truth-free.

Integer representation: the median of the pooled counts can be a half, so the document gives `median_twice` = 2 x the median (the sum of the two middle values);
`all_at_least_two` is 0 or 1.

The output goes outside the repository (S6 (a)): `output_problem` is the mechanics of `--repro-log` (PREREG section 8 step 12) for a new file: the parent directory
exists and is resolved with links followed, the name is a plain file name, neither the resolved parent nor any ancestor is the repository root (by
`os.path.samefile`, never as text), an existing target is refused (the tool never overwrites). The SHA-256 of the written file is printed. Nothing else is written.
The content is canonical JSON (UTF-8, sorted keys, LF, two-space indent) that passes `audit.v06.allowlist` and a type check of every value: integers, the seed
triples, the Python and NumPy versions and `runtime_seconds`. No AUC, no label, no correctness value, no claim, atom, row or source identity.

Purity: the AUC code lies in this tool's import closure (through the gate's judge and `confirm.arms`) but is never called; no module of the seal, the runners or the
plasmode is in the closure; this file names no AUC, judge or access function. The tests replace the AUC entry points, `confirm.values`, `h1_test`, the judge and the
truth access with functions that raise, and run the tool on fixture records.

Exit codes: 0 written, 1 a draw failed or a value broke the allowlist's type check (an error, never a skip), 2 usage or I/O error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
import time
from pathlib import Path

import numpy as np

from audit.v06 import allowlist
from audit.v06.confirm import structure
from audit.v06.gate import common as gate_common
from audit.v06.groups import GROUPS
from audit.v06.seeds import dev_seeds

REPO = Path(__file__).resolve().parent.parent.parent
N_DRAWS = 100
GATE_DRAWS = 30
N_FOLDS = 4
OMEGA_PERCENT = 100
CONTESTED = ("D|OC", "D|OR")
ALLOWED_KEYS = frozenset({
    "n_draws", "omega_percent", "python", "numpy", "runtime_seconds", "draws", "seeds", "folds", "claims", "contested", "pooled_contested", "OC", "OR", "D",
    *CONTESTED, "summary", "min", "median_twice", "max", "draws_with_none", "gate", "draws_checked", "per_draw_min_claims", "overall_min_claims",
    "component_folds_below_two", "all_at_least_two",
})
STRING_KEYS = ("python", "numpy")
FLOAT_KEYS = ("runtime_seconds",)


class DevCountsError(RuntimeError):
    """A draw could not be produced or its report is not made of integers."""


def _int(value, what: str) -> int:
    if type(value) is not int:
        raise DevCountsError(f"{what} is not an integer")
    return value


def collect(n: int = N_DRAWS, world_record=None) -> list:
    """The raw counts of draws 0 to n - 1, in order: [{"seeds": (world, encoder, split), "folds": [{"claims": {OC, OR, D}, "contested": {D|OC, D|OR}} x 4]}].
    `world_record(i)` is called exactly once per draw, with that index (default `audit.v06.gate.common.world_record`; the argument is for tests). A draw that
    cannot be produced is a DevCountsError: no skip and no replacement draw."""
    produce = gate_common.world_record if world_record is None else world_record
    draws = []
    for i in range(n):
        try:
            record = produce(i)
        except Exception as exc:  # any failure of a draw is an error of the tool, never a smaller sample
            raise DevCountsError(f"development draw {i} cannot be produced ({type(exc).__name__}): {exc}") from exc
        if len(record.folds) != N_FOLDS:
            raise DevCountsError(f"development draw {i} has {len(record.folds)} folds, not {N_FOLDS}")
        folds = []
        for f, fold in enumerate(record.folds):
            report = structure.fold_report(fold, record.inputs)
            folds.append({
                "claims": {g: _int(report["n_claims"][g], f"claims of {g} in draw {i} fold {f}") for g in GROUPS},
                "contested": {k: _int(report["contested_atoms"][k], f"contested {k} in draw {i} fold {f}") for k in CONTESTED},
            })
        draws.append({"seeds": tuple(dev_seeds(i)), "folds": folds})
    return draws


def summarize(draws: list, gate_draws: int = GATE_DRAWS) -> dict:
    """{"pooled": per draw {D|OC, D|OR} over the four folds, "summary": per type min, median_twice, max, draws_with_none, "gate": ...} from the raw counts. The gate
    summary covers the first `gate_draws` draws (ValueError if there are fewer)."""
    if len(draws) < gate_draws:
        raise ValueError(f"the gate summary needs draws 0 to {gate_draws - 1}; only {len(draws)} given")
    pooled = [{k: sum(f["contested"][k] for f in d["folds"]) for k in CONTESTED} for d in draws]
    summary = {}
    for k in CONTESTED:
        ordered = sorted(p[k] for p in pooled)
        summary[k] = {"min": ordered[0], "median_twice": ordered[len(ordered) // 2] + ordered[(len(ordered) - 1) // 2], "max": ordered[-1],
                      "draws_with_none": sum(1 for v in ordered if v == 0)}
    gate_counts = [[f["claims"][g] for f in d["folds"] for g in GROUPS] for d in draws[:gate_draws]]
    per_draw = [min(c) for c in gate_counts]
    below = sum(1 for c in gate_counts for v in c if v < 2)
    gate = {"draws_checked": gate_draws, "per_draw_min_claims": per_draw, "overall_min_claims": min(per_draw), "component_folds_below_two": below,
            "all_at_least_two": 1 if below == 0 else 0}
    return {"pooled": pooled, "summary": summary, "gate": gate}


def document(draws: list, runtime_seconds: float, python: str | None = None, numpy: str | None = None) -> dict:
    """The output document: the raw counts, the pooled counts, the summaries and the gate summary, the versions and `runtime_seconds`."""
    derived = summarize(draws)
    return {
        "n_draws": len(draws),
        "omega_percent": OMEGA_PERCENT,
        "python": platform.python_version() if python is None else python,
        "numpy": np.__version__ if numpy is None else numpy,
        "runtime_seconds": float(runtime_seconds),
        "draws": {str(i): {"seeds": list(d["seeds"]), "folds": {str(f): fold for f, fold in enumerate(d["folds"])}, "pooled_contested": derived["pooled"][i]}
                  for i, d in enumerate(draws)},
        "summary": {"contested": derived["summary"]},
        "gate": derived["gate"],
    }


def type_problems(doc, path: str = "") -> list:
    """What the key allowlist cannot see: every value is a plain int (not a bool) except the strings under `python` and `numpy` and the float of
    `runtime_seconds`; a list holds only plain ints."""
    bad = []
    if isinstance(doc, dict):
        for key, value in doc.items():
            here = f"{path}/{key}"
            if isinstance(value, (dict, list)):
                bad += type_problems(value, here)
            elif key in STRING_KEYS:
                if type(value) is not str:
                    bad.append(f"not a string: {here}")
            elif key in FLOAT_KEYS:
                if type(value) is not float:
                    bad.append(f"not a float: {here}")
            elif type(value) is not int:
                bad.append(f"not a plain integer: {here}")
    elif isinstance(doc, list):
        bad += [f"list element that is not a plain integer: {path}[{i}]" for i, v in enumerate(doc) if type(v) is not int]
    else:
        bad.append(f"unexpected value at {path or '/'}")
    return bad


def validate(doc: dict) -> None:
    """Raises `audit.v06.allowlist.OutputRefused` (keys, lists of numbers, strings that look like an identity) or DevCountsError (a value of the wrong type)."""
    allowlist.validate(doc, ALLOWED_KEYS)
    bad = type_problems(doc)
    if bad:
        raise DevCountsError("; ".join(bad[:5]))


def canonical_bytes(doc: dict) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode("utf-8")


def output_problem(repo: Path, path) -> str | None:
    """Why `path` cannot be the output, or None (PREREG section 9, S6 (a); the mechanics of `--repro-log` for a new file). In this order: the parent directory
    exists and is resolved with links followed (`resolve(strict=True)`), the name is a plain file name (not empty, `.`, `..`, no separator); neither the resolved
    parent nor any of its ancestors is the repository root, compared with `os.path.samefile` (a junction or a `subst` drive is caught too); an existing target
    (a file, a link, anything) is refused. Any error of the file system is a refusal."""
    if path is None:
        return "--out is required: a new file outside the repository"
    try:
        head, name = os.path.split(os.fspath(path))
        if name in ("", ".", "..") or "/" in name or "\\" in name or os.sep in name:
            return f"the file name of the output is not a file name: {name!r}"
        parent = Path(head or ".").resolve(strict=True)
        if not parent.is_dir():
            return f"the folder of the output is not a folder: {parent}"
        for ancestor in (parent, *parent.parents):
            if os.path.samefile(ancestor, repo):
                return "the output must be outside the repository"
        if os.path.lexists(parent / name):
            return "the output exists already: the tool never overwrites"
    except OSError as exc:
        return f"the output path cannot be checked ({type(exc).__name__})"
    return None


def write_new(repo: Path, path, data: bytes) -> str:
    """Write `data` to the new file `path` (after `output_problem`; exclusive creation, never over an existing file) and return its SHA-256."""
    problem = output_problem(repo, path)
    if problem is not None:
        raise OSError(problem)
    head, name = os.path.split(os.fspath(path))
    target = Path(head or ".").resolve(strict=True) / name
    with open(target, "xb") as handle:
        handle.write(data)
    return hashlib.sha256(target.read_bytes()).hexdigest()


def run(repo: Path, out, n: int = N_DRAWS, world_record=None, log=print) -> str:
    """The whole tool: refuse a bad output first (before anything is computed), count the draws, validate the document, write it, return its SHA-256."""
    problem = output_problem(repo, out)
    if problem is not None:
        raise OSError(problem)
    t0 = time.perf_counter()
    draws = collect(n, world_record)
    doc = document(draws, time.perf_counter() - t0)
    validate(doc)
    digest = write_new(repo, out, canonical_bytes(doc))
    gate = doc["gate"]
    log(f"draws {n}; gate: smallest claim count {gate['overall_min_claims']}, component-folds below two {gate['component_folds_below_two']}, "
        f"all at least two {bool(gate['all_at_least_two'])}")
    return digest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="py -B -m audit.v06.devcounts", description=__doc__.split("\n\n")[0])
    ap.add_argument("--n", type=int, required=True, help=f"the number of draws; only {N_DRAWS} is accepted")
    ap.add_argument("--out", required=True, help="a new file outside the repository")
    args = ap.parse_args(argv)
    if args.n != N_DRAWS:
        print(f"refusing: only --n {N_DRAWS} is accepted", file=sys.stderr)
        return 2
    try:
        digest = run(REPO, args.out)
    except DevCountsError as exc:
        print(f"the counts failed: {exc}", file=sys.stderr)
        return 1
    except (OSError, allowlist.OutputRefused) as exc:
        print(f"cannot write the counts: {exc}", file=sys.stderr)
        return 2
    print(f"wrote {args.out}")
    print(f"sha256 {digest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
