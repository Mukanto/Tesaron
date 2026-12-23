"""The sealed label interface of Tesaron v0.6 (PLAN D5, implementation contract item 6): the ONLY place that reads a generated
world's truth.

A `SealedLabels` object is constructed only inside a sealed runner's entry point or worker function (`audit.v06.sealed_eligibility`
and `audit.v06.plasmode.pool`) from the `World` that runner alone holds, and, the third place, by the confirmatory truth module
`audit.v06.confirm.seal` from the world that the run passes to it. Rules: (1) the only API that can reach the raw labels;
(2) development code, world objects passed outward and data structures never carry label columns; (3) its return values live
only in the sealed runner's memory; (4) labels are never logged, serialized, written to disk or put into error messages (every
message here is a constant string); (5) the reads are vectorizable (numpy arrays).

A claim (channel, atom) is correct iff (channel POS and the atom is true) or (channel NEG and the atom is false), by `World.truth`.
A report is wrong iff its (polarity, atom) claim is not correct. T_u of a class atom is the truth of that atom.

The development runner (`audit.v06.dev_runner`) imports neither this module nor any plasmode module (tests/test_v06_boundary.py).
"""

from __future__ import annotations

import numpy as np

from tesaron.enums import Channel

__all__ = ["SealedLabels"]


class SealedLabels:
    """Truth access of one world, held only inside a sealed runner."""

    __slots__ = ("_world",)

    def __init__(self, world):
        self._world = world

    def _truth_values(self, atoms) -> np.ndarray:
        """bool array of W(atom) for each atom: the single read of the truth in v0.6."""
        truth = self._world.truth
        return np.fromiter((bool(truth(a)) for a in atoms), dtype=bool, count=len(atoms))

    def claim_labels(self, claims) -> dict:
        """{claim: correct?}: (POS, a) is correct iff a is true, (NEG, a) iff a is false."""
        claims = list(claims)
        flags = self.claim_correct_array(claims)
        return {c: bool(f) for c, f in zip(claims, flags)}

    def claim_correct_array(self, claims) -> np.ndarray:
        """bool array: is claim k correct?"""
        claims = list(claims)
        true = self._truth_values([c[1] for c in claims])
        pos = np.fromiter((c[0] is Channel.POS for c in claims), dtype=bool, count=len(claims))
        return np.where(pos, true, ~true)

    def class_truth(self, atoms) -> np.ndarray:
        """bool array T_u: the truth of each class atom (the atoms are given in the caller's order)."""
        return self._truth_values(list(atoms))

    def report_wrong(self, reports) -> np.ndarray:
        """bool array: is report k wrong, i.e. is its (polarity, atom) claim not correct?"""
        reports = list(reports)
        return ~self.claim_correct_array([(r.polarity, r.atom) for r in reports])

    def __repr__(self) -> str:
        return "SealedLabels()"

    def __reduce__(self):
        raise TypeError("a label interface is never serialized")
