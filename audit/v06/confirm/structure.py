"""A39b (PREREG_v0.6 section 3.3, "Structural reports (truth-free)"): the structural report of a world, COUNTS ONLY, modelled on the
development module `audit.v06.structural` at F = 4.

`world_report(record, fold_h3s)` returns, for one valid world, per evaluation fold and for the world as a whole, only integers, small
exact counts and floats made from counts: no claim, atom, row id, source name, score-to-truth mapping or per-source degree is in the
result, so it passes the recursive allowlist `audit.v06.allowlist` with `ALLOWED_KEYS` (the test does that). Per fold: the claim counts by
OC, OR and D; the number of source-independent claims per component (the claim's score does not change when the source degrees do: s_all1
equals s_class, the complement of the source-path-sensitive mask of A34); the composition of D by deriving rule and by polarity (R1-13);
the tie-group multiplicities of L's scores per component; R4 ground instances (and the full-world count, for the retention); the reports
per source (min, median); the training-closure overlap by component and the safety-wall exclusions by atom kind (R1-2); the contested
atoms by pair type; the pairing's within-pair distances and the gap to the second-best matching (`confirm.h3` results, if given). For the
world: the claims scored in one, two, three and four passes; for each component the intersection and union sizes summed over the six
fold pairs (the group-specific Jaccard overlap); the number of atoms with reports in more than one evaluation fold.

After the run: `correct_wrong_summary` (the per-component distributions of the correct and wrong counts, in aggregate, from the label
counts of A37) and `selection_effects` (the acceptance rate and the structural properties of accepted and rejected worlds). Nothing
here is read by any verdict, by H1 or by another block.
"""

from __future__ import annotations

import statistics
from collections import Counter
from itertools import combinations

from audit.v04.diagnosis import KIND_CLS, kind_of
from audit.v06.confirm import masks as MASKS
from audit.v06.groups import GROUPS
from audit.v06.scores import claim_scores, initial_facts
from audit.v06.units import relation_units
from tesaron.decoder.datalog import ground_instances, instantiate
from tesaron.enums import Channel

__all__ = ["ALLOWED_KEYS", "aggregate", "correct_wrong_summary", "selection_effects", "world_report"]

R4_ID = "R4"
ZERO_KEYED = ("d_by_rule", "d_by_polarity")  # a rule or a polarity that does not occur in a fold counts as 0 there (PREREG 3.3)
ALLOWED_KEYS = frozenset({
    "world", "folds", "n_claims", "n_universe", "n_source_independent", "d_by_rule", "d_by_polarity", "tie_histogram", "r4_instances",
    "r4_full", "reports_per_source", "min", "median", "max", "closure_overlap", "wall_excluded", "class_atoms", "relation_atoms",
    "wall_remaining", "contested_atoms", "pair_distances", "gap_to_second", "claims_scored_in", "jaccard", "intersection", "union",
    "atom_report_overlap", "n_reports", "OC", "OR", "D", "D|OC", "D|OR", "POS", "NEG", "initial", "R1", "R2", "R3", "R4", "R5", "R6",
    "n", "n_undefined", "correct", "wrong", "accepted", "rejected", "acceptance", "n_valid", "n_eligible", "n_attempts", "properties",
    "total"})


def _r4(claims, rules) -> int:
    return sum(len(ground_instances(r, claims)) for r in rules if r.id == R4_ID)


def _deriving_rules(universe, rules) -> dict:
    """{claim: sorted tuple of the rule ids with a ground instance whose head is that claim} over the universe's closure."""
    derived: dict = {}
    for rule in sorted(rules, key=lambda r: r.id):
        for theta in ground_instances(rule, universe):
            derived.setdefault((rule.head.channel, instantiate(rule.head, theta)), set()).add(rule.id)
    return {c: tuple(sorted(r)) for c, r in derived.items()}


def _histogram(values) -> dict:
    return {str(k): v for k, v in sorted(Counter(values).items())}


def _five(values) -> dict:
    v = sorted(values)
    return {"min": v[0], "median": statistics.median(v), "max": v[-1]} if v else {}


def fold_report(fr, inputs, fold_h3=None) -> dict:
    """The counts of one evaluation fold (see the module docstring)."""
    universe = set(fr.groups)
    members = {g: sorted(c for c in universe if fr.groups[c] == g) for g in GROUPS}
    path = MASKS.source_path(inputs.class_units, fr.eval_reports, inputs.rules, inputs.vocab, inputs.sources, universe)
    deriving = _deriving_rules(universe, inputs.rules)
    d_by_rule: Counter = Counter()
    d_by_polarity: Counter = Counter()
    for c in members["D"]:
        for rule_id in (deriving.get(c) or ("initial",)):
            d_by_rule[rule_id] += 1
        d_by_polarity[c[0].name] += 1
    ties = {g: _histogram(Counter(fr.scores["L"][c] for c in members[g]).values()) for g in GROUPS}
    keep = MASKS.safety_wall(fr.train_reports, inputs.class_units, inputs.rules, inputs.vocab, universe)
    exposed = {g: [c for c in members[g] if not keep[c]] for g in GROUPS}
    contested = {"D|OC": 0, "D|OR": 0}
    atoms = {c[1] for c in universe}
    for atom in atoms:
        pos, neg = (Channel.POS, atom), (Channel.NEG, atom)
        if pos in universe and neg in universe:
            kinds = {fr.groups[pos], fr.groups[neg]}
            if "D" in kinds and kinds != {"D"} and len(kinds) == 2:
                other = (kinds - {"D"}).pop()
                if other in ("OC", "OR"):
                    contested[f"D|{other}"] += 1
    per_source = sorted(sum(1 for r in fr.eval_reports if r.source == s) for s in inputs.sources)
    out = {
        "n_universe": len(universe),
        "n_claims": {g: len(members[g]) for g in GROUPS},
        "n_source_independent": {g: sum(1 for c in members[g] if not path[c]) for g in GROUPS},
        "d_by_rule": dict(sorted(d_by_rule.items())),
        "d_by_polarity": dict(sorted(d_by_polarity.items())),
        "tie_histogram": ties,
        "r4_instances": _r4(universe, inputs.rules),
        "reports_per_source": {"min": per_source[0], "median": statistics.median(per_source), "max": per_source[-1]},
        "closure_overlap": {g: len(exposed[g]) for g in GROUPS},
        "wall_excluded": {g: {"class_atoms": sum(1 for c in exposed[g] if kind_of(c[1]) == KIND_CLS),
                              "relation_atoms": sum(1 for c in exposed[g] if kind_of(c[1]) != KIND_CLS)} for g in GROUPS},
        "wall_remaining": {g: len(members[g]) - len(exposed[g]) for g in GROUPS},
        "contested_atoms": contested,
        "n_reports": len(fr.eval_reports),
    }
    if fold_h3 is not None and fold_h3.total_distance is not None:
        out["pair_distances"] = [float(d) for d in fold_h3.pair_distances]
        out["gap_to_second"] = float(fold_h3.second_distance - fold_h3.total_distance)
    return out


