"""The source degrees of one world from the system input of A: estimator "s12", "s13" or "s14".

| estimator | "first"                                  | "fast"                     | "both" compares                  |
|-----------|------------------------------------------|----------------------------|----------------------------------|
| s12       | the general definition (frozen)          | `evaluation.arms`, "fast"  | `evaluation.arms`, "both"        |
| s13       | count over the checks of the truth table | from S-12 and the scan     | the checks, then exactly         |
| s14       | formulas over the checks of the truth table| patterns over the scan   | the checks, then within 1e-8     |

"both" returns the degrees of the first way, and for s14 its steps and `at_limit`; the two ways may disagree on
`at_limit` (rounding at the threshold). S-12 by its general definition takes about 20 s for a world of the normal size.

An input whose class fit is unusable is refused before any estimator computes, with the exception of the v0.7 study.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from types import MappingProxyType

from evaluation import arms, as_adapted  # noqa: E402  (path set up by paths)
from evaluation import degrees as estimator_of_s12  # noqa: E402
from evaluation.arms import WaysDiffer  # noqa: E402
from evaluation.pair import UnusableFit  # noqa: E402

from counting import checks, plain, weighted

__all__ = ["CLOSE", "ESTIMATORS", "Learned", "UnusableFit", "WAYS", "WaysDiffer", "learn"]

ESTIMATORS = ("s12", "s13", "s14")
WAYS = ("first", "fast", "both")
CLOSE = Fraction(1, 10 ** 8)  # the largest difference of a degree of the two ways of S-14


@dataclass(frozen=True)
class Learned:
    """Degrees and the estimator that made them. It cannot be changed."""

    estimator: str
    values: Mapping  # {source: Fraction}, read only
    steps: int | None  # of S-14; None for s12 and s13
    at_limit: bool | None  # S-14 ended at its step limit; None for s12 and s13


# each of the three returns (degrees, steps, at_limit)
def _s12(adapted, ways: str) -> tuple:
    if ways == "first":
        return estimator_of_s12.exact_degrees(adapted, "rules", "general"), None, None
    return arms.learn(adapted, "rules", ways).values, None, None


def _same_checks(adapted) -> None:
    if not checks.same_checks(checks.by_truth_table(adapted), checks.by_scan(adapted)):
        raise WaysDiffer("the checks of the world")


def _s13(adapted, ways: str) -> tuple:
    if ways == "fast":
        return plain.from_s12(adapted), None, None
    if ways == "first":
        return plain.from_checks(adapted), None, None
    _same_checks(adapted)
    values = plain.from_checks(adapted)
    if plain.from_s12(adapted) != values:
        raise WaysDiffer("the degrees of s13")
    return values, None, None


def _s14(adapted, ways: str) -> tuple:
    if ways == "fast":
        return weighted.by_patterns(adapted)
    if ways == "first":
        return weighted.by_formula(adapted)
    _same_checks(adapted)
    first = weighted.by_formula(adapted)
    values, other = first.degrees, weighted.by_patterns(adapted).degrees
    if set(other) != set(values) or any(abs(values[s] - other[s]) > CLOSE for s in values):
        raise WaysDiffer("the degrees of s14")
    return first


def learn(system_input_A, estimator: str, ways: str) -> Learned:
    """The degrees of `estimator` from the system input of A (or the adapted form made from it alone)."""
    if estimator not in ESTIMATORS:
        raise ValueError(f"unknown estimator {estimator!r}")
    if ways not in WAYS:
        raise ValueError(f"unknown ways {ways!r}")
    adapted = as_adapted(system_input_A)
    if not adapted.fit.usable:
        raise UnusableFit("the class fit of A is not usable")
    values, steps, at_limit = {"s12": _s12, "s13": _s13, "s14": _s14}[estimator](adapted, ways)
    return Learned(estimator, MappingProxyType({s: values[s] for s in sorted(values)}), steps, at_limit)
