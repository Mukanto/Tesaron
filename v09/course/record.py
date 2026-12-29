"""One pair of the study run: its computation, its record, the record's check against itself and the result objects
that the report and the tables take, rebuilt from it (after `v08\\studyrun\\record.py`).

A pair goes through generation, admission (`worlds.check.check_pair`), the comparison of its tables and reference
vectors with the second generator, the learning of the two versions of A in a new process, the evaluation by both ways
(which learns them again in this one) and the comparison of the two learnings; a failure of any of them stops the whole
run. No pair is replaced and no seed is skipped. Nothing here prints.

A lack of memory, and a separate process that cannot be started, are no failures of a step: they leave `compute_pair`
and `check_record` as they are (`MemoryError`, `learn_process.NotStarted`), so that the run is interrupted, not stopped.

The study uses `spec3.GenerateNormalPairV3`. The rehearsal goes the same way on pairs of equally reliable sources with
copying, in its own namespace. An ineligible pair was judged by the fast way alone, so B's claims of both versions are
built by the general way too and compared (the frozen `study._check_ineligible`).

Every value of an eligible pair is in the record as a string (`course.text`), for both versions. `check_record`
recomputes what follows from other parts of the same record.
"""

from __future__ import annotations

import contextlib
import hashlib
import time
from fractions import Fraction
from itertools import combinations
from types import MappingProxyType

import locate  # noqa: F401  (the path to the frozen repository)

from counting import weighted  # noqa: E402  (of v08)

from worldgen import adapter  # noqa: E402

from evaluation import arms as frozen_arms  # noqa: E402
from evaluation import pair as pairs  # noqa: E402
from evaluation import study  # noqa: E402
from evaluation.degrees import system_number  # noqa: E402

from finding import values  # noqa: E402

from second import generator  # noqa: E402

from worlds import check, spec3  # noqa: E402

from course import learn_process, schedule  # noqa: E402
from course.text import decode, encode  # noqa: E402

__all__ = ["DIRECT_MEAN_PAIRS", "PRIVATE_TABLES", "PUBLIC_TABLES", "SECOND_TABLES", "check_record", "compute_pair",
           "rebuild"]

DIRECT_MEAN_PAIRS = 50  # the first pairs whose permutation means are also enumerated
REHEARSAL_RELIABILITIES = (775,) * 8
VERSIONS = learn_process.VERSIONS
WORLDS = ("A", "B")
PUBLIC_TABLES = ("features", "prototypes", "sigma", "reports", "rules", "structure", "true_atoms", "reliabilities",
                 "keys", "blocks", "flips", "provenance")  # of `spec3.public_tables`: all of them are hashed
SECOND_TABLES = ("reports", "features", "true_atoms", "reliabilities")  # what the second generator gives of one world
PRIVATE_TABLES = ("pairs.tsv", "sources.tsv", "A/own.tsv", "A/common.tsv", "B/own.tsv", "B/common.tsv")
METHODS = ("constant", "table", "direct")
DELTA_P_ARMS = values.REQUIRED  # s16f and rho
_DELTA_P_FIELDS = frozenset({"mean_or", "mean_d", "mean_m", "delta_or", "delta_d", "Delta"})
_DELTA_FIELDS = _DELTA_P_FIELDS | {"auc_or", "auc_d", "M", "method"}
_FIELDS = frozenset({"mod", "plan_sha256", "core_sha256", "code_sha256", "index", "seed", "tables_sha256", "eligible",
                     "reports", *VERSIONS})
_VALUE_FIELDS = frozenset({"counts", "degrees", "accuracies", "G", "M", "delta", "C2", "C4", "delta_p", "C4_P",
                           "steps", "at_limit", "source_pairs", "copy_sum", "below_low", "second_differs"})
_PAIR_FIELDS = frozenset({"sources", "m", "h", "weight", "others", "copier", "c"})
_HEX = frozenset("0123456789abcdef")
_SLOTS = (0, 1, 2, 3, 5, 6, 7, 8)  # single reports of one source, besides the 91 + 40 of every source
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


def _configuration():
    return spec3.LockedConfiguration(spec3.VERSION, spec3.MODE_NORMAL, spec3.G, spec3.J)


