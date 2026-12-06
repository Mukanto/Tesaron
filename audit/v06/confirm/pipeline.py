"""The truth-free pipeline of one valid world (PREREG_v0.6 section 8 step 11, step 2): the fold split, the S-12 estimates, the
scores, the universe and the groups of every arm. Nothing here has a label, a truth function or a world object as input; the
`WorldInputs` (reports, shared class units, rules, vocabulary, sources) and the split seed are all it takes.

An evaluation pass f scores fold f's reports with degrees learned on the other three folds. The universe is common to all arms
(`audit.v06.universe.evaluate_pass` raises InvariantViolation if an arm differs or a claim does not score above 0).
"""

from __future__ import annotations

from dataclasses import dataclass

from audit.v06.confirm.arms import FoldArms, build_fold_arms
from audit.v06.folds import fold_reports_balanced, split_relation_atoms_balanced
from audit.v06.groups import assign_groups
from audit.v06.universe import common_universe, evaluate_pass

__all__ = ["FoldRecord", "N_FOLDS", "WorldRecord", "build_world_record"]

N_FOLDS = 4


@dataclass(frozen=True)
class FoldRecord:
    fold: int
    train_reports: tuple
    eval_reports: tuple
    arms: FoldArms
    scores: dict  # arm -> {claim: score}
    universe: tuple  # the claims, sorted
    groups: dict  # claim -> "OC" | "OR" | "D"


@dataclass(frozen=True)
class WorldRecord:
    inputs: object  # audit.v06.outer.WorldInputs
    split_seed: int
    assignment: dict  # {atom: fold}
    folds: tuple  # four FoldRecord


def build_world_record(inputs, split_seed: int, true_support=None, n_folds: int = N_FOLDS) -> WorldRecord:
    assignment = split_relation_atoms_balanced(inputs.vocab, split_seed, n_folds)
    parts = fold_reports_balanced(inputs.reports, assignment, n_folds)
    folds = []
    for f in range(n_folds):
        train = tuple(r for r in inputs.reports if assignment[r.atom] != f)
        arms = build_fold_arms(train, parts[f], inputs.class_units, inputs.rules, inputs.vocab, inputs.sources, true_support)
        scores = evaluate_pass(inputs.class_units, parts[f], arms.supports, inputs.rules, inputs.vocab)
        universe = common_universe(scores)
        groups = assign_groups(universe, inputs.class_units, parts[f])
        folds.append(FoldRecord(f, train, parts[f], arms, scores, tuple(sorted(universe)), groups))
    return WorldRecord(inputs, split_seed, assignment, tuple(folds))
