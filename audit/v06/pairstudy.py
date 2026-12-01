"""Structural support audit of the matched within-pair H3 (PLAN D5, "Structural support audit first" and the strata contract's
"Support audit"; label-free and AUC-free; m = 4, omega = 1.00, F = 4 balanced folds, split seed 720000 + i).

For every world and evaluation fold: the opportunity and coverage features of the eight sources (`audit.v06.pairs`), the optimal
pairing, and counts, ratios and distances only; no claim, atom, row id, source name, label, degree or AUC leaves this module.
`world_pair_study(i, inputs)` takes a `WorldInputs`, never a World.

Reported (`aggregate_pair_study`), over the world-folds:
    pair_distance   the weighted within-pair distances: the four pair distances of a world-fold sorted ascending (smallest, second,
                    third, largest), all pairs pooled, and the total of the matching;
    pair_diff       within-pair |d(M_s/n_s)|, |d n_s|, |d M_s|, each divided by the spread (max - min) of that variable across the
                    eight sources of the world-fold, pooled over pairs; a world-fold with spread 0 is counted in "constant" and
                    never divided; a world-fold with some n_s = 0 is counted in "undefined" for M_s/n_s;
    access_diff     the distributions of the three within-pair differences of the evaluation-side structural access and coverage
                    profile: |dr^OC| (the R1 structural accessibility), |dk^OR| and |dk^D| (counts of claims), each with the number of
                    world-folds where that variable is constant across the eight sources ("constant");
    oc_score_sensitivity   the score-sensitivity count k_s^OC of the old OC feature as a diagnostic (always 0: every OC claim has its
                    own initial class fact at degree 1);
    gap             the best - second-best total distance over the 105 matchings and the number of world-folds where it is 0 (a tie);
    omega_size      |Omega| = 2^4 = 16 per world-fold (asserted) and the number of world-folds where it holds.
"""

from __future__ import annotations

from fractions import Fraction

from audit.v04.diagnosis import check
from audit.v06.estimate import learn_support
from audit.v06.folds import fold_reports_balanced, split_relation_atoms_balanced
from audit.v06.groups import GROUPS
from audit.v06.pairs import access_profile, opportunity_reports, pair_sources, source_counts, within_pair_permutations
from audit.v06.seeds import dev_seeds

__all__ = ["N_FOLDS", "aggregate_pair_study", "summary", "world_pair_study"]

N_FOLDS = 4
EXPECTED_SOURCES = 8
EXPECTED_OMEGA = 16


def world_pair_study(i: int, inputs) -> list:
    """One record per evaluation fold: integer features, the pairing's distances and gap, |Omega|."""
    check(len(inputs.sources) == EXPECTED_SOURCES, "the support audit is defined for eight sources")
    _, _, split_seed = dev_seeds(i)
    assignment = split_relation_atoms_balanced(inputs.vocab, split_seed, N_FOLDS)
    folds = fold_reports_balanced(inputs.reports, assignment, N_FOLDS)
    out = []
    for f in range(N_FOLDS):
        training = tuple(r for r in inputs.reports if assignment[r.atom] != f)
        _, record = learn_support(training, inputs.class_units, inputs.rules, inputs.vocab, inputs.sources)
        n_s = [record["sources"][s]["n_s"] for s in inputs.sources]
        M_s = source_counts(opportunity_reports(training, inputs.class_units), inputs.sources)
        k = access_profile(inputs.class_units, folds[f], inputs.rules, inputs.vocab, inputs.sources)
        pairing = pair_sources(M_s, n_s, k["OC"], k["OR"], k["D"])
        omega = len(within_pair_permutations(pairing.matching, len(inputs.sources)))
        out.append({"M": M_s, "n": n_s, "k": k, "matching": pairing.matching, "distances": list(pairing.distances),
                    "total": pairing.total, "gap": pairing.gap, "omega": omega})
    return out


def _quantile(sorted_values: list, q: Fraction) -> Fraction:
    """Linear interpolation between order statistics (exact)."""
    pos = (len(sorted_values) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (pos - lo)


def summary(values) -> dict:
    """{"n", "min", "q1", "median", "q3", "max"} of the numbers (Fractions stay exact until the JSON layer)."""
    v = sorted(values)
    if not v:
        return {"n": 0}
    return {"n": len(v), "min": v[0], "q1": _quantile(v, Fraction(1, 4)), "median": _quantile(v, Fraction(1, 2)),
            "q3": _quantile(v, Fraction(3, 4)), "max": v[-1]}


def _normalized_diffs(values, matching) -> tuple:
    """(list of |difference| / spread over the pairs, constant?) of one variable in one world-fold."""
    spread = max(values) - min(values)
    if spread == 0:
        return [], True
    return [abs(values[a] - values[b]) / spread for a, b in matching], False


def aggregate_pair_study(records: list) -> dict:
    """`records`: a list of world records (each a list of the fold records of `world_pair_study`)."""
    folds = [r for world in records for r in world]
    sorted_d = [[], [], [], []]
    pooled_d, totals, gaps = [], [], []
    diff = {"M_over_n": [], "n": [], "M": []}
    constant = {"M_over_n": 0, "n": 0, "M": 0}
    undefined = 0
    access_diff = {g: [] for g in GROUPS}
    access_constant = {g: 0 for g in GROUPS}
    oc_sensitivity = []
    ties = count_16 = 0
    for r in folds:
        d = sorted(r["distances"])
        check(len(d) == 4, "a matching of eight sources has four pairs")
        for slot, v in zip(sorted_d, d):
            slot.append(v)
        pooled_d += d
        totals.append(r["total"])
        gaps.append(r["gap"])
        ties += r["gap"] == 0
        check(r["omega"] == EXPECTED_OMEGA, "|Omega| is not 16")
        count_16 += 1
        m = r["matching"]
        if any(x == 0 for x in r["n"]):
            undefined += 1
        else:
            ratios = [Fraction(a, b) for a, b in zip(r["M"], r["n"])]
            vals, const = _normalized_diffs(ratios, m)
            constant["M_over_n"] += const
            diff["M_over_n"] += vals
        for name, variable in (("n", r["n"]), ("M", r["M"])):
            vals, const = _normalized_diffs(variable, m)
            constant[name] += const
            diff[name] += vals
        for g in GROUPS:
            access_diff[g] += [abs(r["k"][g][a] - r["k"][g][b]) for a, b in m]
            access_constant[g] += len(set(r["k"][g])) == 1
        oc_sensitivity += r["k"]["OC_score_sensitivity"]
    return {
        "n_world_folds": len(folds),
        "pair_distance": {"smallest": summary(sorted_d[0]), "second": summary(sorted_d[1]), "third": summary(sorted_d[2]),
                          "largest": summary(sorted_d[3]), "pooled": summary(pooled_d), "total": summary(totals)},
        "pair_diff": {name: {**summary(vals), "constant": constant[name], "undefined": undefined if name == "M_over_n" else 0}
                      for name, vals in diff.items()},
        "access_diff": {g: {**summary(v), "constant": access_constant[g]} for g, v in access_diff.items()},
        "oc_score_sensitivity": summary(oc_sensitivity),
        "gap": {**summary(gaps), "ties": ties},
        "omega_size": {"count_16": count_16},
    }
