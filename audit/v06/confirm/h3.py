"""A27 to A29 (PREREG_v0.6 section 3.3, H3): the matched within-pair L-S comparison, descriptive.

Per world-fold the eight sources get the key of section 3.3 (`audit.v06.pairs`: M_s, n_s on the training folds -f; r_s^OC, k_s^OR,
k_s^D on the evaluation fold), the canonical first-minimal matching of the 105 (exact Fractions) and its 16 within-pair
permutations (the identity first; equal degree vectors are never merged). The S arm of one fold: each permutation is applied to L's
degrees for the WHOLE fold (OC, OR and D together), the claims are scored again (`audit.v06.universe.evaluate_pass`, so the cut sweep
is asserted equal to the max-min fixpoint, A17), and one macro-AUC and the three component AUCs are computed per permutation;
AUC_macro,w,f(S) is the exact mean of the 16 macro-AUCs (never one AUC of averaged degrees), the S component AUCs likewise.
M_w(S) is the mean of the four folds' S values. Delta_H3,w = M_w(L) - M_w(S); the component differences likewise. The world-level
summaries use U4 (`confirm.summary`). There is no bootstrap, no p-value, no K0 correction and no reverse-assignment contrast
here: the all-pairs-reversed assignment is one element of the 16 and is not singled out.

No label is read here: the labels of the fold come in as an argument. The functions take plain data (reports, class units, rules,
vocabulary, sources, L's degrees), so the sign fixture of F6 can be run without a world.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from audit.v06 import pairs as PAIRS
from audit.v06.confirm import summary as SUMMARY
from audit.v06.confirm import values as V
from audit.v06.groups import GROUPS
from audit.v06.universe import evaluate_pass

__all__ = ["FoldH3", "H3Result", "N_PERMUTATIONS", "WorldH3", "analyze", "fold_estimate", "fold_key", "permutation_scores",
           "permuted_supports", "summarize_worlds", "world_h3"]

N_PERMUTATIONS = 16


@dataclass(frozen=True)
class FoldH3:
    fold: int | None
    features: dict  # {"M", "n", "rOC", "kOR", "kD"}: lists over the sources in source order
    matching: tuple  # the chosen pairs (a, b) of source indices, in matching order
    pair_distances: tuple  # the within-pair distance of each pair (Fractions)
    total_distance: Fraction | None
    second_distance: Fraction | None
    perm_components: tuple  # 16 dicts {group: Fraction}: the component AUCs of each permutation, the identity first
    perm_macros: tuple  # 16 Fractions: the fold macro-AUC of each permutation
    s_macro: Fraction  # AUC_macro,w,f(S): the exact mean of the 16
    s_components: dict  # {group: the exact mean of the 16 component AUCs}
    l_components: dict  # the L arm's component AUCs of the fold
    l_macro: Fraction
    perm_scores: tuple = ()  # the 16 score maps {claim: score}, one per permutation (truth-free; the assignment mask and the S-arm subsets)


@dataclass(frozen=True)
class WorldH3:
    folds: tuple  # four FoldH3
    m_l: Fraction
    m_s: Fraction
    delta: Fraction  # Delta_H3,w = M_w(L) - M_w(S)
    comp_l: dict  # {group: the world's component AUC of L}
    comp_s: dict
    comp_delta: dict  # {group: L - S}


@dataclass(frozen=True)
class H3Result:
    worlds: tuple  # one WorldH3 per eligible world, in selection order
    summaries: dict  # {"macro" | "OC" | "OR" | "D": Summary of the world-level differences}
    n: int


def fold_key(train_reports, eval_reports, class_units, rules, vocab, sources) -> dict:
    """The five features of the key, each a list over `sources`: M_s, n_s, r_s^OC, k_s^OR, k_s^D (A27)."""
    sources = tuple(sources)
    profile = PAIRS.access_profile(class_units, eval_reports, rules, vocab, sources)
    return {"M": PAIRS.source_counts(PAIRS.opportunity_reports(train_reports, class_units), sources),
            "n": PAIRS.source_counts(train_reports, sources),
            "rOC": profile["OC"], "kOR": profile["OR"], "kD": profile["D"]}


def permuted_supports(support: dict, sources, permutations) -> list:
    """[{source k: the degree of source perm[k]}] for each row `perm` of the permutation array (perm[k] is the source whose
    degree source k receives)."""
    sources = tuple(sources)
    return [{sources[k]: support[sources[int(perm[k])]] for k in range(len(sources))} for perm in permutations]


def permutation_scores(class_units, eval_reports, rules, vocab, support: dict, sources, permutations) -> list:
    """The 16 score maps {claim: score} of one fold, one per permutation (A29): each scored again on the same universe with the
    permuted degrees of the whole fold. Raises InvariantViolation if a claim set differs or a score is not above 0."""
    arms = {f"P{m:02d}": s for m, s in enumerate(permuted_supports(support, sources, permutations))}
    scores = evaluate_pass(class_units, eval_reports, arms, rules, vocab)
    return [scores[f"P{m:02d}"] for m in range(len(arms))]


def _mean(values):
    values = list(values)
    return sum(values, Fraction(0)) / len(values)


def fold_estimate(train_reports, eval_reports, class_units, rules, vocab, sources, support: dict, groups: dict, labels: dict,
                  matching=None, fold: int | None = None, l_scores: dict | None = None) -> FoldH3:
    """The H3 estimate of one world-fold. `support`: L's {source: degree} of the pass; `groups`, `labels`: the fold's groups and
    reference labels of the universe; `matching`: a fixed matching, in which case the pairing is not searched (hand-built
    fixtures); `l_scores`: L's scores of the fold, for the L values of the difference (None: computed from `support`)."""
    sources = tuple(sources)
    if matching is None:
        features = fold_key(train_reports, eval_reports, class_units, rules, vocab, sources)
        pairing = PAIRS.pair_sources(features["M"], features["n"], features["rOC"], features["kOR"], features["kD"])
        matching, distances, total, second = pairing.matching, pairing.distances, pairing.total, pairing.second
    else:
        features, distances, total, second = None, (), None, None
    perms = PAIRS.within_pair_permutations(matching, len(sources))
    scores = permutation_scores(class_units, eval_reports, rules, vocab, support, sources, perms)
    comps = [V.component_aucs(s, groups, labels) for s in scores]
    macros = [V.fold_macro(c) for c in comps]
    if any(m is None for m in macros):
        raise ValueError("a component is undefined in this fold")
    if l_scores is None:
        l_scores = evaluate_pass(class_units, eval_reports, {"L": support}, rules, vocab)["L"]
    l_components = V.component_aucs(l_scores, groups, labels)
    return FoldH3(fold, features, tuple(matching), tuple(distances), total, second, tuple(comps), tuple(macros), _mean(macros),
                  {g: _mean(c[g] for c in comps) for g in GROUPS}, l_components, V.fold_macro(l_components), tuple(scores))


