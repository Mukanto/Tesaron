"""The H1 path end to end (A9, A21 to A25 and the controls F5, F7, F8): from the result of the attempt loop to the outcome and
the report data.

Order of section 8 step 11 (step 5): on the selected worlds F5, the H1 statistic, the mirror identity and F7; with fewer than N
eligible worlds the partial-sample report (component AUCs and the AUC-only mirror identity). Fail-fast (U6): the first failed
control ends the analysis at once and no later control runs. If anything is invalid no performance number is kept: the returned
result then carries no AUC, t, p or bootstrap value at all. Labels come from the attempt records (read earlier through the injected
truth access); this module reads no truth.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from audit.v06.confirm import bootstrap as BOOT
from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import mirror as MIRROR
from audit.v06.confirm import values as V
from audit.v06.confirm.failure import Failure
from audit.v06.confirm.h1 import h1_test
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


def analyze(attempts_result, bootstrap_seed: int, failure: Failure | None = None, *, crit: float | None = None) -> PrimaryResult:
    """The outcome of a run. `failure`: a failed check of the steps before the loop (the chain, the seal, the seed check), with
    `attempts_result` None if no attempt was made. `crit`: the critical value of the decision, None for the pinned one."""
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
    if full:
        lower = BOOT.lower_bound(prod["values"], BOOT.resamples(bootstrap_seed, n_eligible))
        discordant = (lower > Fraction(1, 2)) != h1.reject
    out = decide((), n_eligible, attempts_result.n_attempts, h1, n_required, attempts_result.max_attempts)
    return PrimaryResult(out, (), attempts_result, h1, lower, discordant, means, summaries, world_components,
                         tuple(prod["values"]), mirror)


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
        mirror_status=None if result.mirror is None else result.mirror.status)
