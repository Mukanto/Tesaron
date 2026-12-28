"""One pair of the study run: its computation, its record, the record's check against itself and the result objects
that the report and the tables take, rebuilt from it.

A pair goes through generation, admission, the comparison of the eight tables with `second.generator`, the learning of A
in the main process and again in a new one, and the evaluation; a failure of any of them stops the whole run. No pair is
replaced and no seed is skipped. Nothing here prints.

A lack of memory, and a separate process that cannot be started, are no failures of a step: they leave `compute_pair`
and `check_record` as they are (`MemoryError`, `learn_process.NotStarted`), so that the run is interrupted, not stopped.

The study uses the frozen generation and admission of v0.7 (`study._generate`, `study._admit`). The rehearsal goes the
same way on N1 pairs of its own namespace. An ineligible pair was judged by the fast way alone, so B's claims are built
by the general way too and compared (`study._check_ineligible`).

Every value of an eligible pair is in the record as a fraction string. `check_record` recomputes what follows from other
parts of the same record.
"""

from __future__ import annotations

import contextlib
import hashlib
import time
from fractions import Fraction
from itertools import combinations
from types import MappingProxyType

import paths  # noqa: F401  (the path to the frozen repository)

from claims import values  # noqa: E402
from counting import weighted  # noqa: E402

from worldgen import adapter, gates  # noqa: E402

from evaluation import pair as pairs  # noqa: E402
from evaluation import study  # noqa: E402
from evaluation.degrees import system_number  # noqa: E402

from second import generator  # noqa: E402

from studyrun import learn_process, schedule  # noqa: E402

__all__ = ["DIRECT_MEAN_PAIRS", "GENERAL_S12_PAIRS", "check_record", "compute_pair", "rebuild"]

DIRECT_MEAN_PAIRS = 50  # the first pairs whose permutation means are also enumerated
GENERAL_S12_PAIRS = 50  # the first pairs whose S-12 degrees also come from the general definition
METHODS = ("constant", "table", "direct")
_FIELDS = frozenset({"mod", "plan_sha256", "core_sha256", "code_sha256", "index", "seed", "tables_sha256", "eligible",
                     "counts"})
_VALUE_FIELDS = frozenset({"degrees", "accuracies", "G", "M", "delta", "C2", "C4", "D2", "D4", "steps",
                           "at_limit"})  # eligible pairs only
_HEX = frozenset("0123456789abcdef")
clock = time.perf_counter


# ------------------------------------------------------------------------------------------------ one pair
@contextlib.contextmanager
def _step(name: str, index: int):
    """The frozen `study._step`, which makes a stop of any failure, but not of an interruption: that one passes it and
    is raised again, bare."""
    interruption = None
    with study._step(name, index):
        try:
            yield
        except (MemoryError, learn_process.NotStarted) as error:
            interruption = MemoryError if isinstance(error, MemoryError) else learn_process.NotStarted
    if interruption is not None:
        raise interruption() from None


def _generate(seed: int, rehearsal: bool):
    if rehearsal:
        return gates.n1_pair(seed, study.G_SETTING, study.J_SETTING, namespace=schedule.REHEARSAL_NAMESPACE,
                             prefix=schedule.REHEARSAL_PREFIX)
    return study._generate(seed, False)


def _admit(made, seed: int, rehearsal: bool):
    """The pair as the evaluation takes it; on N1 pairs only the mode is looked at."""
    return study._admit(made, seed, rehearsal)


def _check_tables(made, seed: int, rehearsal: bool, index: int) -> dict:
    """{world: {table: SHA-256}} of the eight tables, which both generators give byte for byte."""
    first = study._first_tables(made)
    second = (generator.n1_tables(seed, schedule.REHEARSAL_NAMESPACE, schedule.REHEARSAL_PREFIX, study.G_SETTING,
                                  study.J_SETTING) if rehearsal else study._second_tables(seed, False))
    if first != second:
        raise study.StudyStop("the tables of the two generators differ", index, "tables")
    return {W: {name: hashlib.sha256(data).hexdigest() for name, data in first[W].items()} for W in first}


