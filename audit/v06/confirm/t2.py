"""A39 (PREREG_v0.6 section 3.3, R1-8, "The secondary T-2 analyses"): T-2 in v0.6 worlds, secondary and descriptive, never merged with H1.

The frozen v0.5 functions are imported and never copied: the statements of `audit.v05.statements`, `band_outcome`, `wilson_row`,
`undefined_as_fails_row`, `flat_profile_probability`, `poisson_binomial`, `tail_at_least` and `quantile_95` of `audit.v05.runner.arms`
(their hashes are in `prereg/v05/FREEZE_v0.5.json`).

Implemented here:
  T-2-L   the v0.5 replication: the degrees learned in-sample on the whole D_derive (omega = 1) by the S-12 estimator, the units of
          the class evidence and of all the world's relation reports under those degrees, the statements at the 0.50 floor (v0.5's
          S-14), three bands by midrank, at least 20 statements per band, tolerance 1/20. Over the defined worlds N_d with H_d HOLDS:
          "insufficient worlds" if N_d < 16, HOLDS if the one-sided 95% Wilson lower bound L(H_d, N_d) >= 0.80 (v0.5's rule, `wilson_row`),
          not HOLDS otherwise; undefined worlds are never HOLDS and are excluded from that share. Beside it the conservative line
          L(H_d, N) >= 0.80 over all N worlds (v0.5's arm U, `undefined_as_fails_row`), the table of PLAN R1-8 (planned, defined and
          undefined worlds, H_d, both bounds, the main decision) and the structural reasons for undefinedness (the band sizes).
          H_min(N_d) = ceil(0.80 N_d + 0.657942 sqrt(N_d)) is the number of HOLDS the rule needs among N_d defined worlds.
  T-2-Flat  v0.5's flat-profile benchmark over the defined worlds: P_w (exact) of every defined world, their sum, q_95 and the exact
          one-sided Poisson-binomial probability of at least H_d HOLDS. No common degree is used.
  the reading table of section 3.3, item 4, and its fixed sentence.

  T-2-S   (author, 2b-1 (a)) the same degrees shuffled among the sources, 20 uniform permutations per world: the frozen v0.5 functions
          `variants.permutations_of` and `variants.permuted_support`, unchanged, called with the seeder `SeedTable.seeder()`, i.e.
          `sd("perm", 20 i + p)` returns the table's seed of that pair (i the RAW attempt index; no other seed mechanism). Over the worlds where
          T-2-L is defined: the HOLDS count of the permutations per world, the undefined permutations, and the exact one-sided
          Poisson-binomial probability of at least n_holds HOLDS with the corrected probabilities (H_w + 1) / 21 (v0.5's block).
  cross-fitted T-2   (author, 2b-2 (a)) for each evaluation fold f separately: the world's cross-fitted degrees of fold f applied to the fold's
          own reports (class units as they are), the statements at the 0.50 floor of the atoms of fold f only (the relation atoms the split
          assigns to f), v0.5's band outcome per world; per fold the HOLDS, FAILS, undefined and evaluable (defined) numbers and the Wilson
          lower bound (the frozen v0.5 `wilson_row`: level and formula of v0.5, not Truth_Gate's 0.005) of the HOLDS proportion over the
          defined results only. Four rows, never pooled; no decision, no >= 0.80 comparison, no comparison with v0.5; each row is stamped
          "descriptive; not a T-2 decision; not compared with v0.5".

T-2's statements need the reference label of each statement's claim: the labels (of the in-sample, the 20 shuffled and the 4 cross-fitted
statement sets) are read through the injected truth access in the attempt loop, once, for an eligible world, after the labels of its folds
(`attempts.Hooks.t2_statements`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from audit.v05 import statements as S5
from audit.v05.runner import arms as A
from audit.v05.runner import variants as V5
from audit.v06.estimate import learn_support
from audit.v06.units import relation_units
from tesaron.enums import Belnap, Channel

__all__ = ["CROSS_FITTED_STATUS", "NO_ROW_PREFIX", "READING_FIXED_SENTENCE", "READING_ROWS", "T2Result", "UNCOVERED_SENTENCE", "WorldStatements",
           "WorldT2", "claim_of", "claims_of", "h_min", "insample_statements", "main_decision", "reading", "run", "shuffle_block",
           "world_outcome", "world_statements", "world_t2"]

READING_FIXED_SENTENCE = "T-2 cannot change any result of H1 or H3, or its reading."
# (H1, T-2, reading): the table of section 3.3, item 4, verbatim
READING_ROWS = (
    ("supported", "holds", "Ordinal discrimination on average over the components and non-deterioration by the band criterion are both "
                           "observed."),
    ("supported", "fails", "Ordinal discrimination on average over the components is observed, but the band behaviour at the 0.50 floor did "
                           "not meet the T-2 condition."),
    ("not supported", "holds", "Non-deterioration by the band criterion is observed, but ordinal discrimination on average over the components "
                               "is not confirmed."),
    ("not supported", "fails", "Neither measurement met its own success condition."),
)
INSUFFICIENT = "insufficient worlds"
CROSS_FITTED_STATUS = "descriptive; not a T-2 decision; not compared with v0.5"
NO_ROW_PREFIX = "No row of the H1 × T-2 reading table applies: "
NO_H1 = "H1 has no verdict."
NO_T2 = "T-2 has no decision (insufficient worlds)."
UNCOVERED_SENTENCE = "No prespecified row of the H1 × T-2 reading table covers the observed combination."


def _statements_under(inputs, reports, support) -> list:
    units = {**inputs.class_units, **relation_units(reports, support, inputs.vocab)}
    return S5.statements(units, inputs.rules, inputs.vocab)


def insample_support(inputs) -> dict:
    """{source: degree}: S-12 on the whole D_derive of the world (the in-sample learned degrees of T-2-L)."""
    support, _ = learn_support(inputs.reports, inputs.class_units, inputs.rules, inputs.vocab, inputs.sources)
    return support


def insample_statements(inputs) -> list:
    """The statements (frozen v0.5 `Statement`s) of the in-sample learned system of one world, truth-free: S-12 on the whole D_derive,
    the class units of the shared encoding plus the relation units of all the reports under those degrees, floor 0.50."""
    return _statements_under(inputs, inputs.reports, insample_support(inputs))


@dataclass(frozen=True)
class WorldStatements:
    """The truth-free statement sets of one world: T-2-L, the 20 permutations of T-2-S, the four cross-fitted folds."""
    l: list
    s: tuple  # 20 lists
    folds: tuple  # 4 lists


def world_statements(inputs, record, attempt: int, seeds) -> WorldStatements:
    """All the statement sets T-2 needs for one valid world (no label, no truth): `attempt` the RAW attempt index, `seeds` the seed table
    (T-2-S calls the frozen v0.5 permutation function with `seeds.seeder()`)."""
    support = insample_support(inputs)
    l_statements = _statements_under(inputs, inputs.reports, support)
    sources = sorted(inputs.sources)
    perms = V5.permutations_of(seeds.seeder(), attempt, len(sources))
    s_statements = tuple(_statements_under(inputs, inputs.reports, V5.permuted_support(sources, support, perm)) for perm in perms)
    folds = []
    for f, fr in enumerate(record.folds):
        got = _statements_under(inputs, fr.eval_reports, fr.arms.supports["L"])
        folds.append([st for st in got if record.assignment.get(st.atom) == f])  # only the atoms of fold f
    return WorldStatements(l_statements, s_statements, tuple(folds))


def world_t2(ws: WorldStatements, labels: dict) -> WorldT2:
    """T-2-L (with its flat-profile probability), the 20 permutations' outcomes and the four folds' outcomes of one world."""
    own = world_outcome(ws.l, labels)

    def outcome(statements):
        return A.band_outcome([s.degree for s in statements], [bool(labels[claim_of(s)]) for s in statements], 3, A.TOLERANCE)["outcome"]

    from dataclasses import replace

    return replace(own, s_outcomes=tuple(outcome(st) for st in ws.s), fold_outcomes=tuple(outcome(st) for st in ws.folds))


def claims_of_world(ws: WorldStatements) -> list:
    """Every distinct claim of the world's statement sets, in a fixed order (one label read)."""
    seen: dict = {}
    for group in (ws.l, *ws.s, *ws.folds):
        for st in group:
            seen.setdefault(claim_of(st), None)
    return list(seen)


