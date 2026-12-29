"""Names, tolerances and the form of a result, for both ways. No arithmetic. The start, the stopping rule, the step limit
and the rounding are those of `sharing.common`."""

from __future__ import annotations

from typing import NamedTuple

__all__ = ["CLOSE_PI", "ESTIMATORS", "Fact", "FactError", "Outcome", "Pair"]

ESTIMATORS = ("s14rf", "s14f", "s16f")

CLOSE_PI = 1e-6  # the largest difference of a pi of the two ways


class FactError(ValueError):
    """The class facts of a world do not have the form of the specification."""


class Pair(NamedTuple):
    """One pair of sources that have common atoms."""

    sources: tuple  # two names, sorted
    m: int  # same-atom checks
    h: int  # of those, the ones that hold
    weight: object  # of an agreement: Fraction (s16f with h >= 1), None otherwise


class Fact(NamedTuple):
    """A class fact that stands in at least one check."""

    entity: str
    checks: int
    pi: float  # the probability that the fact is wrong, of the last step


class Outcome(NamedTuple):
    degrees: dict  # {source: Fraction}
    steps: int
    at_limit: bool  # the last allowed step still changed some q by TOLERANCE or more
    pairs: tuple  # of Pair, sorted by the source names
    anchor: object  # s16f: {source: Fraction}, the q^RF this way computed; None otherwise
    facts: tuple  # of Fact, sorted by the entity
    q: dict  # {parameter: float}, unrounded, the class facts included
