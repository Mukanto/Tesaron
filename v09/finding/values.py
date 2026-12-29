"""The values of one pair for the claim of v0.9 (PREREG_v0.9, sections 4, 5 and 6).

`evaluate` learns the degrees of both versions (with and without copying) from the system input of each version's world
A alone, then hands them to `evaluate_version`, which computes everything else with the frozen evaluation of v0.7
(`evaluation.pair.evaluate_given_many`): G, M, Delta and its parts of every arm and

    C2 = G(s16f) - G(rho) / 2                C4 = Delta(s16f) - Delta(rho) / 2
    C4_P = Delta_P(s16f) - Delta_P(rho) / 2

The frozen function forms a C2 and a C4 of its own with the personal reliabilities; they are not those of v0.9 and are
not used here. Delta_P replaces the 8! assignments of Delta by the 384 that keep the four source pairs together.

`evaluate_version` takes any degrees as s16f and rho, and any further degrees under names of their own, and assumes
nothing about where one comes from. All values are exact (`Fraction`). No `repr` of a result and no exception shows one.

| ways   | estimators                     | frozen evaluation       | Delta_P                                    |
|--------|--------------------------------|-------------------------|--------------------------------------------|
| "fast" | the second ways                | fast ways only          | the 384 at once, integer counts            |
| "both" | both ways, the first one kept  | both ways and compared  | also each assignment by itself and compared|

With "both" the degrees of the second way of s16f on its own anchor are learned once more and their order is compared
with that of the recorded degrees; a difference is no error but a flag (`Version.second_differs`).
"""

from __future__ import annotations

import itertools
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction
from types import MappingProxyType

import numpy as np

import locate  # noqa: F401  (finds the frozen repository and puts v07 and v08 on the path)

from claims.values import EvaluationFailed, _withholding  # noqa: E402  (of v08)
from counting.learn import UnusableFit, WaysDiffer  # noqa: E402
from counting.learn import learn as counting_learn  # noqa: E402

from evaluation import arms, as_adapted, forms, ranking, truth  # noqa: E402
from evaluation import pair as pairs  # noqa: E402
from worldgen import adapter  # noqa: E402

from facts import learn as facts_learn
from sharing import learn as sharing_learn

__all__ = ["ARMS", "Arm", "EvaluationFailed", "LEARNED", "REQUIRED", "Result", "SourcePair", "UnusableFit", "Version",
           "WaysDiffer", "evaluate", "evaluate_version", "raw_g"]

ARMS = ("s16f", "rho", "s14rf", "s14f", "s13", "s14", "s14r", "s15c", "s15", "s16", "s17", "own", "count", "equal")
REQUIRED = ("s16f", "rho")  # the arms of the pair values, the only ones `evaluate_version` needs
FACT_ESTIMATORS = ("s16f", "s14rf", "s14f")  # facts.learn
COUNTING_ESTIMATORS = ("s13", "s14")  # the frozen counting.learn
SHARING_ESTIMATORS = ("s14r", "s15c", "s15", "s16", "s17")  # sharing.learn
LEARNED = (*FACT_ESTIMATORS, *COUNTING_ESTIMATORS, *SHARING_ESTIMATORS)
WAYS = arms.WAYS  # ("both", "fast")
HALF = Fraction(1, 2)
_COMPONENTS = ("OR", "D")
_SOURCE_PAIRS = 4


@dataclass(frozen=True, repr=False)
class Arm:
    """What one degree vector gives on B. `delta` is the mapping of the frozen `ranking.delta`."""

    degrees: Mapping  # {source: Fraction or float}, read only
    G: Fraction
    M: Fraction
    delta: Mapping  # read only

    def __repr__(self):
        return "Arm()"


@dataclass(frozen=True, repr=False)
class SourcePair:
    """A pair of sources with common atoms in A. `weight` is that of an agreement in S-16F (None with h = 0);
    `others` holds the weights of S-16 and S-17; `c` is the copying share of the copier of the pair, None without one."""

    sources: tuple  # two names, sorted
    m: int  # same-atom checks
    h: int  # of those, the ones that hold
    weight: Fraction | None
    others: Mapping  # {"s16": Fraction or None, "s17": float or None}
    copier: bool
    c: Fraction | None

    def __repr__(self):
        return "SourcePair()"


