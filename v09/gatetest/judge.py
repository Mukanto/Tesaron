"""The judgement of the gate from a complete set of records and the file of the large generator tests (section 6).

`check_set` accepts a complete set, `judge` reads the binding lines and the reported ones from it; every number comes
from the records. The gate passes iff the set is complete, of one code, setting, N and versions, and every binding line
is met. Reported lines decide nothing.
"""

from __future__ import annotations

import dataclasses
import json
import math
import sys
from fractions import Fraction
from pathlib import Path

import locate  # noqa: F401

from evaluation import gate  # noqa: E402

from audit.v06.ttest import wilson_ucb  # noqa: E402

from gatetest import experiments, pools

__all__ = ["FALSE_PASSES", "IncompleteSet", "LARGE_ITEMS", "LIMIT", "MARK", "check_set", "generator_line", "judge",
           "large_sizes", "reported"]

LIMIT = gate.LIMIT  # false passes allowed in 500 experiments
FALSE_PASSES = (("N1", "G"), ("N3", "G"), ("N7", "C2"), ("N7", "C4"))  # also the four that must not drift
REQUIRED = (("T", "C2", True), ("T", "C4", True), ("N6", "C2", False), ("N6", "C4", False))
MARK = Fraction(12, 10_000)  # a mean of raw Delta beyond this goes to the author before the freeze
LARGE_ITEMS = tuple(range(1, 12))
_COMMON = ("code_sha256", "setting", "N", "versions", "trial")
_EXAMPLES = ("weights", "one_check")


class IncompleteSet(ValueError):
    """The records are not exactly one complete set of one run."""


# ------------------------------------------------------------------------------------------------ a complete set
def check_set(records) -> None:
    """Every experiment of every pool exactly once, nothing else, all of one code, setting, N and versions."""
    records = list(records)
    if not records:
        raise IncompleteSet("there is no record")
    failures, seen = [], set()
    first = records[0]
    for record in records:
        try:
            pool, number, n = record["pool"], record["experiment"], record["N"]
            name = f"{pool} {number}"
            if pool not in pools.POOLS or type(number) is not int or not 0 <= number < pools.EXPERIMENTS[pool]:
                failures.append(f"foreign experiment: {name}")
                continue
            if (pool, number) in seen:
                failures.append(f"doubled experiment: {name}")
            seen.add((pool, number))
            if record["seeds"] != [number * n, (number + 1) * n - 1] or record["eligible"] + record["dropped"] != n:
                failures.append(f"foreign experiment: {name} does not hold the pairs of its number")
            if sorted(record["conditions"]) != sorted(pools.CONDITIONS[pool]):
                failures.append(f"foreign experiment: {name} does not hold the conditions of its pool")
            failures += [f"{name}: another {key} than the first record" for key in _COMMON if record[key] != first[key]]
        except (KeyError, TypeError) as error:
            raise IncompleteSet(f"a record is malformed: {error!r}") from error
    for pool in pools.POOLS:
        missing = [e for e in range(pools.EXPERIMENTS[pool]) if (pool, e) not in seen]
        if missing:
            failures.append(f"missing experiments of {pool}: {len(missing)}, the first is {missing[0]}")
    if failures:
        shown = failures[:10] + ([f"... and {len(failures) - 10} more"] if len(failures) > 10 else [])
        raise IncompleteSet("; ".join(shown))


# ------------------------------------------------------------------------------------------------ the large tests
def large_sizes() -> dict:
    """`large_common.LARGE` of the tests, in the form in which the result file holds it."""
    tests = str(Path(__file__).resolve().parents[1] / "tests")
    if tests not in sys.path:
        sys.path.append(tests)
    import large_common

    return json.loads(json.dumps(dataclasses.asdict(large_common.LARGE)))


def generator_line(large: dict, code_sha256: dict, sizes: dict) -> dict:
    """The line of the large generator tests: `large` is the content of BUYUK_SINAMALAR.json, `code_sha256` that of the
    records, `sizes` those of `large_sizes`."""
    problems = []
    try:
        entries = large["entries"]
        if large["result"] != "PASS":
            problems.append("the result is not PASS")
        failed = sorted({entry["item"] for entry in entries if entry["result"] != "PASS"})
        if failed:
            problems.append(f"entries that did not pass, items {failed}")
        missing = sorted(set(LARGE_ITEMS) - {entry["item"] for entry in entries})
        if missing:
            problems.append(f"missing items {missing}")
        if large["sizes"] != sizes:
            problems.append("the sizes are not those of large_common.LARGE")
        theirs = {name: digest for name, digest in large["files"].items() if name.startswith("worlds/")}
        ours = {name[len("v09/"):]: digest for name, digest in code_sha256.items() if name.startswith("v09/worlds/")}
        if not ours or theirs != ours:
            problems.append("the files of worlds are not those of the records")
    except (KeyError, TypeError, AttributeError) as error:
        problems.append(f"the file is malformed ({type(error).__name__})")
    return _line("generator", "generator", "large_tests", not problems, problems=problems)


# ------------------------------------------------------------------------------------------------ the judgement
def _line(condition: str, kind: str, what: str, ok: bool, **more) -> dict:
    return {"condition": condition, "kind": kind, "what": what, "ok": ok, **more}


def _pooled(records: list, condition: str, column: str) -> tuple:
    """(sum, sum of squares, number) of one column over all records."""
    found = [r["conditions"][condition]["columns"][column] for r in records]
    return (sum((Fraction(c["sum"]) for c in found), Fraction(0)),
            sum((Fraction(c["squares"]) for c in found), Fraction(0)), sum(c["n"] for c in found))