def _evaluate(made, index: int):
    return values.evaluate(made, ways="both", direct_mean=index < DIRECT_MEAN_PAIRS,
                           general_s12=index < GENERAL_S12_PAIRS)


def _same_as_learned(result, here: dict) -> bool:
    """Whether the evaluation used the degrees that were learned apart, and the same steps of S-14."""
    return (all(result.arms[name].degrees == degrees for name, (degrees, _, _) in here.items())
            and (result.steps, result.at_limit) == here["s14"][1:])


def _content(result) -> dict:
    """Every exact value of a result, as fraction strings; an ineligible pair has its counts alone."""
    out = {"eligible": result.eligible, "counts": {part: list(c) for part, c in result.counts.items()}}
    if not result.eligible:
        return out
    text = study._text
    out["degrees"] = {name: {s: text(v) for s, v in arm.degrees.items()} for name, arm in result.arms.items()}
    out["accuracies"] = {s: text(v) for s, v in result.accuracies.items()}
    out["G"] = {name: text(arm.G) for name, arm in result.arms.items()}
    out["M"] = {name: text(arm.M) for name, arm in result.arms.items()}
    out["delta"] = {name: {key: v if key == "method" else text(v) for key, v in arm.delta.items()}
                    for name, arm in result.arms.items()}
    out.update(C2=text(result.C2), C4=text(result.C4), D2=text(result.D2), D4=text(result.D4), steps=result.steps,
               at_limit=result.at_limit)
    return out


def compute_pair(index: int, seed: int, *, rehearsal: bool) -> tuple:
    """(content, seconds of the steps) of pair `index`; a failure raises `study.StudyStop`, an interruption its own
    error."""
    seconds, last = {}, [clock()]

    def lap(name):
        now = clock()
        seconds[name] = round(now - last[0], 3)
        last[0] = now

    with _step("generation", index):
        made = _generate(seed, rehearsal)
    lap("generation")
    with _step("admission", index):
        admitted = _admit(made, seed, rehearsal)
    lap("admission")
    with _step("tables", index):
        hashes = _check_tables(made, seed, rehearsal, index)
    lap("tables")
    with _step("learning", index):
        here = learn_process.learn_all(study._learning_input(made))
        apart = learn_process.learn_separately(study._child_input(made))
        if apart != here:
            raise study.StudyStop("the degrees of the separate process differ", index, "learning")
    lap("learning")
    with _step("evaluation", index):
        result = _evaluate(admitted, index)
        if result.eligible and not _same_as_learned(result, here):
            raise study.StudyStop("the degrees of the separate process differ", index, "evaluation")
        content = _content(result)
    lap("evaluation")
    with _step("eligibility", index):
        if not result.eligible:
            study._check_ineligible(admitted, result.counts, index)
    lap("eligibility")
    return {"index": index, "seed": str(seed), "tables_sha256": hashes, **content}, seconds


# ----------------------------------------------------------------------------------------------- the inside of a record
def _exact_delta(mapping: dict) -> dict:
    return {key: v if key == "method" else study._exact(v) for key, v in mapping.items()}


def _delta_agrees(d: dict, M: Fraction) -> bool:
    """M, Delta and its parts of one arm from the two AUCs and their two means."""
    return (d["method"] in METHODS
            and M == d["M"] == (d["auc_or"] + d["auc_d"]) / 2
            and d["mean_m"] == (d["mean_or"] + d["mean_d"]) / 2
            and d["delta_or"] == d["auc_or"] - d["mean_or"]
            and d["delta_d"] == d["auc_d"] - d["mean_d"]
            and d["Delta"] == d["M"] - d["mean_m"] == (d["delta_or"] + d["delta_d"]) / 2)


