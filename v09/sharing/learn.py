"""The source degrees of one world from the system input of A: estimator "s14r", "s15", "s15c", "s16" or "s17".

| ways    | result                                                                                            |
|---------|---------------------------------------------------------------------------------------------------|
| "first" | the recorded way                                                                                  |
| "fast"  | the second way                                                                                    |
| "both"  | the first; raises `WaysDiffer` if the checks, m and h, the pairs left out or the exact S-16       |
|         | weights are not the same, or a degree or an anchor differs by more than 1e-8                      |

The two ways may differ in the number of steps and in `at_limit` (rounding at the threshold), and in the last digits of
the S-17 weights.

The anchor q^R of S-15 and S-16 is the S-14R degree rounded to 1e-9. Each way computes it itself. In "both" the two
rounded anchors are compared source by source (at most 1e-8 apart), and the second way computes the rest (a, P, v) from
the first way's anchor: the pairs left out and the exact weights must be equal, and an anchor at a rounding boundary does
not stop a run. In "fast" the second way uses its own anchor.

An input whose class fit is unusable is refused before anything is computed.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from counting import checks
from counting.learn import CLOSE, WAYS, UnusableFit, WaysDiffer  # noqa: E402

from evaluation import as_adapted  # noqa: E402  (path set up by locate)

from sharing import common, first, second

__all__ = ["CLOSE", "ESTIMATORS", "Learned", "UnusableFit", "WAYS", "WaysDiffer", "learn"]

ESTIMATORS = common.ESTIMATORS


@dataclass(frozen=True)
class Learned:
    """Degrees, the estimator that made them and what it did with every pair of sources. It cannot be changed."""

    estimator: str
    degrees: Mapping  # {source: Fraction rounded to 1e-9}, read only
    steps: int  # of the last iteration (not of the anchor)
    at_limit: bool
    pairs: tuple  # of common.Tally: every pair of sources with common atoms


def _differ(one: Mapping, other: Mapping) -> bool:
    return set(one) != set(other) or any(abs(one[s] - other[s]) > CLOSE for s in one)


def _compare(estimator: str, one: common.Outcome, other: common.Outcome) -> None:
    def facts(outcome, field):
        return [(t.sources, getattr(t, field)) for t in outcome.pairs]

    if (one.anchor is None) != (other.anchor is None) or (one.anchor is not None and _differ(one.anchor, other.anchor)):
        raise WaysDiffer(f"the anchor of {estimator}")
    for field in ("m", "h"):
        if facts(one, field) != facts(other, field):
            raise WaysDiffer(f"{field} of the source pairs")
    if facts(one, "left_out") != facts(other, "left_out"):
        raise WaysDiffer(f"the pairs left out by {estimator}")
    if estimator == "s16" and facts(one, "weight") != facts(other, "weight"):
        raise WaysDiffer("the weights of s16")
    if _differ(one.degrees, other.degrees):
        raise WaysDiffer(f"the degrees of {estimator}")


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
    degrees = MappingProxyType({s: outcome.degrees[s] for s in sorted(outcome.degrees)})
    return Learned(estimator, degrees, outcome.steps, outcome.at_limit, outcome.pairs)
