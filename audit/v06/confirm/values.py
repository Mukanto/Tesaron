"""A20 and A21 (PREREG_v0.6 section 3.1): component AUCs, fold macro-AUCs and world values, in exact arithmetic.

Scores of an arm and the labels of the evaluation fold give, per component OC, OR and D, the tie-aware AUC (`audit.v06.auc`, exact
Fractions); the fold value is their equal-weight mean (None if a component is undefined, never replaced by 0.50); the world value
M_w is the exact mean of the four fold values; a world's component AUC is the exact mean of that component over the four folds.
No label is read here: labels come in as an argument.
"""

from __future__ import annotations

from fractions import Fraction

from audit.v06.auc import macro_auc, tie_aware_auc
from audit.v06.groups import GROUPS

__all__ = ["component_aucs", "fold_macro", "world_components", "world_value"]


def component_aucs(scores: dict, groups: dict, labels: dict) -> dict:
    """{group: Fraction or None}: the tie-aware AUC of each component of one evaluation fold (None for an empty side)."""
    out = {}
    for g in GROUPS:
        correct = [scores[c] for c in sorted(groups) if groups[c] == g and labels[c]]
        wrong = [scores[c] for c in sorted(groups) if groups[c] == g and not labels[c]]
        out[g] = tie_aware_auc(correct, wrong)
    return out


def fold_macro(components: dict):
    """(AUC_OC + AUC_OR + AUC_D) / 3, or None if a component is undefined."""
    return macro_auc(components)


def world_value(fold_macros) -> Fraction:
    """M_w: the exact mean of four fold macro-AUCs; refuses a missing value or a number of folds other than four."""
    fold_macros = list(fold_macros)
    if len(fold_macros) != 4:
        raise ValueError("a world value needs the values of exactly four evaluation folds")
    if any(m is None for m in fold_macros):
        raise ValueError("a fold value is missing")
    return sum((Fraction(m) for m in fold_macros), Fraction(0)) / 4


def world_components(fold_components) -> dict:
    """{group: the exact mean over the four folds of that component's AUC}; None if a fold's component is undefined."""
    fold_components = list(fold_components)
    if len(fold_components) != 4:
        raise ValueError("a world has four evaluation folds")
    out = {}
    for g in GROUPS:
        vals = [fc[g] for fc in fold_components]
        out[g] = None if any(v is None for v in vals) else sum((Fraction(v) for v in vals), Fraction(0)) / 4
    return out
