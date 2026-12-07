"""F6 (PREREG_v0.6 section 6.1, Appendix A row A45): the H3 estimator written again.

The independent reference implementation of the paired within-pair 16-permutation L-S estimator (section 3.3): per world-fold

  features    M_s (the training reports of s whose fact has supply count 1, class facts counted), n_s (the training reports of s),
              r_s^OC (the OC claims with an R1 path specific to s), k_s^OR and k_s^D (the claims of the component whose score drops
              when s alone is lowered from 1 to 0.5, every other initial fact at 1);
  z ranks     z = (average rank - 1) / (n - 1) within the eight sources, 1/2 for a constant variable;
  distance    d(s, t) = 1/4 |dz_M| + 1/4 |dz_n| + 1/6 |dz_rOC| + 1/6 |dz_kOR| + 1/6 |dz_kD|, exact fractions;
  matching    the perfect matching of the sources with the smallest total distance, found by a full scan of the 105 in the canonical
              order (the lowest unpaired source with each higher unpaired source, increasing), the first minimal one winning ties;
  16 AUCs     for each of the 2^4 choices (pair j swapped iff bit j of the choice number is set; choice 0 = identity), the degrees of
              L are exchanged inside the swapped pairs for the whole fold, the claims are scored again (max-min fixed point over
              the independent closure), and the macro-AUC (and the three component AUCs) is computed with exact integer counts;
  aggregate   AUC_macro,w,f(S) = the mean of the 16 values (never one AUC of averaged degrees).

Inputs are plain data (reports, class units, rules, vocabulary, labels as {fact key: bool}). Nothing here imports a production
module of the path it verifies (see the independence boundary of Appendix A); it uses the independent modules `closure`, `scores`,
`groups` and `s12` of this package, which are themselves independent of production.
"""

from __future__ import annotations

from fractions import Fraction

from audit.v06.indep import auc as IA
from audit.v06.indep import groups as IG
from audit.v06.indep import s12 as IS
from audit.v06.indep import scores as ISC
from audit.v06.indep.closure import closure, ground_instances

__all__ = ["FEATURE_NAMES", "WEIGHTS", "average_ranks", "best_matching", "compare_fold", "distance_matrix", "features_of",
           "fold_estimate", "matchings", "permutation_choices", "permuted_degrees", "sign_check", "z_ranks"]

FEATURE_NAMES = ("M", "n", "rOC", "kOR", "kD")
WEIGHTS = (Fraction(1, 4), Fraction(1, 4), Fraction(1, 6), Fraction(1, 6), Fraction(1, 6))
R1_ID = "R1"


# ------------------------------------------------------------------------------------------------------------ features
def _key(atom) -> tuple:
    return (atom.pred, tuple(atom.args))


def _at_one(class_units, eval_reports, source_degree, vkeys) -> dict:
    """Initial degrees with every class channel with a positive degree at 1 and the relation channels at the largest degree of
    their reporters (`source_degree` = {source: degree})."""
    out = {}
    for atom, unit in class_units.items():
        if unit.status.name == "NOT_COMPUTED" or _key(atom) not in vkeys:
            continue
        for ch, degree in (("POS", unit.mu_pos.value), ("NEG", unit.mu_neg.value)):
            if degree > 0.0:
                out[(ch, *_key(atom))] = 1.0
    best = {}
    for r in eval_reports:
        fact = (r.polarity.name, *_key(r.atom))
        if _key(r.atom) in vkeys:
            best[fact] = max(best.get(fact, 0.0), source_degree[r.source])
    out.update({f: d for f, d in best.items() if d > 0.0})
    return out


def _coverage(class_units, eval_reports, rules, vocab, sources) -> dict:
    """{"OC": [k_s], "OR": [k_s], "D": [k_s]}: the claims whose score drops when only that source is lowered to 0.5."""
    vkeys = IS.vocab_keys(vocab)
    base_initial = _at_one(class_units, eval_reports, {s: 1.0 for s in sources}, vkeys)
    base = ISC.claim_scores(base_initial, rules, vkeys)
    groups = IG.assign(set(base), class_units, eval_reports)
    out = {g: [] for g in IG.GROUPS}
    for s in sources:
        lowered = _at_one(class_units, eval_reports, {t: (0.5 if t == s else 1.0) for t in sources}, vkeys)
        sc = ISC.claim_scores(lowered, rules, vkeys)
        if set(sc) != set(base):
            raise ValueError("the claim set changed under a single 0.5 intervention")
        dropped = [f for f in base if sc[f] < base[f]]
        for g in IG.GROUPS:
            out[g].append(sum(1 for f in dropped if groups[f] == g))
    return out


