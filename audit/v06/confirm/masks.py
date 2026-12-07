"""A34, A35, A38 (PREREG_v0.6 section 3.3): the claim masks of the descriptive subset analyses and the AUCs on a subset.

Three masks, each built per world and evaluation fold WITHOUT labels and used unchanged in every arm:
  source-path-sensitive (A34)    s_all1(f) != s_class(f): s_all1 is the score with every source degree at 1 (the class units as
                                 they are), s_class the score from the shared PCM class evidence alone (0 if the claim is in no
                                 closure of the class facts); truth-free, kept separate from the assignment mask.
  assignment-sensitive (A35)     M_A(f) = 1 iff max over the 16 within-pair permutations of the score is greater than the minimum,
                                 compared directly (epsilon = 0); exchanging two sources with the same degree cannot set it. Built ONCE per world-fold from
                                 L's degrees under the S arm's 16 permutations and passed unchanged (the same object) to all five arms.
  safety wall (A38)              the claims whose atom is a target atom of the S-12 closure of the pass's training folds (an atom with at
                                 least one fact of either polarity in that closure; the
                                 training relation reports plus the shared class facts with mu+ >= 0.7, the fixed rules): both
                                 polarities of such an atom are removed from the evaluation universe.
`subset_world` computes, for one world, the component AUCs and the macro of the L, S and E arms (and IN and TRUE where present) on the kept claims (S: the exact
mean of the 16 permutations' AUCs on the subset), the L-S difference, and the counts of the kept claims; an undefined component is
stated as None and never replaced, never dropped from the world, and the weights are never renormalized.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from audit.v06.confirm import summary as SUMMARY
from audit.v06.confirm import values as V
from audit.v06.estimate import s12_closure
from audit.v06.groups import GROUPS
from audit.v06.scores import claim_scores, initial_facts
from audit.v06.universe import evaluate_pass

__all__ = ["ARMS", "EXTRA_ARMS", "FIVE_ARMS", "LEVELS", "SubsetSummary", "WorldSubset", "assignment", "safety_wall", "source_path",
           "subset_summary", "subset_world"]

ARMS = ("L", "S", "E")
EXTRA_ARMS = ("IN", "TRUE")  # the in-sample and true-reliability arms: reported on the A34 and A38 subsets where the access provides them
FIVE_ARMS = ARMS + EXTRA_ARMS
LEVELS = ("macro",) + GROUPS


def source_path(class_units, eval_reports, rules, vocab, sources, universe) -> dict:
    """{claim: True iff s_all1(claim) != s_class(claim)} over `universe` (A34): truth-free, the same for every arm."""
    all1 = evaluate_pass(class_units, eval_reports, {"all1": {s: 1.0 for s in sources}}, rules, vocab)["all1"]
    if set(all1) != set(universe):
        raise ValueError("the all-ones arm has a claim set different from the universe")
    only_class = claim_scores(initial_facts(class_units, vocab), rules, vocab)
    return {c: all1[c] != only_class.get(c, 0.0) for c in universe}


def assignment(perm_scores) -> dict:
    """{claim: True iff max over the permutations of the score > the minimum} (A35, epsilon = 0, a direct comparison). Takes scores
    only: no label is involved."""
    perm_scores = list(perm_scores)
    if not perm_scores:
        raise ValueError("no permutation scores")
    claims = set(perm_scores[0])
    if any(set(sc) != claims for sc in perm_scores):
        raise ValueError("the permutations have different claim sets")
    return {c: max(sc[c] for sc in perm_scores) > min(sc[c] for sc in perm_scores) for c in claims}


def safety_wall(train_reports, class_units, rules, vocab, universe) -> dict:
    """{claim: True iff the claim is kept} (A38): False for both polarities of every atom that has a fact in the S-12 closure of the
    training reports and the class facts with mu+ >= 0.7."""
    exposed = {atom for _, atom in s12_closure(tuple(train_reports), class_units, rules, vocab)}
    return {c: c[1] not in exposed for c in universe}


# ---------------------------------------------------------------------------------------------------- the subset AUCs
def _mean(values):
    values = list(values)
    return None if any(v is None for v in values) else sum(values, Fraction(0)) / len(values)


def subset_components(scores, groups, labels, keep) -> dict:
    """{group: tie-aware AUC or None} of one fold on the kept claims."""
    kept = {c: g for c, g in groups.items() if keep[c]}
    return V.component_aucs(scores, kept, labels)


@dataclass(frozen=True)
class WorldSubset:
    comps: dict  # arm -> {group: Fraction | None}: the world's component AUC (mean of the four folds; None if one fold is undefined)
    macro: dict  # arm -> Fraction | None: the world value on the subset (None if a fold's component is undefined)
    diff_comps: dict  # {group: L - S or None}
    diff_macro: Fraction | None
    n_kept: dict  # {group: kept claims summed over the four folds} (counts only)
    n_removed: int  # claims of the four folds' universes not kept


def _fold_arm(scores_by_arm, perm_scores, groups, labels, keep, arms) -> dict:
    out = {"L": subset_components(scores_by_arm["L"], groups, labels, keep),
           "E": subset_components(scores_by_arm["E"], groups, labels, keep)}
    for arm in arms:
        if arm in EXTRA_ARMS:
            out[arm] = subset_components(scores_by_arm[arm], groups, labels, keep)
    if perm_scores is None:  # the S arm was withheld (F6 failed): nothing S-dependent is computed
        out["S"] = {g: None for g in GROUPS}
    else:
        perm = [subset_components(sc, groups, labels, keep) for sc in perm_scores]
        out["S"] = {g: _mean(p[g] for p in perm) for g in GROUPS}
    return out


def subset_world(folds, labels_by_fold, perm_scores_by_fold, keeps, extra_arms: bool = False) -> WorldSubset:
    """The subset analysis of one world: `folds` the four FoldRecords, `labels_by_fold` their labels, `perm_scores_by_fold` the 16
    permutation score maps per fold (None: the S arm is withheld, so S and the L-S difference are undefined), `keeps` the
    {claim: kept?} mask per fold. `extra_arms`: also the IN and TRUE arms, for those present in every fold (2b-4 (b); the masks are
    arm-independent, so the same mask is used in every arm); False keeps the three arms L, S and E."""
    perm_scores_by_fold = [None] * len(folds) if perm_scores_by_fold is None else perm_scores_by_fold
    arms = ARMS + (tuple(a for a in EXTRA_ARMS if all(a in fr.scores for fr in folds)) if extra_arms else ())
    per_fold = [_fold_arm(fr.scores, perms, fr.groups, labels, keep, arms)
                for fr, labels, perms, keep in zip(folds, labels_by_fold, perm_scores_by_fold, keeps)]
    comps, macro = {}, {}
    for arm in arms:
        comps[arm] = V.world_components([pf[arm] for pf in per_fold])
        fold_macros = [V.fold_macro(pf[arm]) for pf in per_fold]
        macro[arm] = None if any(m is None for m in fold_macros) else V.world_value(fold_macros)
    diff_comps = {g: None if comps["L"][g] is None or comps["S"][g] is None else comps["L"][g] - comps["S"][g] for g in GROUPS}
    diff_macro = None if macro["L"] is None or macro["S"] is None else macro["L"] - macro["S"]
    n_kept = {g: sum(1 for fr, keep in zip(folds, keeps) for c, grp in fr.groups.items() if grp == g and keep[c]) for g in GROUPS}
    n_removed = sum(1 for fr, keep in zip(folds, keeps) for c in fr.groups if not keep[c])
    return WorldSubset(comps, macro, diff_comps, diff_macro, n_kept, n_removed)


@dataclass(frozen=True)
class SubsetSummary:
    n_worlds: int
    arms: dict  # arm -> level -> {"summary": Summary of the defined world values, "n_undefined": int}
    difference: dict  # level -> {"summary": ..., "n_undefined": ...}: L - S
    n_kept: dict  # {group: total kept claims over the worlds}
    n_removed: int
    n_affected_worlds: int  # worlds from which at least one claim was removed
    unavailable: tuple = ()  # arms of FIVE_ARMS not reported (IN, TRUE when the access does not provide them)


def _cell(values) -> dict:
    defined = [v for v in values if v is not None]
    return {"summary": SUMMARY.summarize(defined), "n_undefined": len(values) - len(defined)}


def subset_summary(worlds) -> SubsetSummary:
    """The U4 summaries over worlds of each arm's macro and component values on the subset and of the L-S difference; the undefined
    values are counted, not imputed."""
    worlds = list(worlds)
    arms = {}
    present = tuple(a for a in FIVE_ARMS if worlds and all(a in w.comps for w in worlds)) if worlds else ARMS
    for arm in present:
        arms[arm] = {"macro": _cell([w.macro[arm] for w in worlds])}
        arms[arm].update({g: _cell([w.comps[arm][g] for w in worlds]) for g in GROUPS})
    difference = {"macro": _cell([w.diff_macro for w in worlds])}
    difference.update({g: _cell([w.diff_comps[g] for w in worlds]) for g in GROUPS})
    return SubsetSummary(len(worlds), arms, difference, {g: sum(w.n_kept[g] for w in worlds) for g in GROUPS},
                         sum(w.n_removed for w in worlds), sum(1 for w in worlds if w.n_removed),
                         tuple(a for a in EXTRA_ARMS if a not in present))
