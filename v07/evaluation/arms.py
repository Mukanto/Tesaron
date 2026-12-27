"""Degree vectors with their origin (design sections 2, 6 and 7).

An origin says where the numbers come from: "learned" (by an estimator from one world's system input), "reliability"
(handed in by the caller as the reference vector), "structure" (report counts), "equal" (the median of learned degrees)
or "synthetic" (invented). Learning takes the system input of A and nothing else.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
from types import MappingProxyType

from worldgen import adapter
from worldgen import serialize as ser

from evaluation import as_adapted
from evaluation import degrees as estimator

__all__ = ["ORIGINS", "WAYS", "Degrees", "WaysDiffer", "equal", "learn", "of_reliability", "reassigned", "synthetic"]

ORIGINS = ("learned", "reliability", "structure", "equal", "synthetic")
WAYS = ("both", "fast")


class WaysDiffer(RuntimeError):
    """Two ways of computing the same quantity disagree. The message names the quantity and holds no value."""


class Degrees:
    """{source name: Fraction or float} and the origin of the numbers. It cannot be changed."""

    __slots__ = ("_values", "_origin")

    def __init__(self, values, origin: str):
        if origin not in ORIGINS:
            raise ValueError(f"unknown origin {origin!r}")
        copy = {s: values[s] for s in sorted(values)}
        for value in copy.values():
            if not isinstance(value, (float, Fraction)) or not 0 < value <= 1:
                raise ValueError("a degree must be a float or a Fraction in (0, 1]")
        object.__setattr__(self, "_values", MappingProxyType(copy))
        object.__setattr__(self, "_origin", origin)

    def __setattr__(self, name, value):
        raise AttributeError("Degrees cannot be changed")

    def __delattr__(self, name):
        raise AttributeError("Degrees cannot be changed")

    @property
    def values(self):
        return self._values

    @property
    def origin(self) -> str:
        return self._origin

    def numbers(self) -> dict:
        """{source: float}: the degrees as the scorer receives them."""
        return {s: estimator.system_number(v) for s, v in self._values.items()}

    def __eq__(self, other):
        if not isinstance(other, Degrees):
            return NotImplemented
        return self._origin == other._origin and dict(self._values) == dict(other._values)

    def __hash__(self):
        return hash((self._origin, tuple(self._values.items())))

    def __repr__(self):
        return f"Degrees(origin={self._origin!r}, sources={len(self._values)})"


def _fast_way(adapted, arm: str) -> dict:
    """The local calculation where it covers the world, else the piece-by-piece one (the second gate theory and the
    theory of the first draft, which the local calculation refuses)."""
    try:
        return estimator.exact_degrees(adapted, arm, "local")
    except ValueError:
        return estimator.exact_degrees(adapted, arm, "topicwise")


def learn(system_input_A, arm: str, ways: str) -> Degrees:
    """The degrees of an arm from the system input of A (or the adapted form made from it).

    "rules", "no_rules" and "no_class" are learned; with ways="both" the general and the local calculation are compared,
    with ways="fast" only the local one runs. "count" has the origin "structure", "equal" the origin "equal"."""
    if ways not in WAYS:
        raise ValueError(f"unknown ways {ways!r}")
    if arm == "count":
        return _count(system_input_A)
    adapted = as_adapted(system_input_A)
    if arm == "equal":
        return equal(learn(adapted, "rules", ways))
    if arm not in estimator.LEARNED_ARMS:
        raise ValueError(f"unknown arm {arm!r}")
    values = _fast_way(adapted, arm)
    if ways == "both" and estimator.exact_degrees(adapted, arm, "general") != values:
        raise WaysDiffer(f"the degrees of the arm {arm!r}")
    return Degrees(values, "learned")


def _count(system_input_A) -> Degrees:
    """n / (n + 1). From a system input the reports are counted as they stand: no class fit is needed for that."""
    if isinstance(system_input_A, adapter.Adapted):
        return Degrees(estimator.exact_degrees(system_input_A, "count"), "structure")
    n = Counter(ser.source_str(r.source) for r in system_input_A.reports)
    return Degrees({s: Fraction(n[s], n[s] + 1) for s in adapter.SOURCES}, "structure")


def equal(learned: Degrees) -> Degrees:
    """Every source gets the median of the learned degrees, as the equal arm of v0.6."""
    common = estimator.equal_c(learned.numbers())
    return Degrees({s: common for s in learned.values}, "equal")


def of_reliability(values) -> Degrees:
    """The reference vector; the caller hands in the numbers."""
    return Degrees(values, "reliability")


def synthetic(values) -> Degrees:
    return Degrees(values, "synthetic")


def reassigned(degrees: Degrees, order) -> Degrees:
    """The same values on other sources, the origin kept: in sorted name order, source i gets the value that source
    order[i] had."""
    names = tuple(degrees.values)
    order = tuple(order)
    if sorted(order) != list(range(len(names))):
        raise ValueError("`order` must be a permutation of the source positions")
    return Degrees({s: degrees.values[names[k]] for s, k in zip(names, order)}, degrees.origin)
