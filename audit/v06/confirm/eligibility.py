"""A11 (PREREG_v0.6 section 3.1, D2.4, R1-17): the eligibility of a world.

A world is eligible iff in every one of its evaluation folds each of OC, OR and D holds at least one reference-correct and at
least one reference-wrong claim. Depends only on the universe's groups and the labels; the rule of the frozen
`audit.v06.sealed_eligibility.fold_failures`, applied to all folds.
"""

from __future__ import annotations

__all__ = ["GROUPS", "world_eligible"]

GROUPS = ("OC", "OR", "D")


def world_eligible(groups_by_fold, labels_by_fold) -> tuple:
    """(eligible, failures): failures = [(fold index, component)] that lack a correct or a wrong claim (a component without
    any claim fails). `groups_by_fold`: a list of {claim: group}; `labels_by_fold`: a list of {claim: bool} covering them."""
    groups_by_fold, labels_by_fold = list(groups_by_fold), list(labels_by_fold)
    if len(groups_by_fold) != len(labels_by_fold):
        raise ValueError("one label dict per fold is needed")
    failures = []
    for f, (groups, labels) in enumerate(zip(groups_by_fold, labels_by_fold)):
        if not set(groups) <= set(labels):
            raise ValueError("the labels do not cover the claims of a fold")
        for g in GROUPS:
            flags = {bool(labels[c]) for c, v in groups.items() if v == g}
            if flags != {True, False}:
                failures.append((f, g))
    return not failures, failures
