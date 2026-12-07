"""A30 (PREREG_v0.6 section 3.3, H2; section 3.4; A.8 T4): the equal-degree comparison and its decomposition, descriptive.

Per world and component (and for the world value): dH2 = AUC_L - AUC_E, dH3 = AUC_L - AUC_S, dHet = AUC_S - AUC_E, so that
dH2 = dH3 + dHet exactly (Fractions), per world and for the means over worlds (SDs and quartiles are not expected to add). The S
values come from `confirm.h3` (the exact mean of the 16 permutation AUCs); the L and E values from the truth-free record and the
fold labels. Exactly two two-sided 95% percentile bootstrap intervals (b_[250], b_[9750]) are computed: the WORLD-LEVEL dH2 and
dHet (author, Q2 (a)); none per component (OC, OR and D keep their summary statistics) and none for dH3. They are labelled
descriptive and use the SAME (10000, N) index array as H1's lower bound: the paired arms are carried together with the same
world indices, so a replicate of dH2 is the mean of the resampled dH2 values. The partial sample gets no index array and so no
interval (Q3 (a)). No p-value, no threshold, no decision.

If F6 (the check of the S arm) failed, the S-dependent quantities are not kept at all (Q1 (a)): `world_h2_without_s` builds worlds
that hold dH2 = L - E only, so `analyze` has no dH3, no dHet, no identity and no dHet interval to publish.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from audit.v06.confirm import bootstrap as BOOT
from audit.v06.confirm import summary as SUMMARY
from audit.v06.confirm import values as V
from audit.v06.groups import GROUPS

__all__ = ["H2Result", "IdentityBroken", "WorldH2", "analyze", "decomposition", "e_world_values", "interval_of", "summarize", "world_h2",
           "world_h2_without_s"]

QUANTITIES = ("H2", "H3", "Het")
INTERVAL_QUANTITIES = ("H2", "Het")  # the two world-level intervals (Q2 (a))
LEVELS = ("macro",) + GROUPS


class IdentityBroken(ArithmeticError):
    """The identity dH2 = dH3 + dHet does not hold: a mathematical-implementation invariant (section 4, outcome 1; U6 fail-fast).
    `level` is the level ("macro", "OC", "OR", "D") where it broke, or None where it is not known (the decomposition of one triple)."""

    def __init__(self, message: str, level: str | None = None):
        super().__init__(message)
        self.level = level


def decomposition(auc_l, auc_s, auc_e) -> dict:
    """{"H2", "H3", "Het"} of one AUC triple (Fractions or None); the identity dH2 = dH3 + dHet is asserted exactly
    (IdentityBroken otherwise)."""
    if any(v is None for v in (auc_l, auc_s, auc_e)):
        return {"H2": None, "H3": None, "Het": None}
    out = {"H2": Fraction(auc_l) - Fraction(auc_e), "H3": Fraction(auc_l) - Fraction(auc_s), "Het": Fraction(auc_s) - Fraction(auc_e)}
    if out["H2"] != out["H3"] + out["Het"]:
        raise IdentityBroken("the identity dH2 = dH3 + dHet does not hold")
    return out


def e_world_values(record, labels_by_fold) -> tuple:
    """(M_w(E), {group: the world's component AUC of E}) from the record's E arm and the fold labels."""
    comps = [V.component_aucs(fr.scores["E"], fr.groups, labels) for fr, labels in zip(record.folds, labels_by_fold)]
    return V.world_value(V.fold_macro(c) for c in comps), V.world_components(comps)


@dataclass(frozen=True)
class WorldH2:
    values: dict  # level ("macro" | "OC" | "OR" | "D") -> {"H2", "H3", "Het"} Fractions


@dataclass(frozen=True)
class H2Result:
    worlds: tuple  # WorldH2 per eligible world, in selection order
    summaries: dict  # level -> quantity -> Summary (only "H2" if the S-dependent quantities were withheld)
    mean_identity: dict | None  # level -> True iff mean dH2 == mean dH3 + mean dHet (exactly); None if withheld (F6 failed)
    intervals: dict | None  # {"H2": (lo, hi), "Het": (lo, hi)} at the world level ("Het" absent if withheld); None if not computed
    n: int


def world_h2(h3: "object", m_e, comp_e: dict) -> WorldH2:
    """The decomposition of one world from its H3 values (`confirm.h3.WorldH3`) and E's world value and component AUCs."""
    values = {}
    for level, triple in (("macro", (h3.m_l, h3.m_s, m_e)),) + tuple((g, (h3.comp_l[g], h3.comp_s[g], comp_e[g])) for g in GROUPS):
        try:
            d = decomposition(*triple)
        except IdentityBroken as exc:
            raise IdentityBroken(str(exc), level) from exc
        if d["H2"] is not None and d["H2"] != d["H3"] + d["Het"]:  # the world's own check, whatever `decomposition` returned
            raise IdentityBroken("the identity dH2 = dH3 + dHet does not hold", level)
        values[level] = d
    return WorldH2(values)


def world_h2_without_s(m_l, comp_l: dict, m_e, comp_e: dict) -> WorldH2:
    """The world's dH2 = AUC_L - AUC_E only (world value and components), for a run whose F6 check failed: nothing that depends on
    the S arm is kept."""
    values = {"macro": {"H2": Fraction(m_l) - Fraction(m_e)}}
    for g in GROUPS:
        values[g] = {"H2": None if comp_l[g] is None or comp_e[g] is None else Fraction(comp_l[g]) - Fraction(comp_e[g])}
    return WorldH2(values)


def _quantities(worlds) -> tuple:
    """The quantities the worlds hold: all three, or dH2 alone when the S-dependent ones were withheld."""
    held = {tuple(w.values["macro"]) for w in worlds}
    return QUANTITIES if not held or held == {QUANTITIES} else ("H2",)


def summarize(worlds) -> tuple:
    """(summaries, mean_identity) over the worlds; the identity is None when only dH2 is held."""
    worlds = list(worlds)
    quantities = _quantities(worlds)
    summaries, identity = {}, {}
    for level in LEVELS:
        summaries[level] = {q: SUMMARY.summarize([w.values[level][q] for w in worlds]) for q in quantities}
        if quantities != QUANTITIES:
            identity[level] = None
        elif worlds:
            means = {q: summaries[level][q].mean for q in QUANTITIES}
            identity[level] = means["H2"] == means["H3"] + means["Het"]
        else:
            identity[level] = None
    return summaries, (None if quantities != QUANTITIES else identity)


def interval_of(values, index) -> tuple:
    """The two-sided 95% percentile interval (b_[250], b_[9750]) of the replicate means of `values` under `index`."""
    return BOOT.interval(values, index)


def analyze(worlds_h2, index=None) -> H2Result:
    """The H2 result over the eligible worlds. `index`: the (10000, N) bootstrap resample array (the one of H1's lower bound), or
    None to compute no interval (the partial sample). Exactly two intervals, world level: dH2 and dHet (dH2 alone if withheld)."""
    worlds = tuple(worlds_h2)
    summaries, identity = summarize(worlds)
    intervals = None
    if index is not None and worlds:
        intervals = {q: interval_of([w.values["macro"][q] for w in worlds], index)
                     for q in INTERVAL_QUANTITIES if q in worlds[0].values["macro"]}
    return H2Result(worlds, summaries, identity, intervals, len(worlds))
