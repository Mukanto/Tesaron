"""Truth-free structural diagnostics of the v0.6 design (PLAN section 7, "D. The structural output allowlist").

`world_structure(i, inputs)` computes, for one valid world and both cross-fitting passes, only counts, shares and size
histograms: no claim, atom, row id, score-truth mapping or per-source learned degree is returned. `inputs` is a
`WorldInputs`; nothing here receives a `World`, a label or an AUC. `aggregate_structural` pools the per-world records into
min / median / max summaries and summed histograms.

Pass "trainA" trains on fold A and evaluates fold B; pass "trainB" the reverse. `inputs` belong to one observation share
omega (the D_derive rows of the encoding at that omega); folds are assigned over the vocabulary's relation atoms, so they do
not depend on omega.
"""

from __future__ import annotations

import statistics
from collections import Counter

import numpy as np

from audit.v04.diagnosis import KIND_CLS, kind_of
from audit.v06.estimate import c_median, learn_support, s12_closure
from audit.v06.folds import fold_reports, split_relation_atoms
from audit.v06.groups import GROUPS, assign_groups
from audit.v06.scores import claim_scores, initial_facts
from audit.v06.seeds import dev_seeds, test_vector_seed
from audit.v06.universe import common_universe, evaluate_pass
from audit.v06.units import relation_units
from tesaron.decoder.datalog import ground_instances
from tesaron.enums import Channel

__all__ = ["PASSES", "TEST_ARMS", "aggregate_structural", "summarize", "world_structure"]

PASSES = (("trainA", "A", "B"), ("trainB", "B", "A"))  # (name, training fold, evaluated fold)
TEST_ARMS = ("t30", "t60", "t90", "u1", "u2")  # the five test vectors of the score-variability measure
R4_ID = "R4"


def _share(num: int, den: int):
    return None if den == 0 else num / den


def _r4_instances(claims, rules) -> int:
    return sum(len(ground_instances(r, claims)) for r in rules if r.id == R4_ID)


def _test_supports(i: int, sources) -> dict:
    """The arms of the structural study besides the learned one: three constant vectors, two U(0.55, 0.97) draws from
    PCG64(740000 + i), and all 1.0 (for the source-path-sensitivity mask)."""
    rng = np.random.Generator(np.random.PCG64(test_vector_seed(i)))
    out = {"t30": {s: 0.30 for s in sources}, "t60": {s: 0.60 for s in sources}, "t90": {s: 0.90 for s in sources}}
    for name in ("u1", "u2"):
        out[name] = {s: float(v) for s, v in zip(sources, rng.uniform(0.55, 0.97, size=len(sources)))}
    out["all1"] = {s: 1.0 for s in sources}
    return out


def _pass_structure(train, ev, inputs, s_class: dict, tests: dict) -> tuple:
    """(record, groups) of one cross-fitting pass: `train` and `ev` are the training and the evaluated reports."""
    support, rec = learn_support(train, inputs.class_units, inputs.rules, inputs.vocab, inputs.sources)
    arms = {"learned": support, **tests}
    scores = evaluate_pass(inputs.class_units, ev, arms, inputs.rules, inputs.vocab)
    universe = common_universe(scores)
    groups = assign_groups(universe, inputs.class_units, ev)
    members = {g: [c for c in sorted(universe) if groups[c] == g] for g in GROUPS}

    composition = Counter()
    for c in members["D"]:
        composition[("cls_" if kind_of(c[1]) == KIND_CLS else "rel_") + ("pos" if c[0] is Channel.POS else "neg")] += 1

    varies = {g: sum(1 for c in cl if len({scores[a][c] for a in TEST_ARMS}) > 1) for g, cl in members.items()}
    sensitive = {g: sum(1 for c in cl if scores["all1"][c] != s_class.get(c, 0.0)) for g, cl in members.items()}
    ties = {}
    for g, cl in members.items():
        sizes = Counter(Counter(scores["learned"][c] for c in cl).values())
        ties[g] = {str(k): v for k, v in sorted(sizes.items())}

    closure_atoms = {a for _, a in s12_closure(train, inputs.class_units, inputs.rules, inputs.vocab)}
    exposed = {g: [c for c in cl if c[1] in closure_atoms] for g, cl in members.items()}
    n_s = sorted(v["n_s"] for v in rec["sources"].values())
    record = {
        "n_universe": len(universe),
        "n_claims": {g: len(members[g]) for g in GROUPS},
        "d_composition": {k: composition.get(k, 0) for k in ("rel_pos", "rel_neg", "cls_pos", "cls_neg")},
        "variability_share": {g: _share(varies[g], len(members[g])) for g in GROUPS},
        "path_sensitive_share": {g: _share(sensitive[g], len(members[g])) for g in GROUPS},
        "tie_histogram": ties,
        "r4_instances": _r4_instances(universe, inputs.rules),
        "closure_overlap_share": {g: _share(len(exposed[g]), len(members[g])) for g in GROUPS},
        "wall_excluded": {g: {"class_atoms": sum(1 for c in exposed[g] if kind_of(c[1]) == KIND_CLS),
                              "relation_atoms": sum(1 for c in exposed[g] if kind_of(c[1]) != KIND_CLS)} for g in GROUPS},
        "wall_remaining": {g: len(members[g]) - len(exposed[g]) for g in GROUPS},
        "C": float(c_median(rec)),
        "n_s": {"min": n_s[0], "median": statistics.median(n_s), "max": n_s[-1]},
        "n_conflict_atoms": rec["n_conflict_atoms"],
    }
    return record, {c: groups[c] for c in universe}