def _r1_accessibility(class_units, eval_reports, rules, vocab, sources) -> list:
    """r_s^OC: the distinct OC claims with an R1 ground instance whose relation premise has s as its only direct report source."""
    vkeys = IS.vocab_keys(vocab)
    r1 = [r for r in rules if r.id == R1_ID]
    if len(r1) != 1:
        raise ValueError("there is not exactly one R1 rule")
    rule = r1[0]
    initial = _at_one(class_units, eval_reports, {s: 1.0 for s in sources}, vkeys)
    cl = closure(set(initial), rules, vkeys)
    groups = IG.assign(cl, class_units, eval_reports)
    reporters: dict = {}
    for r in eval_reports:
        reporters.setdefault((r.polarity.name, *_key(r.atom)), set()).add(r.source)
    counted = {s: set() for s in sources}
    for head, body in ground_instances(cl, [rule], vkeys):
        if groups.get(head) != "OC":
            continue
        premises = [b for b in body if not b[1].startswith("c")]
        if len(premises) != 1:
            raise ValueError("the R1 body has not exactly one relation premise")
        direct = reporters.get(premises[0], set())
        if len(direct) == 1:
            counted[next(iter(direct))].add(head)
    return [len(counted[s]) for s in sources]


def features_of(train_reports, eval_reports, class_units, rules, vocab, sources) -> dict:
    """{"M", "n", "rOC", "kOR", "kD"}: each a list over `sources` (in that order)."""
    sources = tuple(sources)
    train = list(train_reports)
    opportunity = IS.opportunity_counts(train, class_units, sources)
    cover = _coverage(class_units, eval_reports, rules, vocab, sources)
    return {"M": [opportunity[s] for s in sources], "n": [sum(1 for r in train if r.source == s) for s in sources],
            "rOC": _r1_accessibility(class_units, eval_reports, rules, vocab, sources), "kOR": cover["OR"], "kD": cover["D"]}


# --------------------------------------------------------------------------------------------------- ranks, distances
def average_ranks(values) -> list:
    """1-based average ranks as exact fractions: rank of x = (number of smaller values) + (number of equal values + 1) / 2."""
    values = list(values)
    return [Fraction(sum(1 for y in values if y < x)) + Fraction(sum(1 for y in values if y == x) + 1, 2) for x in values]


def z_ranks(values) -> list:
    n = len(values)
    return [(r - 1) / (n - 1) for r in average_ranks(values)]


def distance_matrix(features: dict) -> list:
    """d[s][t] for all source pairs, from the five features in the order of `FEATURE_NAMES`."""
    zs = [z_ranks(features[name]) for name in FEATURE_NAMES]
    n = len(zs[0])
    return [[sum((w * abs(z[s] - z[t]) for w, z in zip(WEIGHTS, zs)), Fraction(0)) for t in range(n)] for s in range(n)]


def matchings(n: int) -> list:
    """Every perfect matching of 0..n-1 in the canonical order: the lowest unpaired source takes each higher unpaired source in
    increasing order. Written with an explicit stack of partial matchings (depth first, lower partner first)."""
    out = []
    stack = [((), tuple(range(n)))]
    while stack:
        pairs, free = stack.pop()
        if not free:
            out.append(pairs)
            continue
        first, rest = free[0], free[1:]
        for partner in reversed(rest):  # pushed in reverse so that the lowest partner is expanded first
            stack.append((pairs + ((first, partner),), tuple(x for x in rest if x != partner)))
    return out


def best_matching(features: dict) -> dict:
    """{"matching", "distances", "total", "second", "count", "z"}: the first matching of minimal total distance."""
    d = distance_matrix(features)
    n = len(d)
    totals = []
    chosen, best = None, None
    for m in matchings(n):
        total = sum((d[a][b] for a, b in m), Fraction(0))
        totals.append(total)
        if best is None or total < best:
            chosen, best = m, total
    return {"matching": chosen, "distances": [d[a][b] for a, b in chosen], "total": best, "second": sorted(totals)[1],
            "count": len(totals), "z": [z_ranks(features[name]) for name in FEATURE_NAMES]}


# ------------------------------------------------------------------------------------------------------ permutations
def permutation_choices(matching, n: int) -> list:
    """The 2^pairs lists `perm` (choice number c = 0 .. 2^pairs - 1; pair j is swapped iff bit j of c is set; c = 0 is the
    identity). perm[k] is the source whose degree source k receives."""
    out = []
    for c in range(2 ** len(matching)):
        perm = list(range(n))
        for j, (a, b) in enumerate(matching):
            if c >> j & 1:
                perm[a], perm[b] = b, a
        out.append(perm)
    return out