def world_report(record, fold_h3s=None) -> dict:
    """{"world": {...}, "folds": {"0": ..., "3": ...}} of one valid world: counts only."""
    inp = record.inputs
    fold_h3s = list(fold_h3s) if fold_h3s is not None else [None] * len(record.folds)
    folds = [fold_report(fr, inp, h3) for fr, h3 in zip(record.folds, fold_h3s)]
    full_units = {**inp.class_units, **relation_units(inp.reports, {s: 1.0 for s in inp.sources}, inp.vocab)}
    full = claim_scores(initial_facts(full_units, inp.vocab), inp.rules, inp.vocab)
    sets = [set(fr.groups) for fr in record.folds]
    times = Counter(c for s in sets for c in s)
    jaccard = {}
    for g in GROUPS:
        per_fold = [{c for c in fr.groups if fr.groups[c] == g} for fr in record.folds]
        jaccard[g] = {"intersection": sum(len(a & b) for a, b in combinations(per_fold, 2)),
                      "union": sum(len(a | b) for a, b in combinations(per_fold, 2))}
    report_atoms = Counter(a for fr in record.folds for a in {r.atom for r in fr.eval_reports})
    world = {
        "n_reports": len(inp.reports),
        "r4_full": _r4(set(full), inp.rules),
        "claims_scored_in": _histogram(times.values()),
        "jaccard": jaccard,
        "atom_report_overlap": sum(1 for n in report_atoms.values() if n > 1),
    }
    return {"world": world, "folds": {str(i): f for i, f in enumerate(folds)}}  # keyed by the fold index (a list may hold numbers only)


# ----------------------------------------------------------------------------------------------- after the run (aggregate)
def aggregate(world_reports) -> dict:
    """The per-world counts pooled over worlds: for each scalar count of a fold, the min, median and max over the world-folds. D's composition
    by deriving rule and by polarity is pooled over all world-folds: a key that does not occur in a fold counts as 0 there."""
    folds = [f for r in world_reports for f in r["folds"].values()]

    def pool(records):
        first = records[0]
        if isinstance(first, dict):
            return {k: pool([r[k] for r in records if k in r]) for k in sorted({k for r in records for k in r})}
        if isinstance(first, list):
            return {}
        return _five(records)

    if not folds:
        return {}
    out = pool(folds)
    for name in ZERO_KEYED:
        out[name] = {k: _five([f[name].get(k, 0) for f in folds]) for k in sorted({k for f in folds for k in f[name]})}
    return out


def correct_wrong_summary(worlds_cells) -> dict:
    """{group: {"correct": {min, median, max}, "wrong": {...}}} over all world-folds, from A37's {(fold, group): (correct, wrong)} per
    world: the per-component distributions of the correct and wrong counts in aggregate."""
    out = {}
    for g in GROUPS:
        cells = [cw for cells in worlds_cells for (f, grp), cw in cells.items() if grp == g]
        out[g] = {"correct": _five([c for c, _ in cells]), "wrong": _five([w for _, w in cells])}
    return out


def selection_effects(attempts) -> dict:
    """The acceptance rate and the structural properties of accepted and rejected worlds: `attempts` the run's AttemptRecords. Accepted:
    eligible; rejected: valid but ineligible. Properties (counts only): the universe size and the claims per component, over their
    folds, as min, median and max."""
    attempts = list(attempts)
    valid = [a for a in attempts if a.status in ("eligible", "ineligible") and a.record is not None]
    eligible = [a for a in valid if a.status == "eligible"]

    def properties(records):
        folds = [fr for a in records for fr in a.record.folds]
        if not folds:
            return {"n": 0}
        return {"n": len(records), "n_universe": _five([len(fr.groups) for fr in folds]),
                "n_claims": {g: _five([sum(1 for v in fr.groups.values() if v == g) for fr in folds]) for g in GROUPS}}

    return {"acceptance": {"n_attempts": len(list(attempts)), "n_valid": len(valid), "n_eligible": len(eligible)},
            "accepted": properties(eligible), "rejected": properties([a for a in valid if a.status == "ineligible"])}
