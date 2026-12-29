"""One pair of the exploration and the record files.

A record holds, for copying on and for copying off: the degrees of the seven estimators (learned from the A of that
version alone, both ways) and of rho, the reference of that version; G, M, Delta and its parts of every vector; and what
is needed to describe the run. Fractions are strings.
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from collections import Counter
from fractions import Fraction
from pathlib import Path

from counting import checks
from counting import learn as counting_learn

from worlds import spec3

from worldgen import adapter  # noqa: E402  (path set up by locate)

from evaluation import arms, forms, truth  # noqa: E402
from evaluation import pair as pairs  # noqa: E402

from sharing import learn as sharing_learn

__all__ = ["ESTIMATORS", "N", "NAMESPACE", "PREFIX", "REFERENCE", "Refused", "VECTORS", "VERSIONS", "code_hashes",
           "compute_range", "compute_record", "learn_from_A", "load_records", "open_degrees", "read_record",
           "record_path", "write_atomically"]

NAMESPACE, PREFIX = "diagnostic", "v09-explore/"
N = 1000
FROZEN_ESTIMATORS = ("s13", "s14")  # counting of v0.8
ESTIMATORS = (*FROZEN_ESTIMATORS, *sharing_learn.ESTIMATORS)
REFERENCE = "rho"
VECTORS = (*ESTIMATORS, REFERENCE)
VERSIONS = ("on", "off")
ROOT = Path(__file__).resolve().parents[1]  # the folder of v09
CODE = ("locate.py", "worlds/*.py", "sharing/*.py", "explore/*.py")
KINDS = checks.KINDS


class Refused(RuntimeError):
    """The requested step may not run on what is there."""


def code_hashes() -> dict:
    """{path under v09: SHA-256} of every code file of v09 that the exploration uses."""
    files = sorted(path for pattern in CODE for path in ROOT.glob(pattern))
    return {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in files}


# ------------------------------------------------------------------------------------------------ one version
def learn_from_A(system_input_A) -> tuple:
    """(the adapted input of A, {estimator: result}). The only place where degrees are learned: the system input of A
    and nothing else goes in."""
    adapted = adapter.adapt(system_input_A)
    results = {name: counting_learn.learn(adapted, name, "both") for name in FROZEN_ESTIMATORS}
    for name in sharing_learn.ESTIMATORS:
        results[name] = sharing_learn.learn(adapted, name, "both")
    return adapted, results


def open_degrees(learned: dict):
    """Learned degrees under the origin "synthetic", the only place where this happens.

    `evaluate_given_many` refuses the origin "learned"; that lock belongs to the sealed study of v0.7. Here comparing
    learned degrees with truth is the purpose of the exploration."""
    return arms.synthetic(dict(learned))


def _source_pairs(results: dict, pair) -> list:
    """What is kept of every pair of sources with common atoms, with its habit."""
    number = {tuple(sorted((adapter.SOURCES[i], adapter.SOURCES[j]))): b for b, (i, j) in enumerate(pair.shared.pairs)}
    tallies = {name: {t.sources: t for t in results[name].pairs} for name in ("s15", "s15c", "s16", "s17")}
    out = []
    for sources, tally in tallies["s15"].items():
        b = number.get(sources)
        active = b is not None and b in pair.habits.active
        c = Fraction(pair.habits.K[b], pair.habits.L) if active else None
        weight = tallies["s16"][sources].weight
        out.append({"sources": list(sources), "m": tally.m, "h": tally.h, "active": active,
                    "c": None if c is None else f"{float(c):.17g}",
                    "quarter": None if c is None else min(3, int(4 * c)),  # [0, 1/4), ... [3/4, 1]
                    "left_out": {name: tallies[name][sources].left_out for name in ("s15", "s15c")},
                    "weight": {"s16": None if weight is None else str(weight),
                               "s17": tallies["s17"][sources].weight}})
    return out


def _below_low(world_B, numbers: dict) -> dict:
    """{vector: number of its degrees that lie below a low (weak) class membership of B}."""
    weak = [v for v in forms.class_memberships(adapter.adapt(world_B.system_input)).values() if forms.is_weak(v)]
    return {name: sum(any(degree < v for v in weak) for degree in vector.values()) for name, vector in numbers.items()}


def _version(pair, world, reference: tuple) -> dict:
    """The record of one version: `world` is pair.on or pair.off, `reference` its rho by source index."""
    adapted, results = learn_from_A(world.A.system_input)
    degrees = {name: (results[name].values if name in FROZEN_ESTIMATORS else results[name].degrees)
               for name in ESTIMATORS}
    vectors = {name: open_degrees(degrees[name]) for name in ESTIMATORS}
    vectors[REFERENCE] = arms.of_reliability(dict(zip(adapter.SOURCES, reference, strict=True)))
    given = pairs.evaluate_given_many(world, vectors, ways="fast")  # its C2 and C4 are not used: personal reliabilities
    eligible = given[REFERENCE].eligible
    kinds = Counter(check.kind for check in checks.by_truth_table(adapted))
    out = {"eligible": eligible,
           "degrees": {name: {s: str(Fraction(v)) for s, v in vector.values.items()}
                       for name, vector in vectors.items()},
           "accuracies": {s: str(v) for s, v in truth.accuracies(world.B).items()},
           "steps": {name: results[name].steps for name in ESTIMATORS},
           "at_limit": {name: results[name].at_limit for name in ESTIMATORS},
           "checks": {kind: kinds[kind] for kind in KINDS},
           "pairs": _source_pairs(results, pair),
           "below_low": _below_low(world.B, {name: vector.numbers() for name, vector in vectors.items()})}
    if eligible:
        out["values"] = {name: {"G": str(v.G), "M": str(v.M), "Delta": str(v.delta["Delta"]),
                                "delta_or": str(v.delta["delta_or"]), "delta_d": str(v.delta["delta_d"])}
                         for name, v in given.items()}
    return out


def compute_record(index: int, prefix: str, code: dict) -> dict:
    """The record of the pair with seed = index."""
    pair = spec3.generate_pair(index, namespace=NAMESPACE, prefix=prefix)
    return {"index": index, "seed": index, "namespace": NAMESPACE, "prefix": prefix, "code_sha256": code,
            "on": _version(pair, pair.on, pair.reference_on),
            "off": _version(pair, pair.off, pair.reference_off)}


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
    if not {"prefix", "code_sha256", *VERSIONS} <= set(record):
        return None
    needed = {"eligible", "degrees", "accuracies", "steps", "at_limit", "checks", "pairs", "below_low"}
    for version in VERSIONS:
        found = record[version]
        if not needed <= set(found) or (found["eligible"] and "values" not in found):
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
    out = []
    for index in range(N):
        record = read_record(record_path(directory, index), index)
        if record is None:
            raise Refused(f"the record of pair {index} is not complete")
        _check_origin(record, index, prefix, out[0]["code_sha256"] if out else record["code_sha256"])
        out.append(record)
    return out