def claim_of(statement) -> tuple:
    """The claim (channel, atom) a statement asserts: (POS, a) for T, (NEG, a) for F."""
    return (Channel.POS if statement.value is Belnap.T else Channel.NEG, statement.atom)


def claims_of(statements) -> list:
    return [claim_of(s) for s in statements]


@dataclass(frozen=True)
class WorldT2:
    outcome: str  # HOLDS | FAILS | UNDEFINED (the frozen constants)
    band_sizes: tuple
    errors: tuple | None
    n_statements: int
    n_wrong: int
    flat: Fraction | None  # P_w of a defined world (T-2-Flat), exact
    s_outcomes: tuple = ()  # T-2-S: the outcome of each of the 20 permutations (HOLDS | FAILS | UNDEFINED), in permutation order
    fold_outcomes: tuple = ()  # the cross-fitted T-2: the outcome of each of the four evaluation folds


def world_outcome(statements, labels: dict) -> WorldT2:
    """T-2 of one world: `statements` the in-sample statements, `labels` {claim: correct?} of their claims."""
    degrees = [s.degree for s in statements]
    flags = [bool(labels[claim_of(s)]) for s in statements]
    res = A.band_outcome(degrees, flags, 3, A.TOLERANCE)
    n_wrong = sum(1 for f in flags if not f)
    flat = A.flat_profile_probability(res["band_sizes"], n_wrong, A.TOLERANCE) if res["defined"] else None
    return WorldT2(res["outcome"], tuple(res["band_sizes"]), res["errors"], res["n"], n_wrong, flat)


