"""The H1 path end to end (A9, A21 to A25 and the controls F5, F7, F8): from the result of the attempt loop to the outcome and
the report data.

Order of section 8 step 11 (step 5): on the selected worlds F5, the H1 statistic, the mirror identity and F7; with fewer than N
eligible worlds the partial-sample report (component AUCs and the AUC-only mirror identity). Fail-fast (U6): the first failed
control ends the analysis at once and no later control runs. If anything is invalid no performance number is kept: the returned
result then carries no AUC, t, p or bootstrap value at all. Labels come from the attempt records (read earlier through the injected
truth access); this module reads no truth.

The levels of the arms E and S (`arm_levels`, the head of block 7) are part of H2's side of the run and are computed outside the guard of the
further descriptive analyses (`confirm.further`); the S levels are None if F6 failed.

With a full selection (`n_required` worlds) `analyze` computes the world-level bootstrap index array ONCE (`BOOT.resamples`), uses that very array for
the lower bound and the H2 intervals, and keeps it in `PrimaryResult.bootstrap_index` (part 3c-2 B, B-K2: the post-run recomputation gets the array that
was used, never a regenerated one). With fewer worlds, and in an invalid result, it is None.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction

from audit.v06.confirm import bootstrap as BOOT
from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import further as FURTHER
from audit.v06.confirm import h2 as H2
from audit.v06.confirm import h3 as H3
from audit.v06.confirm import mirror as MIRROR
from audit.v06.confirm import values as V
from audit.v06.confirm.failure import Failure
from audit.v06.confirm.h1 import h1_test
from audit.v06.confirm.pipeline import WorldRecord
from audit.v06.confirm.report import ReportData
from audit.v06.confirm.summary import summarize
from audit.v06.confirm.verdict import INVALID, outcome as decide
from audit.v06.groups import GROUPS

__all__ = ["PrimaryResult", "analyze", "invalid_result", "learned_world_data", "report_data"]

ARM_L = "L"


@dataclass(frozen=True)
class PrimaryResult:
    outcome: str
    invalid: tuple
    attempts: object  # the AttemptsResult, or None if the run failed before any attempt
    h1: object = None
    lower_bound: Fraction | None = None
    discordant: bool = False
    component_means: dict | None = None
    component_summaries: dict | None = None  # {group: confirm.summary.Summary} over the eligible worlds
    world_components: tuple = ()  # per eligible world {group: Fraction}
    world_values: tuple = ()  # M_w of the learned arm, per eligible world
    mirror: object = None
    failure: Failure | None = None
    h3: object = None  # a confirm.h3.H3Result: the descriptive H3 comparison (None: not computed)
    h2: object = None  # a confirm.h2.H2Result
    further: object = None  # a confirm.further.Further: the descriptive analyses of phase 2b (None: not computed)
    f6: object = None  # the F6 FidelityResult (a failure withholds the H3 block and the S-dependent H2 quantities; the run stays valid)
    bootstrap_index: object = field(default=None, compare=False, repr=False)  # B-K2: the (10000, N) index array `analyze` computed once and used for the lower bound and the H2 intervals (None: no full selection)
    arm_levels: dict | None = None  # {"E": {level: Summary}, "S": the same or None (F6 failed)}: the levels of the arms, the head of block 7


def learned_world_data(attempt, arm: str = ARM_L) -> list:
    """The four (scores, groups, labels) of the evaluation folds of an attempt for `arm`."""
    return [(fr.scores[arm], fr.groups, labels) for fr, labels in zip(attempt.record.folds, attempt.labels)]


def _production_values(worlds) -> dict:
    comps = [[V.component_aucs(*triple) for triple in folds] for folds in worlds]
    macros = [[V.fold_macro(c) for c in cs] for cs in comps]
    values = [V.world_value(ms) for ms in macros]
    return {"components": comps, "macros": macros, "values": values}


def invalid_result(attempts_result, failure: Failure) -> PrimaryResult:
    """An invalid run: no number of any kind is kept."""
    return PrimaryResult(INVALID, (failure.as_pair(),), attempts_result, failure=failure)


def _f6_production(world_h3s, attempts) -> list:
    """F6 on the selected worlds: the independent estimator against the production one, world by world (the fixture checks of F6
    run before the generation, `runner.confirmatory_run`; a caller that did not run them gets them in `analyze`)."""
    problems = []
    for wh3, attempt in zip(world_h3s, attempts):
        problems += FID.f6_world(wh3, attempt.record, attempt.labels)
    return problems


class _IdentityFailure(Exception):
    """The H2 identity broke: carries the `Failure` of the invalid run (code H2_IDENTITY, where it broke)."""

    def __init__(self, failure: Failure):
        super().__init__(failure.code)
        self.failure = failure


def _levels(pairs: list) -> dict:
    """The five-number summaries of the world values and of the component AUCs of one arm: `pairs` is [(M_w, {group: AUC})] over the worlds."""
    out = {"macro": summarize([m for m, _ in pairs])}
    out.update({g: summarize([comp[g] for _, comp in pairs]) for g in GROUPS})
    return out


def _descriptive(attempts_result, index, f6_check, fixture_problems, world_components) -> tuple:
    """(H3Result, H2Result, F6 result, Further, the levels of the arms E and S) of the selected worlds, computed from their truth-free records and the labels read earlier.
    Every selected record must be a `WorldRecord`: anything else is a programming error (TypeError), never a silent skip of the
    H3 and H2 blocks."""
    attempts = attempts_result.selected_attempts
    for a in attempts:
        if not isinstance(a.record, WorldRecord):
            raise TypeError("the descriptive analyses need a WorldRecord for every selected world")
    world_h3s = [H3.world_h3(a.record, a.labels) for a in attempts]
    f6 = FID.result("F6", list(fixture_problems) + list(f6_check(world_h3s, attempts)))
    h2_worlds = []
    e_values = []
    for wh3, a in zip(world_h3s, attempts):
        m_e, comp_e = H2.e_world_values(a.record, a.labels)
        e_values.append((m_e, comp_e))
        if f6.ok:
            try:
                h2_worlds.append(H2.world_h2(wh3, m_e, comp_e))
            except H2.IdentityBroken as exc:
                raise _IdentityFailure(Failure("H2_IDENTITY", f"selected worlds, level {exc.level}", a.attempt, None)) from exc
        else:  # F6 checks the S arm: only dH2 = L - E survives (Q1 (a)); no S-dependent number is kept
            h2_worlds.append(H2.world_h2_without_s(wh3.m_l, wh3.comp_l, m_e, comp_e))
    h2 = H2.analyze(h2_worlds, index)
    if h2.mean_identity is not None:
        for level, holds in h2.mean_identity.items():
            if holds is False:  # the identity of the means broke
                raise _IdentityFailure(Failure("H2_IDENTITY", f"selected worlds (means), level {level}", None, None))
    levels = {"E": _levels(e_values), "S": _levels([(w.m_s, w.comp_s) for w in world_h3s]) if f6.ok else None}
    further = FURTHER.analyze(attempts_result, world_h3s if f6.ok else None, h2_worlds, world_components)
    return (H3.analyze(world_h3s) if f6.ok else None), h2, f6, further, levels


def analyze(attempts_result, bootstrap_seed: int, failure: Failure | None = None, *, crit: float | None = None,
            f6_check=_f6_production, f6_fixture_problems=None, descriptive: bool = True) -> PrimaryResult:
    """The outcome of a run. `failure`: a failed check of the steps before the loop (the chain, the seal, the seed check), with
    `attempts_result` None if no attempt was made. `crit`: the critical value of the decision, None for the pinned one.
    `f6_check(world_h3s, attempts)`: the F6 problems of the selected worlds (production: the independent estimator world by
    world); `f6_fixture_problems`: the problems of F6's fixture checks, run before the generation (None: run here).
    `descriptive`: True (the runner never passes anything else) computes H3, H2 and F6 and requires a `WorldRecord` for every
    selected world (TypeError otherwise); False skips them and is for unit tests that feed hand-built records to the H1 path only."""
    if failure is None and attempts_result is not None:
        failure = attempts_result.failure
    if failure is not None:
        return invalid_result(attempts_result, failure)
    n_required = attempts_result.n_required
    n_eligible = attempts_result.n_eligible
    worlds = [learned_world_data(a) for a in attempts_result.selected_attempts]
    full = n_eligible == n_required
    prod = _production_values(worlds) if worlds else {"components": [], "macros": [], "values": []}
    h1 = h1_test(prod["values"], crit=crit) if full and n_eligible >= 2 else None
    found = FID.result("F5", FID.f5(worlds, {**prod, "h1": h1}))
    if not found.ok:
        return invalid_result(attempts_result, Failure("F5", "selected worlds", None, found.fold))
    mirror = MIRROR.check(worlds, with_t=full)
    if mirror.status == MIRROR.FAIL:
        return invalid_result(attempts_result, Failure("MIRROR", "selected worlds"))
    found = FID.result("F7", FID.f7(worlds, mirror, with_t=full))
    if not found.ok:
        return invalid_result(attempts_result, Failure("F7", "selected worlds", None, found.fold))
    world_components = tuple(V.world_components(cs) for cs in prod["components"])
    means = summaries = None
    if world_components:
        summaries = {g: summarize([wc[g] for wc in world_components]) for g in GROUPS}
        means = {g: summaries[g].mean for g in GROUPS}
    lower = None
    discordant = False
    index = BOOT.resamples(bootstrap_seed, n_eligible) if full else None  # the one index array of the role bootstrap
    if full:
        lower = BOOT.lower_bound(prod["values"], index)
        discordant = (lower > Fraction(1, 2)) != h1.reject
    out = decide((), n_eligible, attempts_result.n_attempts, h1, n_required, attempts_result.max_attempts)
    if descriptive:
        fixture = FID.f6_fixture() if f6_fixture_problems is None else f6_fixture_problems
        try:
            h3, h2, f6, further, levels = _descriptive(attempts_result, index, f6_check, fixture, world_components)
        except _IdentityFailure as exc:  # a broken mathematical invariant: an invalid run, no number kept
            return invalid_result(attempts_result, exc.failure)
    else:
        h3 = h2 = f6 = further = levels = None
    return PrimaryResult(out, (), attempts_result, h1, lower, discordant, means, summaries, world_components,
                         tuple(prod["values"]), mirror, None, h3, h2, further, f6, bootstrap_index=index, arm_levels=levels)


def report_data(result: PrimaryResult) -> ReportData:
    """The numbers the report prints, as `report.ReportData` (an invalid result carries no performance number)."""
    ar = result.attempts
    reasons: dict = {}
    components: dict = {}
    counters = None  # None: every counter "not yet evaluated" (the run failed before any attempt)
    if ar is not None:
        for a in ar.attempts:
            if a.status == "invalid":
                reasons[a.reason] = reasons.get(a.reason, 0) + 1
            elif a.status == "ineligible":
                for g in {g for _, g in a.failures}:
                    components[g] = components.get(g, 0) + 1
        c = ar.counts()
        counters = {"attempts": ar.n_attempts, "generation_failures": c["generation_failed"], "validity_rejections": c["invalid"],
                    "ineligible": c["ineligible"], "eligible": c["eligible"]}
    return ReportData(
        n_attempts=0 if ar is None else ar.n_attempts, n_eligible=0 if ar is None else ar.n_eligible,
        n_required=30 if ar is None else ar.n_required, max_attempts=64 if ar is None else ar.max_attempts,
        counts={} if ar is None else ar.counts(), validity_reasons=reasons, ineligible_components=components,
        invalid=result.invalid, failure=result.failure, counters=counters, h1=result.h1, lower_bound=result.lower_bound,
        discordant=result.discordant, component_means=result.component_means, component_summaries=result.component_summaries,
        mirror_status=None if result.mirror is None else result.mirror.status, h3=result.h3, h2=result.h2,
        f6_ok=None if result.f6 is None else result.f6.ok, further=result.further, arm_levels=result.arm_levels,
        further_error=getattr(result.further, "error", None))