@dataclass(frozen=True, repr=False)
class Version:
    """One version of a pair. An ineligible one has `eligible`, `counts` and nothing else.

    `evaluate_version` fills the fields up to `C4_P`; the last two of those only with `source_pairs`. The fields after
    them describe the learning and stand only in what `evaluate` returns."""

    eligible: bool
    counts: Mapping  # {part: (correct statements, wrong statements)}
    arms: Mapping | None = None  # {name: Arm}, exactly the given names, those of REQUIRED first
    accuracies: Mapping | None = None  # {source: Fraction}, of B
    C2: Fraction | None = None
    C4: Fraction | None = None
    delta_p: Mapping | None = None  # {"s16f" and "rho": {mean_or, mean_d, mean_m, delta_or, delta_d, Delta}}
    C4_P: Fraction | None = None
    steps: Mapping | None = None  # {estimator: steps of the last iteration, None where there is no iteration}
    at_limit: Mapping | None = None  # {estimator: bool or None}
    source_pairs: tuple | None = None  # of SourcePair, sorted by the source names
    copy_sum: Fraction | None = None  # the sum of the two copying shares of the pair
    below_low: int | None = None  # degrees of s16f below at least one low class membership of B
    second_differs: bool | None = None  # the second way of s16f orders its degrees differently; None if "fast"

    def __repr__(self):
        return f"Version(eligible={self.eligible})"


@dataclass(frozen=True, repr=False)
class Result:
    on: Version  # with copying
    off: Version  # the matched version without

    @property
    def eligible(self) -> bool:
        return self.on.eligible

    def __repr__(self):
        return f"Result(eligible={self.eligible})"


def _check_ways(ways: str) -> None:
    if ways not in WAYS:
        raise ValueError(f"unknown ways {ways!r}")


def _opened(degrees) -> arms.Degrees:
    """Degrees (an `arms.Degrees` or {source: number}) under the origin "synthetic", the only place where this happens.

    The frozen `evaluate_given_many` refuses the origin "learned"; that lock belongs to the sealed study of v0.7. Here
    the comparison of learned degrees with truth is the purpose."""
    values = degrees.values if isinstance(degrees, arms.Degrees) else degrees
    return arms.synthetic(dict(values))


# ------------------------------------------------------------------------------------------------ the 384 assignments
def _partners(names: tuple, source_pairs: tuple) -> list:
    """The four pairs as pairs of positions in `names`."""
    position = {name: i for i, name in enumerate(names)}
    return [(position[s], position[t]) for s, t in source_pairs]


def _block_assignments(names: tuple, source_pairs: tuple) -> np.ndarray:
    """(384, 8): row k gives the source at position i the value of the source at position row[i]. The pairs are permuted
    as blocks and the two members of each may be exchanged."""
    blocks = _partners(names, source_pairs)
    rows = []
    for order in itertools.permutations(range(_SOURCE_PAIRS)):
        for swaps in itertools.product((0, 1), repeat=_SOURCE_PAIRS):
            row = [None] * len(names)
            for block, (other, swap) in enumerate(zip(order, swaps)):
                for member in (0, 1):
                    row[blocks[block][member]] = blocks[other][member ^ swap]
            rows.append(row)
    return np.array(rows, dtype=np.intp)


def _keeping_assignments(names: tuple, source_pairs: tuple) -> list:
    """The same set by its property, for the second way: every assignment of all 8! under which the two sources of each
    pair take the two values of one pair."""
    together = {frozenset(pair) for pair in _partners(names, source_pairs)}
    return [order for order in itertools.permutations(range(len(names)))
            if all(frozenset(order[i] for i in pair) in together for pair in together)]