def world_structure(i: int, inputs) -> dict:
    """{"world": {...}, "passes": [record trainA, record trainB]} of development world i. Counts only."""
    _, _, split_seed = dev_seeds(i)
    folds = fold_reports(inputs.reports, split_relation_atoms(inputs.vocab, split_seed))
    tests = _test_supports(i, inputs.sources)
    s_class = claim_scores(initial_facts(inputs.class_units, inputs.vocab), inputs.rules, inputs.vocab)

    full_units = {**inputs.class_units, **relation_units(inputs.reports, tests["all1"], inputs.vocab)}
    full_universe = claim_scores(initial_facts(full_units, inputs.vocab), inputs.rules, inputs.vocab)
    r4_full = _r4_instances(set(full_universe), inputs.rules)

    records, groups_by_pass = [], []
    for name, train_fold, eval_fold in PASSES:
        rec, groups = _pass_structure(folds[train_fold], folds[eval_fold], inputs, s_class, tests)
        records.append(rec)
        groups_by_pass.append(groups)

    ga, gb = groups_by_pass
    both = set(ga) & set(gb)
    jaccard = {}
    for g in GROUPS:
        sa = {c for c, v in ga.items() if v == g}
        sb = {c for c, v in gb.items() if v == g}
        jaccard[g] = _share(len(sa & sb), len(sa | sb))
    per_source = {}
    for fold in ("A", "B"):
        counts = Counter(r.source for r in folds[fold])
        v = sorted(counts.get(s, 0) for s in inputs.sources)
        per_source[fold] = {"min": v[0], "median": statistics.median(v)}
    r4_pass = sum(r["r4_instances"] for r in records)
    world = {
        "n_reports": len(inputs.reports),
        "n_reports_fold": {f: len(folds[f]) for f in ("A", "B")},
        "reports_per_source_fold": per_source,
        "r4_instances_passes": r4_pass,
        "r4_instances_full": r4_full,
        "r4_retention": _share(r4_pass, r4_full),
        "claims_scored_twice": len(both),
        "claims_scored_once": len(set(ga) ^ set(gb)),
        "jaccard": jaccard,
        "atom_report_overlap": len({r.atom for r in folds["A"]} & {r.atom for r in folds["B"]}),
        "C_trainA": records[0]["C"],
        "C_trainB": records[1]["C"],
    }
    return {"world": world, "passes": records}


# =========================================================================================== aggregation over worlds
def summarize(values) -> dict:
    """{"n", "min", "median", "max"} of the numeric values; None values are counted in "n_undefined" and left out."""
    defined = [v for v in values if v is not None]
    out = {"n": len(defined), "n_undefined": len(values) - len(defined)}
    if defined:
        out.update({"min": min(defined), "median": statistics.median(defined), "max": max(defined)})
    return out


def _is_histogram(d: dict) -> bool:
    return bool(d) and all(isinstance(k, str) and k.isdigit() for k in d)


def _pool(records: list):
    """Pool a list of equally shaped scalar records: numbers -> summary, size histograms -> summed."""
    first = records[0]
    if isinstance(first, dict):
        keys = sorted({k for r in records for k in r})
        if all(_is_histogram(r) for r in records if r):
            total: Counter = Counter()
            for r in records:
                total.update(r)
            return {k: total[k] for k in sorted(total, key=int)}
        return {k: _pool([r[k] for r in records if k in r]) for k in keys}
    return summarize(records)


def aggregate_structural(records: list) -> dict:
    """{"world": ..., "pass": ...}: the per-world records pooled over worlds, the per-pass records over worlds and passes."""
    worlds = [r["world"] for r in records]
    passes = [p for r in records for p in r["passes"]]
    return {"world": _pool(worlds), "pass": _pool(passes)}
