"""What one pair gives and the record of one experiment (TASARIM_v0.8.md section 5).

Every pair goes through one call of `claims.values.evaluate_vectors`, every world is adapted once and nothing is learned
that no line needs:

| pool   | s13, s14, r             | further arms                 | what a pair gives                                  |
|--------|-------------------------|------------------------------|----------------------------------------------------|
| n1     | S-13(A), S-14(A), r     |                              | N1: G, Delta of s13 and s14; D2, D4 (and C2, C4)   |
| twin   | S-14(A_2), S-14(A_1), r | S-13(A_1), S-13(A_2)         | N8: G, Delta of S-14 and of S-13, A_1 minus A_2    |
| normal | r, r, r                 | r reversed, S-13(A), S-12(A) | T: C2, C4; N6: same of r reversed; P2: S-13 - S-12 |

On the pool "normal" no value of a learned degree leaves this module: its record holds decisions, identities and the
sums of G(r) and Delta(r). An error is passed on without its message and traceback unless it is a stop reason of the
run.

A record holds decisions, counts, the truth of the identities, sum and sum of squares of the values whose mean must be
zero, the sums of G(r) and Delta(r), and how many S-14 estimates were made, how many ended at the step limit and
the largest number of steps.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from claims import values, verdict  # sets up the path, so it comes before the imports below
from counting.learn import learn

from evaluation import arms, as_adapted, gate, truth  # noqa: E402
from evaluation import pair as pairs  # noqa: E402

from gatecheck import worlds

__all__ = ["CONDITIONS", "Observation", "SLOW_PAIRS", "ZERO", "compute", "experiment", "observe", "record_values",
           "slow_agrees"]

CONDITIONS = {"normal": ("T", "N6", "P2"), "n1": ("N1",), "twin": ("N8",)}
ZERO = {"N1": ("G_s13", "Delta_s13", "G_s14", "Delta_s14", "D2", "D4"),  # the values whose mean must be zero
        "N8": ("G_s14", "Delta_s14", "G_s13", "Delta_s13")}
SLOW_PAIRS = gate.SLOW_PAIRS  # the first pairs of every pool that are also computed the slow way


# ------------------------------------------------------------------------------------------------ one pair
def _n1(made, ways: str, direct_mean: bool) -> tuple:
    first = as_adapted(made.A.system_input)
    s13, s14 = learn(first, "s13", ways), learn(first, "s14", ways)
    vectors = {"s13": s13.values, "s14": s14.values, "r": truth.reliabilities(made)}
    return values.evaluate_vectors(made, vectors, ways=ways, direct_mean=direct_mean), (s14,)


def _twin(made, ways: str, direct_mean: bool) -> tuple:
    """S-14 of A_1 stands as s14 and that of A_2 as s13, so that D2 and D4 are the differences of the twins."""
    pair = made.pair
    first, second = as_adapted(pair.A.system_input), as_adapted(made.second.system_input)
    plain_1, plain_2 = learn(first, "s13", ways), learn(second, "s13", ways)
    weighted_1, weighted_2 = learn(first, "s14", ways), learn(second, "s14", ways)
    vectors = {"s13": weighted_2.values, "s14": weighted_1.values, "r": truth.reliabilities(pair),
               "plain_1": plain_1.values, "plain_2": plain_2.values}
    return values.evaluate_vectors(pair, vectors, ways=ways, direct_mean=direct_mean), (weighted_1, weighted_2)


def _normal(made, ways: str, direct_mean: bool) -> tuple:
    """No S-14 is learned: r stands as s14, which only the required arms ask for."""
    first = as_adapted(made.A.system_input)
    plain, frozen = learn(first, "s13", ways), learn(first, "s12", ways)
    r = truth.reliabilities(made)
    vectors = {"s13": r, "s14": r, "r": r, "reversed": gate.n6_vector(arms.of_reliability(r)), "plain": plain.values,
               "s12": frozen.values}
    return values.evaluate_vectors(made, vectors, ways=ways, direct_mean=direct_mean), ()


_COMPUTE = {"normal": _normal, "n1": _n1, "twin": _twin}


def compute(pool: str, made, ways: str, direct_mean: bool) -> tuple:
    """(the `values.Result` of the pair of `worlds.make_pair`, its learned S-14 estimates). With ways="both" every
    estimator and the frozen evaluation compare their two ways."""
    return _COMPUTE[pool](made, ways, direct_mean)


def _of_every_arm(result) -> tuple:
    every = {name: (a.G, a.M, dict(a.delta)) for name, a in result.arms.items()} if result.eligible else {}
    return result.eligible, dict(result.counts), every


def slow_agrees(pool: str, made, result) -> bool:
    """Is `result`, got by the fast ways, exactly what both ways with the enumerated permutation mean give?"""
    slow, _ = compute(pool, made, "both", True)
    return _of_every_arm(result) == _of_every_arm(slow)


# ------------------------------------------------------------------------------------------------ what a record is of
@dataclass(frozen=True, repr=False)
class Observation:
    """The part of a pair's values that a record is made of; it lives in memory only."""

    eligible: bool
    values: dict  # {(condition, name): Fraction}
    identities: dict  # {condition: bool}
    steps: tuple = ()  # of every S-14 estimate of the pair
    at_limit: int = 0  # how many of them ended at the step limit

    def __repr__(self):
        return f"Observation(eligible={self.eligible})"