def h_min(n_defined: int) -> int:
    """H_min(N_d) = ceil(0.80 N_d + 0.657942 sqrt(N_d)): the HOLDS needed among N_d defined worlds (section 3.3)."""
    return math.ceil(0.80 * n_defined + 0.657942 * math.sqrt(n_defined))


def main_decision(row: dict) -> str:
    """v0.5's rule for T-2-L: "insufficient worlds" if N_d < 16, "HOLDS" if the Wilson bound is >= 0.80, else "not HOLDS"."""
    if row["n_defined"] < A.MIN_DEFINED:
        return INSUFFICIENT
    return "HOLDS" if row["holds"] else "not HOLDS"


@dataclass(frozen=True)
class T2Result:
    worlds: tuple
    n_planned: int  # N: the eligible worlds of the run
    n_defined: int
    n_undefined: int
    n_holds: int  # H_d
    row: dict  # the frozen wilson_row over all outcomes (defined worlds only enter the share)
    row_all: dict  # the frozen undefined_as_fails_row
    decision: str  # HOLDS | not HOLDS | insufficient worlds
    h_min: int  # H_min(N_d)
    undefined_by_smallest_band: dict  # smallest band size -> number of undefined worlds (the structural reason, counts only)
    flat: dict  # {"n_defined", "n_holds", "sum_p", "q95", "p_at_least_h_d", "n_statements", "n_wrong"}
    shuffle: dict | None  # T-2-S (v0.5's block) or None if a world carries no permutation outcomes
    cross_fitted: tuple | None  # four rows {"fold", "n_holds", "n_fails", "n_undefined", "n_defined", "wilson_lower", "status"} or None


