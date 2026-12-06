"""A23 (PREREG_v0.6 section 3.2, 4): the mirror identity, an implementation-correctness check with no rejection criterion.

With every score s replaced by 1 - s (exactly, as a Fraction) within each component, the tie-aware AUC of each component of each
evaluation fold of each world is 1 - AUC, so are the fold macro-AUC and the world value, and the one-sample statistic of the
reversed world values is the negative of the original (+inf <-> -inf, 0 <-> 0 in the zero-variance cases). `check` recomputes
the reversed quantities and compares them; the independent version of the same arithmetic is `audit.v06.indep.mirror` (F7).

Statuses: PASS, FAIL (a broken identity: an invalid run) and NOT_EVALUABLE (zero worlds; not a failure). With `with_t=False`
(the partial-sample variant of section 4, outcome 2) only the AUC identities are checked and no t-statistic is computed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

from audit.v06.confirm import values as V
from audit.v06.confirm.h1 import statistic
from audit.v06.groups import GROUPS

__all__ = ["FAIL", "MirrorResult", "NOT_EVALUABLE", "PASS", "check", "reverse_scores"]

PASS, FAIL, NOT_EVALUABLE = "PASS", "FAIL", "NOT_EVALUABLE"


@dataclass(frozen=True)
class MirrorResult:
    status: str
    problems: tuple = ()
    rev_values: tuple = field(default=())  # the reversed world values (for F7), one per world with defined folds


def reverse_scores(scores: dict) -> dict:
    """1 - s for every claim, exactly."""
    return {c: 1 - Fraction(s) for c, s in scores.items()}


def _ok(a, b) -> bool:
    return (a is None and b is None) or (a is not None and b is not None and b == 1 - a)


def check(worlds, with_t: bool = True) -> MirrorResult:
    """`worlds`: one entry per world, a list of four (scores, groups, labels) triples (the learned arm's final scores, the groups
    and the labels of each evaluation fold). See the module docstring."""
    worlds = [list(w) for w in worlds]
    if not worlds:
        return MirrorResult(NOT_EVALUABLE)
    problems = []
    values, rev_values = [], []
    for w, folds in enumerate(worlds):
        macros, rev_macros = [], []
        for f, (scores, groups, labels) in enumerate(folds):
            a = V.component_aucs(scores, groups, labels)
            b = V.component_aucs(reverse_scores(scores), groups, labels)
            for g in GROUPS:
                if not _ok(a[g], b[g]):
                    problems.append(f"world {w} fold {f} {g}: the reversed AUC is not 1 - AUC")
            ma, mb = V.fold_macro(a), V.fold_macro(b)
            if not _ok(ma, mb):
                problems.append(f"world {w} fold {f}: the reversed macro-AUC is not 1 - macro-AUC")
            macros.append(ma)
            rev_macros.append(mb)
        if len(macros) == 4 and all(m is not None for m in macros) and all(m is not None for m in rev_macros):
            va, vb = V.world_value(macros), V.world_value(rev_macros)
            if vb != 1 - va:
                problems.append(f"world {w}: the reversed world value is not 1 - world value")
            values.append(va)
            rev_values.append(vb)
    if with_t and len(values) >= 2 and len(values) == len(worlds):
        t, t_rev = statistic(values).t, statistic(rev_values).t
        if t_rev != -t:
            problems.append("the reversed t statistic is not the negative of the original")
    return MirrorResult(FAIL if problems else PASS, tuple(problems), tuple(rev_values))
