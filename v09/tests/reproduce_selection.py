"""Gives `finding` the records of the selection run again (PREREG_v0.9, section 6: "The final code has to give all 1,000
pairs of the selection run again").

    python -B tests\\reproduce_selection.py FIRST LAST [--ways fast|both] [--records DIR] [--strict]

For the records FIRST <= index < LAST of DIR the pair is generated again (diagnostic, v09-select/)
and evaluated with `finding.values.evaluate`. Compared, in both versions: eligibility, accuracies, the degrees of every
vector of the record, G, M, Delta and its parts, m, h, the weights, the copier and c of every source pair, the steps and
step limits of every estimator and the number of degrees of S-16F below a low class membership.

With --ways both, the way the records were made, everything is compared exactly. With --ways fast the second ways of the
estimators run, and what `sharing.learn` and `facts.learn` themselves do not require of their two ways is treated so:
the steps and step limits (they may differ by rounding at the threshold) are not compared, and the S-17 weights (they
may differ in their last digits) have to agree within 1e-8. Everything else is compared exactly.

M is counted apart. The class fit of B uses a matrix product and OpenBLAS chooses its kernel by the processor, so on
another processor than that of the run the last digit of a class membership, and with it M, can differ. Everything else
(eligibility, accuracies, degrees, G, Delta and its parts, m, h, weights, copier, c, steps, below_low) stays exact.
With --strict a difference in M is counted as a difference too.

DIR is by default `tests\\data\\kayit`, which holds only the records that the tests use; the folder with all records of
the selection run is named with --records. A range with a record that is not in DIR is refused before anything is
computed (exit code 2).

Only the number of compared values, of differences and of differing M is printed. The exit code is 1 if there is a
difference (without --strict: one outside M).
"""

from __future__ import annotations

import argparse
import json
import sys
from fractions import Fraction
from pathlib import Path

TESTS = Path(__file__).resolve().parent
if str(TESTS.parent) not in sys.path:
    sys.path.insert(0, str(TESTS.parent))

import locate  # noqa: E402,F401

from worlds import spec3  # noqa: E402

from finding import values  # noqa: E402

__all__ = ["PREFIX", "RECORDS", "compare", "main", "read", "regenerate"]

RECORDS = TESTS / "data" / "kayit"
NAMESPACE, PREFIX = "diagnostic", "v09-select/"
S17_CLOSE = 1e-8


def _path(index: int, directory: Path) -> Path:
    return directory / f"pair_{index:04d}.json"


def read(index: int, directory: Path = RECORDS) -> dict:
    record = json.loads(_path(index, directory).read_bytes().decode("utf-8"))
    if (record["index"], record["prefix"], record["namespace"]) != (index, PREFIX, NAMESPACE):
        raise ValueError(f"the file of pair {index} is not the record of that pair of the selection run")
    return record


def regenerate(index: int):
    return spec3.generate_pair(index, namespace=NAMESPACE, prefix=PREFIX)


def _fractions(vector: dict) -> dict:
    return {key: Fraction(value) for key, value in vector.items()}


def _source_pairs(recorded: list, version, ways: str):
    found = {tuple(p.sources): p for p in version.source_pairs}
    yield len(found) == len(recorded)
    for entry in recorded:
        pair = found.get(tuple(entry["sources"]))
        if pair is None:
            yield False
            continue
        yield pair.m == entry["m"]
        yield pair.h == entry["h"]
        for name, weight in (("s16f", pair.weight), ("s16", pair.others["s16"])):
            yield (None if weight is None else str(weight)) == entry["weight"][name]
        of_s17, wanted = pair.others["s17"], entry["weight"]["s17"]
        if ways == "fast" and of_s17 is not None and wanted is not None:
            yield abs(of_s17 - wanted) <= S17_CLOSE
        else:
            yield of_s17 == wanted
        yield pair.copier == entry["active"]
        yield (None if pair.c is None else f"{float(pair.c):.17g}") == entry["c"]


def _version(recorded: dict, version, ways: str):
    """One boolean for every value that has to be exact: all but M."""
    same = version.eligible == recorded["eligible"]
    yield same
    if not same or not version.eligible:
        return
    accuracies = _fractions(recorded["accuracies"])
    for source, value in accuracies.items():
        yield version.accuracies.get(source) == value
    for name, degrees in recorded["degrees"].items():
        of = version.arms[name].degrees
        for source, value in _fractions(degrees).items():
            yield Fraction(of[source]) == value
    for name, wanted in recorded["values"].items():
        arm = version.arms[name]
        got = {"G": arm.G, "M": arm.M, **{key: arm.delta[key] for key in ("Delta", "delta_or", "delta_d")}}
        for key, value in _fractions(wanted).items():
            if key != "M":
                yield got[key] == value
    yield from _source_pairs(recorded["pairs"], version, ways)
    for name in values.LEARNED if ways == "both" else ():
        yield version.steps[name] == recorded["steps"][name]
        yield version.at_limit[name] == recorded["at_limit"][name]
    yield version.below_low == recorded["below_low"]["s16f"]


def _m_of_version(recorded: dict, version):
    """One boolean for every compared M."""
    if not (recorded["eligible"] and version.eligible):
        return  # `_version` counts a difference in eligibility
    for name, wanted in recorded["values"].items():
        yield version.arms[name].M == Fraction(wanted["M"])


def compare(record: dict, result, ways: str) -> tuple:
    """(compared values, differences outside M, differing M) of one record and the `values.Result` of the same pair."""
    both = [(record[name], getattr(result, name)) for name in ("on", "off")]
    exact = [same for recorded, version in both for same in _version(recorded, version, ways)]
    of_m = [same for recorded, version in both for same in _m_of_version(recorded, version)]
    return len(exact) + len(of_m), sum(not same for same in exact), sum(not same for same in of_m)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="compare finding with the records of the selection run")
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int, help="the first index that is not compared")
    parser.add_argument("--ways", choices=("fast", "both"), default="fast")
    parser.add_argument("--records", type=Path, default=RECORDS, help="the folder of the records")
    parser.add_argument("--strict", action="store_true", help="count a difference in M as a difference")
    arguments = parser.parse_args(argv)
    if not 0 <= arguments.first < arguments.last:
        parser.error("0 <= FIRST < LAST is required")
    wanted = range(arguments.first, arguments.last)
    missing = [index for index in wanted if not _path(index, arguments.records).is_file()]
    if missing:
        first = _path(missing[0], arguments.records)
        parser.error(f"records that are not there: {len(missing)}, the first is {first}; "
                     "tests\\data holds only those of the tests, name the folder with all records with --records")
    compared = differences = of_m = 0
    for index in wanted:
        record = read(index, arguments.records)
        result = values.evaluate(regenerate(index), ways=arguments.ways, direct_mean=False)
        of_pair = compare(record, result, arguments.ways)
        compared, differences, of_m = compared + of_pair[0], differences + of_pair[1], of_m + of_pair[2]
    if arguments.strict:
        differences += of_m
    print(f"compared {compared} values, {differences} differences, M differs {of_m} times")
    return 1 if differences else 0


if __name__ == "__main__":
    sys.exit(main())
