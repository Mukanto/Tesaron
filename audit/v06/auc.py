"""Tie-aware ranking AUC and the equal-weight macro-AUC (PLAN D2.2, "The measure").

Pure functions, no I/O. This module is NOT imported by any development-runner module: before the freeze no AUC of a real
arm is computed or shown (PLAN section 7, redaction boundary). The tests use only hand-made toy lists.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from fractions import Fraction

__all__ = ["macro_auc", "tie_aware_auc"]


def tie_aware_auc(scores_correct, scores_wrong) -> Fraction | None:
    """P(correct > wrong) + 1/2 P(correct = wrong) over the pairs (Mann-Whitney U / (n_c n_w)), exact; None if a side is
    empty."""
    correct, wrong = list(scores_correct), sorted(scores_wrong)
    if not correct or not wrong:
        return None
    twice_u = 0
    for x in correct:
        below = bisect_left(wrong, x)
        equal = bisect_right(wrong, x) - below
        twice_u += 2 * below + equal
    return Fraction(twice_u, 2 * len(correct) * len(wrong))


def macro_auc(components: dict) -> Fraction | None:
    """(AUC_OC + AUC_OR + AUC_D) / 3; None if a component is missing or undefined (the weights are never renormalized)."""
    values = [components.get(g) for g in ("OC", "OR", "D")]
    if any(v is None for v in values):
        return None
    return sum((Fraction(v) for v in values), Fraction(0)) / 3
