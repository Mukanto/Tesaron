"""The gate (design sections 6, 7, 8 and 12): what the chain says when there is nothing to find, and whether it finds
something when it is there.

A pool is a family of pairs, an experiment the pairs with the seeds N e ... N e + N - 1 of its pool. The conditions are
functions of a pair and its values; N2, N3, N7, T and N6 share the pool of normal pairs. `experiment` computes one record,
`check_set` accepts a complete set of records and `judge` reads the gate's table from it.

On normal pairs learned degrees never meet truth: the normal pool calls `evaluate_given_many` only and its one vector
that comes from A is the report count ("count"), which is not learned.

A record holds decisions, counts, the truth of the exact identities, sum and sum of squares of the values whose mean must
be zero, and the sums of G(r) and Delta(r). No other value leaves this module's records; on P1 only the two decisions do.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from worldgen import gates, spec1, spec2
from worldgen import serialize as ser
from worldgen.streams import Streams

from audit.v06.ttest import wilson_ucb  # noqa: E402  (path set up by the adapter)

from evaluation import arms, verdict
from evaluation import pair as pairs

__all__ = ["EVAL_LABEL", "EXPERIMENTS", "IncompleteSet", "LIMIT", "N", "NORMAL_CONDITIONS", "Observation", "POOLS",
           "PREFIXES", "check_set", "draw_n2", "draw_n7", "drift", "experiment", "judge", "make_pair", "n2_vector",
           "n3_vector", "n6_vector", "n7_vector", "observe", "pair_values", "record_values", "slow_agrees",
           "stream_name"]

EVAL_LABEL = "TESARON-V07-EVAL"  # the version label of the gate's own random streams
NAMESPACE = "gate"
G_SETTING, J_SETTING = 2, 40
N = 1000  # pairs per experiment
LIMIT = 38  # false passes allowed in 500 experiments: the Wilson upper bound stays <= 0.10
DRIFT = 4  # standard errors
TIE_ONE_IN = 64  # N2: in one pair of so many two values are made equal
SLOW_PAIRS = 2  # the first pairs of every pool that are also computed the slow way

POOLS = ("normal", "n1", "n5", "b1", "p1")
PREFIXES = {"normal": "eval-normal/", "n1": "eval-n1/", "n5": "eval-n5/", "b1": "eval-b1/",
            "p1": ""}  # P1 keeps its fixed name rule
EXPERIMENTS = {"normal": 500, "n1": 500, "n5": 500, "b1": 1, "p1": 1}
NORMAL_CONDITIONS = ("N2", "N3", "N7", "T", "N6")
CONDITIONS = {"normal": NORMAL_CONDITIONS, "n1": ("N1",), "n5": ("N5",), "b1": ("B1",), "p1": ("P1",)}


class IncompleteSet(ValueError):
    """The records are not exactly one complete set of one run."""


# ------------------------------------------------------------------------------------------------ pairs
def make_pair(pool: str, seed: int, *, namespace: str = NAMESPACE, root: str = ""):
    """Pair `seed` of a pool. The gate uses the namespace `gate` without a root; development puts its own prefix in front
    of the pool's and takes another namespace."""
    if pool not in POOLS:
        raise ValueError(f"unknown pool {pool!r}")
    where = {"namespace": namespace, "prefix": root + PREFIXES[pool]}
    if pool == "normal":
        return spec2.generate_pair(seed, G_SETTING, J_SETTING, **where)
    if pool == "n1":
        return gates.n1_pair(seed, G_SETTING, J_SETTING, **where)
    if pool == "n5":
        return gates.n5_pair(seed, G_SETTING, J_SETTING, **where)
    if pool == "b1":
        return gates.b1_pair(seed, G_SETTING, J_SETTING, **where)
    if (namespace, root) == (NAMESPACE, ""):
        return gates.GenerateGateP1PairV1(seed)
    return spec1.generate_pair(seed, spec1.DEFAULT_L, spec1.DEFAULT_J, mode="P1", **where)


# ------------------------------------------------------------------------------------------------ the gate's streams
def stream_name(condition: str, purpose: str, *, root: str = "") -> str:
    """The full stream name: N2 and N7 live under the prefix of the normal pool."""
    return f"{root}{PREFIXES['normal']}{condition}/{purpose}"


