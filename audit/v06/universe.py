"""The common claim universe of a v0.6 evaluation pass (PLAN D2.3 C).

For one evaluation fold the units of every arm are the shared class units plus the relation units of that fold's reports
under the arm's support. All source degrees must lie in (0, 1], so every arm derives the same claim set U and every score
is positive; anything else is an invariant violation and the run fails.
"""

from __future__ import annotations

import math

from audit.v06.scores import claim_scores, initial_facts
from audit.v06.units import relation_units

__all__ = ["InvariantViolation", "common_universe", "evaluate_pass"]


class InvariantViolation(RuntimeError):
    """The claim universe differs between arms, or a claim scores 0 in an arm."""


def _check_support(arm: str, support: dict, eval_reports) -> None:
    for source in sorted({r.source for r in eval_reports}):
        if source not in support:
            raise ValueError(f"arm {arm!r}: no support value for source {source!r}")
    for source in sorted(support):
        v = support[source]
        v = v.value if hasattr(v, "value") else v
        if not (isinstance(v, (int, float)) and math.isfinite(v) and 0.0 < v <= 1.0):
            raise ValueError(f"arm {arm!r}: the support of source {source!r} must lie in (0, 1], got {v!r}")


def common_universe(arm_scores: dict) -> frozenset:
    """U, the claim set shared by all arms. Raises InvariantViolation if the arms differ or a score is not > 0."""
    if not arm_scores:
        raise InvariantViolation("no arm")
    arms = sorted(arm_scores)
    universe = frozenset(arm_scores[arms[0]])
    for arm in arms:
        if frozenset(arm_scores[arm]) != universe:
            raise InvariantViolation(f"arm {arm!r} has a claim set different from arm {arms[0]!r}")
        if any(not v > 0.0 for v in arm_scores[arm].values()):
            raise InvariantViolation(f"arm {arm!r} has a claim that does not score above 0")
    return universe


def evaluate_pass(class_units: dict, eval_reports, arm_supports: dict, rules, vocab) -> dict:
    """{arm: {claim: score}} of one evaluation pass. Every arm has the same claim set and every score is > 0."""
    for arm in sorted(arm_supports):
        _check_support(arm, arm_supports[arm], eval_reports)
    out = {}
    for arm in sorted(arm_supports):
        units = {**class_units, **relation_units(eval_reports, arm_supports[arm], vocab)}
        out[arm] = claim_scores(initial_facts(units, vocab), rules, vocab)
    common_universe(out)
    return out