def _means_at_once(closed, labels: dict, numbers: dict, orders: np.ndarray) -> dict:
    """{"OR" and "D": mean AUC over the assignments}: order codes in place of the values, integer counts."""
    names = tuple(sorted(numbers))
    memberships = {v for proofs in closed.statements.values() for _, values in proofs for v in values}
    levels = sorted(memberships | set(numbers.values()))
    code = {v: i for i, v in enumerate(levels)}
    codes = np.array([code[numbers[s]] for s in names], dtype=np.int16)[orders]  # (assignments, sources)
    position = {s: i for i, s in enumerate(names)}
    rows = np.arange(len(orders))
    columns: dict = {}

    def column(proofs):
        if proofs not in columns:
            found = []
            for sources, values in proofs:
                parts = [codes[:, position[s]] for s in sources]
                parts += [np.full(len(orders), code[v], dtype=np.int16) for v in values]
                found.append(np.minimum.reduce(parts))
            columns[proofs] = np.maximum.reduce(found)
        return columns[proofs]

    out = {}
    for component, sides in ranking.split(closed.statements, labels).items():
        histograms = []
        for side in sides:
            histogram = np.zeros((len(orders), len(levels)), dtype=np.int64)
            for proofs, count in Counter(proofs for _, proofs in side).items():
                histogram[rows, column(proofs)] += count  # one cell per row: no index is repeated
            histograms.append(histogram)
        correct, wrong = histograms
        below = np.cumsum(wrong, axis=1) - wrong
        total = int((correct * (2 * below + wrong)).sum())
        out[component] = Fraction(total, 2 * len(orders) * len(sides[0]) * len(sides[1]))
    return out


def _means_one_by_one(closed, labels: dict, numbers: dict, orders: list) -> dict:
    """The same means, every assignment scored on its own by the frozen fast scorer and AUC."""
    names = tuple(sorted(numbers))
    keys = {component: tuple([k for k in closed.statements if k[0] == component and labels[k] is label]
                             for label in (True, False)) for component in _COMPONENTS}
    totals = dict.fromkeys(_COMPONENTS, Fraction(0))
    for order in orders:
        scores = forms.evaluate(closed, {name: numbers[names[k]] for name, k in zip(names, order, strict=True)})
        for component, (correct, wrong) in keys.items():
            totals[component] += ranking.auc([scores[k] for k in correct], [scores[k] for k in wrong])
    return {component: total / len(orders) for component, total in totals.items()}


def _delta_p(world, evaluated: Mapping, vectors: dict, source_pairs: tuple, ways: str) -> dict:
    """{arm of REQUIRED: the mapping of Delta_P}. `evaluated` are the arms on this world, `vectors` their numbers."""
    adapted = as_adapted(world.B.system_input)
    closed = forms.build(adapted)
    labels = truth.labels(world.B, adapted=adapted, closed=closed)
    names = tuple(sorted(vectors[REQUIRED[0]]))
    at_once = _block_assignments(names, source_pairs)
    one_by_one = _keeping_assignments(names, source_pairs) if ways == "both" else None
    out = {}
    for name in REQUIRED:
        means = _means_at_once(closed, labels, vectors[name], at_once)
        if one_by_one is not None and _means_one_by_one(closed, labels, vectors[name], one_by_one) != means:
            raise WaysDiffer("the permutation mean over the pairs")
        of = evaluated[name].delta
        mean_m = (means["OR"] + means["D"]) / 2
        out[name] = MappingProxyType(
            {"mean_or": means["OR"], "mean_d": means["D"], "mean_m": mean_m, "delta_or": of["auc_or"] - means["OR"],
             "delta_d": of["auc_d"] - means["D"], "Delta": evaluated[name].M - mean_m})
    return out


# ------------------------------------------------------------------------------------------------ from the degrees on
def _pair_names(source_pairs, sources) -> tuple:
    """The four pairs as tuples of two names; they must hold every source of the degrees once."""
    out = tuple(tuple(pair) for pair in source_pairs)
    listed = [name for pair in out for name in pair]
    if len(out) != _SOURCE_PAIRS or any(len(pair) != 2 for pair in out) or sorted(listed) != sorted(sources):
        raise ValueError("source_pairs must be four pairs that hold each of the eight sources once")
    return out