def _stream(condition: str, purpose: str, seed: int, namespace: str, root: str):
    """One stream per condition, pair seed and purpose (S2 section 3.2 with the gate's own version label)."""
    return Streams(EVAL_LABEL, seed, namespace).stream(stream_name(condition, purpose, root=root))


def draw_n2(seed: int, *, namespace: str = NAMESPACE, root: str = "") -> tuple:
    """(tie, order): tie is None or two different source positions (i, j), order a permutation of the eight positions."""
    stream = _stream("N2", "tie", seed, namespace, root)
    tie = tuple(stream.shuffle(range(8))[:2]) if stream.uniform_below(TIE_ONE_IN) == 0 else None
    return tie, tuple(_stream("N2", "order", seed, namespace, root).shuffle(range(8)))


def draw_n7(seed: int, *, namespace: str = NAMESPACE, root: str = "") -> tuple:
    """(coin, order): coin 0 keeps r, coin 1 reassigns it with `order`."""
    coin = _stream("N7", "coin", seed, namespace, root).bit()
    return coin, tuple(_stream("N7", "order", seed, namespace, root).shuffle(range(8)))


# ------------------------------------------------------------------------------------------------ degree vectors
def _reference(pair) -> arms.Degrees:
    """r by source name, from the vector the pair carries. `truth` is imported by `pair` alone; `evaluate_given_many`
    checks on every call that the vectors of A, of B and of the pair are the same by name."""
    return arms.of_reliability({ser.source_str(s): Fraction(v, 1000) for s, v in enumerate(pair.reliabilities)})


def n2_vector(reference: arms.Degrees, tie, order) -> arms.Degrees:
    """r, with tie = (i, j) the source j given the value of source i (positions in name order), then reassigned."""
    if tie is not None:
        names = tuple(reference.values)
        values = dict(reference.values)
        values[names[tie[1]]] = values[names[tie[0]]]
        reference = arms.of_reliability(values)
    return arms.reassigned(reference, order)


def n3_vector(pair) -> arms.Degrees:
    """n / (n + 1) from A's reports: it counts and learns nothing."""
    return arms.learn(pair.A.system_input, "count", "fast")


def n6_vector(reference: arms.Degrees) -> arms.Degrees:
    """r reversed by rank: the best source gets the lowest value, and so on."""
    values = tuple(reference.values.values())
    ranked = sorted(range(len(values)), key=values.__getitem__)
    order = [None] * len(values)
    for source, other in zip(ranked, reversed(ranked)):
        order[source] = other
    return arms.reassigned(reference, order)


def n7_vector(reference: arms.Degrees, coin: int, order) -> arms.Degrees:
    return arms.reassigned(reference, order) if coin else reference


# ------------------------------------------------------------------------------------------------ the values of a pair
def _normal_values(pair, seed: int, conditions, ways: str, direct_mean: bool, namespace: str, root: str) -> dict:
    """{vector name: Given} of the normal pool. "T" is r itself, the identities of T and N6 need it."""
    reference = _reference(pair)
    vectors = {}
    if "N2" in conditions:
        vectors["N2"] = n2_vector(reference, *draw_n2(seed, namespace=namespace, root=root))
    if "N3" in conditions:
        vectors["N3"] = n3_vector(pair)
    if "N7" in conditions:
        vectors["N7"] = n7_vector(reference, *draw_n7(seed, namespace=namespace, root=root))
    if "T" in conditions or "N6" in conditions:
        vectors["T"] = reference
    if "N6" in conditions:
        vectors["N6"] = n6_vector(reference)
    return pairs.evaluate_given_many(pair, vectors, ways=ways, direct_mean=direct_mean)


def pair_values(pool: str, pair, seed: int, *, ways: str = "fast", direct_mean: bool = False, conditions=None,
                namespace: str = NAMESPACE, root: str = ""):
    """What the chain returns for a pair of a pool: {name: Given} for the normal and the B1 pool, a `pair.Result` for N1
    and P1, a `pair.OnlyK` for N5."""
    conditions = CONDITIONS[pool] if conditions is None else conditions
    if pool == "normal":
        return _normal_values(pair, seed, conditions, ways, direct_mean, namespace, root)
    if pool == "b1":
        vectors = {"count": n3_vector(pair), "r": _reference(pair)}
        return pairs.evaluate_given_many(pair, vectors, ways=ways, direct_mean=direct_mean)
    return pairs.evaluate(pair, ways=ways, direct_mean=direct_mean, full=False)  # an N5 pair gives K alone


