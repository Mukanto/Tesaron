"""The exploration of v0.8, step 0: S-12, S-13, S-14 and the true reliabilities r on new pairs of the v0.7 generator.

    kesif.py hesapla --cikti DIR --cift a:b   pairs with seed = index in [a, b), one JSON record per pair
    kesif.py ozet --cikti DIR                 OZET.json and OZET.txt from exactly the records 0 to 999

`--onek PREFIX` replaces the stream prefix, for tests only. A record is written atomically; a complete record of the same
code and prefix is skipped, so an interrupted run resumes and several processes can share DIR. `hesapla` prints progress
only, no value.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
from collections import Counter
from fractions import Fraction
from pathlib import Path

import kestiriciler  # sets up the path to the frozen repository, so it comes before the imports below

from worldgen import adapter, spec2

from evaluation import arms, truth
from evaluation import pair as pairs

NAMESPACE, PREFIX = "diagnostic", "v08-explore/"
G_SETTING, J_SETTING = 2, 40
N = 1000
HERE = Path(__file__).resolve().parent
CODE_FILES = ("kesif.py", "kestiriciler.py")
ESTIMATORS = ("s12", "s13", "s14", "r")
QUANTITIES = ("G", "Delta", "C2", "C4")
DIFFERENCES = (("s13", "s12"), ("s14", "s13"))
DIFFERENCE_QUANTITIES = ("G", "Delta")
ENTER_T, ASK_T = Fraction(3), Fraction(7, 4)


class Refused(RuntimeError):
    """The requested step may not run on what is there."""


def code_hashes() -> dict:
    return {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in CODE_FILES}


# ------------------------------------------------------------------------------------------------ one pair
def open_degrees(learned: dict):
    """Learned degrees under the origin "synthetic", the only place where this happens.

    `evaluate_given_many` refuses the origin "learned"; that lock belongs to the sealed study of v0.7. Here comparing
    learned degrees with truth is the purpose of the exploration."""
    return arms.synthetic(dict(learned))


def make_pair(index: int, prefix: str):
    return spec2.generate_pair(index, G_SETTING, J_SETTING, namespace=NAMESPACE, prefix=prefix)


def compute_record(index: int, prefix: str, code: dict) -> dict:
    """The record of one pair. The degrees are learned from A alone."""
    made = make_pair(index, prefix)
    first = adapter.adapt(made.A.system_input)
    if not first.fit.usable:
        raise pairs.UnusableFit("the class fit of A is not usable")
    s12 = arms.learn(first, "rules", "fast").values
    s13, total = kestiriciler.simple_count(first)
    s14, steps = kestiriciler.weighted(first)
    kinds = Counter(check.kind for check in kestiriciler.checks_of(first))
    vectors = {"s12": open_degrees(s12), "s13": open_degrees(s13), "s14": open_degrees(s14),
               "r": arms.of_reliability(truth.reliabilities(made))}
    given = pairs.evaluate_given_many(made, vectors, ways="fast")
    eligible = given["r"].eligible
    record = {"index": index, "seed": index, "namespace": NAMESPACE, "prefix": prefix, "g": G_SETTING,
              "J": J_SETTING, "code_sha256": code, "eligible": eligible,
              "degrees": {name: {s: str(Fraction(v)) for s, v in vector.values.items()}
                          for name, vector in vectors.items()},
              "T": total, "steps": steps, "checks": {kind: kinds[kind] for kind in kestiriciler.KINDS}}
    if eligible:
        record["values"] = {name: {"G": str(v.G), "M": str(v.M), "Delta": str(v.delta["Delta"]), "C2": str(v.C2),
                                   "C4": str(v.C4)} for name, v in given.items()}
    return record


# ------------------------------------------------------------------------------------------------ files
def record_path(directory: Path, index: int) -> Path:
    return directory / f"pair_{index:04d}.json"


def read_record(path: Path, index: int) -> dict | None:
    """None if there is no complete record of this index at the path."""
    try:
        record = json.loads(path.read_bytes().decode("utf-8"))
    except (FileNotFoundError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    if not isinstance(record, dict) or record.get("index") != index:
        return None
    needed = {"prefix", "code_sha256", "eligible", "degrees", "T", "steps", "checks"}
    if not needed <= set(record) or (record["eligible"] and "values" not in record):
        return None
    return record


def _check_origin(record: dict, index: int, prefix: str, code: dict) -> None:
    if record["prefix"] != prefix or record["code_sha256"] != code:
        raise Refused(f"the record of pair {index} was written with another prefix or other code")


def write_atomically(path: Path, text: str) -> None:
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_bytes(text.encode("utf-8"))
    try:
        os.replace(temporary, path)
    except PermissionError:  # Windows: another process is reading the same record it wrote itself
        if not path.exists():
            raise
        temporary.unlink()


def compute_range(directory: Path, first: int, last: int, prefix: str = PREFIX) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    code = code_hashes()
    for index in range(first, last):
        path = record_path(directory, index)
        found = read_record(path, index)
        if found is not None:
            _check_origin(found, index, prefix, code)
            print(f"pair {index}: present", flush=True)
            continue
        start = time.perf_counter()
        record = compute_record(index, prefix, code)
        write_atomically(path, json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")
        print(f"pair {index}: written ({time.perf_counter() - start:.1f} s)", flush=True)


def load_records(directory: Path, prefix: str = PREFIX) -> list:
    """Exactly the records 0 to N - 1, all of one code and of the given prefix."""
    expected = {record_path(directory, i).name for i in range(N)}
    present = {p.name for p in directory.glob("pair_*.json")}
    if present != expected:
        raise Refused(f"the records 0 to {N - 1} are needed: {len(expected - present)} missing, "
                      f"{len(present - expected)} too many")
    records = []
    for index in range(N):
        record = read_record(record_path(directory, index), index)
        if record is None:
            raise Refused(f"the record of pair {index} is not complete")
        records.append(record)
    code = records[0]["code_sha256"]
    for index, record in enumerate(records):
        _check_origin(record, index, prefix, code)
    return records


# ------------------------------------------------------------------------------------------------ the summary
def moments(values: list) -> tuple:
    """(mean, variance of the mean), exact."""
    n = len(values)
    if n < 2:
        raise Refused("fewer than two eligible pairs")
    mean = sum(values, Fraction(0)) / n
    variance = sum(((v - mean) ** 2 for v in values), Fraction(0)) / (n - 1)
    return mean, variance / n


def t_at_least(values: list, limit: Fraction) -> bool:
    """t >= limit (limit > 0), decided in exact fractions."""
    mean, of_mean = moments(values)
    return mean > 0 and mean ** 2 >= limit ** 2 * of_mean


def t_above(values: list, limit: Fraction) -> bool:
    mean, of_mean = moments(values)
    return mean > 0 and mean ** 2 > limit ** 2 * of_mean


def main_claim(c2: list, c4: list) -> str:
    if t_at_least(c2, ENTER_T) and t_at_least(c4, ENTER_T):
        return "enter"
    if t_above(c2, ASK_T) and t_above(c4, ASK_T):
        return "ask"
    return "stop"


def second_claim(g: list, delta: list) -> str:
    return "enter" if t_at_least(g, ENTER_T) and t_at_least(delta, ENTER_T) else "drop"


def _statistics(values: list) -> dict:
    """t is None if the standard error is zero."""
    mean, of_mean = moments(values)
    se = math.sqrt(float(of_mean))
    return {"mean": float(mean), "se": se, "t": float(mean) / se if of_mean else None}


def summarise(records: list) -> dict:
    """The summary over the eligible pairs."""
    eligible = [r for r in records if r["eligible"]]

    def column(estimator: str, quantity: str) -> list:
        return [Fraction(r["values"][estimator][quantity]) for r in eligible]

    estimators = {}
    for name in ESTIMATORS:
        out = {quantity: _statistics(column(name, quantity)) for quantity in QUANTITIES}
        for quantity in DIFFERENCE_QUANTITIES:
            above, below = sum(column(name, quantity), Fraction(0)), sum(column("r", quantity), Fraction(0))
            out[f"ratio_{quantity}"] = float(above / below) if below else None
        estimators[name] = out

    def difference(first: str, second: str, quantity: str) -> list:
        return [a - b for a, b in zip(column(first, quantity), column(second, quantity), strict=True)]

    return {"records": len(records), "eligible": len(eligible), "dropped": len(records) - len(eligible),
            "estimators": estimators,
            "differences": {f"{a}-{b}": {q: _statistics(difference(a, b, q)) for q in DIFFERENCE_QUANTITIES}
                            for a, b in DIFFERENCES},
            "main_claim": main_claim(column("s13", "C2"), column("s13", "C4")),
            "second_claim": second_claim(difference("s14", "s13", "G"), difference("s14", "s13", "Delta"))}


def _number(value) -> str:
    return "undefined" if value is None else f"{value:.6f}"


def _line(name: str, entry: dict) -> str:
    return f"  {name}: mean {_number(entry['mean'])}  se {_number(entry['se'])}  t {_number(entry['t'])}"


def render(summary: dict) -> str:
    lines = [f"records {summary['records']}, eligible {summary['eligible']}, dropped {summary['dropped']}",
             f"prefix {summary['prefix']}"]
    lines += [f"{name} {digest}" for name, digest in sorted(summary["code_sha256"].items())]
    for name, entry in summary["estimators"].items():
        lines += ["", name] + [_line(quantity, entry[quantity]) for quantity in QUANTITIES]
        lines += [f"  ratio of means to r: G {_number(entry['ratio_G'])}  Delta {_number(entry['ratio_Delta'])}"]
    for name, entry in summary["differences"].items():
        lines += ["", name] + [_line(quantity, entry[quantity]) for quantity in DIFFERENCE_QUANTITIES]
    lines += ["", f"main_claim: {summary['main_claim']}", f"second_claim: {summary['second_claim']}"]
    return "\n".join(lines) + "\n"


def write_summary(directory: Path, prefix: str = PREFIX) -> None:
    records = load_records(directory, prefix)
    summary = {**summarise(records), "prefix": prefix, "code_sha256": records[0]["code_sha256"]}
    write_atomically(directory / "OZET.json", json.dumps(summary, sort_keys=False, indent=1) + "\n")
    write_atomically(directory / "OZET.txt", render(summary))


# ------------------------------------------------------------------------------------------------ command line
def _range(text: str) -> tuple:
    first, last = (int(part) for part in text.split(":"))
    if not 0 <= first < last:
        raise argparse.ArgumentTypeError("a:b with 0 <= a < b is required")
    return first, last


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="v0.8 exploration")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("hesapla", "ozet"):
        command = commands.add_parser(name)
        command.add_argument("--cikti", required=True, type=Path)
        command.add_argument("--onek", default=PREFIX, help="for tests only")
        if name == "hesapla":
            command.add_argument("--cift", required=True, type=_range)
    args = parser.parse_args(argv)
    if args.command == "hesapla":
        compute_range(args.cikti, *args.cift, prefix=args.onek)
    else:
        write_summary(args.cikti, args.onek)
        print("OZET.json and OZET.txt written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