def _values_agree(record: dict) -> bool:
    """G of every arm from its degrees and the accuracies; M, Delta, C2, C4, D2 and D4 from their parts."""
    degrees, accuracies, delta = (record[key] for key in ("degrees", "accuracies", "delta"))
    G, M = record["G"], record["M"]
    arms, sources = set(values.ARMS), set(adapter.SOURCES)
    for mapping, keys in ((degrees, arms), (G, arms), (M, arms), (delta, arms), (accuracies, sources),
                          *((d, sources) for d in degrees.values()),
                          *((d, study._DELTA_FIELDS) for d in delta.values())):
        if set(mapping) != set(keys):
            return False
    a = {s: study._exact(v) for s, v in accuracies.items()}
    source_pairs = tuple(combinations(sorted(sources), 2))
    of = {}
    for arm in values.ARMS:
        d = {s: system_number(study._exact(v)) for s, v in degrees[arm].items()}  # compared as the system's numbers
        total = sum(((d[i] > d[j]) - (d[i] < d[j])) * (a[i] - a[j]) for i, j in source_pairs)
        of[arm] = _exact_delta(delta[arm])
        if study._exact(G[arm]) != total / len(source_pairs) or not _delta_agrees(of[arm], study._exact(M[arm])):
            return False
    g = {arm: study._exact(v) for arm, v in G.items()}
    steps, at_limit = record["steps"], record["at_limit"]
    return (type(steps) is int and type(at_limit) is bool and 1 <= steps <= weighted.MAX_STEPS
            and (not at_limit or steps == weighted.MAX_STEPS)
            and study._exact(record["C2"]) == g["s13"] - g["r"] / 2
            and study._exact(record["C4"]) == of["s13"]["Delta"] - of["r"]["Delta"] / 2
            and study._exact(record["D2"]) == g["s14"] - g["s13"]
            and study._exact(record["D4"]) == of["s14"]["Delta"] - of["s13"]["Delta"])


def _is_consistent(record: dict) -> bool:
    eligible, counts, hashes = record["eligible"], record["counts"], record["tables_sha256"]
    if type(eligible) is not bool or set(record) != _FIELDS | (_VALUE_FIELDS if eligible else frozenset()):
        return False
    if set(counts) != set(pairs.PARTS) or any(
            len(c) != 2 or any(type(n) is not int or n < 0 for n in c) for c in counts.values()):
        return False
    if eligible != all(n > 0 for part in ("OR", "D") for n in counts[part]):  # `truth.eligible`: both in OR and in D
        return False
    if set(hashes) != {"A", "B"} or any(
            set(of) != set(generator.TABLES) or not all(len(h) == 64 and set(h) <= _HEX for h in of.values())
            for of in hashes.values()):
        return False
    return not eligible or _values_agree(record)


def check_record(record: dict, index: int) -> None:
    """A record that does not agree with itself stops the run."""
    try:
        sound = _is_consistent(record)
    except MemoryError:
        raise
    except Exception:  # a part of another shape or type
        sound = False
    if not sound:
        raise study.StudyStop("a pair record is inconsistent", index, "records")


# ------------------------------------------------------------------------------------------------ back to a result
def rebuild(record: dict) -> values.Result:
    """The `values.Result` of a sound record: what `claims.report` and `claims.tables` take."""
    counts = MappingProxyType({part: tuple(c) for part, c in record["counts"].items()})
    if not record["eligible"]:
        return values.Result(False, counts)

    def fractions(mapping: dict) -> MappingProxyType:
        return MappingProxyType({s: Fraction(v) for s, v in sorted(mapping.items())})

    arms = {name: values.Arm(fractions(record["degrees"][name]), Fraction(record["G"][name]),
                             Fraction(record["M"][name]), MappingProxyType(_exact_delta(record["delta"][name])))
            for name in values.ARMS}
    return values.Result(True, counts, MappingProxyType(arms), fractions(record["accuracies"]),
                         **{name: Fraction(record[name]) for name in ("C2", "C4", "D2", "D4")},
                         steps=record["steps"], at_limit=record["at_limit"])