def slow_agrees(pool: str, pair, seed: int, *, conditions=None, namespace: str = NAMESPACE, root: str = "") -> bool:
    """Every value by the fast ways and by both ways with the enumerated permutation mean: are they the same?"""
    where = {"conditions": conditions, "namespace": namespace, "root": root}
    return (pair_values(pool, pair, seed, ways="fast", **where)
            == pair_values(pool, pair, seed, ways="both", direct_mean=True, **where))


@dataclass(frozen=True, repr=False)
class Observation:
    """The part of a pair's values that a record is made of; it lives in memory only."""

    eligible: bool
    values: dict  # {(condition, name): Fraction}
    identities: dict  # {condition: bool}

    def __repr__(self):
        return f"Observation(eligible={self.eligible})"


def _differing_branch(pair) -> bool:
    return dict(pair.A.audit_data.configuration)["mixture"] == 1


def _observe_normal(out: dict, conditions) -> Observation:
    if not next(iter(out.values())).eligible:
        return Observation(False, {}, {})
    values, identities = {}, {}
    for c in ("N2", "N3"):
        if c in conditions:
            values[c, "G"], values[c, "Delta"] = out[c].G, out[c].delta["Delta"]
    if "N7" in conditions:
        values["N7", "C2"], values["N7", "C4"] = out["N7"].C2, out["N7"].C4
    if "T" in conditions:
        t = out["T"]
        values["T", "C2"], values["T", "C4"] = t.C2, t.C4
        values["T", "G_r"], values["T", "Delta_r"] = t.G, t.delta["Delta"]
        identities["T"] = t.C2 == t.G / 2 and t.C4 == t.delta["Delta"] / 2
    if "N6" in conditions:
        values["N6", "C2"], values["N6", "C4"] = out["N6"].C2, out["N6"].C4
        identities["N6"] = out["N6"].C2 == Fraction(-3, 2) * out["T"].G
    return Observation(True, values, identities)


def observe(pool: str, pair, out, *, conditions=None) -> Observation:
    """The observation of the values `pair_values` returned."""
    conditions = CONDITIONS[pool] if conditions is None else conditions
    if pool == "normal":
        return _observe_normal(out, conditions)
    if pool == "b1":
        count, reference = out["count"], out["r"]
        if not count.eligible:
            return Observation(False, {}, {})
        same = count.G == reference.G and count.delta["Delta"] == reference.delta["Delta"]
        return Observation(True, {("B1", "C2"): count.C2, ("B1", "C4"): count.C4}, {"B1": same})
    if not out.eligible:
        return Observation(False, {}, {})
    if pool == "n1":
        return Observation(True, {("N1", "C2"): out.C2, ("N1", "C4"): out.C4, ("N1", "K"): out.K}, {})
    if pool == "n5":
        return Observation(True, {("N5", "K"): out.K}, {"N5": out.K == 0 or not _differing_branch(pair)})
    return Observation(True, {("P1", "G"): out.G["rules"], ("P1", "K"): out.K}, {})


# ------------------------------------------------------------------------------------------------ one experiment
def _passed(values, alpha: float):
    """The decision of the chain's t-test; None where the number of pairs allows no verdict."""
    try:
        return verdict.test(values, alpha).passed
    except verdict.NoVerdict:
        return None


def _zero(values) -> list:
    return [str(sum(values, Fraction(0))), str(sum((v * v for v in values), Fraction(0)))]


def _n1(column) -> dict:
    c2, c4, k = column("C2"), column("C4"), column("K")
    try:
        found = verdict.decide(c2, c4, k)
        passes = {"C2": found.c2.passed, "C4": found.c4.passed, "K": found.k_supported, "main": found.main,
                  "main_or_K": found.main or found.k_supported}
    except verdict.NoVerdict:
        passes = dict.fromkeys(("C2", "C4", "K", "main", "main_or_K"))
    return {"passes": passes, "zero": {"C2": _zero(c2), "C4": _zero(c4), "K": _zero(k)}}


