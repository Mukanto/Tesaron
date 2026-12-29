"""One pair of the selection run and the record files.

A record holds, for copying on and for copying off, everything a record of the exploration holds for its seven estimators
and rho, the same for S-14RF, S-14F, S-16F and for `own` (the personal reliabilities as degrees), the weight of S-16F of
every pair of sources, and for every class fact the number of its checks, its last pi in S-16F and whether it is wrong.
The last is read from the truth of A after learning and is for description only. Fractions are strings.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections import Counter
from fractions import Fraction
from pathlib import Path

from counting import checks
from worldgen import adapter, measures

from evaluation import arms, truth  # noqa: E402  (path set up by locate)
from evaluation import pair as pairs  # noqa: E402

from tesaron.atoms import Atom  # noqa: E402

from worlds import spec3

from explore import records as explored
from explore.records import Refused, record_path, write_atomically

from facts import learn as facts_learn

__all__ = ["CODE", "ESTIMATORS", "N", "NAMESPACE", "OWN", "PREFIX", "REFERENCE", "Refused", "VECTORS", "VERSIONS",
           "code_hashes", "compute_range", "compute_record", "learn_from_A", "load_records", "read_record",
           "record_path", "write_atomically"]

NAMESPACE, PREFIX = "diagnostic", "v09-select/"
N = explored.N
NEW = facts_learn.ESTIMATORS
ESTIMATORS = (*explored.ESTIMATORS, *NEW)  # the learned ones
OWN = "own"
REFERENCE = explored.REFERENCE
VECTORS = (*ESTIMATORS, OWN, REFERENCE)
VERSIONS = explored.VERSIONS
CODE = (*explored.CODE, "facts/*.py", "choice/*.py")


def code_hashes() -> dict:
    """{path under v09: SHA-256} of every code file of v09 that the selection run uses."""
    files = sorted(path for pattern in CODE for path in explored.ROOT.glob(pattern))
    return {path.relative_to(explored.ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in files}


# ------------------------------------------------------------------------------------------------ one version
def learn_from_A(system_input_A) -> tuple:
    """(the adapted input of A, {estimator: result}): the seven estimators as `explore` learns them, then the three
    fact-level ones, both ways. The system input of A and nothing else goes in."""
    adapted, results = explored.learn_from_A(system_input_A)
    for name in NEW:
        results[name] = facts_learn.learn(adapted, name, "both")
    return adapted, results


def _facts(adapted, result, world_A) -> list:
    """The class facts of S-16F, with the truth of A."""
    true = frozenset(adapter.atom(a) for a in world_A.scoring_data.true_atoms)
    admitted = measures.observed_classes(adapted.class_units)
    return [{"entity": f.entity, "checks": f.checks, "pi": f"{f.pi:.17g}",
             "wrong": Atom(admitted[f.entity][0], (f.entity,)) not in true} for f in result.facts]


def _source_pairs(results: dict, pair) -> list:
    """What `explore` keeps of every pair of sources, and the weight of S-16F."""
    out = explored._source_pairs(results, pair)
    weights = {p.sources: p.weight for p in results["s16f"].pairs}
    for entry in out:
        weight = weights[tuple(entry["sources"])]
        entry["weight"]["s16f"] = None if weight is None else str(weight)
    return out


def _version(pair, world, reference: tuple) -> dict:
    """The record of one version: `world` is pair.on or pair.off, `reference` its rho by source index."""
    adapted, results = learn_from_A(world.A.system_input)
    vectors = {name: explored.open_degrees(results[name].values if name in explored.FROZEN_ESTIMATORS
                                           else results[name].degrees) for name in ESTIMATORS}
    vectors[OWN] = arms.of_reliability(dict(zip(adapter.SOURCES, pair.reference_off, strict=True)))
    vectors[REFERENCE] = arms.of_reliability(dict(zip(adapter.SOURCES, reference, strict=True)))
    given = pairs.evaluate_given_many(world, vectors, ways="fast")  # its C2 and C4 are not used: personal reliabilities
    eligible = given[REFERENCE].eligible
    kinds = Counter(check.kind for check in checks.by_truth_table(adapted))
    out = {"eligible": eligible,
           "degrees": {name: {s: str(Fraction(v)) for s, v in vector.values.items()}
                       for name, vector in vectors.items()},
           "accuracies": {s: str(v) for s, v in truth.accuracies(world.B).items()},
           "steps": {name: results[name].steps if name in results else None for name in (*ESTIMATORS, OWN)},
           "at_limit": {name: results[name].at_limit if name in results else None for name in (*ESTIMATORS, OWN)},
           "checks": {kind: kinds[kind] for kind in explored.KINDS},
           "pairs": _source_pairs(results, pair),
           "facts": _facts(adapted, results["s16f"], world.A),
           "below_low": explored._below_low(world.B, {name: vector.numbers() for name, vector in vectors.items()})}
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
def _has_facts(record: dict) -> bool:
    return all("facts" in record[version] for version in VERSIONS)


def read_record(path: Path, index: int) -> dict | None:
    """None if there is no complete record of this index at the path."""
    record = explored.read_record(path, index)
    return record if record is not None and _has_facts(record) else None


def compute_range(directory: Path, first: int, last: int, prefix: str = PREFIX) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    code = code_hashes()
    for index in range(first, last):
        path = record_path(directory, index)
        found = read_record(path, index)
        if found is not None:
            explored._check_origin(found, index, prefix, code)
            print(f"pair {index}: present", flush=True)
            continue
        start = time.perf_counter()
        record = compute_record(index, prefix, code)
        write_atomically(path, json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n")
        print(f"pair {index}: written ({time.perf_counter() - start:.1f} s)", flush=True)


def load_records(directory: Path, prefix: str = PREFIX) -> list:
    """Exactly the records 0 to N - 1, all of one code and of the given prefix."""
    out = explored.load_records(directory, prefix)
    for record in out:
        if not _has_facts(record):
            raise Refused(f"the record of pair {record['index']} is not complete")
    return out
