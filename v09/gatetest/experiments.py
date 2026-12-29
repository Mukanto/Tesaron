"""What the gate computes for one pair of each pool and the record of one experiment (PREREG_v0.9, section 6).

`observe` gives what a pair contributes; `record_values` makes a record of the observations of an experiment;
`experiment` computes experiment `number` of a pool. All values come from the version with copying unless stated. Degrees are learned
from the system input of A, adapted once; G is taken over every proposed pair (`raw_g`), everything else from
`evaluate_version`, so only over eligible ones. The first `SLOW_PAIRS` pairs of a pool are computed a second time with
both ways and the enumerated permutation means; every value has to be the same.

A column of a record holds the number of its values, their sum and their sum of squares as exact fractions, and the
decision of the t-test where the column is tested (None: not tested, or the number of pairs allows no verdict). The
record also holds every value of the first pair of the experiment, with the degrees it comes from.
"""

from __future__ import annotations

import time
from contextlib import contextmanager
from dataclasses import dataclass
from fractions import Fraction

import locate  # noqa: F401

from evaluation import arms, as_adapted, gate  # noqa: E402

from facts import learn as facts_learn
from finding import values, verdict
from gatetest import examples, identities, learning, pools

__all__ = ["COLUMNS", "DIFFERENCES", "IDENTITIES", "MOVED", "Observation", "Timer", "experiment", "observe",
           "record_values", "same_values"]

MOVED = Fraction(1, 10 ** 6)  # a degree from another start moves if it differs by more than this
# difference: (minuend, subtrahend) among the degrees of `one`; "off" is the matched version without copying
DIFFERENCES = {"s16f-s14rf": ("s16f", "s14rf"), "s16f-s14f": ("s16f", "s14f"), "s14f_off-s14f": ("s14f_off", "s14f")}
IDENTITIES = ("equal", "copying", "s14rf", "weights_one")
_METRICS = ("G", "Delta")
COLUMNS = {
    "N1": _METRICS, "N3": _METRICS, "N7": ("C2", "C4"), "T": ("C2", "C4"), "N6": ("C2", "C4"),
    "differences": tuple(f"{name}:{metric}" for name in DIFFERENCES for metric in _METRICS),
    "start": tuple(f"{name}:{metric}" for name in pools.STARTS for metric in _METRICS),
}


class Timer:
    """Seconds by step, added up."""

    def __init__(self):
        self.seconds: dict = {}

    @contextmanager
    def __call__(self, step: str):
        start = time.perf_counter()
        try:
            yield
        finally:
            self.seconds[step] = self.seconds.get(step, 0.0) + time.perf_counter() - start


@dataclass(frozen=True, repr=False)
class Observation:
    """What one pair contributes to a record; it lives in memory only.

    `values` is {(condition, column): Fraction}, without the columns that do not exist for the pair; `holds` {identity:
    bool}, without those that do not apply; `limits` {(condition, run): ended at the step limit}; `moved` {start: a
    rounded degree moved}; `degrees` {name: {source: Fraction}} and `notes` the draws of the gate."""

    eligible: bool
    values: dict
    holds: dict
    limits: dict
    moved: dict
    degrees: dict
    notes: dict

    def __repr__(self):
        return f"Observation(eligible={self.eligible})"


def same_values(first: Observation, second: Observation) -> bool:
    """Every value and every truth of a pair computed two ways; step limits may differ between the ways."""
    return (first.eligible, first.values, first.holds, first.moved) == (second.eligible, second.values, second.holds,
                                                                       second.moved)


# ------------------------------------------------------------------------------------------------ one pair
def _evaluate(world, vectors: dict, ways: str, direct_mean: bool):
    return values.evaluate_version(world, vectors, ways=ways, direct_mean=direct_mean)


def _delta(version, name: str) -> Fraction:
    return version.arms[name].delta["Delta"]


