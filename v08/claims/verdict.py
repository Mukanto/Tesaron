"""The two claims of v0.8 from the pair values of the eligible pairs (TASARIM_v0.8.md section 2).

The main claim holds iff C2 and C4 both pass at 0.04. The second claim is tested at 0.05 if the main claim holds and at
0.01 otherwise, holds iff D2 and D4 both pass at that level, and never changes the main claim. The test, its critical
values and `NoVerdict` are the frozen ones; every decision is exact.
"""

from __future__ import annotations

from dataclasses import dataclass

import paths  # noqa: F401  (the path to the frozen repository)

from evaluation import verdict as frozen  # noqa: E402

__all__ = ["MAIN_ALPHA", "SECOND_ALPHA_ALONE", "SECOND_ALPHA_IF_MAIN", "Decision", "NoVerdict", "decide"]

NoVerdict = frozen.NoVerdict
MAIN_ALPHA = 0.04
SECOND_ALPHA_IF_MAIN = 0.05
SECOND_ALPHA_ALONE = 0.01


@dataclass(frozen=True, repr=False)
class Decision:
    c2: frozen.Outcome
    c4: frozen.Outcome
    d2: frozen.Outcome
    d4: frozen.Outcome
    main: bool
    second_alpha: float
    second: bool

    def __repr__(self):
        return "Decision()"


def decide(c2, c4, d2, d4) -> Decision:
    """The verdict from the four lists of pair values (`Fraction` or int), one value per eligible pair in each."""
    c2, c4, d2, d4 = list(c2), list(c4), list(d2), list(d4)
    if not len(c2) == len(c4) == len(d2) == len(d4):
        raise ValueError("C2, C4, D2 and D4 belong to the same pairs: their lengths differ")
    two, four = frozen.test(c2, MAIN_ALPHA), frozen.test(c4, MAIN_ALPHA)
    main = two.passed and four.passed
    level = SECOND_ALPHA_IF_MAIN if main else SECOND_ALPHA_ALONE
    g, delta = frozen.test(d2, level), frozen.test(d4, level)
    return Decision(two, four, g, delta, main, level, g.passed and delta.passed)
