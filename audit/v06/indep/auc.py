"""F5 (PREREG_v0.6 section 6.1): tie-aware AUCs, fold macro-AUCs, world values and the t statistic, written again with exact
integer counts.

For one component of one evaluation fold: wins = the (correct, wrong) pairs with the correct score strictly above the wrong one,
ties = the pairs with equal scores, AUC = (2 wins + ties) / (2 n_correct n_wrong), by a double loop over the pairs. The fold
macro-AUC is the sum of the three component AUCs divided by 3, the world value the sum of the four fold macros divided by 4, all
as exact fractions; an undefined component (an empty side) makes the macro undefined and is never replaced by 0.50. t is
computed from exact fractions: mean, the sample variance, and t^2 = N (mean - 1/2)^2 / variance, t the square root with the sign
of the mean difference; a zero variance is decided exactly (the three degenerate cases of section 3.2).
"""

from __future__ import annotations

import math
from fractions import Fraction

__all__ = ["GROUPS", "auc", "component_aucs", "macro", "pair_counts", "t_statistic", "world_components", "world_value"]

GROUPS = ("OC", "OR", "D")


def pair_counts(correct, wrong) -> tuple:
    """(wins, ties, pairs) over all (correct, wrong) pairs."""
    wins = ties = 0
    for c in correct:
        for w in wrong:
            if c > w:
                wins += 1
            elif c == w:
                ties += 1
    return wins, ties, len(correct) * len(wrong)


def auc(correct, wrong):
    """The tie-aware AUC as a Fraction, or None if a side is empty."""
    wins, ties, pairs = pair_counts(correct, wrong)
    return None if pairs == 0 else Fraction(2 * wins + ties, 2 * pairs)


def component_aucs(scores: dict, groups: dict, labels: dict) -> dict:
    """{group: AUC or None} of one evaluation fold. The three dicts share their keys (the universe)."""
    out = {}
    for g in GROUPS:
        correct = [scores[k] for k in sorted(groups) if groups[k] == g and labels[k]]
        wrong = [scores[k] for k in sorted(groups) if groups[k] == g and not labels[k]]
        out[g] = auc(correct, wrong)
    return out


def macro(components: dict):
    """(AUC_OC + AUC_OR + AUC_D) / 3, or None if a component is undefined."""
    values = [components[g] for g in GROUPS]
    return None if any(v is None for v in values) else (values[0] + values[1] + values[2]) / 3


def world_value(fold_macros) -> Fraction:
    """The mean of exactly four fold macro-AUCs."""
    fold_macros = list(fold_macros)
    if len(fold_macros) != 4 or any(m is None for m in fold_macros):
        raise ValueError("a world value needs four defined fold values")
    return sum(fold_macros, Fraction(0)) / 4


def world_components(fold_components) -> dict:
    """{group: the mean over the four folds of that component's AUC} (None if a fold's component is undefined)."""
    fold_components = list(fold_components)
    if len(fold_components) != 4:
        raise ValueError("a world has four evaluation folds")
    out = {}
    for g in GROUPS:
        vals = [fc[g] for fc in fold_components]
        out[g] = None if any(v is None for v in vals) else sum(vals, Fraction(0)) / 4
    return out


def t_statistic(values, reference=Fraction(1, 2)) -> dict:
    """{"n", "mean", "variance", "t", "degenerate"}: t is a float, +inf or -inf for zero variance with a mean away from the
    reference, and 0.0 for zero variance with the mean at the reference."""
    values = [Fraction(v) for v in values]
    n = len(values)
    if n < 2:
        raise ValueError("a t statistic needs at least two values")
    mean = sum(values, Fraction(0)) / n
    variance = sum(((v - mean) ** 2 for v in values), Fraction(0)) / (n - 1)
    diff = mean - reference
    if variance == 0:
        t = 0.0 if diff == 0 else math.copysign(math.inf, float(diff))
        return {"n": n, "mean": mean, "variance": variance, "t": t, "degenerate": True}
    t = math.sqrt(float(n * diff * diff / variance))
    return {"n": n, "mean": mean, "variance": variance, "t": t if diff >= 0 else -t, "degenerate": False}
