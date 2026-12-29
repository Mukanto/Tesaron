"""The claim of v0.9 from the pair values of the eligible pairs (PREREG_v0.9, section 4).

The claim holds iff C2 and C4 both pass at 0.04. The test, its critical values and `NoVerdict` are the frozen ones;
every decision is exact.
"""

from __future__ import annotations

from dataclasses import dataclass

import locate  # noqa: F401  (the path to the frozen repository)

from evaluation import verdict as frozen  # noqa: E402

__all__ = ["ALPHA", "Decision", "NoVerdict", "decide"]

NoVerdict = frozen.NoVerdict
ALPHA = 0.04


@dataclass(frozen=True, repr=False)
class Decision:
    c2: frozen.Outcome
    c4: frozen.Outcome
    holds: bool

    def __repr__(self):
        return "Decision()"


def decide(c2, c4) -> Decision:
    """The verdict from the two lists of pair values (`Fraction` or int), one value per eligible pair in each."""
    c2, c4 = list(c2), list(c4)
    if len(c2) != len(c4):
        raise ValueError("C2 and C4 belong to the same pairs: their lengths differ")
    two, four = frozen.test(c2, ALPHA), frozen.test(c4, ALPHA)
    return Decision(two, four, two.passed and four.passed)
