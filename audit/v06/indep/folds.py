"""F1 (PREREG_v0.6 section 6.1): the fold split written again from the rule of section 3.1.

The atoms are the sorted relation atoms of the vocabulary (class atoms, whose predicate starts with "c", excluded), permuted by
`numpy.random.Generator(numpy.random.PCG64(seed)).permutation(n)`; the atom at position j of the permuted order gets fold
j mod F. The assignment does not depend on the reports. All reports of one ground atom (both polarities, all sources) go to
the fold of that atom. Atoms are read by attribute (pred, args) and keyed as (pred, args). In every evaluation pass the
evaluation reports are exactly the fold's and the training reports exactly those of the other folds (PREREG 6.1, F1,
2026-12-23): both are compared.
"""

from __future__ import annotations

import numpy as np

__all__ = ["assignment", "balance_problems", "compare", "partition"]


def _relation_keys(vocab) -> list:
    return sorted((a.pred, tuple(a.args)) for a in vocab if not a.pred.startswith("c"))


def assignment(vocab, seed: int, n_folds: int) -> dict:
    """{(pred, args): fold} for every relation atom of `vocab`."""
    keys = _relation_keys(vocab)
    order = np.random.Generator(np.random.PCG64(seed)).permutation(len(keys))
    return {keys[int(order[j])]: j % n_folds for j in range(len(keys))}


def balance_problems(assign: dict, n_folds: int) -> list:
    sizes = [sum(1 for f in assign.values() if f == k) for k in range(n_folds)]
    if max(sizes) - min(sizes) > 1:
        return [f"the atom counts of the folds differ by more than one: {sizes}"]
    return []


def partition(reports, assign: dict, n_folds: int) -> list:
    """[set of row ids of the reports of fold 0, ..., of fold F-1]."""
    out = [set() for _ in range(n_folds)]
    for r in reports:
        out[assign[(r.atom.pred, tuple(r.atom.args))]].add(r.row_id)
    return out


def compare(production_assignment: dict, production_eval_reports, production_train_reports, vocab, reports, seed: int,
            n_folds: int) -> list:
    """Disagreements (strings) between the production assignment {Atom: fold}, its evaluation report tuples and its training report
    tuples (one tuple of reports per evaluation pass, in fold order) and this module's. Empty = identical."""
    mine = assignment(vocab, seed, n_folds)
    theirs = {(a.pred, tuple(a.args)): f for a, f in production_assignment.items()}
    problems = []
    if mine != theirs:
        bad = sorted(k for k in set(mine) | set(theirs) if mine.get(k) != theirs.get(k))
        problems.append(f"the fold assignment differs on {len(bad)} atom(s)")
    problems += balance_problems(mine, n_folds)
    if [sorted(r.row_id for r in fold) for fold in production_eval_reports] != [sorted(part) for part in partition(reports, mine, n_folds)]:
        problems.append("the report partition differs")
    complements = [sorted(r.row_id for r in reports if mine[(r.atom.pred, tuple(r.atom.args))] != f) for f in range(n_folds)]
    training = [sorted(r.row_id for r in train) for train in production_train_reports]
    if training != complements:
        bad = next((f for f, (a, b) in enumerate(zip(training, complements)) if a != b), None)
        where = "" if bad is None else f"fold {bad}: "
        problems.append(f"{where}the training reports are not exactly those of the other folds")
    return problems