def _n1(pair, ways: str, direct_mean: bool, timer: Timer) -> Observation:
    with timer("adapt"):
        adapted = as_adapted(pair.on.A.system_input)
    with timer("learn"), learning.anchor_limits() as anchors:
        learned = facts_learn.learn(adapted, "s16f", ways)
    degrees, rho = dict(learned.degrees), pools.rho_of(pair)
    with timer("evaluate"):
        found = {("N1", "G"): values.raw_g(pair.on, degrees)}
        version = _evaluate(pair.on, {"s16f": degrees, "rho": rho}, ways, direct_mean)
        if version.eligible:
            found["N1", "Delta"] = _delta(version, "s16f")
    limits = {("N1", "s16f"): learned.at_limit, ("N1", "s14rf"): anchors[-1]}
    return Observation(version.eligible, found, {}, limits, {}, {"s16f": degrees, "rho": rho}, {})


def _normal(pair, seed: int, ways: str, direct_mean: bool, place: dict, timer: Timer) -> Observation:
    rho = pools.rho_of(pair)
    with timer("vectors"):
        coin, order = pools.draw_n7(seed, **place)
        n7 = gate.n7_vector(arms.of_reliability(rho), coin, order)
        count = gate.n3_vector(pair.on)
    n7_degrees, count_degrees = dict(n7.values), dict(count.values)
    with timer("evaluate"):
        found = {("N3", "G"): values.raw_g(pair.on, count_degrees)}
        version = _evaluate(pair.on, {"s16f": n7, "rho": rho, "count": count}, ways, direct_mean)
        if version.eligible:
            found["N3", "Delta"] = _delta(version, "count")
            found["N7", "C2"], found["N7", "C4"] = version.C2, version.C4
    return Observation(version.eligible, found, {}, {}, {},
                       {"rho": rho, "count": count_degrees, "n7": n7_degrees}, {"coin": coin, "order": list(order)})


def _learned_one(pair, ways: str, timer: Timer) -> tuple:
    """(adapted A with copying, {name: result of `facts`}): S-16F, S-14RF and S-14F with copying, S-14F and S-14RF
    without."""
    with timer("adapt"):
        on, off = as_adapted(pair.on.A.system_input), as_adapted(pair.off.A.system_input)
    with timer("learn"):
        results = {name: facts_learn.learn(on, name, ways) for name in ("s16f", "s14rf", "s14f")}
        results.update({f"{name}_off": facts_learn.learn(off, name, ways) for name in ("s14f", "s14rf")})
    return on, results


def _starts(adapted, seed: int, recorded: dict, place: dict, timer: Timer) -> tuple:
    """({start: degrees}, {start: moved}, {("start", start:run): at the limit}, {start: its nine values})."""
    degrees, moved, limits = {}, {}, {}
    with timer("starts"):
        starts = pools.draw_starts(seed, **place)
        for name, start in starts.items():
            found, anchor_limit, last_limit = learning.from_start(adapted, start)
            degrees[name] = dict(found)
            moved[name] = any(abs(found[source] - value) > MOVED for source, value in recorded.items())
            limits["start", f"{name}:anchor"], limits["start", f"{name}:last"] = anchor_limit, last_limit
    return degrees, moved, limits, starts


