"""Evaluation chain of Tesaron v0.7, part 1: source degrees, statement scores, ranking (design sections 1, 2, 7).

`degrees` learns the source degrees of one world, `scoring` turns degrees into statement scores, `forms` gives every
OR and D statement its closed form and `ranking` compares. Every function reads the system input of a world (or what is
derived from it alone); labels and accuracies come from the caller as plain mappings.

A `world` argument is a system input or the `adapter.Adapted` made from one.
"""

from __future__ import annotations

from worldgen import adapter

__all__ = ["as_adapted", "check_degrees"]


def as_adapted(world) -> adapter.Adapted:
    return world if isinstance(world, adapter.Adapted) else adapter.adapt(world)


def check_degrees(sources, degrees: dict) -> None:
    """Every reporting source has a degree, and every degree is a binary64 number in (0, 1] (the v0.6 condition)."""
    missing = sorted(set(sources) - set(degrees))
    if missing:
        raise ValueError(f"no degree for the sources {missing}")
    for source in sorted(degrees):
        value = degrees[source]
        if not isinstance(value, float):
            raise TypeError(f"the degree of {source!r} must be a float, got {type(value).__name__}")
        if not 0.0 < value <= 1.0:  # also false for NaN
            raise ValueError(f"the degree of {source!r} must lie in (0, 1]")
