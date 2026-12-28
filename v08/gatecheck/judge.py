"""A complete set of records and the gate's table from it (TASARIM_v0.8.md section 5). Records alone are read.

| kind         | for                               | rule                                                              |
|--------------|-----------------------------------|-------------------------------------------------------------------|
| false_passes | every decision of N1 and N8       | at most 38 of 500; an experiment without a verdict fails the line |
| drift        | the values of `experiments.ZERO`  | mean over all pairs at most 4 standard errors from zero           |
| identity     | T, N6                             | holds in every pair                                               |
| required     | T, N6, P2                         | the decision of the one experiment                                |
| slow_way     | every pool                        | the first pairs give the same values both ways                    |

The gate passes iff every line is met; `check_set` says whether the set of records is complete, of one code, one
setting, one N and one set of versions.
"""

from __future__ import annotations

from evaluation import gate  # noqa: E402  (path set up by gatecheck)

from gatecheck import worlds
from gatecheck.experiments import CONDITIONS, ZERO

__all__ = ["FALSE_PASSES", "IDENTITIES", "IncompleteSet", "REQUIRED", "check_set", "judge"]

IncompleteSet = gate.IncompleteSet
FALSE_PASSES = {"N1": ("G_s13", "Delta_s13", "G_s14", "Delta_s14", "D2", "D4", "second", "main_or_second"),
                "N8": ("G_s14", "Delta_s14", "both_s14", "G_s13", "Delta_s13", "both_s13")}
IDENTITIES = ("T", "N6")
REQUIRED = {"T": (("C2", True), ("C4", True)), "N6": (("C2", False), ("C4", False), ("C4_mean_negative", True)),
            "P2": (("G", True), ("Delta", True))}
_COMMON = ("code_sha256", "setting", "N", "versions")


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
            if pool not in worlds.POOLS or type(number) is not int or not 0 <= number < worlds.EXPERIMENTS[pool]:
                failures.append(f"foreign experiment: {name}")
                continue
            if (pool, number) in seen:
                failures.append(f"doubled experiment: {name}")
            seen.add((pool, number))
            if record["seeds"] != [number * n, (number + 1) * n - 1] or record["eligible"] + record["dropped"] != n:
                failures.append(f"foreign experiment: {name} does not hold the pairs of its number")
            if sorted(record["conditions"]) != sorted(CONDITIONS[pool]):
                failures.append(f"foreign experiment: {name} does not hold the conditions of its pool")
            failures += [f"{name}: another {key} than the first record" for key in _COMMON if record[key] != first[key]]
        except (KeyError, TypeError) as error:
            raise IncompleteSet(f"a record is malformed: {error!r}") from error
    for pool in worlds.POOLS:
        missing = [e for e in range(worlds.EXPERIMENTS[pool]) if (pool, e) not in seen]
        if missing:
            failures.append(f"missing experiments of {pool}: {len(missing)}, the first is {missing[0]}")
    if failures:
        shown = failures[:10] + ([f"... and {len(failures) - 10} more"] if len(failures) > 10 else [])
        raise IncompleteSet("; ".join(shown))


def judge(records) -> dict:
    """{"lines": [...], "passed": bool} of the gate's table. Completeness is `check_set`'s business: here the lines are
    those of the conditions the records hold, and the gate passes only if every condition is among them."""
    records = sorted(records, key=lambda r: (worlds.POOLS.index(r["pool"]), r["experiment"]))
    lines, judged = [], []
    for pool in worlds.POOLS:
        of_pool = [r for r in records if r["pool"] == pool]
        if not of_pool:
            continue
        for c in CONDITIONS[pool]:
            holding = [r for r in of_pool if c in r["conditions"]]
            if not holding:
                continue
            judged.append(c)
            lines += [gate._false_passes(holding, c, what) for what in FALSE_PASSES.get(c, ())]
            lines += [gate._drift_line(holding, c, what) for what in ZERO.get(c, ())]
            if c in IDENTITIES:
                lines.append(gate._identity_line(holding, c))
            lines += [gate._required(holding, c, what, wanted) for what, wanted in REQUIRED.get(c, ())]
        first = [r["slow_way_agrees"] for r in of_pool if r["experiment"] == 0]
        lines.append(gate._line(pool, "slow_way", "slow_way", first == [True]))
    every = [c for pool in worlds.POOLS for c in CONDITIONS[pool]]
    return {"lines": lines, "passed": sorted(judged) == sorted(every) and all(line["ok"] for line in lines)}
