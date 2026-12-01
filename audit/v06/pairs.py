"""The matched within-pair pairing of the conditional H3 (PLAN D5, "Decided (author, 2026-12-01, after run 2): conditional H3" and
"the strata contract, option (a), optimal pairs, with four conditions"). Label-free and AUC-free: no truth, no typicality, no
degree of a learned arm; importable by the development runner and by the sealed plasmode alike.

Per world and evaluation fold f the eight sources (sorted source order) get five integer features, the training opportunity
(M_s, n_s) and the evaluation-side structural access and coverage profile (r_s^OC, k_s^OR, k_s^D); the three components of the
profile need not be measured the same way (PLAN, "Amended (author, 2026-12-01, before any run of the pairing; option (c) ...): the OC
coverage feature"):
    M_s     the training reports of s whose (polarity, atom) fact has supply count 1, by the frozen estimator's own supply count
            (the blame opportunity pool);
    n_s     the training reports of s (the real S-12 record);
    r_s^OC  the R1 structural accessibility: the number of distinct OC claims of the evaluation fold with at least one R1 ground
            instance whose relation premise has s as its ONLY direct report source (a structural proxy for source access; no score,
            no typicality, no degree is used, and it is not a score sensitivity);
    k_s^OR, k_s^D   the number of claims of the component on the evaluation fold whose score drops when s alone is lowered from 1 to
            0.5 (every initial fact, class facts included, at 1 and every other source at 1; the frozen scorer; the comparison is
            exact: every score is exactly 1 or 0.5). The same measurement for OC (`coverage_counts`) is identically 0, because every
            OC claim has its own initial class fact at degree 1; it is kept only as a diagnostic.
Ranks: z_sj = (average rank - 1) / (n - 1) among the sources (n = 8: / 7); a variable equal for all sources gives 0.5 to all.
Distance: d(s, t) = 1/4 |dz_M| + 1/4 |dz_n| + 1/6 |dz_rOC| + 1/6 |dz_kOR| + 1/6 |dz_kD|, in exact Fractions; a dimension constant
within a world-fold gets 0.5 for every source and its weight is never redistributed.
Pairing: all perfect matchings are enumerated canonically (the lowest-index unpaired source is paired with each higher unpaired
index in increasing order; 105 matchings of 8 sources); the chosen matching is the FIRST one with the minimal total distance; the
best and the second-best totals are returned (a second-best equal to the best is a tie).
Permutations: a choice of swap / no swap per pair, over source indices; column m of the (2^pairs, n) array has pair j swapped iff bit j
of m is set (pair j = the j-th pair of the matching in its order); m = 0 is the identity and comes first; equal degree vectors are
never merged. `perm[k]` is the source whose degree source k receives.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

import numpy as np

from audit.v04.diagnosis import KIND_CLS, check, closure_of, kind_of
from audit.v05.estimator import ALPHA_E, _evidence
from audit.v06.groups import GROUPS, assign_groups
from audit.v06.scores import initial_facts
from audit.v06.units import relation_units
from audit.v06.universe import common_universe, evaluate_pass
from tesaron.decoder.datalog import ground_instances, instantiate
from tesaron.degrees import Membership
from tesaron.meaning import MeaningUnit

__all__ = ["FEATURES", "Pairing", "R1_ID", "WEIGHTS", "access_profile", "average_ranks", "coverage_counts", "distance", "matchings",
           "opportunity_reports", "pair_sources", "r1_accessibility", "rank_z", "source_counts", "within_pair_permutations"]

FEATURES = ("M", "n", "rOC", "kOR", "kD")  # the key: M_s, n_s, r_s^OC, k_s^OR, k_s^D
R1_ID = "R1"  # the one rule that derives a class claim from a relation premise and a class premise (tesaron/worlds/generator.py)
WEIGHTS = (Fraction(1, 4), Fraction(1, 4), Fraction(1, 6), Fraction(1, 6), Fraction(1, 6))


# ----------------------------------------------------------------------------------------------------- the features
def opportunity_reports(training, class_units: dict) -> list:
    """The training reports whose (polarity, atom) fact is supplied by that report alone (the frozen estimator's supply count,
    class facts counted), in the order of `training`. M_s is their count per source."""
    supply, _ = _evidence(tuple(training), class_units, ALPHA_E)
    return [r for r in training if supply[(r.polarity, r.atom)] == 1]


def source_counts(reports, sources) -> list:
    """[number of `reports` of each source], in the order of `sources`."""
    return [sum(1 for r in reports if r.source == s) for s in sources]


def _unit_at_one(unit):
    return MeaningUnit(atom=unit.atom, mu_pos=Membership(1.0 if unit.mu_pos.value > 0.0 else 0.0),
                       mu_neg=Membership(1.0 if unit.mu_neg.value > 0.0 else 0.0), provenance=unit.provenance, status=unit.status)


def coverage_counts(class_units: dict, eval_reports, rules, vocab, sources) -> dict:
    """{"OC": [k_s], "OR": [k_s], "D": [k_s]}: per source and component the number of claims whose score drops when that source's
    degree is lowered to 0.5 and the others stay at 1. Every initial fact (class facts included) is at degree 1, so no typicality
    is used; each source gets its own intervention; the claim universe and the OC / OR / D membership are those of the common
    universe and never change; the frozen scorer (cut sweep asserted equal to the max-min fixpoint) is used; every score must be
    exactly 1.0 or 0.5 and the comparison is exact."""
    sources = tuple(sources)
    at_one = {a: _unit_at_one(u) for a, u in class_units.items()}
    arms = {"all1": {s: 1.0 for s in sources}}
    for k, source in enumerate(sources):
        arms[f"d{k}"] = {s: (0.5 if s == source else 1.0) for s in sources}
    scores = evaluate_pass(at_one, eval_reports, arms, rules, vocab)
    universe = common_universe(scores)
    groups = assign_groups(universe, class_units, eval_reports)
    base = scores["all1"]
    check(all(v == 1.0 for v in base.values()), "a score with every degree at 1 is not exactly 1")
    out = {g: [] for g in GROUPS}
    for k in range(len(sources)):
        sc = scores[f"d{k}"]
        check(all(v in (0.5, 1.0) for v in sc.values()), "a score under a single 0.5 intervention is not exactly 1 or 0.5")
        dropped = [c for c in sorted(universe) if sc[c] < base[c]]
        for g in GROUPS:
            out[g].append(sum(1 for c in dropped if groups[c] == g))
    return out


def r1_accessibility(class_units: dict, eval_reports, rules, vocab, sources) -> list:
    """r_s^OC per source: the number of distinct OC claims of the evaluation fold that have at least one R1 path specific to s.

    Only the frozen R1 rule is used (exactly one, asserted). Its ground instances are taken over the closure of the initial facts at
    a constant support (the class units and the fold's relation units: the closure `compile_fold` and `survival_fixpoint` use; heads
    outside the vocabulary are skipped). The head (POS, class atom) counts only if it is an OC claim of the common universe
    (`assign_groups` on the evaluation fold). The relation premise (the body literal of relation kind, identified by kind and
    asserted unique) is s-specific iff the set of sources with a report of that (polarity, atom) in the evaluation fold is exactly
    {s}; a derived, unreported premise has the empty set and is specific to no one. A claim counts once per source however many
    specific paths it has; different sources count the same claim each. No score, typicality, label or degree is used or changed."""
    sources = tuple(sources)
    candidates = [r for r in rules if r.id == R1_ID]
    check(len(candidates) == 1, "there is not exactly one R1 rule")
    r1 = candidates[0]
    check(kind_of(r1.head) == KIND_CLS, "the R1 head is not a class literal")
    premises = [lit for lit in r1.body if kind_of(lit) != KIND_CLS]
    check(len(premises) == 1, "the R1 body has not exactly one relation premise")
    premise = premises[0]
    const = {s: 1.0 for s in sources}
    units = {**class_units, **relation_units(eval_reports, const, vocab)}
    closure = closure_of(initial_facts(units, vocab), rules, vocab)
    groups = assign_groups(frozenset(closure), class_units, eval_reports)
    reporters: dict = {}
    for r in eval_reports:
        reporters.setdefault((r.polarity, r.atom), set()).add(r.source)
    claims = {s: set() for s in sources}
    for theta in ground_instances(r1, closure):
        head = instantiate(r1.head, theta)
        if head not in vocab:
            continue
        claim = (r1.head.channel, head)
        if groups.get(claim) != "OC":
            continue
        direct = reporters.get((premise.channel, instantiate(premise, theta)), set())
        if len(direct) == 1:
            claims[next(iter(direct))].add(claim)
    return [len(claims[s]) for s in sources]


def access_profile(class_units: dict, eval_reports, rules, vocab, sources) -> dict:
    """The evaluation-side structural access and coverage profile: {"OC": r_s^OC, "OR": k_s^OR, "D": k_s^D} per source, and the
    score-sensitivity count of OC as a diagnostic under "OC_score_sensitivity" (always 0)."""
    cover = coverage_counts(class_units, eval_reports, rules, vocab, sources)
    return {"OC": r1_accessibility(class_units, eval_reports, rules, vocab, sources), "OR": cover["OR"], "D": cover["D"],
            "OC_score_sensitivity": cover["OC"]}


# ------------------------------------------------------------------------------------------------ ranks and distances
def average_ranks(values) -> list:
    """Average ranks (1-based, ties share the mean of their ranks) as exact Fractions."""
    values = list(values)
    return [Fraction(sum(1 for y in values if y < x)) + Fraction(sum(1 for y in values if y == x) + 1, 2) for x in values]


def rank_z(values) -> list:
    """z_s = (average rank - 1) / (n - 1); every source gets 1/2 if all values are equal."""
    n = len(values)
    return [(r - 1) / (n - 1) for r in average_ranks(values)]


def distance(z: list, s: int, t: int) -> Fraction:
    """d(s, t) for z = [z_M, z_n, z_OC, z_OR, z_D] (each a list over the sources)."""
    return sum((w * abs(zf[s] - zf[t]) for w, zf in zip(WEIGHTS, z)), Fraction(0))


# --------------------------------------------------------------------------------------------------------- the pairing
def matchings(n: int):
    """All perfect matchings of sources 0..n-1 (n even), canonically: the lowest-index unpaired source is paired with each higher
    unpaired index in increasing order. Each matching is a tuple of pairs (a, b), a < b, ordered by a."""
    if n % 2 or n < 2:
        raise ValueError("the number of sources must be even")

    def rec(free):
        if not free:
            yield ()
            return
        a, rest = free[0], free[1:]
        for i, b in enumerate(rest):
            for tail in rec(rest[:i] + rest[i + 1:]):
                yield ((a, b),) + tail

    yield from rec(tuple(range(n)))


@dataclass(frozen=True)
class Pairing:
    matching: tuple  # the chosen pairs in matching order
    distances: tuple  # the within-pair distance of each pair (Fractions)
    total: Fraction  # the minimal total distance
    second: Fraction  # the second-best total (equal to `total` if the minimum is not unique)
    n_matchings: int
    z: tuple  # the five rank vectors (Fractions), for the audit

    @property
    def gap(self) -> Fraction:
        return self.second - self.total


def pair_sources(M, n, r_oc, k_or, k_d) -> Pairing:
    """The optimal pairing of the sources by the weighted Manhattan distance of the five rank features (M_s, n_s, r_s^OC, k_s^OR,
    k_s^D): the first matching, in the canonical enumeration order, with the minimal total distance."""
    features = (list(M), list(n), list(r_oc), list(k_or), list(k_d))
    size = len(features[0])
    if any(len(f) != size for f in features):
        raise ValueError("the features must have one value per source")
    z = [rank_z(f) for f in features]
    d = {(s, t): distance(z, s, t) for s in range(size) for t in range(s + 1, size)}
    best, best_total, totals = None, None, []
    for m in matchings(size):
        total = sum((d[p] for p in m), Fraction(0))
        totals.append(total)
        if best_total is None or total < best_total:  # strict: the first minimal matching stays
            best, best_total = m, total
    totals.sort()
    return Pairing(matching=best, distances=tuple(d[p] for p in best), total=best_total, second=totals[1],
                   n_matchings=len(totals), z=tuple(tuple(v) for v in z))


def within_pair_permutations(matching, n: int) -> np.ndarray:
    """(2^pairs, n) int array: row m swaps pair j iff bit j of m is set (m = 0 is the identity, first). perm[k] is the source whose
    degree source k receives. Never de-duplicated."""
    p = len(matching)
    out = np.empty((2 ** p, n), dtype=np.int64)
    for m in range(2 ** p):
        perm = list(range(n))
        for j, (a, b) in enumerate(matching):
            if (m >> j) & 1:
                perm[a], perm[b] = b, a
        out[m] = perm
    return out
