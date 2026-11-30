"""Mutually exclusive claim groups (PLAN D2.3 D). Membership never depends on a score or on an arm.

OC: positive class claims whose class unit in the shared encoding is OBSERVED with mu+ > 0.
OR: relation claims with at least one report of the same atom and polarity in the evaluation fold.
D (Derived / Other): every other claim of the universe.
"""

from __future__ import annotations

from audit.v04.diagnosis import KIND_CLS, kind_of
from tesaron.enums import Channel, EpistemicStatus

__all__ = ["GROUPS", "assign_groups"]

GROUPS = ("OC", "OR", "D")


def assign_groups(universe, class_units: dict, eval_reports) -> dict:
    """{claim: "OC" | "OR" | "D"} for every claim of `universe`; takes no scores."""
    reported = {(r.polarity, r.atom) for r in eval_reports}
    out = {}
    for claim in sorted(universe):
        channel, atom = claim
        if kind_of(atom) == KIND_CLS:
            unit = class_units.get(atom)
            observed = unit is not None and unit.status is EpistemicStatus.OBSERVED and unit.mu_pos.value > 0.0
            out[claim] = "OC" if channel is Channel.POS and observed else "D"
        else:
            out[claim] = "OR" if claim in reported else "D"
    return out
