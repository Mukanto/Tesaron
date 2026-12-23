"""The further descriptive analyses of PREREG_v0.6 section 3.3 (phase 2b: A31 to A39b), gathered in one in-memory structure.

Everything here is descriptive: no verdict, no p-value, no decision, and nothing in the verdict, H1, H3, H2 or the mirror identity reads
it. It is computed from the selected worlds' truth-free records, the labels read earlier (the attempt loop) and the H3 results; when the
F6 check of the H3 estimator failed (`world_h3s` is None) every S-dependent quantity is withheld (the assignment-sensitive subset, the S
arm and the L-S difference on every subset, dHeterogeneity of E_min and E_max) and nothing S-dependent is computed at all.

    A31  E_min / E_max         `confirm.sensitivity_arms`          A32  the in-sample and true-reliability arms   `confirm.arms.summaries`
    A33  the pooled AUC (L)    `confirm.descriptive`               A34  the source-path-sensitive subset          `confirm.masks`
    A35  the assignment-sensitive subset                           A36  the contested atoms (L only)              `confirm.contested`
    A37  the >= 5/>= 5 subset  `confirm.sensitivity`               A38  the safety-wall subset                    `confirm.masks`
    A39  T-2 (L, Flat)         `confirm.t2`                        A39b the structural reports                    `confirm.structure`
The writing of files, the canonical run manifest and the output allowlist belong to phase 3.

An error here (PREREG 3.3, "An error in a descriptive analysis", author K1 (a), 2026-12-23): the contested atoms are part of `RESULTS.json`; they
are computed first and outside the guard, and an error there ends the run. An `Exception` (never a BaseException) while the rest is computed
withholds it: the result keeps the contested atoms and `error`, the exception's type name, and nothing else. The T-2 data of each selected world
comes from the attempt loop, before the verdict, so a missing one is not an error of these analyses and is refused as before.
"""

from __future__ import annotations

from dataclasses import dataclass

from audit.v06.confirm import arms as ARMS
from audit.v06.confirm import contested as CONTESTED
from audit.v06.confirm import descriptive as DESC
from audit.v06.confirm import h2 as H2
from audit.v06.confirm import h3 as H3
from audit.v06.confirm import masks as MASKS
from audit.v06.confirm import sensitivity as SENS
from audit.v06.confirm import sensitivity_arms as SARMS
from audit.v06.confirm import structure as STRUCT
from audit.v06.confirm import summary as SUMMARY
from audit.v06.confirm import t2 as T2
from audit.v06.confirm import values as V
from audit.v06.groups import GROUPS

__all__ = ["Further", "OTHER_ARMS", "analyze"]

OTHER_ARMS = ("IN", "TRUE")


@dataclass(frozen=True)
class Further:
    n: int  # eligible worlds
    s_available: bool  # False: F6 failed, the S-dependent parts are not computed
    other_arms: dict  # arm -> {"n_worlds", level -> {"summary", "n_undefined"}} (levels "macro", OC, OR, D)
    pooled: dict  # {"summary", "n_undefined"}: the L arm's pooled AUC
    sensitivity: object  # SensitivityResult (E_min, E_max)
    source_path: object  # SubsetSummary
    assignment: object | None  # SubsetSummary, None if F6 failed
    safety_wall: object  # SubsetSummary
    contested: object  # ContestedResult
    five_five: object  # FiveFive
    subset: dict  # the descriptive analyses recomputed on the >= 5/>= 5 subset: {"components", "h3", "h2"}
    five_five_values: tuple  # the world values of the worlds that remain in the >= 5/>= 5 subset
    t2: object | None  # T2Result, None without T-2 data
    structure: dict  # {"worlds", "aggregate", "correct_wrong", "selection"}
    error: str | None = None  # the type of the exception that withheld everything but `n`, `s_available` and `contested`


def _other_arm(arm, attempts) -> dict:
    with_arm = [a for a in attempts if all(arm in fr.scores for fr in a.record.folds)]
    per_world = [ARMS.summaries(arm, [fr.scores[arm] for fr in a.record.folds], [fr.groups for fr in a.record.folds], a.labels)
                 for a in with_arm]
    out = {"n_worlds": len(with_arm)}
    for level in ("macro",) + GROUPS:
        values = [w[level] for w in per_world]
        defined = [v for v in values if v is not None]
        out[level] = {"summary": SUMMARY.summarize(defined), "n_undefined": len(values) - len(defined)}
    return out


def _l_world_value(attempt):
    """M_w(L) of an eligible world from its record and labels (the same value H1 uses)."""
    return V.world_value(V.fold_macro(V.component_aucs(fr.scores["L"], fr.groups, lab)) for fr, lab in zip(attempt.record.folds, attempt.labels))