def _one(pair, seed: int, ways: str, direct_mean: bool, place: dict, timer: Timer) -> Observation:
    adapted, results = _learned_one(pair, ways, timer)
    degrees = {name: dict(result.degrees) for name, result in results.items()}
    rho = pools.rho_of(pair)
    half, reversed_rho = pools.equal_vector(), pools.n6_vector(rho)
    started, moved, limits, starts = _starts(adapted, seed, degrees["s16f"], place, timer)
    limits.update({("limits", name): results[name].at_limit for name in ("s16f", "s14rf")})
    with timer("evaluate"):
        # T: rho in the place of s16f; the further arms of this call are read for G and Delta alone
        of_t = _evaluate(pair.on, {"s16f": rho, "rho": rho, "equal": half, "learned": degrees["s16f"],
                                   "s14rf": degrees["s14rf"], "s14f": degrees["s14f"],
                                   **{f"start:{name}": found for name, found in started.items()}}, ways, direct_mean)
        of_n6 = _evaluate(pair.on, {"s16f": reversed_rho, "rho": rho}, ways, direct_mean)
        of_off = _evaluate(pair.off, {"s16f": degrees["s14f_off"], "rho": rho, "equal": half}, ways, direct_mean)
        vectors = {"s16f": degrees["s16f"], "s14rf": degrees["s14rf"], "s14f": degrees["s14f"]}
        g = {name: values.raw_g(pair.on, vector) for name, vector in vectors.items()}
        g["s14f_off"] = values.raw_g(pair.off, degrees["s14f_off"])
        g_rho, g_n6 = values.raw_g(pair.on, rho), values.raw_g(pair.on, reversed_rho)
        g_starts = {name: values.raw_g(pair.on, found) for name, found in started.items()}
        g_equal = (values.raw_g(pair.on, half), values.raw_g(pair.off, half))
    eligible = of_t.eligible
    found: dict = {}
    for name, (minuend, subtrahend) in DIFFERENCES.items():
        found["differences", f"{name}:G"] = g[minuend] - g[subtrahend]
    for name, value in g_starts.items():
        found["start", f"{name}:G"] = value - g["s16f"]
    holds = {"N6": g_n6 == -g_rho}
    found["T", "G_rho"], found["N6", "G"] = g_rho, g_n6  # no columns: values of the identities, for the first pair
    zero = [value == 0 for value in g_equal]
    if eligible:
        delta = {"s16f": _delta(of_t, "learned"), "s14rf": _delta(of_t, "s14rf"), "s14f": _delta(of_t, "s14f"),
                 "s14f_off": _delta(of_off, "s16f")}
        for name, (minuend, subtrahend) in DIFFERENCES.items():
            found["differences", f"{name}:Delta"] = delta[minuend] - delta[subtrahend]
        for name in started:
            found["start", f"{name}:Delta"] = _delta(of_t, f"start:{name}") - delta["s16f"]
        found["T", "C2"], found["T", "C4"] = of_t.C2, of_t.C4
        found["N6", "C2"], found["N6", "C4"] = of_n6.C2, of_n6.C4
        found["T", "Delta_rho"] = _delta(of_t, "rho")
        holds["T"] = of_t.C2 == of_t.arms["rho"].G / 2 and of_t.C4 == found["T", "Delta_rho"] / 2
        zero += [_delta(of_t, "equal") == 0, _delta(of_off, "equal") == 0]
    with timer("identities"):
        holds["equal"] = all(zero)
        holds["copying"] = identities.same_d(pair, rho)
        holds["s14rf"] = degrees["s14rf"] == degrees["s14rf_off"]
        plain = {way: (degrees["s14f"] if way == "fast" and ways == "fast"
                       else dict(facts_learn.learn(adapted, "s14f", way).degrees)) for way in ("first", "fast")}
        holds["weights_one"] = identities.weights_one(adapted, plain)
    degrees.update({"rho": rho, "n6": reversed_rho, **{f"start:{name}": d for name, d in started.items()}})
    return Observation(eligible, found, holds, limits, moved, degrees,
                       {"starts": {name: list(start) for name, start in starts.items()}})


def observe(pool: str, pair, seed: int, *, ways: str, direct_mean: bool, place: dict, timer: Timer | None = None):
    """The observation of pair `seed` of a pool, made by `pools.make_pair`."""
    timer = Timer() if timer is None else timer
    if pool == "n1":
        return _n1(pair, ways, direct_mean, timer)
    if pool == "normal":
        return _normal(pair, seed, ways, direct_mean, place, timer)
    if pool == "one":
        return _one(pair, seed, ways, direct_mean, place, timer)
    raise ValueError(f"unknown pool {pool!r}")


# ------------------------------------------------------------------------------------------------ one experiment
def _column(found: list, passes) -> dict:
    total, squares = gate._zero(found)
    return {"n": len(found), "sum": total, "squares": squares, "passes": passes}


def _decisions(c2: list, c4: list) -> tuple:
    """(C2 passes, C4 passes, both pass) by `finding.verdict`; all None where the number of pairs allows no verdict."""
    try:
        found = verdict.decide(c2, c4)
    except verdict.NoVerdict:
        return None, None, None
    return found.c2.passed, found.c4.passed, found.holds