def _raw(column) -> dict:
    """N2 and N3: raw G and raw Delta."""
    g, delta = column("G"), column("Delta")
    return {"passes": {"G": _passed(g, verdict.MAIN_ALPHA), "Delta": _passed(delta, verdict.MAIN_ALPHA)},
            "zero": {"G": _zero(g), "Delta": _zero(delta)}}


def _n7(column) -> dict:
    c2, c4 = column("C2"), column("C4")
    two, four = _passed(c2, verdict.MAIN_ALPHA), _passed(c4, verdict.MAIN_ALPHA)
    main = None if two is None or four is None else two and four
    return {"passes": {"C2": two, "C4": four, "main": main}, "zero": {"C2": _zero(c2), "C4": _zero(c4)}}


def _c_passes(column) -> dict:
    return {"C2": _passed(column("C2"), verdict.MAIN_ALPHA), "C4": _passed(column("C4"), verdict.MAIN_ALPHA)}


def record_values(pool: str, number: int, seeds, observations, slow, *, conditions=None) -> dict:
    """The record of experiment `number` without what the driver adds (versions, hashes, setting, times)."""
    conditions = CONDITIONS[pool] if conditions is None else conditions
    seeds, observations = list(seeds), list(observations)
    if len(seeds) != len(observations):
        raise ValueError("one observation per proposed pair")
    eligible = [o for o in observations if o.eligible]
    out = {}
    for c in conditions:
        def column(name, c=c):
            return [o.values[c, name] for o in eligible]

        identity = all(o.identities.get(c, True) for o in eligible)
        if c == "N1":
            out[c] = _n1(column)
        elif c in ("N2", "N3"):
            out[c] = _raw(column)
        elif c == "N5":
            k = column("K")
            out[c] = {"identity": identity, "passes": {"K": _passed(k, verdict.K_ALPHA_IF_MAIN)},
                      "zero": {"K": _zero(k)}}
        elif c == "N7":
            out[c] = _n7(column)
        elif c == "T":
            out[c] = {"identity": identity, "passes": _c_passes(column),
                      "sums": {name: str(sum(column(name), Fraction(0))) for name in ("G_r", "Delta_r")}}
        elif c == "N6":
            c4 = column("C4")
            out[c] = {"identity": identity,
                      "passes": {**_c_passes(column), "C4_mean_negative": sum(c4, Fraction(0)) < 0 if c4 else None}}
        elif c == "B1":
            out[c] = {"identity": identity, "passes": _c_passes(column)}
        elif c == "P1":
            out[c] = {"passes": {"G": _passed(column("G"), verdict.MAIN_ALPHA),
                                 "K": _passed(column("K"), verdict.K_ALPHA_IF_MAIN)}}
        else:
            raise ValueError(f"unknown condition {c!r}")
    return {"pool": pool, "experiment": number, "seeds": [seeds[0], seeds[-1]], "eligible": len(eligible),
            "dropped": len(observations) - len(eligible), "slow_way_agrees": slow, "conditions": out}


def experiment(pool: str, number: int, *, namespace: str = NAMESPACE, root: str = "", n: int = N, conditions=None,
               slow: bool = True) -> dict:
    """Computes experiment `number` of a pool. With `slow` the first pairs of the pool are also computed the slow way."""
    seeds = range(number * n, (number + 1) * n)
    where = {"namespace": namespace, "root": root}
    observations, agrees = [], None
    for seed in seeds:
        made = make_pair(pool, seed, **where)
        out = pair_values(pool, made, seed, conditions=conditions, **where)
        if slow and seed < SLOW_PAIRS:
            agrees = slow_agrees(pool, made, seed, conditions=conditions, **where) and agrees is not False
        observations.append(observe(pool, made, out, conditions=conditions))
    return record_values(pool, number, seeds, observations, agrees, conditions=conditions)


# ------------------------------------------------------------------------------------------------ a complete set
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
            if pool not in POOLS or type(number) is not int or not 0 <= number < EXPERIMENTS[pool]:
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
    for pool in POOLS:
        missing = [e for e in range(EXPERIMENTS[pool]) if (pool, e) not in seen]
        if missing:
            failures.append(f"missing experiments of {pool}: {len(missing)}, the first is {missing[0]}")
    if failures:
        shown = failures[:10] + ([f"... and {len(failures) - 10} more"] if len(failures) > 10 else [])
        raise IncompleteSet("; ".join(shown))