def analyze(attempts_result, world_h3s, h2_worlds, world_components) -> Further:
    """`world_h3s`: the WorldH3 of each selected world, or None if F6 failed; `h2_worlds`: the WorldH2 of each (dH2 only if F6
    failed); `world_components`: the learned arm's {group: component AUC} of each selected world."""
    attempts = list(attempts_result.selected_attempts)
    n = len(attempts)
    s_ok = world_h3s is not None
    # A36, first and outside the guard: it is part of RESULTS.json
    contested = CONTESTED.analyze([CONTESTED.world_proportion([fr.scores["L"] for fr in a.record.folds],
                                                              [fr.groups for fr in a.record.folds], a.labels) for a in attempts])
    for a in attempts:
        if a.t2 is None or len(a.t2.s_outcomes) != 20 or len(a.t2.fold_outcomes) != 4:
            raise TypeError("the further analyses need the full T-2 result (in-sample, 20 permutations, four folds) of every selected world")
    try:
        return _rest(attempts_result, attempts, world_h3s, h2_worlds, world_components, contested)
    except Exception as exc:  # noqa: BLE001  K1 (a): the section is withheld, the verdict stands
        return Further(n=n, s_available=s_ok, other_arms=None, pooled=None, sensitivity=None, source_path=None, assignment=None,
                       safety_wall=None, contested=contested, five_five=None, subset=None, five_five_values=(), t2=None, structure=None,
                       error=type(exc).__name__)


def _rest(attempts_result, attempts: list, world_h3s, h2_worlds, world_components, contested) -> Further:
    """Everything of `analyze` but the contested atoms: the part that an error withholds."""
    n = len(attempts)
    s_ok = world_h3s is not None
    perms = [[f.perm_scores for f in w.folds] for w in world_h3s] if s_ok else [None] * n
    m_l = [_l_world_value(a) for a in attempts]

    # A31
    sensitivity = SARMS.analyze([SARMS.evaluate_world(a.record, a.labels, m_l[i], world_h3s[i].m_s if s_ok else None)
                                 for i, a in enumerate(attempts)])
    # A32, A33
    other = {arm: _other_arm(arm, attempts) for arm in OTHER_ARMS}
    pooled = DESC.pooled_summary([DESC.world_pooled([fr.scores["L"] for fr in a.record.folds], a.labels) for a in attempts])

    # A34, A35, A38: the masks are built per world and fold without labels and used unchanged in every arm
    def subset(mask_of, extra_arms=True):
        worlds = []
        for a, p in zip(attempts, perms):
            inp = a.record.inputs
            keeps = [mask_of(inp, fr, p[i] if p is not None else None) for i, fr in enumerate(a.record.folds)]
            worlds.append(MASKS.subset_world(a.record.folds, a.labels, p, keeps, extra_arms))
        return MASKS.subset_summary(worlds)

    source_path = subset(lambda inp, fr, p: MASKS.source_path(inp.class_units, fr.eval_reports, inp.rules, inp.vocab, inp.sources,
                                                                set(fr.groups)))
    # A35 (a): ONE mask per world-fold, built from L's degrees under the 16 permutations of the S arm; the same object goes to all five arms
    assignment = subset(lambda inp, fr, p: MASKS.assignment(p)) if s_ok else None
    safety_wall = subset(lambda inp, fr, p: MASKS.safety_wall(fr.train_reports, inp.class_units, inp.rules, inp.vocab, set(fr.groups)))

    # A37: the subset and the descriptive analyses recomputed on it
    cells = [SENS.world_cells([fr.groups for fr in a.record.folds], a.labels) for a in attempts]
    five = SENS.five_five(cells, m_l)
    kept = list(five.kept)
    subset_descriptive = {"components": {g: SUMMARY.summarize([world_components[i][g] for i in kept]) for g in GROUPS},
                          "h3": H3.analyze([world_h3s[i] for i in kept]) if s_ok else None,
                          "h2": H2.analyze([h2_worlds[i] for i in kept], None)}

    # A39, A39b
    t2 = T2.run([a.t2 for a in attempts])
    reports = [STRUCT.world_report(a.record, world_h3s[i].folds if s_ok else None) for i, a in enumerate(attempts)]
    structure = {"worlds": reports, "aggregate": STRUCT.aggregate(reports), "correct_wrong": STRUCT.correct_wrong_summary(cells),
                 "selection": STRUCT.selection_effects(attempts_result.attempts)}
    return Further(n, s_ok, other, pooled, sensitivity, source_path, assignment, safety_wall, contested, five, subset_descriptive,
                   tuple(m_l[i] for i in kept), t2, structure)
