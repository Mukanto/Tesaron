"""Atom-cluster cross-fitting folds (PLAN D3).

All reports on one ground atom go together into one fold, whatever their polarity and source. Pass A: fold A trains and
fold B is evaluated; pass B: the reverse.

The v0.6 confirmatory run and the four-fold studies use `split_relation_atoms_balanced` (F = 4 balanced folds: fold f is
evaluated and the other three train); the two-fold studies used `split_relation_atoms`. Both assign once over the sorted
RELATION atoms of the vocabulary (class atoms excluded) from PCG64(seed), so an atom's fold does not depend on which reports
a given observation share omega puts into D_derive. `split_atoms` (one draw per atom present in a set of reports) is kept for
reference only; no study uses it, because its assignment would change with the reports.
"""

from __future__ import annotations

import numpy as np

from audit.v04.diagnosis import KIND_CLS, kind_of

__all__ = ["fold_reports", "fold_reports_balanced", "split_atoms", "split_relation_atoms",
           "split_relation_atoms_balanced"]


def split_relation_atoms(vocab, seed: int) -> dict:
    """{atom: "A" | "B"} for every relation atom of `vocab` (kind != class), one draw per atom in sorted order from
    PCG64(seed); independent of the reports and of omega."""
    atoms = sorted(a for a in vocab if kind_of(a) != KIND_CLS)
    rng = np.random.Generator(np.random.PCG64(seed))
    return {a: "A" if rng.random() < 0.5 else "B" for a in atoms}


def split_relation_atoms_balanced(vocab, seed: int, n_folds: int) -> dict:
    """{atom: fold in 0..F-1} for every relation atom of `vocab` (kind != class): the sorted relation atoms are permuted by
    PCG64(seed).permutation(n) and the atom at position j of the permuted order gets fold j mod F, so the folds have equal
    atom counts (+- 1). The seed is the world's split seed for every F (never varied by F); the two-fold function above is
    unchanged."""
    if isinstance(n_folds, bool) or not isinstance(n_folds, int) or n_folds < 2:
        raise ValueError("the number of folds must be an int >= 2")
    atoms = sorted(a for a in vocab if kind_of(a) != KIND_CLS)
    perm = np.random.Generator(np.random.PCG64(seed)).permutation(len(atoms))
    return {atoms[int(perm[j])]: j % n_folds for j in range(len(atoms))}


def fold_reports_balanced(reports, assignment: dict, n_folds: int) -> tuple:
    """A tuple of F tuples: the reports of each fold 0..F-1, in the order of `reports`."""
    out = [[] for _ in range(n_folds)]
    for r in reports:
        out[assignment[r.atom]].append(r)
    return tuple(tuple(part) for part in out)


def split_atoms(reports, seed: int) -> dict:
    """{atom: "A" | "B"} for every distinct atom among `reports` (reference only; the studies use split_relation_atoms)."""
    atoms = sorted({r.atom for r in reports})
    rng = np.random.Generator(np.random.PCG64(seed))
    return {a: "A" if rng.random() < 0.5 else "B" for a in atoms}


def fold_reports(reports, assignment: dict) -> dict:
    """{"A": tuple, "B": tuple}: the reports of each fold, in the order of `reports`."""
    out = {"A": [], "B": []}
    for r in reports:
        out[assignment[r.atom]].append(r)
    return {k: tuple(v) for k, v in out.items()}