# ------------------------------------------------------------------------------------------------ the judgement
def _line(condition: str, kind: str, what: str, ok: bool, **more) -> dict:
    return {"condition": condition, "kind": kind, "what": what, "ok": ok, **more}


def _false_passes(records, condition: str, what: str) -> dict:
    decisions = [r["conditions"][condition]["passes"][what] for r in records]
    passes, undecided = decisions.count(True), decisions.count(None)
    return _line(condition, "false_passes", what, undecided == 0 and passes <= LIMIT, passes=passes,
                 experiments=len(decisions), no_verdict=undecided, limit=LIMIT,
                 wilson_ucb=wilson_ucb(passes, len(decisions)))


def drift(total: Fraction, squares: Fraction, n: int) -> tuple:
    """(ok, mean / standard error or None): |mean| <= DRIFT standard errors; with a standard error of zero the mean must
    be zero. Exact; the returned ratio is for display."""
    if n < 2:
        return False, None
    mean = total / n
    variance = (squares - total * total / n) / (n - 1)
    ok = n * mean * mean <= DRIFT * DRIFT * variance
    return ok, None if variance == 0 else float(mean) / math.sqrt(variance / n)


def _drift_line(records, condition: str, what: str) -> dict:
    found = [r["conditions"][condition]["zero"][what] for r in records]
    total = sum((Fraction(s) for s, _ in found), Fraction(0))
    squares = sum((Fraction(q) for _, q in found), Fraction(0))
    n = sum(r["eligible"] for r in records)
    ok, z = drift(total, squares, n)
    return _line(condition, "drift", what, ok, z=z, pairs=n, limit=DRIFT)


def _identity_line(records, condition: str) -> dict:
    broken = sum(r["conditions"][condition]["identity"] is not True for r in records)
    return _line(condition, "identity", "identity", broken == 0, broken_experiments=broken, experiments=len(records))


def _required(records, condition: str, what: str, wanted: bool) -> dict:
    """A decision of the first experiment."""
    first = [r for r in records if r["experiment"] == 0]
    found = first[0]["conditions"][condition]["passes"][what] if len(first) == 1 else None
    return _line(condition, "required", what, found is wanted, wanted=wanted, found=found)


_FALSE_PASSES = {"N1": ("C2", "C4", "K", "main_or_K"), "N2": ("G", "Delta"), "N3": ("G", "Delta"), "N5": ("K",),
                 "N7": ("C2", "C4", "main")}
_ZERO = {"N1": ("C2", "C4", "K"), "N2": ("G", "Delta"), "N3": ("G", "Delta"), "N5": ("K",), "N7": ("C2", "C4")}
_IDENTITIES = ("N5", "T", "N6", "B1")
_REQUIRED = {"T": (("C2", True), ("C4", True)), "N6": (("C2", False), ("C4", False), ("C4_mean_negative", True)),
             "B1": (("C2", True), ("C4", True)), "P1": (("G", True), ("K", True))}


def judge(records) -> dict:
    """{"lines": [...], "passed": bool} of the gate's table. Completeness is `check_set`'s business: here the lines are
    those of the conditions the records hold, and the gate passes only if every condition is among them."""
    records = sorted(records, key=lambda r: (POOLS.index(r["pool"]), r["experiment"]))
    lines, judged = [], []
    for pool in POOLS:
        of_pool = [r for r in records if r["pool"] == pool]
        if not of_pool:
            continue
        for c in CONDITIONS[pool]:
            holding = [r for r in of_pool if c in r["conditions"]]
            if not holding:
                continue
            judged.append(c)
            lines += [_false_passes(holding, c, what) for what in _FALSE_PASSES.get(c, ())]
            lines += [_drift_line(holding, c, what) for what in _ZERO.get(c, ())]
            if c in _IDENTITIES:
                lines.append(_identity_line(holding, c))
            lines += [_required(holding, c, what, wanted) for what, wanted in _REQUIRED.get(c, ())]
        first = [r["slow_way_agrees"] for r in of_pool if r["experiment"] == 0]
        lines.append(_line(pool, "slow_way", "slow_way", first == [True]))
    every = [c for pool in POOLS for c in CONDITIONS[pool]]
    return {"lines": lines, "passed": sorted(judged) == sorted(every) and all(line["ok"] for line in lines)}
