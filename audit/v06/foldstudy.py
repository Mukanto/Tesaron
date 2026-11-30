"""Training sufficiency of F-fold atom-cluster cross-fitting (milestone 1d, part 1; truth-free).

World parameter m = 4, omega = 1.00 (all rows in D_derive), fold grid G_F = (2, ..., 8), the same development worlds for every F
(split seed 720000 + i, never varied by F). Folds come from `split_relation_atoms_balanced`: equal atom counts (+- 1), all
reports of an atom in one fold. For every world, every F and every evaluation fold f the frozen S-12 estimator is run on the
D_derive reports NOT in fold f (the training reports); C_{w,f} = median_s c_s. Per F, for every fold f the median over worlds
of C_{w,f} (and its range), their minimum over f and E_train(F) = (min_f median_w C_{w,f} >= 5). Also the evaluation-fold
report counts and the per-source report counts in the evaluation fold (min and median over the sources). Counts only: no
truth, no label, no AUC.

`world_fold_study(i, inputs, grid)` takes a `WorldInputs`, never a World; every F of the grid is computed (no stopping).
"""

from __future__ import annotations

import statistics
from collections import Counter
from fractions import Fraction

from audit.v06.estimate import c_median, learn_support, median_fraction
from audit.v06.folds import fold_reports_balanced, split_relation_atoms_balanced
from audit.v06.seeds import dev_seeds
from audit.v06.structural import summarize

__all__ = ["CRITERION", "G_F", "G_F_QUICK", "aggregate_fold_study", "world_fold_study"]

G_F = (2, 3, 4, 5, 6, 7, 8)
G_F_QUICK = (2, 3)
CRITERION = Fraction(5)


def world_fold_study(i: int, inputs, grid=G_F) -> dict:
    """{F: {"C": [C_{w,f}], "eval_reports": [n_f], "eval_source_min": [..], "eval_source_median": [..]}} for one world."""
    _, _, split_seed = dev_seeds(i)
    out = {}
    for n_folds in grid:
        assignment = split_relation_atoms_balanced(inputs.vocab, split_seed, n_folds)
        folds = fold_reports_balanced(inputs.reports, assignment, n_folds)
        rec = {"C": [], "eval_reports": [], "eval_source_min": [], "eval_source_median": []}
        for f in range(n_folds):
            training = tuple(r for r in inputs.reports if assignment[r.atom] != f)
            _, est = learn_support(training, inputs.class_units, inputs.rules, inputs.vocab, inputs.sources)
            rec["C"].append(c_median(est))
            counts = Counter(r.source for r in folds[f])
            per_source = sorted(counts.get(s, 0) for s in inputs.sources)
            rec["eval_reports"].append(len(folds[f]))
            rec["eval_source_min"].append(per_source[0])
            rec["eval_source_median"].append(statistics.median(per_source))
        out[n_folds] = rec
    return out


def aggregate_fold_study(records: list, grid=G_F) -> dict:
    """{F: summary}: per fold the median over worlds of C_{w,f} and its range, the minimum over folds of those medians,
    E_train(F) and the evaluation-fold report-count summaries (pooled over worlds and folds)."""
    out = {}
    for n_folds in grid:
        per_fold = [[r[n_folds]["C"][f] for r in records] for f in range(n_folds)]
        medians = [median_fraction(v) for v in per_fold]
        low = min(medians)
        pooled = lambda key: [x for r in records for x in r[n_folds][key]]  # noqa: E731
        out[n_folds] = {
            "n_folds": n_folds,
            "fold_median_C": {str(f): medians[f] for f in range(n_folds)},
            "fold_C_range": {str(f): {"min": min(per_fold[f]), "max": max(per_fold[f])} for f in range(n_folds)},
            "min_fold_median_C": low,
            "E_train": low >= CRITERION,
            "eval_reports": summarize(pooled("eval_reports")),
            "eval_source_min": summarize(pooled("eval_source_min")),
            "eval_source_median": summarize(pooled("eval_source_median")),
        }
    return out