def _condition(condition: str, observations: list, first_examples: dict | None) -> dict:
    def column(name):
        return [o.values[condition, name] for o in observations if (condition, name) in o.values]

    def count(flags: str, key):
        return sum(getattr(o, flags).get(key, False) for o in observations)

    if condition in ("N1", "N3"):
        out = {"columns": {}}
        for name in COLUMNS[condition]:  # G is tested, raw Delta is reported
            passes = gate._passed(column(name), verdict.ALPHA) if name == "G" else None
            out["columns"][name] = _column(column(name), passes)
        if condition == "N1":
            out["at_limit"] = {run: count("limits", (condition, run)) for run in ("s16f", "s14rf")}
        return out
    if condition in ("N7", "T", "N6"):
        c2, c4 = column("C2"), column("C4")
        two, four, both = _decisions(c2, c4)
        out = {"columns": {"C2": _column(c2, two), "C4": _column(c4, four)}}
        if condition == "N7":
            out["joint"] = both
        else:
            checked = [o.holds[condition] for o in observations if condition in o.holds]
            out["checked"], out["broken"] = len(checked), checked.count(False)
        return out
    if condition == "identities":
        checked = {name: [o.holds[name] for o in observations if name in o.holds] for name in IDENTITIES}
        return {"checked": {name: len(found) for name, found in checked.items()},
                "broken": {name: found.count(False) for name, found in checked.items()}}
    if condition == "examples":
        if first_examples is None:
            return {"holds": {}, "found": {}}
        weighed, alone = first_examples["weights"], first_examples["one_check"]
        return {"holds": {"weights": weighed["holds"],
                          "one_check": len(alone) >= 2 and all(entry["holds"] for entry in alone)},
                "found": first_examples}
    if condition == "differences":
        return {"columns": {name: _column(column(name), None) for name in COLUMNS[condition]}}
    if condition == "start":
        return {"columns": {name: _column(column(name), None) for name in COLUMNS[condition]},
                "moved": {name: count("moved", name) for name in pools.STARTS},
                "at_limit": {name: {run: count("limits", ("start", f"{name}:{run}")) for run in ("anchor", "last")}
                             for name in pools.STARTS}}
    if condition == "limits":
        return {run: count("limits", (condition, run)) for run in ("s16f", "s14rf")}
    raise ValueError(f"unknown condition {condition!r}")


def _first_pair(seed: int, observation: Observation) -> dict:
    """Every value of the first pair as exact fractions, and what they come from."""
    return {"seed": seed, "eligible": observation.eligible,
            "values": {f"{condition}.{name}": str(value) for (condition, name), value in observation.values.items()},
            "holds": dict(observation.holds), "moved": dict(observation.moved),
            "degrees": {name: {source: str(value) for source, value in found.items()}
                        for name, found in observation.degrees.items()},
            "draws": observation.notes}


def record_values(pool: str, number: int, seeds, observations, slow, *, first_examples: dict | None = None) -> dict:
    """The record of experiment `number` without what the driver adds (versions, hashes, setting, times)."""
    seeds, observations = list(seeds), list(observations)
    if len(seeds) != len(observations):
        raise ValueError("one observation per proposed pair")
    eligible = sum(o.eligible for o in observations)
    return {"pool": pool, "experiment": number, "seeds": [seeds[0], seeds[-1]], "eligible": eligible,
            "dropped": len(observations) - eligible, "slow_way_agrees": slow,
            "conditions": {c: _condition(c, observations, first_examples) for c in pools.CONDITIONS[pool]},
            "first_pair": _first_pair(seeds[0], observations[0])}


def experiment(pool: str, number: int, *, namespace: str, root: str, n: int = pools.N, slow: bool = True) -> tuple:
    """(record of experiment `number` of a pool, {step: seconds}). With `slow` the first pairs of the pool are also
    computed with both ways."""
    place = {"namespace": namespace, "root": root}
    seeds = range(number * n, (number + 1) * n)
    timer = Timer()
    observations, agrees, made_by_hand = [], None, None
    if "examples" in pools.CONDITIONS[pool]:
        with timer("examples"):
            made_by_hand = {"weights": examples.weights(), "one_check": examples.one_check()}
    for seed in seeds:
        with timer("generate"):
            pair = pools.make_pair(pool, seed, **place)
        observed = observe(pool, pair, seed, ways="fast", direct_mean=False, place=place, timer=timer)
        if slow and seed < pools.SLOW_PAIRS:
            with timer("both ways"):
                both = observe(pool, pair, seed, ways="both", direct_mean=True, place=place)
            agrees = same_values(observed, both) and agrees is not False
        observations.append(observed)
    record = record_values(pool, number, seeds, observations, agrees, first_examples=made_by_hand)
    return record, timer.seconds