def world_h3(record, labels_by_fold) -> WorldH3:
    """A29: the S arm and Delta_H3,w of one eligible world from its truth-free record and its fold labels."""
    inp = record.inputs
    folds = []
    for fr, labels in zip(record.folds, labels_by_fold):
        folds.append(fold_estimate(fr.train_reports, fr.eval_reports, inp.class_units, inp.rules, inp.vocab, inp.sources,
                                   fr.arms.supports["L"], fr.groups, labels, fold=fr.fold, l_scores=fr.scores["L"]))
    m_l = V.world_value(f.l_macro for f in folds)
    m_s = V.world_value(f.s_macro for f in folds)
    comp_l = V.world_components([f.l_components for f in folds])
    comp_s = V.world_components([f.s_components for f in folds])
    return WorldH3(tuple(folds), m_l, m_s, m_l - m_s, comp_l, comp_s, {g: comp_l[g] - comp_s[g] for g in GROUPS})


def summarize_worlds(worlds) -> dict:
    """{"macro": Summary of the Delta_H3,w, "OC"/"OR"/"D": Summary of the component differences} (U4)."""
    worlds = list(worlds)
    out = {"macro": SUMMARY.summarize([w.delta for w in worlds])}
    for g in GROUPS:
        out[g] = SUMMARY.summarize([w.comp_delta[g] for w in worlds])
    return out


def analyze(worlds_h3) -> H3Result:
    worlds = tuple(worlds_h3)
    return H3Result(worlds, summarize_worlds(worlds), len(worlds))