def _version(world, vectors: dict, ways: str, direct_mean: bool, source_pairs) -> Version:
    names = (*REQUIRED, *(name for name in vectors if name not in REQUIRED))
    opened = {name: _opened(vectors[name]) for name in names}
    given = pairs.evaluate_given_many(world, opened, ways=ways, direct_mean=direct_mean)  # its C2, C4 are not ours
    counts = MappingProxyType(dict(given[REQUIRED[0]].counts))
    if not given[REQUIRED[0]].eligible:
        return Version(False, counts)
    of = {name: Arm(opened[name].values, v.G, v.M, MappingProxyType(dict(v.delta))) for name, v in given.items()}
    accuracies = truth.accuracies(pairs._accuracy_world(world))
    system, reference = of[REQUIRED[0]], of[REQUIRED[1]]
    out = Version(True, counts, MappingProxyType(of), MappingProxyType(accuracies),
                  C2=system.G - HALF * reference.G, C4=system.delta["Delta"] - HALF * reference.delta["Delta"])
    if source_pairs is None:
        return out
    numbers = {name: opened[name].numbers() for name in REQUIRED}
    delta_p = _delta_p(world, of, numbers, source_pairs, ways)
    return replace(out, delta_p=MappingProxyType(delta_p),
                   C4_P=delta_p[REQUIRED[0]]["Delta"] - HALF * delta_p[REQUIRED[1]]["Delta"])


def evaluate_version(world, vectors: Mapping, *, ways: str, direct_mean: bool, source_pairs=None) -> Version:
    """One world pair (`pair.on`, `pair.off` or a hand-made pair of the frozen evaluation) with the degrees of the
    caller: {name: degrees}, the arms of `REQUIRED` and any further ones under non-empty names. `source_pairs`, the four
    pairs of source names, asks for Delta_P and C4_P as well.

    ways="both": the frozen scores, AUCs and, with `direct_mean`, permutation means two ways, and Delta_P two ways; a
    difference raises `WaysDiffer`. ways="fast": the fast ways only, `direct_mean` has no effect."""
    _check_ways(ways)
    if not all(isinstance(name, str) and name for name in vectors):
        raise ValueError("the name of an arm must be a non-empty string")
    if not set(REQUIRED) <= set(vectors):
        raise ValueError(f"degrees of the arms {', '.join(REQUIRED)} are required")
    if source_pairs is not None:
        first = vectors[REQUIRED[0]]
        source_pairs = _pair_names(source_pairs, first.values if isinstance(first, arms.Degrees) else first)
    return _withholding(lambda: _version(world, dict(vectors), ways, direct_mean, source_pairs))


def raw_g(world, degrees) -> Fraction:
    """G alone, of an eligible or an ineligible pair."""
    return _withholding(lambda: ranking.G(_opened(degrees).numbers(), truth.accuracies(pairs._accuracy_world(world))))


# ------------------------------------------------------------------------------------------------ the degrees
def _learn(system_input_A, ways: str) -> tuple:
    """(the adapted input of A, {estimator of LEARNED: result}). The only place where degrees are learned: the system
    input of A and nothing else goes in."""
    adapted = as_adapted(system_input_A)
    results = {name: facts_learn.learn(adapted, name, ways) for name in FACT_ESTIMATORS}
    results.update({name: counting_learn(adapted, name, ways) for name in COUNTING_ESTIMATORS})
    results.update({name: sharing_learn.learn(adapted, name, ways) for name in SHARING_ESTIMATORS})
    return adapted, results


def _degrees_of(result):
    """The degrees of a result: `counting` calls them `values`."""
    return result.degrees if hasattr(result, "degrees") else result.values


def _order(degrees: Mapping) -> tuple:
    """For every two sources, in name order: which has the larger degree, or that they are equal."""
    return tuple((degrees[s] > degrees[t]) - (degrees[s] < degrees[t])
                 for s, t in itertools.combinations(sorted(degrees), 2))


def _second_differs(adapted, recorded: Mapping) -> bool:
    """Whether the second way of S-16F on its own anchor orders the sources unlike the recorded degrees."""
    return _order(facts_learn.learn(adapted, "s16f", "fast").degrees) != _order(recorded)