def permuted_degrees(degrees: dict, sources, perm) -> dict:
    """{source k: degree of source perm[k]}."""
    sources = tuple(sources)
    return {sources[k]: degrees[sources[perm[k]]] for k in range(len(sources))}


# ------------------------------------------------------------------------------------------------------ the estimator
def fold_estimate(train_reports, eval_reports, class_units, rules, vocab, sources, degrees: dict, labels: dict,
                  matching=None) -> dict:
    """The independent H3 estimate of one world-fold. `degrees`: L's {source: degree}; `labels`: {fact key: bool} of the fold's
    universe; `matching`: a fixed matching (the pairing is then not searched; used by hand-built fixtures) or None to find it.

    Returns {"features", "pairing" (or None when `matching` is given), "matching", "perm_components" (16 dicts {group: Fraction}),
    "perm_macros" (16 Fractions), "S_macro" (their mean), "S_components" ({group: mean over the 16}), "universe_size"}."""
    sources = tuple(sources)
    vkeys = IS.vocab_keys(vocab)
    pairing = None
    feats = None
    if matching is None:
        feats = features_of(train_reports, eval_reports, class_units, rules, vocab, sources)
        pairing = best_matching(feats)
        matching = pairing["matching"]
    perms = permutation_choices(matching, len(sources))
    perm_components, perm_macros = [], []
    universe = None
    for perm in perms:
        support = permuted_degrees(degrees, sources, perm)
        initial = ISC.initial_degrees(class_units, eval_reports, support, vkeys)
        sc = ISC.claim_scores(initial, rules, vkeys)
        if universe is None:
            universe = set(sc)
            groups = IG.assign(universe, class_units, eval_reports)
        elif set(sc) != universe:
            raise ValueError("the claim set changes with the permutation")
        comp = IA.component_aucs(sc, groups, labels)
        perm_components.append(comp)
        perm_macros.append(IA.macro(comp))
    defined = all(m is not None for m in perm_macros)
    mean = (lambda xs: sum(xs, Fraction(0)) / len(xs))
    return {"features": feats, "pairing": pairing, "matching": matching, "perm_components": perm_components,
            "perm_macros": perm_macros, "S_macro": mean(perm_macros) if defined else None,
            "S_components": {g: (None if any(c[g] is None for c in perm_components) else mean([c[g] for c in perm_components]))
                             for g in IG.GROUPS},
            "universe_size": len(universe)}


def sign_check(perm_macros: list) -> dict:
    """The sign check of section 6.1 on the 16 macro-AUCs of a fixture: Delta_pi = AUC_pi - (1/16) sum AUC_sigma. Returns
    {"identity": Delta_identity, "reverse": Delta_reverse (all pairs swapped = the last choice)}."""
    mean = sum(perm_macros, Fraction(0)) / len(perm_macros)
    return {"identity": perm_macros[0] - mean, "reverse": perm_macros[-1] - mean}


# --------------------------------------------------------------------------------------------------------- comparison
def compare_fold(mine: dict, production, where: str) -> list:
    """Disagreements between `fold_estimate`'s result and a production `confirm.h3.FoldH3` (read by attribute): the key
    features, the distances and the chosen matching, the 16 permutation AUCs (macro and components) and the aggregate. Exact
    equality of fractions. Problems are short strings without any value."""
    problems = []
    f = production.features
    if mine["features"] is not None:
        for name, theirs in zip(FEATURE_NAMES, (f["M"], f["n"], f["rOC"], f["kOR"], f["kD"])):
            if list(mine["features"][name]) != list(theirs):
                problems.append(f"{where}: the feature {name} differs")
        if mine["pairing"]["matching"] != tuple(production.matching):
            problems.append(f"{where}: the chosen matching differs")
        if list(mine["pairing"]["distances"]) != list(production.pair_distances):
            problems.append(f"{where}: the pair distances differ")
        if (mine["pairing"]["total"], mine["pairing"]["second"]) != (production.total_distance, production.second_distance):
            problems.append(f"{where}: the best or second-best total distance differs")
    if [tuple(sorted(c.items())) for c in mine["perm_components"]] != [tuple(sorted(c.items())) for c in production.perm_components]:
        problems.append(f"{where}: a permutation's component AUC differs")
    if list(mine["perm_macros"]) != list(production.perm_macros):
        problems.append(f"{where}: a permutation's macro-AUC differs")
    if mine["S_macro"] != production.s_macro:
        problems.append(f"{where}: the aggregate S macro-AUC differs")
    if {g: mine["S_components"][g] for g in IG.GROUPS} != dict(production.s_components):
        problems.append(f"{where}: an aggregate S component AUC differs")
    return problems
