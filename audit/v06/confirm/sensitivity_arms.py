"""A31 (PREREG_v0.6 section 3.3, T5; A.8 T5): the complementary descriptive sensitivity arms E_min and E_max.

For each world and each transition r (an evaluation pass f with its training folds -f), D_{w,r} are the eight L-arm training
estimates that enter the construction of arm E's common median value (`FoldArms.estimates`). c^min_{w,r} = min(D_{w,r}) and
c^max_{w,r} = max(D_{w,r}) are taken separately per world and per transition, never pooled across transitions or worlds. In E_min every
source of that transition gets c^min as the common degree, in E_max c^max. The universe, the claims, the reference labels, the scoring
and the AUC definitions are those of the baseline analysis (the claim set is asserted equal). M_w(E_min), M_w(E_max), and with them
dH2 = M_w(L) - M_w(E_*) and dHeterogeneity = M_w(S) - M_w(E_*), use the existing definitions and contrast directions. The baseline E arm
is unchanged. c^min <= c <= c^max is checked; no ordering of M_w(E_min), M_w(E), M_w(E_max) or of their AUCs is assumed or asserted.

Descriptive only: no p-value, no interval, no threshold, no decision; nothing in the verdict, in H1 or in any other block reads these
results (they are returned to nobody but the report's own section).
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from audit.v06.confirm import summary as SUMMARY
from audit.v06.confirm import values as V
from audit.v06.universe import evaluate_pass

__all__ = ["ARMS", "SensitivityResult", "WorldSensitivity", "analyze", "common_support", "evaluate_world", "extremes"]

ARMS = ("E_min", "E_max")


def extremes(estimates_by_pass) -> list:
    """[(c_min, c_max)] per transition: the minimum and the maximum of that transition's own eight estimates (never of another
    transition's)."""
    out = []
    for estimates in estimates_by_pass:
        estimates = list(estimates)
        if not estimates:
            raise ValueError("a transition without estimates")
        out.append((min(estimates), max(estimates)))
    return out


def common_support(value: float, sources) -> dict:
    """Every source at the one common degree `value`."""
    return {s: value for s in sources}


@dataclass(frozen=True)
class WorldSensitivity:
    c_min: tuple  # per transition (fold)
    c_max: tuple
    m: dict  # arm -> M_w(E_*) (Fraction)
    delta_h2: dict  # arm -> M_w(L) - M_w(E_*)
    delta_het: dict | None  # arm -> M_w(S) - M_w(E_*); None if the S arm is not available (F6 failed)


def evaluate_world(record, labels_by_fold, m_l, m_s=None) -> WorldSensitivity:
    """E_min and E_max of one world: `record` the truth-free world record, `labels_by_fold` the fold labels, `m_l` and `m_s` the
    world values of L and S (`m_s` None if the S arm was withheld)."""
    inp = record.inputs
    ext = extremes([fr.arms.estimates for fr in record.folds])
    fold_macros = {arm: [] for arm in ARMS}
    for fr, labels, (c_min, c_max) in zip(record.folds, labels_by_fold, ext):
        if not c_min <= fr.arms.c <= c_max:
            raise ValueError("the common degree of the baseline E arm is outside [c_min, c_max]")
        arms = {"E_min": common_support(c_min, inp.sources), "E_max": common_support(c_max, inp.sources)}
        scores = evaluate_pass(inp.class_units, fr.eval_reports, arms, inp.rules, inp.vocab)
        for arm in ARMS:
            if set(scores[arm]) != set(fr.groups):
                raise ValueError("the sensitivity arm has a claim set different from the evaluation universe")
            fold_macros[arm].append(V.fold_macro(V.component_aucs(scores[arm], fr.groups, labels)))
    m = {arm: V.world_value(fold_macros[arm]) for arm in ARMS}
    return WorldSensitivity(tuple(c[0] for c in ext), tuple(c[1] for c in ext), m, {arm: m_l - m[arm] for arm in ARMS},
                            None if m_s is None else {arm: m_s - m[arm] for arm in ARMS})


@dataclass(frozen=True)
class SensitivityResult:
    worlds: tuple
    summaries: dict  # arm -> {"M": Summary, "dH2": Summary, "dHet": Summary | None}
    n_evaluable: int


def analyze(worlds) -> SensitivityResult:
    """The U4 summaries over the evaluable worlds of M_w, dH2 and dHeterogeneity for E_min and E_max, with their number."""
    worlds = tuple(worlds)
    out = {}
    for arm in ARMS:
        out[arm] = {"M": SUMMARY.summarize([w.m[arm] for w in worlds]),
                    "dH2": SUMMARY.summarize([w.delta_h2[arm] for w in worlds]),
                    "dHet": (SUMMARY.summarize([w.delta_het[arm] for w in worlds])
                             if worlds and all(w.delta_het is not None for w in worlds) else None)}
    return SensitivityResult(worlds, out, len(worlds))
