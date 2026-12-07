"""A32, A33 (PREREG_v0.6 section 3.3): the pooled (cross-component) AUC and the world-level summaries of the other arms.

The pooled AUC of an evaluation fold is the tie-aware AUC of ALL claims of the fold in one set (OC, OR and D together), a "global
ranking" with natural weighting by claim counts, never an equal-component-weight result; the four folds' pooled AUCs are averaged per
world (claims are never pooled across folds) and summarized over worlds (U4). It is the L arm's (the learned system's final scores).
"""

from __future__ import annotations

from fractions import Fraction

from audit.v06.auc import tie_aware_auc
from audit.v06.confirm import summary as SUMMARY

__all__ = ["pooled_auc", "pooled_summary", "world_pooled"]


def pooled_auc(scores: dict, labels: dict):
    """The tie-aware AUC over every claim of one fold (None if a class is empty)."""
    claims = sorted(scores)
    return tie_aware_auc([scores[c] for c in claims if labels[c]], [scores[c] for c in claims if not labels[c]])


def world_pooled(folds_scores, folds_labels):
    """The mean of the four folds' pooled AUCs (None if a fold's is undefined)."""
    values = [pooled_auc(s, l) for s, l in zip(folds_scores, folds_labels)]
    if len(values) != 4:
        raise ValueError("a world has four evaluation folds")
    return None if any(v is None for v in values) else sum((Fraction(v) for v in values), Fraction(0)) / 4


def pooled_summary(world_values) -> dict:
    """{"summary": U4 summary over the worlds with a defined value, "n_undefined": number of worlds without one}."""
    values = list(world_values)
    defined = [v for v in values if v is not None]
    return {"summary": SUMMARY.summarize(defined), "n_undefined": len(values) - len(defined)}
