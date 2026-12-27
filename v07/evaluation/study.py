"""The study run (design sections 3, 4, 7 and 8): the schedule, one pair, its record and the stops.

A pair goes through generation, admission, the comparison of the eight tables with `second.generator`, the learning of A
in a separate process, the sealed evaluation and the opening with the worker's permit; a failure of any of them stops the
whole run. No pair is replaced and no seed is skipped. Nothing here prints.

An ineligible pair was judged by the fast way alone, so B's claims are built by the general way too and compared. Every
record that is read again, at resume or at merge, is checked inside (`check_record`): its fields, its eligibility against
its counts, and the values that follow from other parts of the same record.

The rehearsal goes the same way on N1 pairs, whose results are open: it needs no permit, and the admission of normal
pairs cannot be applied to it.

Nothing reaches the learning process but the system input of A: one new process per pair (`learn_process`), which gets
the five fields on standard input and the word "fast" on its command line.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import time
from collections import Counter
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from second import generator
from worldgen import adapter, gates, spec2, verify

from tesaron.enums import Channel  # noqa: E402  (path set up by the adapter)

from evaluation import arms, as_adapted, forms, learn_process, scoring, seal
from evaluation import pair as pairs
from evaluation.degrees import LEARNED_ARMS, system_number

__all__ = ["DEV_SEEDS", "N", "Refused", "SCHEDULE_TEXT", "ScheduleError", "StudyStop", "belongs", "check_record",
           "compute_pair", "pair_seeds", "read_records", "record_name", "stopped", "to_bytes", "write_new", "write_stop"]

SCHEDULE_TEXT = "TESARON-V07-STUDY|{core}|{salt}|pair|{i}"  # a draft of the pre-registration
DEV_SEEDS = (990000001, 990000002)  # DEV_SEEDS.md: excluded from the study for ever
N = 1000
G_SETTING, J_SETTING = 2, 40
DIRECT_MEAN_PAIRS = 50  # the first pairs whose permutation means are also enumerated
GENERAL_NO_CLASS_PAIRS = 100  # the first pairs whose "no_class" degrees also come from the general calculation
STUDY_MODE, REHEARSAL_MODE = "study", "PROVA"
REHEARSAL_NAMESPACE, REHEARSAL_PREFIX = "diagnostic", "evaluation-part5/"
REHEARSAL_BOTH_PAIRS = 2  # the first pairs of the rehearsal computed both ways
RECORDS, TIMES, STOP = "kayit", "sure", "DURDU.json"
TEMPORARY_SUFFIX = ".yazim"
_HEX64 = re.compile(r"[0-9a-f]{64}")
clock = time.perf_counter
_FIELDS = frozenset({"tur", "mod", "kosu", "code_sha256", "index", "seed", "tables_sha256", "eligible", "counts"})
_VALUE_FIELDS = frozenset({"degrees", "accuracies", "G", "M", "auc", "delta", "C2", "C4", "K"})  # eligible pairs only
_DELTA_FIELDS = frozenset({"auc_or", "auc_d", "M", "mean_or", "mean_d", "mean_m", "delta_or", "delta_d", "Delta",
                           "method"})


class ScheduleError(RuntimeError):
    """No schedule may be made of these inputs."""


class Refused(RuntimeError):
    """The requested step may not run on what is there. The run is not stopped by it."""


class StudyStop(RuntimeError):
    """The run stops; no verdict follows. No field holds a value."""

    def __init__(self, reason: str, index=None, step=None, error=None, detail=None):
        super().__init__(reason)
        self.reason, self.index, self.step, self.error, self.detail = reason, index, step, error, detail


# ------------------------------------------------------------------------------------------------ the schedule
def _seed(core: str, salt: str, i: int) -> int:
    text = SCHEDULE_TEXT.format(core=core, salt=salt, i=i)
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:16], "big")


def pair_seeds(core: str, salt: str, n: int) -> tuple:
    """The pair seeds 0 ... n-1: pairwise different and none of the development seeds."""
    for name, value in (("core", core), ("salt", salt)):
        if not isinstance(value, str) or not _HEX64.fullmatch(value):
            raise ScheduleError(f"the {name} must be 64 lower-case hexadecimal characters")
    seeds = tuple(_seed(core, salt, i) for i in range(n))
    if len(set(seeds)) != len(seeds):
        raise ScheduleError("a seed appears twice in the schedule")
    if set(seeds) & set(DEV_SEEDS):
        raise ScheduleError("a development seed appears in the schedule")
    return seeds


# ------------------------------------------------------------------------------------------------ one pair
def _configuration() -> spec2.LockedConfiguration:
    return spec2.LockedConfiguration(spec2.VERSION, spec2.MODE_NORMAL, G_SETTING, J_SETTING)


def _generate(seed: int, rehearsal: bool):
    if rehearsal:
        return gates.n1_pair(seed, G_SETTING, J_SETTING, namespace=REHEARSAL_NAMESPACE, prefix=REHEARSAL_PREFIX)
    return spec2.GenerateNormalPairV2(seed, _configuration())


def _admit(made, seed: int, rehearsal: bool):
    """The pair as the evaluation takes it. On N1 pairs only the mode is looked at."""
    if rehearsal:
        if {made.A.audit_data.mode, made.B.audit_data.mode} != {"N1"}:
            raise verify.AdmissionError(["not an N1 pair"])
        return made
    return pairs.study_pair(made, seed, _configuration())


def _first_tables(made) -> dict:
    out = {}
    for W, world in (("A", made.A), ("B", made.B)):
        all_tables = spec2.tables(world)
        out[W] = {name: all_tables[name] for name in generator.TABLES}
    return out


def _second_tables(seed: int, rehearsal: bool) -> dict:
    if rehearsal:
        return generator.n1_tables(seed, REHEARSAL_NAMESPACE, REHEARSAL_PREFIX, G_SETTING, J_SETTING)
    return generator.tables(seed, "study", "", G_SETTING, J_SETTING)


def _check_tables(made, seed: int, rehearsal: bool, index: int) -> dict:
    """{world: {table: SHA-256}} of the eight tables, which both generators give byte for byte."""
    first, second = _first_tables(made), _second_tables(seed, rehearsal)
    if first != second:
        raise StudyStop("the tables of the two generators differ", index, "tables")
    return {W: {name: hashlib.sha256(data).hexdigest() for name, data in first[W].items()} for W in first}


def _learning_input(made):
    """What the estimators of the main process receive."""
    return made.A.system_input


def _child_input(made):
    """What the separate process receives: the system input of A and nothing else of the pair."""
    return made.A.system_input


def _learn_in_main(made) -> dict:
    adapted = as_adapted(_learning_input(made))
    if not adapted.fit.usable:
        raise pairs.UnusableFit("the class fit of A is not usable")
    return {arm: arms.learn(adapted, arm, "fast") for arm in LEARNED_ARMS}


@contextlib.contextmanager
def _step(name: str, index: int):
    """Turns a failure of a step into the stop of the run. Messages are kept only where they are known to hold no value."""
    try:
        yield
    except StudyStop:
        raise
    except pairs.WaysDiffer as error:
        raise StudyStop("two ways of computing differ", index, name, type(error).__name__, str(error)) from None
    except pairs.UnusableFit as error:
        raise StudyStop("a class fit is unusable", index, name, type(error).__name__, str(error)) from None
    except verify.AdmissionError as error:
        raise StudyStop("admission refused", index, name, type(error).__name__) from None
    except Exception as error:
        raise StudyStop(f"the step '{name}' failed", index, name, type(error).__name__) from None


def _check_ineligible(made, counts: dict, index: int) -> None:
    """The claims of B by the general way, with one constant degree for every source: the same statements in the same
    components as the fast way, and the four counts of OR and D that made the pair ineligible. No learned degree enters."""
    adapted = as_adapted(made.B.system_input)
    constant = {source: 0.5 for source in adapted.sources}
    general = scoring.general(adapted, constant)
    fast = {*scoring.fast(adapted, constant), *(("OC", *claim) for claim in forms.class_memberships(adapted))}
    true = {adapter.atom(a) for a in made.B.scoring_data.true_atoms}
    found = Counter((key[0], (key[1] is Channel.POS) == (key[2] in true)) for key in general)
    if set(general) != fast or any([found[part, True], found[part, False]] != list(counts[part]) for part in ("OR", "D")):
        raise StudyStop("two ways of computing differ", index, "eligibility")


def _text(value) -> str | None:
    return None if value is None else str(Fraction(value))


def _content(result) -> dict:
    """Every exact value of an opened result, as fraction strings; an ineligible pair has its counts alone."""
    out = {"eligible": result.eligible, "counts": {part: list(c) for part, c in result.counts.items()}}
    if not result.eligible:
        return out
    out["degrees"] = {arm: {s: _text(v) for s, v in d.values.items()} for arm, d in result.degrees.items()}
    out["accuracies"] = {s: _text(v) for s, v in result.accuracies.items()}
    out["G"] = {arm: _text(v) for arm, v in result.G.items()}
    out["M"] = {arm: _text(v) for arm, v in result.M.items()}
    out["auc"] = {arm: {part: _text(v) for part, v in parts.items()} for arm, parts in result.auc.items()}
    out["delta"] = {arm: {key: v if key == "method" else _text(v) for key, v in mapping.items()}
                    for arm, mapping in result.delta.items()}
    out.update(C2=_text(result.C2), C4=_text(result.C4), K=_text(result.K))
    return out


def compute_pair(index: int, seed: int, *, rehearsal: bool, permit=None) -> tuple:
    """(content, seconds of the steps) of pair `index`; any failure raises `StudyStop`. A study pair needs a permit."""
    if not rehearsal and type(permit) is not seal.Permit:
        raise Refused("a study pair needs a permit")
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
        here = _learn_in_main(made)
        apart = learn_process.learn_separately(_child_input(made), ways="fast")
        if apart != here:
            raise StudyStop("the degrees of the separate process differ", index, "learning")
    lap("learning")
    both = not rehearsal or index < REHEARSAL_BOTH_PAIRS
    with _step("evaluation", index):
        result = pairs.evaluate(admitted, ways="both" if both else "fast", direct_mean=index < DIRECT_MEAN_PAIRS,
                                general_no_class=index < GENERAL_NO_CLASS_PAIRS, full=True)
        if not rehearsal and type(result) is not seal.Sealed:
            raise StudyStop("the result of a study pair is not sealed", index, "evaluation")
    lap("evaluation")
    with _step("opening", index):
        if not rehearsal:
            result = seal.open_sealed(result, permit)
        if result.eligible and {arm: result.degrees[arm] for arm in LEARNED_ARMS} != apart:
            raise StudyStop("the degrees of the separate process differ", index, "opening")
        content = _content(result)
    lap("opening")
    with _step("eligibility", index):
        if not result.eligible:
            _check_ineligible(admitted, result.counts, index)
    lap("eligibility")
    return {"index": index, "seed": str(seed), "tables_sha256": hashes, **content}, seconds


# ------------------------------------------------------------------------------------------------ the inside of a record
def _exact(text) -> Fraction:
    if not isinstance(text, str):
        raise TypeError("a value of a record is a fraction string")
    return Fraction(text)


def _values_agree(record: dict) -> bool:
    """G of every arm from its degrees and the accuracies; C2, C4, K, Delta and M from their parts."""
    degrees, accuracies, auc, delta = (record[key] for key in ("degrees", "accuracies", "auc", "delta"))
    G, M = record["G"], record["M"]
    sources = set(adapter.SOURCES)
    for mapping, keys in ((degrees, pairs.M_ARMS), (G, pairs.G_ARMS), (M, pairs.M_ARMS), (auc, pairs.SPLIT_ARMS),
                          (delta, pairs.DELTA_ARMS), (accuracies, sources), *((d, sources) for d in degrees.values()),
                          *((a, pairs.PARTS) for a in auc.values()), *((d, _DELTA_FIELDS) for d in delta.values())):
        if set(mapping) != set(keys):
            return False
    a = {s: _exact(v) for s, v in accuracies.items()}
    source_pairs = tuple(combinations(sorted(sources), 2))
    for arm in pairs.G_ARMS:
        d = {s: system_number(_exact(v)) for s, v in degrees[arm].items()}  # degrees are compared as the system's numbers
        total = sum(((d[i] > d[j]) - (d[i] < d[j])) * (a[i] - a[j]) for i, j in source_pairs)
        if _exact(G[arm]) != total / len(source_pairs):
            return False
    delta_of = {arm: _exact(delta[arm]["Delta"]) for arm in pairs.DELTA_ARMS}
    return (all(delta_of[arm] == (_exact(delta[arm]["delta_or"]) + _exact(delta[arm]["delta_d"])) / 2
                for arm in pairs.DELTA_ARMS)
            and all(_exact(M[arm]) == (_exact(auc[arm]["OR"]) + _exact(auc[arm]["D"])) / 2 for arm in pairs.SPLIT_ARMS)
            and _exact(record["C2"]) == _exact(G["rules"]) - _exact(G["r"]) / 2
            and _exact(record["C4"]) == delta_of["rules"] - delta_of["r"] / 2
            and _exact(record["K"]) == _exact(G["rules"]) - _exact(G["no_rules"]))


def _is_consistent(record: dict) -> bool:
    eligible, counts, hashes = record["eligible"], record["counts"], record["tables_sha256"]
    if type(eligible) is not bool or record["tur"] != "cift" or set(record) != _FIELDS | (_VALUE_FIELDS if eligible
                                                                                        else frozenset()):
        return False
    if set(counts) != set(pairs.PARTS) or any(
            len(c) != 2 or any(type(n) is not int or n < 0 for n in c) for c in counts.values()):
        return False
    if eligible != all(n > 0 for part in ("OR", "D") for n in counts[part]):  # `truth.eligible`: both in OR and in D
        return False
    if set(hashes) != {"A", "B"} or any(
            set(of) != set(generator.TABLES) or not all(_HEX64.fullmatch(h) for h in of.values()) for of in hashes.values()):
        return False
    return not eligible or _values_agree(record)


def check_record(record: dict, index: int) -> None:
    """A record that does not agree with itself stops the run."""
    try:
        sound = _is_consistent(record)
    except Exception:  # a part of another shape or type
        sound = False
    if not sound:
        raise StudyStop("a pair record is inconsistent", index, "records")


# ------------------------------------------------------------------------------------------------ files
def to_bytes(data: dict) -> bytes:
    return (json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def write_new(path: Path, data: bytes) -> bool:
    """The file appears complete or not at all, and an existing file is never overwritten. False: it is there already."""
    temporary = path.with_name(f"{path.name}.{os.getpid()}{TEMPORARY_SUFFIX}")
    with open(temporary, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        if os.name == "nt":
            os.rename(temporary, path)  # fails if the target exists
        else:
            os.link(temporary, path)
            os.unlink(temporary)
    except FileExistsError:
        os.unlink(temporary)
        return False
    return True


def record_name(index: int) -> str:
    return f"cift_{index:04d}.json"


def stopped(out: Path) -> bool:
    return (out / STOP).exists()


def write_stop(out: Path, mode: str, stop: StudyStop) -> None:
    """DURDU.json; the first reason stays."""
    data = {"mod": mode, "reason": stop.reason, "pair": stop.index, "step": stop.step, "error": stop.error,
            "detail": stop.detail}
    write_new(out / STOP, to_bytes(data))


def belongs(record, header: dict, seeds) -> bool:
    """Whether the record is one of this run: its header, and the seed of its pair number."""
    if not isinstance(record, dict) or any(record.get(key) != value for key, value in header.items()):
        return False
    index = record.get("index")
    return type(index) is int and 0 <= index < len(seeds) and record.get("seed") == str(seeds[index])


def read_records(out: Path, header: dict, seeds) -> list:
    """All records of a run in pair order. A foreign or unreadable file is refused; a missing, doubled or inconsistent
    record stops."""
    found, doubled = {}, []
    for path in sorted((out / RECORDS).glob("*")):
        if path.name.endswith(TEMPORARY_SUFFIX):
            continue
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raise Refused(f"unreadable record file: {path}") from None
        if not belongs(record, header, seeds):
            raise Refused(f"not a record of this run: {path}")
        index = record["index"]
        if path.name != record_name(index) or index in found:
            doubled.append(index)
        else:
            found[index] = record
    if doubled:
        raise StudyStop("a pair record is doubled", min(doubled), "records")
    missing = [i for i in range(len(seeds)) if i not in found]
    if missing:
        raise StudyStop("a pair record is missing", missing[0], "records")
    for i in range(len(seeds)):
        check_record(found[i], i)
    return [found[i] for i in range(len(seeds))]
