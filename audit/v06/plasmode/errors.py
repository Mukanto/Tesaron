"""Exceptions of the sealed plasmode. Every message is a constant string: a label, a parameter value or a statistic never
appears in an error message (implementation contract item 6, rule 4)."""

from __future__ import annotations

__all__ = ["PlasmodeError", "WorldIneligible"]


class PlasmodeError(RuntimeError):
    """An invariant of the sealed plasmode failed (the message is a constant)."""


class WorldIneligible(PlasmodeError):
    """A development world's evaluation fold lacks a correct or a wrong claim in OC, OR or D."""