def _observed_n1(of: dict, result) -> tuple:
    s13, s14 = of["s13"], of["s14"]
    values_of = {"G_s13": s13.G, "Delta_s13": s13.delta["Delta"], "G_s14": s14.G, "Delta_s14": s14.delta["Delta"],
                 "D2": result.D2, "D4": result.D4, "C2": result.C2, "C4": result.C4}
    return {("N1", name): value for name, value in values_of.items()}, {}


def _observed_twin(of: dict, result) -> tuple:
    first, second = of["plain_1"], of["plain_2"]
    values_of = {"G_s14": result.D2, "Delta_s14": result.D4, "G_s13": first.G - second.G,
                 "Delta_s13": first.delta["Delta"] - second.delta["Delta"]}
    return {("N8", name): value for name, value in values_of.items()}, {}


def _observed_normal(of: dict, result) -> tuple:
    r, reverse, plain, frozen = of["r"], of["reversed"], of["plain"], of["s12"]
    g_r, delta_r = r.G, r.delta["Delta"]
    reverse_c2 = pairs._c_value(reverse.G, g_r)  # C2 and C4 with the reversed r in the place of s13
    values_of = {("T", "C2"): result.C2, ("T", "C4"): result.C4, ("T", "G_r"): g_r, ("T", "Delta_r"): delta_r,
                 ("N6", "C2"): reverse_c2, ("N6", "C4"): pairs._c_value(reverse.delta["Delta"], delta_r),
                 ("P2", "G"): plain.G - frozen.G, ("P2", "Delta"): plain.delta["Delta"] - frozen.delta["Delta"]}
    identities = {"T": result.C2 == g_r / 2 and result.C4 == delta_r / 2, "N6": reverse_c2 == Fraction(-3, 2) * g_r}
    return values_of, identities


_OBSERVED = {"normal": _observed_normal, "n1": _observed_n1, "twin": _observed_twin}


def observe(pool: str, result, estimates) -> Observation:
    """The observation of what `compute` returned."""
    steps = tuple(e.steps for e in estimates)
    at_limit = sum(e.at_limit for e in estimates)
    if not result.eligible:
        return Observation(False, {}, {}, steps, at_limit)
    return Observation(True, *_OBSERVED[pool](result.arms, result), steps, at_limit)


# ------------------------------------------------------------------------------------------------ one experiment
def _both_pass(one, two):
    return None if one is None or two is None else one and two


