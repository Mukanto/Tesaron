"""The source degrees of one world from the system input of A: estimator "s14rf", "s14f" or "s16f".

| ways    | result                                                                                              |
|---------|-----------------------------------------------------------------------------------------------------|
| "first" | the recorded way                                                                                    |
| "fast"  | the second way                                                                                      |
| "both"  | the first; raises `WaysDiffer` if the checks, m and h, the exact weights or the facts are not the   |
|         | same, a degree or an anchor differs by more than 1e-8, or a pi differs by more than 1e-6            |

The two ways may differ in the number of steps and in `at_limit` (rounding at the threshold). As in `sharing.learn`, the
rounded anchors are compared first, and the second way computes its weights from the first way's anchor.

An input whose class fit is unusable is refused before anything is computed.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from counting import checks
from counting.learn import CLOSE, WAYS, UnusableFit, WaysDiffer  # noqa: E402

from evaluation import as_adapted  # noqa: E402  (path set up by locate)

from facts import common, first, second

__all__ = ["CLOSE", "ESTIMATORS", "Learned", "UnusableFit", "WAYS", "WaysDiffer", "learn"]

ESTIMATORS = common.ESTIMATORS


@dataclass(frozen=True)
class Learned:
    """Degrees, the estimator that made them and what it did with the source pairs and the class facts. It cannot be
    changed."""

    estimator: str
    degrees: Mapping  # {source: Fraction rounded to 1e-9}, read only
    steps: int  # of the last iteration (not of the anchor)
    at_limit: bool
    pairs: tuple  # of common.Pair: every pair of sources with common atoms
    anchor: Mapping | None  # s16f: {source: Fraction}, read only; None otherwise
    facts: tuple  # of common.Fact: every class fact that stands in a check


def _differ(one: Mapping, other: Mapping) -> bool:
    return set(one) != set(other) or any(abs(one[s] - other[s]) > CLOSE for s in one)


def _compare(estimator: str, one: common.Outcome, other: common.Outcome) -> None:
    def of_pairs(outcome, field):
        return [(p.sources, getattr(p, field)) for p in outcome.pairs]

    if (one.anchor is None) != (other.anchor is None) or (one.anchor is not None and _differ(one.anchor, other.anchor)):
        raise WaysDiffer(f"the anchor of {estimator}")
    for field in ("m", "h"):
        if of_pairs(one, field) != of_pairs(other, field):
            raise WaysDiffer(f"{field} of the source pairs")
    if of_pairs(one, "weight") != of_pairs(other, "weight"):
        raise WaysDiffer(f"the weights of {estimator}")
    if [(f.entity, f.checks) for f in one.facts] != [(f.entity, f.checks) for f in other.facts]:
        raise WaysDiffer("the class facts")
    if _differ(one.degrees, other.degrees):
        raise WaysDiffer(f"the degrees of {estimator}")
    if not all(abs(a.pi - b.pi) <= common.CLOSE_PI for a, b in zip(one.facts, other.facts)):
        raise WaysDiffer(f"a pi of {estimator}")


def learn(system_input_A, estimator: str, ways: str) -> Learned:
    """The degrees of `estimator` from the system input of A (or the adapted form made from it alone)."""
    if estimator not in ESTIMATORS:
        raise ValueError(f"unknown estimator {estimator!r}")
    if ways not in WAYS:
        raise ValueError(f"unknown ways {ways!r}")
    adapted = as_adapted(system_input_A)
    if not adapted.fit.usable:
        raise UnusableFit("the class fit of A is not usable")
    if ways == "fast":
        outcome = second.run(adapted, estimator)
    else:
        outcome = first.run(adapted, estimator)
        if ways == "both":
            if not checks.same_checks(checks.by_truth_table(adapted), checks.by_scan(adapted)):
                raise WaysDiffer("the checks of the world")
            _compare(estimator, outcome, second.run(adapted, estimator, anchor=outcome.anchor))

    def frozen(vector):
        return MappingProxyType({s: vector[s] for s in sorted(vector)})

    return Learned(estimator, frozen(outcome.degrees), outcome.steps, outcome.at_limit, outcome.pairs,
                   None if outcome.anchor is None else frozen(outcome.anchor), outcome.facts)
