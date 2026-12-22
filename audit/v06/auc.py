"""Tie-aware ranking AUC and the equal-weight macro-AUC (PLAN D2.2, "The measure").

Pure functions, no I/O. This module is NOT imported by any development-runner module: before the freeze no AUC of a real
arm is computed or shown (PLAN section 7, redaction boundary). The tests use only hand-made toy lists.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from fractions import Fraction

__all__ = ["macro_auc", "pair_counts", "tie_aware_auc"]


def pair_counts(scores_correct, scores_wrong) -> tuple:
    """(n_correct, n_wrong, wins, ties): THE comparison loop of the tie-aware AUC (the only one; `tie_aware_auc` is built on it). `wins` is the
    number of pairs (correct, wrong) whose correct score is strictly higher, `ties` the number with equal scores; the integers are exact."""
    correct, wrong = list(scores_correct), sorted(scores_wrong)
    wins = ties = 0
    for x in correct:
        below = bisect_left(wrong, x)
        wins += below
        ties += bisect_right(wrong, x) - below
    return len(correct), len(wrong), wins, ties


def tie_aware_auc(scores_correct, scores_wrong) -> Fraction | None:
    """P(correct > wrong) + 1/2 P(correct = wrong) over the pairs (Mann-Whitney U / (n_c n_w)), exact; None if a side is
    empty."""
    n_correct, n_wrong, wins, ties = pair_counts(scores_correct, scores_wrong)
    if not n_correct or not n_wrong:
        return None
    return Fraction(2 * wins + ties, 2 * n_correct * n_wrong)


def macro_auc(components: dict) -> Fraction | None:
    """(AUC_OC + AUC_OR + AUC_D) / 3; None if a component is missing or undefined (the weights are never renormalized)."""
    values = [components.get(g) for g in ("OC", "OR", "D")]
    if any(v is None for v in values):
        return None
    return sum((Fraction(v) for v in values), Fraction(0)) / 3
