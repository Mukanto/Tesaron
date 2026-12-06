"""A25 (PREREG_v0.6 section 4): the outcome and its order of precedence.

Exactly one outcome, checked in this order: INVALID (a shared score, universe, seal or mathematical-implementation invariant is
broken: any entry in `invalid`), NOT_ENOUGH (the generation attempts are complete and fewer than N eligible worlds were obtained),
SUPPORTED (N eligible worlds, no invalid check, t >= the critical value) and NOT_SUPPORTED (the same, t below it). The statistic
is H1's `confirm.h1.h1_test` result on the N eligible worlds; the outcome never reads p or the bootstrap.
"""

from __future__ import annotations

__all__ = ["INVALID", "NOT_ENOUGH", "NOT_SUPPORTED", "OUTCOMES", "SUPPORTED", "outcome"]

INVALID, NOT_ENOUGH, SUPPORTED, NOT_SUPPORTED = "invalid", "not_enough_eligible_worlds", "supported", "not_supported"
OUTCOMES = (INVALID, NOT_ENOUGH, SUPPORTED, NOT_SUPPORTED)


def outcome(invalid, n_eligible: int, n_attempts: int, h1, n_required: int = 30, max_attempts: int = 64) -> str:
    """`invalid`: the failed validity checks, a sequence of (code, stage) (empty = every check passed). `h1`: the H1Result of the
    N eligible worlds, or None. Raises ValueError for an input that is no outcome: attempts still open, or a missing or extra
    statistic."""
    if list(invalid):
        return INVALID
    if n_eligible < n_required:
        if n_attempts < max_attempts:
            raise ValueError("the generation attempts are not complete")
        return NOT_ENOUGH
    if n_eligible != n_required or h1 is None or h1.n != n_required:
        raise ValueError("a verdict needs the H1 statistic of exactly the required number of eligible worlds")
    return SUPPORTED if h1.reject else NOT_SUPPORTED