def _generate(seed: int, rehearsal: bool):
    if rehearsal:
        return spec3.generate_pair(seed, schedule.REHEARSAL_NAMESPACE, schedule.REHEARSAL_PREFIX,
                                   reliabilities=REHEARSAL_RELIABILITIES)
    return spec3.GenerateNormalPairV3(seed, _configuration())


def _second_tables(seed: int, rehearsal: bool) -> dict:
    if rehearsal:
        return generator.tables(seed, schedule.REHEARSAL_NAMESPACE, schedule.REHEARSAL_PREFIX,
                                REHEARSAL_RELIABILITIES)
    return generator.tables(seed, "study", "")


def _check_tables(made, seed: int, rehearsal: bool, index: int) -> dict:
    """{"on" and "off": {world: {table: SHA-256}}, "private": {path: SHA-256}} of every table of the pair. Every table
    that the second generator gives, and the two reference vectors, are the same byte for byte."""
    second = _second_tables(seed, rehearsal)
    out = {}
    for version in VERSIONS:
        pair = getattr(made, version)
        out[version] = {}
        for W in WORLDS:
            tables = spec3.public_tables(getattr(pair, W))
            if any(tables[name] != second[version][W][name] for name in SECOND_TABLES):
                raise study.StudyStop("the tables of the two generators differ", index, "tables")
            out[version][W] = {name: hashlib.sha256(data).hexdigest() for name, data in tables.items()}
    private = spec3.private_tables(made)
    if private != second["private"]:
        raise study.StudyStop("the private tables of the two generators differ", index, "tables")
    out["private"] = {name: hashlib.sha256(data).hexdigest() for name, data in private.items()}
    for version in VERSIONS:
        first, other = getattr(made, f"reference_{version}"), second[f"reference_{version}"]
        if [str(v) for v in first] != [str(v) for v in other] or list(first) != list(other):
            raise study.StudyStop("the reference vectors of the two generators differ", index, "tables")
    return out


def _child_inputs(made) -> tuple:
    """What the separate process receives: the system inputs of the two versions of A and nothing else of the pair."""
    return made.on.A.system_input, made.off.A.system_input


def _evaluate(made, index: int):
    return values.evaluate(made, ways="both", direct_mean=index < DIRECT_MEAN_PAIRS)


def _learned_in(result) -> dict:
    """The learning as the evaluation holds it, in the form of `learn_process.learn_all`."""
    return {version: {name: (dict(one.arms[name].degrees), one.steps[name], one.at_limit[name])
                      for name in values.LEARNED}
            for version, one in ((v, getattr(result, v)) for v in VERSIONS)}


def _as_written(learned: dict) -> dict:
    """A learning with its values as they would be written: a float and a fraction are never taken for the same."""
    return {version: {name: ({s: encode(v) for s, v in degrees.items()}, steps, at_limit)
                      for name, (degrees, steps, at_limit) in of.items()}
            for version, of in learned.items()}


def _reports(made) -> dict:
    """{source name: number of its reports}, the same in every world and version of the pair."""
    out = dict.fromkeys(adapter.SOURCES, 0)
    for report in made.on.A.system_input.reports:
        out[adapter.SOURCES[report.source]] += 1
    return out


def _copiers(made) -> dict:
    """{(two source names): name of the source that copies} of the copying pairs."""
    habits = made.habits
    return {tuple(sorted(adapter.SOURCES[k] for k in made.shared.pairs[b])): adapter.SOURCES[habits.copier[b]]
            for b in habits.active}