def run(worlds_t2) -> T2Result:
    worlds = tuple(worlds_t2)
    outcomes = [w.outcome for w in worlds]
    row, row_all = A.wilson_row(outcomes), A.undefined_as_fails_row(outcomes)
    defined = [w for w in worlds if w.outcome != A.UNDEFINED]
    reasons: dict = {}
    for w in worlds:
        if w.outcome == A.UNDEFINED:
            smallest = min(w.band_sizes)
            reasons[smallest] = reasons.get(smallest, 0) + 1
    ps = [w.flat for w in defined]
    flat = {"n_defined": len(defined), "n_holds": row["n_holds"],
            "sum_p": sum(ps, Fraction(0)), "q95": A.quantile_95(ps) if ps else None,
            "p_at_least_h_d": A.tail_at_least(ps, row["n_holds"]) if ps else None,
            "n_statements": sum(w.n_statements for w in defined), "n_wrong": sum(w.n_wrong for w in defined)}
    return T2Result(worlds, len(worlds), row["n_defined"], row["n_undefined"], row["n_holds"], row, row_all, main_decision(row),
                    h_min(row["n_defined"]), dict(sorted(reasons.items())), flat, shuffle_block(worlds), cross_fitted_rows(worlds))


def shuffle_block(worlds) -> dict | None:
    """T-2-S over the worlds where T-2-L is defined (v0.5's `shuffle_block`, with the frozen Poisson-binomial tail): {"n_defined_t2",
    "n_holds", "sum_h" (exact, H_w / K), "sum_u" (undefined permutations), "p_at_least" (exact)}. None without permutation outcomes."""
    worlds = list(worlds)
    if not worlds or any(len(w.s_outcomes) != V5.N_PERMUTATIONS for w in worlds):
        return None
    mine = [w for w in worlds if w.outcome != A.UNDEFINED]
    held = [sum(1 for o in w.s_outcomes if o == A.HOLDS) for w in mine]
    undefined = [sum(1 for o in w.s_outcomes if o == A.UNDEFINED) for w in mine]
    ks = [len(w.s_outcomes) for w in mine]
    corrected = [Fraction(h + 1, k + 1) for h, k in zip(held, ks)]  # (H_w + 1) / (K + 1)
    n_holds = sum(1 for w in mine if w.outcome == A.HOLDS)
    return {"n_defined_t2": len(mine), "n_holds": n_holds, "sum_h": sum((Fraction(h, k) for h, k in zip(held, ks)), Fraction(0)),
            "sum_u": sum(undefined), "p_at_least": A.tail_at_least(corrected, n_holds)}


def cross_fitted_rows(worlds) -> tuple | None:
    """Four rows, one per evaluation fold, never pooled: the HOLDS, FAILS, undefined and evaluable (defined) world numbers and the
    Wilson lower bound of the HOLDS proportion over the defined results only (the frozen `wilson_row`). No decision field."""
    worlds = list(worlds)
    if not worlds or any(len(w.fold_outcomes) != 4 for w in worlds):
        return None
    rows = []
    for f in range(4):
        row = A.wilson_row([w.fold_outcomes[f] for w in worlds])
        rows.append({"fold": f, "n_holds": row["n_holds"], "n_fails": row["n_fails"], "n_undefined": row["n_undefined"],
                     "n_defined": row["n_defined"], "wilson_lower": row["wilson_lower"], "status": CROSS_FITTED_STATUS})
    return tuple(rows)


def reading(h1, decision: str) -> tuple:
    """The H1 x T-2 reading (section 3.3, item 4): ("row", index into READING_ROWS), ("none", [reasons]) when H1 has no verdict
    (`h1` None) and/or T-2 has no decision (insufficient worlds), or ("uncovered",) when both have a result but no row covers it."""
    reasons = ([NO_H1] if h1 is None else []) + ([NO_T2] if decision == INSUFFICIENT else [])
    if reasons:
        return ("none", reasons)
    h1_key = "supported" if h1.reject else "not supported"
    t2_key = {"HOLDS": "holds", "not HOLDS": "fails"}.get(decision)
    for index, (a, b, _) in enumerate(READING_ROWS):
        if (a, b) == (h1_key, t2_key):
            return ("row", index)
    return ("uncovered",)
