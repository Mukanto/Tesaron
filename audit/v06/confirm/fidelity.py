"""A40 to A44, A46, A47 (PREREG_v0.6 section 6.1): the glue that runs the independent fidelity controls F1 to F5, F7 and F8
against the production records. The independent code is in `audit.v06.indep`; this module only feeds it the blind inputs and
compares. F6 (the H3 estimator): `f6_fixture` (the sign fixture and the 16 AUCs of the hand-built fold; needs no world) and
`f6_world` (the key features, distances, chosen matching, 16 AUCs and aggregate of a selected world against `indep.h3`); a
disagreement withholds the H3 block and the S-dependent quantities of the H2 block; the run stays valid (section 6.1, Q1 (a)).

F1 to F4 are truth-free and run on every valid world before any label of it is read; F5 and F7 run on the selected worlds; F8 on
the whole attempt sequence. A returned problem list is empty iff the control passes; problems are short strings without a label,
a score or an AUC.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction

from audit.v06 import pairs as PAIRS
from audit.v06.confirm import h3 as H3
from audit.v06.confirm import h3_fixture as FX
from audit.v06.groups import assign_groups
from audit.v06.indep import auc as IA
from audit.v06.indep import folds as IF
from audit.v06.indep import groups as IG
from audit.v06.indep import h3 as IH3
from audit.v06.indep import mirror as IM
from audit.v06.indep import s12 as IS
from audit.v06.indep import selection as ISEL
from audit.v06.indep import universe as IU
from audit.v06.indep.closure import fact_key
from audit.v06.universe import evaluate_pass

__all__ = ["FidelityResult", "T_TOLERANCE", "f1", "f2", "f3", "f3_f4", "f4", "f5", "f6_fixture", "f6_world", "f7", "f8",
           "independent_scores", "result", "run_f1_f4"]

T_TOLERANCE = 1e-12


@dataclass(frozen=True)
class FidelityResult:
    code: str  # F1 ... F8
    ok: bool
    detail: str = ""
    fold: int | None = None  # the evaluation fold of the first problem, if it has one


def result(code: str, problems) -> FidelityResult:
    problems = list(problems)
    m = re.match(r"(?:world \d+ )?fold (\d+)", problems[0]) if problems else None
    return FidelityResult(code, not problems, "; ".join(problems[:3]), int(m.group(1)) if m else None)


# ------------------------------------------------------------------------------------------------ F1 to F4 (truth-free)
def f1(record) -> list:
    inp = record.inputs
    return IF.compare(record.assignment, [fr.eval_reports for fr in record.folds], [fr.train_reports for fr in record.folds], inp.vocab,
                      inp.reports, record.split_seed, len(record.folds))


def _compare_record(mine: dict, theirs: dict, where: str) -> list:
    problems = []
    for s, row in mine["sources"].items():
        got = theirs["sources"][s]
        if (row["n_s"], row["c_s"], row["d_s"]) != (got["n_s"], got["c_s"], got["d_s"]):
            problems.append(f"{where}: n_s, c_s or d_s of a source differs")
    if mine["implicated"] != sorted(theirs["implicated_row_ids"]):
        problems.append(f"{where}: the implicated rows differ")
    if mine["n_conflict_atoms"] != theirs["n_conflict_atoms"]:
        problems.append(f"{where}: the number of conflict atoms differs")
    return problems


def f2(record) -> list:
    inp = record.inputs
    problems = []
    for fr in record.folds:
        mine = IS.estimate(fr.train_reports, inp.class_units, inp.rules, inp.vocab, inp.sources)
        problems += _compare_record(mine, fr.arms.record_L, f"fold {fr.fold} training")
        if mine["M"] != dict(zip(inp.sources, PAIRS.source_counts(PAIRS.opportunity_reports(fr.train_reports, inp.class_units),
                                                                   inp.sources))):
            problems.append(f"fold {fr.fold} training: M_s differs")
        mine_in = IS.estimate(fr.eval_reports, inp.class_units, inp.rules, inp.vocab, inp.sources)
        problems += _compare_record(mine_in, fr.arms.record_IN, f"fold {fr.fold} in-sample")
    return problems


def independent_scores(record) -> list:
    """The independent scores of every arm of every fold: [{arm: {fact key: score}}] (an input of F3 and F4, not a check)."""
    inp = record.inputs
    return [{arm: IU.arm_scores(inp.class_units, fr.eval_reports, sup, inp.rules, inp.vocab)
             for arm, sup in fr.arms.supports.items()} for fr in record.folds]


def f3(record, mine=None) -> list:
    """F3: the scores of every claim, arm and fold, and the first test of R1-5."""
    inp = record.inputs
    mine = independent_scores(record) if mine is None else mine
    out = []
    for fr, m in zip(record.folds, mine):
        out += [f"fold {fr.fold}: {p}" for p in
                IU.compare_pass(inp.class_units, fr.eval_reports, fr.arms.supports, fr.scores, inp.rules, inp.vocab, m)]
    return out


def f4(record, mine=None) -> list:
    """F4: the universe and the groups, and the second test of R1-5."""
    inp = record.inputs
    mine = independent_scores(record) if mine is None else mine
    out = []
    for fr, m in zip(record.folds, mine):
        out += [f"fold {fr.fold}: {p}" for p in
                IG.compare_pass({arm: set(sc) for arm, sc in m.items()}, fr.groups, inp.class_units, fr.eval_reports)]
    return out


def f3_f4(record) -> tuple:
    """(problems of F3, problems of F4)."""
    mine = independent_scores(record)
    return f3(record, mine), f4(record, mine)


def run_f1_f4(record) -> list:
    """The four truth-free controls on one valid world, as FidelityResults, in the order F1, F2, F3, F4. Fail-fast (U6): the list
    ends with the first failed control; no later control runs."""
    out = [result("F1", f1(record))]
    if out[-1].ok:
        out.append(result("F2", f2(record)))
    if out[-1].ok:
        mine = independent_scores(record)
        out.append(result("F3", f3(record, mine)))
        if out[-1].ok:
            out.append(result("F4", f4(record, mine)))
    return out


# ---------------------------------------------------------------------------------------------- F5, F7, F8 (with labels)
def _independent_view(scores: dict, groups: dict, labels: dict) -> tuple:
    keys = {c: fact_key(*c) for c in groups}
    return ({keys[c]: scores[c] for c in groups}, {keys[c]: groups[c] for c in groups}, {keys[c]: bool(labels[c]) for c in groups})


def f5(worlds_l: list, production: dict) -> list:
    """`worlds_l`: per selected world the four (scores, groups, labels) of the learned arm; `production`: {"components": [per
    world, per fold {group: Fraction|None}], "macros": [per world, per fold], "values": [per world], "h1": H1Result or None}.
    Compares the tie-aware component AUCs, fold macros, world values and t (to 1e-12; the mean and the variance exactly)."""
    problems = []
    values = []
    for w, folds in enumerate(worlds_l):
        comps, macros = [], []
        for f, (scores, groups, labels) in enumerate(folds):
            c = IA.component_aucs(*_independent_view(scores, groups, labels))
            if c != production["components"][w][f]:
                problems.append(f"world {w} fold {f}: a component AUC differs")
            m = IA.macro(c)
            if m != production["macros"][w][f]:
                problems.append(f"world {w} fold {f}: the fold macro-AUC differs")
            comps.append(c)
            macros.append(m)
        v = IA.world_value(macros)
        if v != production["values"][w]:
            problems.append(f"world {w}: the world value differs")
        values.append(v)
    h1 = production.get("h1")
    if h1 is not None and len(values) >= 2:
        mine = IA.t_statistic(values)
        if mine["mean"] != h1.mean or mine["variance"] != h1.variance or mine["degenerate"] != h1.degenerate:
            problems.append("the mean, the variance or the degenerate flag of the t statistic differs")
        elif mine["t"] != h1.t and not abs(mine["t"] - h1.t) <= T_TOLERANCE:
            problems.append("the t statistic differs")
    return problems


def f7(worlds_l: list, production_mirror, with_t: bool = True) -> list:
    """The mirror identity by independent arithmetic, and the production check's result compared with it. `with_t=False`: the
    partial-sample variant (AUCs only)."""
    problems = []
    independent = [[_independent_view(*triple) for triple in folds] for folds in worlds_l]
    problems += IM.check_worlds(independent, with_t)
    if worlds_l and production_mirror.status != "PASS":
        problems.append("the production mirror check does not pass")
    if production_mirror.rev_values:
        values = []
        for folds in independent:
            macros = [IA.macro(IA.component_aucs(*triple)) for triple in folds]
            values.append(IA.world_value(macros))
        if [1 - v for v in values] != list(production_mirror.rev_values):
            problems.append("the reversed world values differ from the independent ones")
    return problems


def f8(attempts, selected, n_required: int, max_attempts: int) -> list:
    """`attempts`: the AttemptRecords of the run in order; `selected`: the selected attempt indices."""
    class _A:  # a plain attempt record for the independent replay
        pass

    plain = []
    for a in attempts:
        r = _A()
        r.generation_failed = a.status == "generation_failed"
        r.valid = a.status in ("eligible", "ineligible")
        r.folds = None
        if r.valid:
            r.folds = [({fact_key(*c): g for c, g in fr.groups.items()}, {fact_key(*c): bool(v) for c, v in lab.items()})
                       for fr, lab in zip(a.record.folds, a.labels)]
        plain.append(r)
    status = [a.status for a in attempts]
    return ISEL.compare(status, selected, plain, n_required, max_attempts)


# ------------------------------------------------------------------------------------------------------------------ F6
def f6_fixture() -> list:
    """F6, checks 1 and 2 on the hand-built fixture (no world): the production H3 estimator and the independent one give the same
    16 permutation AUCs and aggregate, both equal the hand formula (1 + u) / 6 per choice, and the signs are Delta_identity > 0
    and Delta_reverse < 0 with Delta_pi = AUC_pi - (1/16) sum_sigma AUC_sigma (equal to the hand values 1/3 and -1/3)."""
    fx = FX.build()
    scores = evaluate_pass(fx.class_units, fx.eval_reports, {"L": fx.degrees}, fx.rules, fx.vocab)["L"]
    groups = assign_groups(frozenset(scores), fx.class_units, fx.eval_reports)
    labels = {c: fx.label(c) for c in groups}
    theirs = H3.fold_estimate(fx.train_reports, fx.eval_reports, fx.class_units, fx.rules, fx.vocab, fx.sources, fx.degrees, groups,
                              labels, matching=fx.matching)
    mine = IH3.fold_estimate(fx.train_reports, fx.eval_reports, fx.class_units, fx.rules, fx.vocab, fx.sources, fx.degrees,
                             {fact_key(*c): v for c, v in labels.items()}, matching=fx.matching)
    problems = IH3.compare_fold(mine, theirs, "fixture")
    if list(theirs.perm_macros) != [FX.expected_macro(c) for c in range(16)]:
        problems.append("fixture: the 16 AUCs differ from the hand formula")
    sign = IH3.sign_check(list(mine["perm_macros"]))
    hand = FX.expected_sign()
    if not (sign["identity"] > 0 and sign["reverse"] < 0):
        problems.append("fixture: the sign of Delta_identity or Delta_reverse is wrong")
    if (sign["identity"], sign["reverse"], mine["S_macro"]) != (hand["identity"], hand["reverse"], hand["mean"]):
        problems.append("fixture: Delta_identity, Delta_reverse or the aggregate differ from the hand values")
    return problems


def f6_world(world_h3, record, labels_by_fold) -> list:
    """F6, check 1 on a selected world: the independent estimator, from the plain blind inputs and the labels, against the
    production `confirm.h3.WorldH3` (features, distances, matching, 16 AUCs, aggregate), fold by fold."""
    inp = record.inputs
    problems = []
    for fr, fold_h3, labels in zip(record.folds, world_h3.folds, labels_by_fold):
        mine = IH3.fold_estimate(fr.train_reports, fr.eval_reports, inp.class_units, inp.rules, inp.vocab, inp.sources,
                                 fr.arms.supports["L"], {fact_key(*c): bool(v) for c, v in labels.items()})
        problems += IH3.compare_fold(mine, fold_h3, f"fold {fr.fold}")
    return problems