def _version_content(version, copiers: dict) -> dict:
    """Every exact value of one version; an ineligible one has its counts alone."""
    out = {"counts": {part: list(c) for part, c in version.counts.items()}}
    if not version.eligible:
        return out
    out["degrees"] = {name: {s: encode(v) for s, v in arm.degrees.items()} for name, arm in version.arms.items()}
    out["accuracies"] = {s: encode(v) for s, v in version.accuracies.items()}
    out["G"] = {name: encode(arm.G) for name, arm in version.arms.items()}
    out["M"] = {name: encode(arm.M) for name, arm in version.arms.items()}
    out["delta"] = {name: {key: v if key == "method" else encode(v) for key, v in arm.delta.items()}
                    for name, arm in version.arms.items()}
    out["C2"], out["C4"], out["C4_P"] = encode(version.C2), encode(version.C4), encode(version.C4_P)
    out["delta_p"] = {name: {key: encode(v) for key, v in of.items()} for name, of in version.delta_p.items()}
    out["steps"], out["at_limit"] = dict(version.steps), dict(version.at_limit)
    out["source_pairs"] = [{"sources": list(p.sources), "m": p.m, "h": p.h, "weight": encode(p.weight),
                            "others": {name: encode(v) for name, v in p.others.items()},
                            "copier": copiers[p.sources] if p.copier else None, "c": encode(p.c)}
                           for p in version.source_pairs]
    out["copy_sum"] = encode(version.copy_sum)
    out["below_low"], out["second_differs"] = version.below_low, version.second_differs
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
        check.check_pair(made)
    lap("admission")
    with _step("tables", index):
        hashes = _check_tables(made, seed, rehearsal, index)
    lap("tables")
    with _step("learning", index):
        apart = learn_process.learn_separately(_child_inputs(made))
    lap("learning")
    with _step("evaluation", index):
        result = _evaluate(made, index)
        lap("evaluation")
        here = _learned_in(result) if result.eligible else learn_process.learn_all(_child_inputs(made))
        if _as_written(apart) != _as_written(here):
            raise study.StudyStop("the degrees of the separate process differ", index, "learning")
        copiers = _copiers(made)
        content = {"eligible": result.eligible, "reports": _reports(made),
                   **{v: _version_content(getattr(result, v), copiers) for v in VERSIONS}}
    lap("comparison")
    with _step("eligibility", index):
        if not result.eligible:
            for version in VERSIONS:
                study._check_ineligible(getattr(made, version), getattr(result, version).counts, index)
    lap("eligibility")
    return {"index": index, "seed": str(seed), "tables_sha256": hashes, **content}, seconds


# ----------------------------------------------------------------------------------------------- the inside of a record
def _exact(text) -> Fraction:
    value = decode(text)
    if not isinstance(value, Fraction):
        raise TypeError("an exact value of a record is a fraction string")
    return value


def _equal_degrees(learned: dict) -> dict:
    """The degrees of the frozen arm "equal" of the degrees of S-16F."""
    return dict(frozen_arms.equal(frozen_arms.synthetic(learned)).values)


def _delta_agrees(d: dict, M: Fraction) -> bool:
    """M, Delta and its parts of one arm from the two AUCs and their two means."""
    e = {key: v if key == "method" else _exact(v) for key, v in d.items()}
    return (e["method"] in METHODS
            and M == e["M"] == (e["auc_or"] + e["auc_d"]) / 2
            and e["mean_m"] == (e["mean_or"] + e["mean_d"]) / 2
            and e["delta_or"] == e["auc_or"] - e["mean_or"]
            and e["delta_d"] == e["auc_d"] - e["mean_d"]
            and e["Delta"] == e["M"] - e["mean_m"] == (e["delta_or"] + e["delta_d"]) / 2)


def _delta_p_agrees(of_p: dict, delta: dict, M: Fraction) -> bool:
    """Delta_P of one arm from the AUCs of its Delta, M and the two means over the 384 assignments."""
    e = {key: _exact(v) for key, v in of_p.items()}
    return (e["mean_m"] == (e["mean_or"] + e["mean_d"]) / 2
            and e["delta_or"] == _exact(delta["auc_or"]) - e["mean_or"]
            and e["delta_d"] == _exact(delta["auc_d"]) - e["mean_d"]
            and e["Delta"] == M - e["mean_m"] == (e["delta_or"] + e["delta_d"]) / 2)