def _n1_record(column) -> dict:
    raw = ("G_s13", "Delta_s13", "G_s14", "Delta_s14")
    passes = {name: gate._passed(column(name), verdict.MAIN_ALPHA) for name in raw}
    passes.update((name, gate._passed(column(name), verdict.SECOND_ALPHA_IF_MAIN)) for name in ("D2", "D4"))
    try:
        found = verdict.decide(column("C2"), column("C4"), column("D2"), column("D4"))
        passes.update(second=found.second, main_or_second=found.main or found.second)
    except verdict.NoVerdict:
        passes.update(second=None, main_or_second=None)
    return {"passes": passes, "zero": {name: gate._zero(column(name)) for name in ZERO["N1"]}}


def _n8_record(column) -> dict:
    passes = {name: gate._passed(column(name), verdict.SECOND_ALPHA_IF_MAIN) for name in ZERO["N8"]}
    for estimator in ("s14", "s13"):
        passes[f"both_{estimator}"] = _both_pass(passes[f"G_{estimator}"], passes[f"Delta_{estimator}"])
    return {"passes": passes, "zero": {name: gate._zero(column(name)) for name in ZERO["N8"]}}


def _condition(condition: str, column, identity: bool) -> dict:
    if condition == "N1":
        return _n1_record(column)
    if condition == "N8":
        return _n8_record(column)
    if condition == "T":
        return {"identity": identity, "passes": gate._c_passes(column),
                "sums": {name: str(sum(column(name), Fraction(0))) for name in ("G_r", "Delta_r")}}
    if condition == "N6":
        c4 = column("C4")
        return {"identity": identity,
                "passes": {**gate._c_passes(column), "C4_mean_negative": sum(c4, Fraction(0)) < 0 if c4 else None}}
    if condition == "P2":
        return {"passes": {name: gate._passed(column(name), verdict.MAIN_ALPHA) for name in ("G", "Delta")}}
    raise ValueError(f"unknown condition {condition!r}")


def record_values(pool: str, number: int, seeds, observations, slow) -> dict:
    """The record of experiment `number` without what the driver adds (versions, hashes, setting, times)."""
    seeds, observations = list(seeds), list(observations)
    if len(seeds) != len(observations):
        raise ValueError("one observation per proposed pair")
    eligible = [o for o in observations if o.eligible]
    out = {}
    for c in CONDITIONS[pool]:
        def column(name, c=c):
            return [o.values[c, name] for o in eligible]

        out[c] = _condition(c, column, all(o.identities.get(c, True) for o in eligible))
    steps = [s for o in observations for s in o.steps]
    return {"pool": pool, "experiment": number, "seeds": [seeds[0], seeds[-1]], "eligible": len(eligible),
            "dropped": len(observations) - len(eligible), "slow_way_agrees": slow, "conditions": out,
            "s14_estimates": len(steps), "s14_at_limit": sum(o.at_limit for o in observations),
            "s14_max_steps": max(steps, default=None)}


def experiment(pool: str, number: int, *, namespace: str = worlds.NAMESPACE, root: str = "", n: int = worlds.N) -> dict:
    """Computes experiment `number` of a pool by the fast ways; the first `SLOW_PAIRS` pairs of the pool also the slow
    way. An error is passed on without its message and traceback unless it is a stop reason of the run."""
    seeds = range(number * n, (number + 1) * n)
    observations, agrees = [], None
    for seed in seeds:
        made = worlds.make_pair(pool, seed, namespace=namespace, root=root)
        result, estimates = values._withholding(lambda: compute(pool, made, "fast", False))
        if seed < SLOW_PAIRS:
            agrees = values._withholding(lambda: slow_agrees(pool, made, result)) and agrees is not False
        observations.append(values._withholding(lambda: observe(pool, result, estimates)))
    return values._withholding(lambda: record_values(pool, number, seeds, observations, agrees))
