"""F7 (PREREG_v0.6 sections 3.2 and 6.1): the mirror identity by independent arithmetic.

With every score s replaced by 1 - s (exactly, in fractions) the tie-aware AUC of each component of each fold is 1 - AUC, so is
the fold macro, the world value, and t^rev = -t (+inf <-> -inf, 0 <-> 0 for the zero-variance cases). The check recomputes
everything with `audit.v06.indep.auc`.
"""

from __future__ import annotations

from fractions import Fraction

from audit.v06.indep import auc as A

__all__ = ["check_worlds", "reverse"]


def reverse(scores: dict) -> dict:
    return {k: 1 - Fraction(v) for k, v in scores.items()}


def check_worlds(worlds, with_t: bool = True) -> list:
    """`worlds`: [[(scores, groups, labels) for each of the four folds] for each world]. Disagreements as strings (empty = the
    identity holds). With zero worlds nothing is checked (not evaluable, not a failure). With `with_t`, also t^rev = -t over the
    world values (needs at least two worlds)."""
    problems = []
    values, rev_values = [], []
    for w, folds in enumerate(worlds):
        macros, rev_macros = [], []
        comps, rev_comps = [], []
        for f, (scores, groups, labels) in enumerate(folds):
            a = A.component_aucs(scores, groups, labels)
            b = A.component_aucs(reverse(scores), groups, labels)
            for g in A.GROUPS:
                if (a[g] is None) != (b[g] is None) or (a[g] is not None and b[g] != 1 - a[g]):
                    problems.append(f"world {w} fold {f} {g}: the reversed AUC is not 1 - AUC")
            ma, mb = A.macro(a), A.macro(b)
            if (ma is None) != (mb is None) or (ma is not None and mb != 1 - ma):
                problems.append(f"world {w} fold {f}: the reversed macro-AUC is not 1 - macro-AUC")
            comps.append(a)
            rev_comps.append(b)
            macros.append(ma)
            rev_macros.append(mb)
        if all(m is not None for m in macros) and len(macros) == 4:
            va, vb = A.world_value(macros), A.world_value(rev_macros)
            if vb != 1 - va:
                problems.append(f"world {w}: the reversed world value is not 1 - world value")
            values.append(va)
            rev_values.append(vb)
    if with_t and len(values) >= 2:
        ta, tb = A.t_statistic(values), A.t_statistic(rev_values)
        if tb["t"] != -ta["t"]:
            problems.append("the reversed t statistic is not the negative of the original")
    return problems