def _shapes_agree(version: dict) -> bool:
    sources, names = set(adapter.SOURCES), set(values.ARMS)
    degrees, delta, delta_p = version["degrees"], version["delta"], version["delta_p"]
    for mapping, keys in ((degrees, names), (version["G"], names), (version["M"], names), (delta, names),
                          (version["accuracies"], sources), *((d, sources) for d in degrees.values()),
                          *((d, _DELTA_FIELDS) for d in delta.values()), (delta_p, set(DELTA_P_ARMS)),
                          *((d, _DELTA_P_FIELDS) for d in delta_p.values()),
                          (version["steps"], set(values.LEARNED)), (version["at_limit"], set(values.LEARNED))):
        if set(mapping) != set(keys):
            return False
    for name in values.LEARNED:
        steps, at_limit = version["steps"][name], version["at_limit"][name]
        if (steps is None) != (at_limit is None):
            return False
        if steps is not None and not (type(steps) is int and type(at_limit) is bool and 1 <= steps <= weighted.MAX_STEPS
                                      and (not at_limit or steps == weighted.MAX_STEPS)):
            return False
    below, differs = version["below_low"], version["second_differs"]
    return type(below) is int and 0 <= below <= len(sources) and type(differs) is bool


def _values_agree(version: dict) -> bool:
    """G of every arm from its degrees and the accuracies; M, Delta, Delta_P, C2, C4 and C4_P from their parts."""
    a = {s: _exact(v) for s, v in version["accuracies"].items()}
    source_pairs = tuple(combinations(sorted(adapter.SOURCES), 2))
    G, delta, delta_p = version["G"], version["delta"], version["delta_p"]
    for arm in values.ARMS:
        d = {s: system_number(decode(v)) for s, v in version["degrees"][arm].items()}  # as the system's numbers
        total = sum(((d[i] > d[j]) - (d[i] < d[j])) * (a[i] - a[j]) for i, j in source_pairs)
        if _exact(G[arm]) != total / len(source_pairs) or not _delta_agrees(delta[arm], _exact(version["M"][arm])):
            return False
    if not all(_delta_p_agrees(delta_p[arm], delta[arm], _exact(version["M"][arm])) for arm in DELTA_P_ARMS):
        return False
    system, reference = DELTA_P_ARMS
    return (_exact(version["C2"]) == _exact(G[system]) - _exact(G[reference]) / 2
            and _exact(version["C4"]) == _exact(delta[system]["Delta"]) - _exact(delta[reference]["Delta"]) / 2
            and _exact(version["C4_P"])
            == _exact(delta_p[system]["Delta"]) - _exact(delta_p[reference]["Delta"]) / 2)


def _pairs_agree(version: dict) -> bool:
    """Four pairs of sources with common atoms that hold every source once, two of them with a copier."""
    entries = version["source_pairs"]
    if len(entries) != spec3.N_PAIRS or any(set(e) != _PAIR_FIELDS for e in entries):
        return False
    names = [tuple(e["sources"]) for e in entries]
    if names != sorted(names) or sorted(s for pair in names for s in pair) != sorted(adapter.SOURCES) \
            or any(len(pair) != 2 or pair[0] >= pair[1] for pair in names):
        return False
    copying, total = 0, Fraction(0)
    for e in entries:
        m, h, weight = e["m"], e["h"], decode(e["weight"])
        if type(m) is not int or type(h) is not int or m != spec3.J or not 0 <= h <= m:
            return False
        if (weight is None) != (h == 0) or (weight is not None and not 0 < weight <= 1):
            return False
        if set(e["others"]) != {"s16", "s17"} or (e["copier"] is None) != (e["c"] is None):
            return False
        if e["copier"] is not None:
            c = _exact(e["c"])
            if e["copier"] not in e["sources"] or not 0 <= c <= 1:
                return False
            copying, total = copying + 1, total + c
    return copying == spec3.N_ACTIVE and _exact(version["copy_sum"]) == total


def _degrees_agree(version: dict, reports: dict, copying: bool) -> bool:
    """rho from the personal reliabilities, c and the numbers of reports; the report count and the equal degrees."""
    degrees = version["degrees"]
    own = {s: _exact(v) for s, v in degrees["own"].items()}
    expected = dict(own)
    if copying:
        for e in version["source_pairs"]:
            s = e["copier"]
            if s is not None:
                o = next(name for name in e["sources"] if name != s)
                expected[s] = own[s] + spec3.J * _exact(e["c"]) / reports[s] * (own[o] - own[s])
    equal = _equal_degrees({s: decode(v) for s, v in degrees["s16f"].items()})
    return ({s: _exact(v) for s, v in degrees["rho"].items()} == expected
            and {s: _exact(v) for s, v in degrees["count"].items()}
            == {s: Fraction(n, n + 1) for s, n in reports.items()}
            and {s: decode(v) for s, v in degrees["equal"].items()} == equal)


