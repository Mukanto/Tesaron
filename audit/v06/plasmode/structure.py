"""The fixed real structure of one world, built once per world by the sealed runner (PLAN, designer's plasmode procedure,
"Fixed real structure").

Per world: the 60 class units with their real typicality values and, from the sealed label interface, their reference truth T_u;
per evaluation fold (F = 4, balanced atom-cluster folds, split seed 720000 + i): the compiled max-min instances, the OC / OR / D
groups, the correctness of every claim (sealed), eligibility (each component holds a correct and a wrong claim, else the run
stops), the matched within-pair H3's pairing of the sources (label-free, `audit.v06.pairs`: M_s and n_s of the training fold, the
evaluation-side structural access and coverage profile (r_s^OC, k_s^OR, k_s^D) of the evaluation fold, the optimal matching, the 2^pairs within-pair permutations, identity first), and the
blame structure of the TRAINING fold: n_s and c_s of the real S-12 run, the opportunity reports M_s (reports
whose (polarity, atom) fact has supply count 1, by the frozen estimator's own supply count; label-free), their wrongness W_s
(sealed) and the invariants c_s <= M_s, C <= M.

`labels` is an object with `claim_correct_array`, `class_truth` and `report_wrong` (`audit.v06.sealed_labels.SealedLabels`); this
module does not import the label interface. Everything returned lives in the sealed process's memory only.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from audit.v06.estimate import learn_support
from audit.v06.folds import fold_reports_balanced, split_relation_atoms_balanced
from audit.v06.groups import GROUPS, assign_groups
from audit.v06.pairs import access_profile, opportunity_reports, pair_sources, within_pair_permutations
from audit.v06.plasmode.compiled import CompiledFold, compile_fold
from audit.v06.plasmode.errors import PlasmodeError, WorldIneligible

__all__ = ["FoldStruct", "N_FOLDS", "WorldStruct", "build_world_struct"]

N_FOLDS = 4


@dataclass(frozen=True, repr=False)
class FoldStruct:
    compiled: CompiledFold
    eval_reports: tuple
    comp_rows: tuple  # per component (OC, OR, D): the rows of the claims
    comp_correct: tuple  # SEALED: per component, the correctness flags of those rows
    n_s: np.ndarray  # training reports per source
    c_s: np.ndarray  # implicated reports per source (the real S-12)
    M_s: np.ndarray  # opportunity reports per source (supply count 1)
    W_s: np.ndarray  # SEALED: wrong opportunity reports per source
    opp_source: np.ndarray  # source index of each opportunity report, by row id
    opp_wrong: np.ndarray  # SEALED: wrongness of each opportunity report
    pair_perms: np.ndarray  # (2^pairs, n_sources): the within-pair permutations of the S arm (identity first); label-free

    @property
    def M(self) -> int:
        return int(self.M_s.sum())

    @property
    def W(self) -> int:
        return int(self.W_s.sum())

    @property
    def C(self) -> int:
        return int(self.c_s.sum())

    def __repr__(self) -> str:  # the label columns never reach a log line or a traceback
        return "FoldStruct()"


@dataclass(frozen=True, repr=False)
class WorldStruct:
    index: int
    sources: tuple
    class_units: dict  # the real class units (label-free; for the exactness guard)
    rules: tuple
    vocab: frozenset
    class_atoms: tuple
    typ_sorted: np.ndarray  # the world's real typicality values, ascending
    class_truth: np.ndarray  # SEALED: T_u in class_atoms order
    folds: tuple

    def __repr__(self) -> str:
        return "WorldStruct()"


def build_world_struct(index: int, inputs, labels, split_seed: int, n_folds: int = N_FOLDS) -> WorldStruct:
    sources = tuple(inputs.sources)
    src_index = {s: k for k, s in enumerate(sources)}
    class_atoms = tuple(sorted(inputs.class_units))
    typ = np.array([inputs.class_units[a].mu_pos.value for a in class_atoms])
    if not np.all(typ > 0.0):
        raise PlasmodeError("a class typicality is not positive")
    assignment = split_relation_atoms_balanced(inputs.vocab, split_seed, n_folds)
    folds = fold_reports_balanced(inputs.reports, assignment, n_folds)
    out = []
    for f in range(n_folds):
        compiled = compile_fold(inputs.class_units, folds[f], inputs.rules, inputs.vocab, sources)
        groups = assign_groups(frozenset(compiled.claims), inputs.class_units, folds[f])
        correct = labels.claim_correct_array(compiled.claims)
        comp_rows, comp_correct = [], []
        for g in GROUPS:
            rows = np.array([k for k, c in enumerate(compiled.claims) if groups[c] == g], dtype=np.int64)
            flags = correct[rows]
            if rows.size == 0 or not (flags.any() and (~flags).any()):
                raise WorldIneligible("an evaluation fold lacks a correct or a wrong claim in a component")
            comp_rows.append(rows)
            comp_correct.append(flags)
        training = tuple(r for r in inputs.reports if assignment[r.atom] != f)
        _, record = learn_support(training, inputs.class_units, inputs.rules, inputs.vocab, sources)
        opp = opportunity_reports(training, inputs.class_units)
        opp_source = np.array([src_index[r.source] for r in opp], dtype=np.int64)
        opp_wrong = labels.report_wrong(opp) if opp else np.zeros(0, dtype=bool)
        n_s = np.array([record["sources"][s]["n_s"] for s in sources], dtype=np.int64)
        c_s = np.array([record["sources"][s]["c_s"] for s in sources], dtype=np.int64)
        M_s = np.bincount(opp_source, minlength=len(sources)).astype(np.int64)
        W_s = np.bincount(opp_source[opp_wrong], minlength=len(sources)).astype(np.int64)
        if np.any(c_s > M_s) or int(c_s.sum()) > int(M_s.sum()):
            raise PlasmodeError("blame invariant violated: the implicated reports exceed the opportunity reports")
        if not set(record["implicated_row_ids"]) <= {r.row_id for r in opp}:
            raise PlasmodeError("blame invariant violated: an implicated report is outside the opportunity pool")
        profile = access_profile(inputs.class_units, folds[f], inputs.rules, inputs.vocab, sources)
        pairing = pair_sources(M_s.tolist(), n_s.tolist(), profile["OC"], profile["OR"], profile["D"])
        out.append(FoldStruct(compiled=compiled, eval_reports=tuple(folds[f]), comp_rows=tuple(comp_rows),
                              comp_correct=tuple(comp_correct), n_s=n_s, c_s=c_s, M_s=M_s, W_s=W_s,
                              opp_source=opp_source, opp_wrong=opp_wrong,
                              pair_perms=within_pair_permutations(pairing.matching, len(sources))))
    return WorldStruct(index=index, sources=sources, class_units=inputs.class_units, rules=tuple(inputs.rules),
                       vocab=inputs.vocab, class_atoms=class_atoms, typ_sorted=np.sort(typ),
                       class_truth=labels.class_truth(class_atoms), folds=tuple(out))