def _statistics(records: list, condition: str, column: str) -> dict:
    """Mean and standard error of all values of a column; None where there is none."""
    total, squares, n = _pooled(records, condition, column)
    mean = None if n == 0 else total / n
    error = None if n < 2 else math.sqrt((squares - total * total / n) / (n - 1) / n)
    return {"n": n, "mean": None if mean is None else str(mean),
            "mean_value": None if mean is None else float(mean), "se": error}


def _false_passes(records: list, condition: str, column: str) -> dict:
    decisions = [r["conditions"][condition]["columns"][column]["passes"] for r in records]
    passes, undecided = decisions.count(True), decisions.count(None)
    return _line(condition, "false_passes", column, undecided == 0 and passes <= LIMIT, passes=passes,
                 experiments=len(decisions), no_verdict=undecided, limit=LIMIT,
                 wilson_ucb=wilson_ucb(passes, len(decisions)))


def _drift_line(records: list, condition: str, column: str) -> dict:
    total, squares, n = _pooled(records, condition, column)
    ok, z = gate.drift(total, squares, n)
    return _line(condition, "drift", column, ok, z=z, pairs=n, limit=gate.DRIFT)


def _identity_line(condition: str, what: str, checked: int, broken: int, wanted: int) -> dict:
    """Holds in every pair: nothing broken, and `wanted` pairs were looked at."""
    return _line(condition, "identity", what, broken == 0 and checked == wanted and checked > 0, checked=checked,
                 broken=broken, wanted=wanted)


def _one_lines(record: dict) -> list:
    """The lines of the single experiment of normal pairs."""
    conditions, n = record["conditions"], record["N"]
    lines = []
    for condition in ("T", "N6"):
        of = conditions[condition]
        wanted = record["eligible"] if condition == "T" else n
        lines.append(_identity_line(condition, condition, of["checked"], of["broken"], wanted))
        for _, column, expected in (r for r in REQUIRED if r[0] == condition):
            found = of["columns"][column]["passes"]
            lines.append(_line(condition, "required", column, found is expected, wanted=expected, found=found))
    found = conditions["identities"]
    lines += [_identity_line("identities", name, found["checked"][name], found["broken"][name], n)
              for name in experiments.IDENTITIES]
    holds = conditions["examples"]["holds"]
    lines += [_line("examples", "example", name, holds.get(name) is True) for name in _EXAMPLES]
    return lines


def _two_ways(records: list, pool: str) -> dict:
    first = [r["slow_way_agrees"] for r in records if r["experiment"] == 0]
    return _line(pool, "two_ways", "two_ways", first == [True])


def reported(records: list) -> dict:
    """The lines that decide nothing."""
    by_pool = {pool: [r for r in records if r["pool"] == pool] for pool in pools.POOLS}
    out: dict = {"raw_delta": {}, "limits": {}}
    for condition, pool in (("N1", "n1"), ("N3", "normal")):
        found = _statistics(by_pool[pool], condition, "Delta")
        found["to_author"] = found["mean"] is not None and abs(Fraction(found["mean"])) > MARK
        out["raw_delta"][condition] = found
    joint = [r["conditions"]["N7"]["joint"] for r in by_pool["normal"]]
    out["n7_joint"] = {"passes": joint.count(True), "experiments": len(joint), "no_verdict": joint.count(None)}
    one = by_pool["one"]
    out["differences"] = {column: _statistics(one, "differences", column)
                          for column in experiments.COLUMNS["differences"]}
    out["start"] = {
        name: {"moved": sum(r["conditions"]["start"]["moved"][name] for r in one), "pairs": sum(r["N"] for r in one),
               "at_limit": {run: sum(r["conditions"]["start"]["at_limit"][name][run] for r in one)
                            for run in ("anchor", "last")},
               **{metric: _statistics(one, "start", f"{name}:{metric}") for metric in ("G", "Delta")}}
        for name in pools.STARTS}
    for condition, pool in (("N1", "n1"), ("limits", "one")):
        counts = [r["conditions"][condition] for r in by_pool[pool]]
        counts = [c["at_limit"] if condition == "N1" else c for c in counts]
        out["limits"]["N1" if condition == "N1" else "one"] = {
            "pairs": sum(r["N"] for r in by_pool[pool]),
            **{run: sum(c[run] for c in counts) for run in ("s16f", "s14rf")}}
    return out


def judge(records, large: dict, sizes: dict) -> dict:
    """{"lines": the binding lines, "reported": ..., "passed": bool} of a complete set (`check_set` is the caller's)."""
    records = sorted(records, key=lambda r: (pools.POOLS.index(r["pool"]), r["experiment"]))
    by_pool = {pool: [r for r in records if r["pool"] == pool] for pool in pools.POOLS}
    lines = []
    for record in by_pool["one"]:
        lines += _one_lines(record)
    for condition, column in FALSE_PASSES:
        holding = by_pool["n1" if condition == "N1" else "normal"]
        lines += [_false_passes(holding, condition, column), _drift_line(holding, condition, column)]
    lines += [_two_ways(by_pool[pool], pool) for pool in pools.POOLS]
    lines.append(generator_line(large, records[0]["code_sha256"], sizes))
    return {"lines": lines, "reported": reported(records), "passed": all(line["ok"] for line in lines)}