def _matched(on: dict, off: dict) -> bool:
    """What the two versions share: the source pairs, their copiers and shares, the personal reliabilities."""
    def of(version):
        return [(e["sources"], e["m"], e["copier"], e["c"]) for e in version["source_pairs"]]

    return (of(on) == of(off) and on["copy_sum"] == off["copy_sum"]
            and on["degrees"]["own"] == off["degrees"]["own"])


def _hashes_agree(hashes: dict) -> bool:
    def sound(mapping, names):
        return set(mapping) == set(names) and all(len(h) == 64 and set(h) <= _HEX for h in mapping.values())

    return (set(hashes) == {*VERSIONS, "private"} and sound(hashes["private"], PRIVATE_TABLES)
            and all(set(hashes[v]) == set(WORLDS) and all(sound(hashes[v][W], PUBLIC_TABLES) for W in WORLDS)
                    for v in VERSIONS))


def _is_consistent(record: dict) -> bool:
    eligible, reports = record["eligible"], record["reports"]
    if type(eligible) is not bool or set(record) != _FIELDS or not _hashes_agree(record["tables_sha256"]):
        return False
    if set(reports) != set(adapter.SOURCES) or any(type(n) is not int for n in reports.values()) \
            or sorted(reports.values()) != [91 + spec3.J + slot for slot in _SLOTS]:
        return False
    for version in VERSIONS:
        one = record[version]
        if set(one) != (_VALUE_FIELDS if eligible else {"counts"}):
            return False
        counts = one["counts"]
        if set(counts) != set(pairs.PARTS) or any(
                len(c) != 2 or any(type(n) is not int or n < 0 for n in c) for c in counts.values()):
            return False
        if eligible != all(n > 0 for part in ("OR", "D") for n in counts[part]):  # `truth.eligible`: both in OR and D
            return False
    if not eligible:
        return True
    for version in VERSIONS:
        one = record[version]
        if not (_shapes_agree(one) and _values_agree(one) and _pairs_agree(one)
                and _degrees_agree(one, reports, version == "on")):
            return False
    return _matched(record["on"], record["off"])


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
def _rebuild_version(one: dict, eligible: bool) -> values.Version:
    counts = MappingProxyType({part: tuple(c) for part, c in one["counts"].items()})
    if not eligible:
        return values.Version(False, counts)

    def mapping(found: dict) -> MappingProxyType:
        return MappingProxyType({s: decode(v) for s, v in sorted(found.items())})

    def parts(found: dict) -> MappingProxyType:
        return MappingProxyType({key: v if key == "method" else decode(v) for key, v in found.items()})

    arms = {name: values.Arm(mapping(one["degrees"][name]), decode(one["G"][name]), decode(one["M"][name]),
                             parts(one["delta"][name]))
            for name in values.ARMS}
    source_pairs = tuple(
        values.SourcePair(tuple(e["sources"]), e["m"], e["h"], decode(e["weight"]),
                          MappingProxyType({name: decode(e["others"][name]) for name in ("s16", "s17")}),
                          e["copier"] is not None, decode(e["c"]))
        for e in one["source_pairs"])
    return values.Version(
        True, counts, MappingProxyType(arms), mapping(one["accuracies"]), C2=decode(one["C2"]), C4=decode(one["C4"]),
        delta_p=MappingProxyType({name: parts(one["delta_p"][name]) for name in DELTA_P_ARMS}),
        C4_P=decode(one["C4_P"]),
        steps=MappingProxyType({name: one["steps"][name] for name in values.LEARNED}),
        at_limit=MappingProxyType({name: one["at_limit"][name] for name in values.LEARNED}),
        source_pairs=source_pairs, copy_sum=decode(one["copy_sum"]), below_low=one["below_low"],
        second_differs=one["second_differs"])


def rebuild(record: dict) -> values.Result:
    """The `values.Result` of a sound record: what `finding.report` and `finding.tables` take."""
    return values.Result(*(_rebuild_version(record[v], record["eligible"]) for v in VERSIONS))