def _structure(vector) -> dict:
    """A reference vector by source index under the source names."""
    return dict(zip(adapter.SOURCES, vector, strict=True))


def _vectors(pair, adapted, results: dict, reference: tuple) -> dict:
    """{arm of ARMS: degrees} of one version: `reference` is its rho; `own` are the personal reliabilities."""
    out = {name: dict(_degrees_of(results[name])) for name in LEARNED}
    out["rho"] = _structure(reference)
    out["own"] = _structure(pair.reference_off)
    out["count"] = dict(arms.learn(adapted, "count", "fast").values)
    out["equal"] = dict(arms.equal(arms.synthetic(out["s16f"])).values)
    return {name: out[name] for name in ARMS}


def _source_pairs(pair, results: dict) -> tuple:
    number = {tuple(sorted((adapter.SOURCES[i], adapter.SOURCES[j]))): b for b, (i, j) in enumerate(pair.shared.pairs)}
    others = {name: {t.sources: t.weight for t in results[name].pairs} for name in ("s16", "s17")}
    out = []
    for found in results["s16f"].pairs:
        b = number.get(found.sources)
        copier = b is not None and b in pair.habits.active
        out.append(SourcePair(found.sources, found.m, found.h, found.weight,
                              MappingProxyType({name: of[found.sources] for name, of in others.items()}),
                              copier, Fraction(pair.habits.K[b], pair.habits.L) if copier else None))
    return tuple(out)


def _below_low(world_B, numbers: dict) -> int:
    """How many degrees lie below at least one low (weak) class membership of B."""
    weak = [v for v in forms.class_memberships(as_adapted(world_B.system_input)).values() if forms.is_weak(v)]
    return sum(any(degree < v for v in weak) for degree in numbers.values())


def _described(pair, world, version: Version, adapted, results: dict, ways: str) -> Version:
    """The version with the description of its learning; an ineligible one stays as it is."""
    if not version.eligible:
        return version
    recorded = version.arms["s16f"]
    return replace(
        version,
        steps=MappingProxyType({name: getattr(results[name], "steps", None) for name in LEARNED}),
        at_limit=MappingProxyType({name: getattr(results[name], "at_limit", None) for name in LEARNED}),
        source_pairs=_source_pairs(pair, results),
        copy_sum=sum((Fraction(pair.habits.K[b], pair.habits.L) for b in pair.habits.active), Fraction(0)),
        below_low=_below_low(world.B, _opened(recorded.degrees).numbers()),
        second_differs=_second_differs(adapted, recorded.degrees) if ways == "both" else None)


def _evaluate(pair, ways: str, direct_mean: bool) -> Result:
    worlds = {"on": pair.on, "off": pair.off}
    references = {"on": pair.reference_on, "off": pair.reference_off}
    learned = {v: _learn(world.A.system_input, ways) for v, world in worlds.items()}  # before any scoring data
    four = tuple(tuple(adapter.SOURCES[k] for k in members) for members in pair.shared.pairs)
    out = {}
    for name, world in worlds.items():
        adapted, results = learned[name]
        version = evaluate_version(world, _vectors(pair, adapted, results, references[name]), ways=ways,
                                   direct_mean=direct_mean, source_pairs=four)
        out[name] = _described(pair, world, version, adapted, results, ways)
    on, off = out["on"], out["off"]
    if on.eligible != off.eligible:
        raise EvaluationFailed("the two versions of the pair differ in eligibility")
    if on.eligible and set(on.accuracies) != set(off.accuracies):
        raise EvaluationFailed("the two versions of the pair differ in the sources of their accuracies")
    return Result(on, off)


def evaluate(pair, *, ways: str, direct_mean: bool) -> Result:
    """The result of a `worlds.spec3.Pair` with the learned degrees (the module's table says which way learns what).

    With ways="both" every estimator is learned both ways, the frozen evaluation and Delta_P are computed two ways and,
    with `direct_mean`, the permutation mean also by enumeration; a difference raises `WaysDiffer`."""
    _check_ways(ways)
    return _withholding(lambda: _evaluate(pair, ways, direct_mean))
