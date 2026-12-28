"""The values of one pair for the claims of v0.8 (TASARIM_v0.8.md sections 2 and 3).

`evaluate` makes the degrees of the six arms and hands them to `evaluate_vectors`, which computes everything else with
the frozen evaluation of v0.7 (`evaluation.pair.evaluate_given_many`): G, M, Delta and its parts of every arm and

    C2 = G(s13) - G(r) / 2        C4 = Delta(s13) - Delta(r) / 2
    D2 = G(s14) - G(s13)          D4 = Delta(s14) - Delta(s13)

`evaluate_vectors` takes any degrees as s13, s14 and r, and any further degrees under names of their own, and assumes
nothing about where one comes from. All values are exact (`Fraction`). Nothing here seals a value; no `repr` of a result
and no exception shows one.

| ways   | s13, s14 learned         | s12 learned                       | frozen evaluation      |
|--------|--------------------------|-----------------------------------|------------------------|
| "fast" | the second way           | "fast"                            | fast ways only         |
| "both" | both ways, the first kept| "fast"; "both" with `general_s12` | both ways and compared |
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from fractions import Fraction
from types import MappingProxyType

from counting.learn import UnusableFit, WaysDiffer, learn  # sets up the path, so it comes before the imports below
from counting.plain import NotApplicable

from evaluation import arms, as_adapted, truth  # noqa: E402
from evaluation import pair as pairs  # noqa: E402

__all__ = ["ARMS", "Arm", "EvaluationFailed", "NotApplicable", "Result", "UnusableFit", "WaysDiffer", "evaluate",
           "evaluate_vectors"]

ARMS = ("s13", "s14", "r", "s12", "count", "equal")  # what `evaluate` passes
REQUIRED = ARMS[:3]  # the arms of the pair values, the only ones `evaluate_vectors` needs
EQUAL = Fraction(1, 2)  # the degree of every source in the arm "equal"
_STOPS = (WaysDiffer, UnusableFit, NotApplicable)  # their messages hold no value


class EvaluationFailed(RuntimeError):
    """An unexpected error; its message is withheld because it could hold a value."""


@dataclass(frozen=True, repr=False)
class Arm:
    """What one degree vector gives on B. `delta` is the mapping of the frozen `ranking.delta`: "auc_or", "auc_d",
    "mean_or", "mean_d" (means over the assignments), "delta_or", "delta_d" (their differences), "Delta" and more."""

    degrees: Mapping  # {source: Fraction or float}, read only
    G: Fraction
    M: Fraction
    delta: Mapping  # read only

    def __repr__(self):
        return "Arm()"


@dataclass(frozen=True, repr=False)
class Result:
    """An ineligible pair has `eligible`, `counts` and nothing else. `steps` and `at_limit` are those of S-14 and stand
    only in what `evaluate` returns."""

    eligible: bool
    counts: Mapping  # {part: (correct statements, wrong statements)}
    arms: Mapping | None = None  # {name: Arm}, exactly the given names, those of REQUIRED first
    accuracies: Mapping | None = None  # {source: Fraction}, of B
    C2: Fraction | None = None
    C4: Fraction | None = None
    D2: Fraction | None = None
    D4: Fraction | None = None
    steps: int | None = None
    at_limit: bool | None = None

    def __repr__(self):
        return f"Result(eligible={self.eligible})"


def _withholding(call):
    """The result of `call`. A stop reason is passed on without its traceback, any other error without its message; a
    lack of memory stays one, bare, so that a caller can tell it from a failure. An `EvaluationFailed` of an inner call
    keeps its own message, which names the type of the first error and holds no value."""
    failure = None
    try:
        return call()
    except MemoryError:  # a lack of memory is no finding
        failure = MemoryError()
    except _STOPS as error:
        failure = type(error)(str(error))
    except EvaluationFailed as error:  # of an inner call
        failure = EvaluationFailed(str(error))
    except Exception as error:
        failure = EvaluationFailed(f"the evaluation failed ({type(error).__name__}); its message is withheld")
    raise failure  # outside the handler: no context, no frames with values


def _check_ways(ways: str) -> None:
    if ways not in arms.WAYS:
        raise ValueError(f"unknown ways {ways!r}")


# ------------------------------------------------------------------------------------------------ from the degrees on
def _opened(degrees) -> arms.Degrees:
    """Degrees (an `arms.Degrees` or {source: number}) under the origin "synthetic", the only place where this happens.

    The frozen `evaluate_given_many` refuses the origin "learned"; that lock belongs to the sealed study of v0.7. Here
    the comparison of learned degrees with truth is the purpose."""
    values = degrees.values if isinstance(degrees, arms.Degrees) else degrees
    return arms.synthetic(dict(values))


def _compute(pair, vectors: dict, ways: str, direct_mean: bool) -> Result:
    names = (*REQUIRED, *(name for name in vectors if name not in REQUIRED))
    opened = {name: _opened(vectors[name]) for name in names}
    given = pairs.evaluate_given_many(pair, opened, ways=ways, direct_mean=direct_mean)
    counts = MappingProxyType(dict(given[REQUIRED[0]].counts))
    if not given[REQUIRED[0]].eligible:
        return Result(False, counts)
    of = {arm: Arm(opened[arm].values, v.G, v.M, MappingProxyType(dict(v.delta))) for arm, v in given.items()}
    accuracies = truth.accuracies(pairs._accuracy_world(pair))
    s13, s14, r = of["s13"], of["s14"], of["r"]
    return Result(True, counts, MappingProxyType(of), MappingProxyType(accuracies),
                  C2=pairs._c_value(s13.G, r.G), C4=pairs._c_value(s13.delta["Delta"], r.delta["Delta"]),
                  D2=s14.G - s13.G, D4=s14.delta["Delta"] - s13.delta["Delta"])


def evaluate_vectors(pair, vectors: Mapping, *, ways: str, direct_mean: bool) -> Result:
    """The result of the pair for {name: degrees}: the arms of `REQUIRED` and any further ones under non-empty names,
    all in one call of the frozen evaluation.

    ways="both": the frozen scores, AUCs and, with `direct_mean`, permutation means two ways; a difference raises
    `WaysDiffer`. ways="fast": the fast ways only, `direct_mean` has no effect."""
    _check_ways(ways)
    if not all(isinstance(name, str) and name for name in vectors):
        raise ValueError("the name of an arm must be a non-empty string")
    if not set(REQUIRED) <= set(vectors):
        raise ValueError(f"degrees of the arms {', '.join(REQUIRED)} are required")
    return _withholding(lambda: _compute(pair, vectors, ways, direct_mean))


# ------------------------------------------------------------------------------------------------ the degrees
def _degrees(pair, ways: str, general_s12: bool) -> tuple:
    """({arm: degrees}, S-14 as learned, the degrees of its second way or None). The estimators get A's system input
    alone, and all of them have run before any scoring data is read."""
    first = as_adapted(pair.A.system_input)
    s12 = learn(first, "s12", "both" if general_s12 else "fast")
    s13 = learn(first, "s13", ways)
    s14 = learn(first, "s14", ways)
    second = learn(first, "s14", "fast").values if ways == "both" else None
    vectors = {"s13": s13.values, "s14": s14.values, "r": truth.reliabilities(pair), "s12": s12.values,
               "count": arms.learn(first, "count", "fast").values, "equal": {s: EQUAL for s in first.sources}}
    return vectors, s14, second


def _require_same_of_s14(first: Arm, second: Arm) -> None:
    for name, one, other in (("G", first.G, second.G), ("Delta", first.delta["Delta"], second.delta["Delta"])):
        if one != other:
            raise WaysDiffer(f"{name} of s14")


def evaluate(pair, *, ways: str, direct_mean: bool, general_s12: bool = False) -> Result:
    """The result of the pair with the learned degrees (the module's table says which way learns what).

    With ways="both", besides what `evaluate_vectors` compares: the two ways of S-13 and of S-14, and G and Delta of the
    degrees of the second way of S-14 must be exactly those of the first. `general_s12` also learns S-12 by its general
    definition (about 20 s) and belongs to ways="both" alone; no claim depends on S-12."""
    _check_ways(ways)
    if general_s12 and ways != "both":
        raise ValueError('general_s12 belongs to ways="both"')
    vectors, s14, second = _withholding(lambda: _degrees(pair, ways, general_s12))
    result = evaluate_vectors(pair, vectors, ways=ways, direct_mean=direct_mean)
    if not result.eligible:
        return result
    if second is not None:  # the frozen evaluation of these degrees was compared above: the fast ways serve here
        other = evaluate_vectors(pair, {**vectors, "s14": second}, ways="fast", direct_mean=False)
        _require_same_of_s14(result.arms["s14"], other.arms["s14"])
    return replace(result, steps=s14.steps, at_limit=s14.at_limit)
