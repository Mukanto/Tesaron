"""A12 to A15 (PREREG_v0.6 section 3.1): the source degrees of the arms of one evaluation pass.

    L   the S-12 estimator on the training folds (`audit.v06.estimate.learn_support`)
    E   every source at c = the median of L's eight estimates (`equal_c`); E_min and E_max are separate, later arms (A31) and
        never enter this module's E or any H1 quantity
    IN  the in-sample learned arm: S-12 on the evaluation fold's own reports
    TRUE the true reliabilities, only if a truth access supplies them (`true_support_of`); absent otherwise
The shuffled arm S (16 within-pair permutations of L) is added in a later phase and is built from `FoldArms.supports["L"]`.
Every degree must lie in (0, 1]; `audit.v06.universe.evaluate_pass` checks that.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from audit.v06.confirm.access import require_access
from audit.v06.estimate import equal_c, learn_support

__all__ = ["CORE_ARMS", "FoldArms", "TRUE_ARM", "build_fold_arms", "summaries", "true_support_of"]

CORE_ARMS = ("L", "E", "IN")
TRUE_ARM = "TRUE"


@dataclass(frozen=True)
class FoldArms:
    supports: dict  # arm -> {source: float}
    record_L: dict  # the S-12 record of the training folds
    record_IN: dict  # the S-12 record of the evaluation fold itself
    c: float  # the common degree of arm E
    estimates: tuple  # D_{w,r}: L's eight estimates in source order (kept for the sensitivity arms of a later phase)


def _plain_support(values: dict, sources) -> dict:
    out = {}
    for s in sources:
        v = values[s]
        v = getattr(v, "value", v)
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or not 0.0 < v <= 1.0:
            raise ValueError("a true reliability must be a finite number in (0, 1]")
        out[s] = float(v)
    return out


def true_support_of(access, world, sources):
    """A15: the true reliabilities of `world` through the access, or None if the access carries no such reader. Refuses
    (TruthRefused) without a granted TruthAccess, so development and test code never reaches it."""
    access = require_access(access)
    if access.true_support is None:
        return None
    values = access.true_support(world)
    if set(values) != set(sources):
        raise ValueError("the true reliabilities must name exactly the world's sources")
    return _plain_support(values, sources)


def build_fold_arms(train_reports, eval_reports, class_units, rules, vocab, sources, true_support=None) -> FoldArms:
    sources = tuple(sources)
    support_l, record_l = learn_support(train_reports, class_units, rules, vocab, sources)
    c = equal_c(support_l)
    support_in, record_in = learn_support(eval_reports, class_units, rules, vocab, sources)
    supports = {"L": support_l, "E": {s: c for s in sources}, "IN": support_in}
    if true_support is not None:
        supports[TRUE_ARM] = _plain_support(true_support, sources)
    return FoldArms(supports, record_l, record_in, c, tuple(support_l[s] for s in sources))


def summaries(arm: str, folds_scores, folds_groups, folds_correct) -> dict:
    """A32: the world value and the three component AUCs of the arm `arm` (the in-sample or the true-reliability arm, descriptive) of
    ONE world, from its four folds' scores of that arm, groups and correctness flags (exact Fractions; None where a component is undefined):
    {"macro": M_w, "OC": ..., "OR": ..., "D": ...}. Summarized over worlds with `confirm.summary.summarize`."""
    from audit.v06.confirm import values as V

    comps = [V.component_aucs(sc, gr, lab) for sc, gr, lab in zip(folds_scores, folds_groups, folds_correct)]
    macros = [V.fold_macro(c) for c in comps]
    world = V.world_components(comps)
    world["macro"] = None if any(m is None for m in macros) else V.world_value(macros)
    return world
