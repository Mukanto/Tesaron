"""S-13, the plain count, in two ways.

First way: over the checks. A source takes part in T checks, each counted once, H of which hold: d = (H + 1) / (T + 2).

Second way, from S-12: d = (m - c + 1) / (m + 2), c = the source's reports the frozen estimator implicates, m = its
reports that stand in at least one check. It is S-13 only if every checked report stands in exactly one check, the
reports of a check come from different sources and every implicated report stands in a check; otherwise it raises
`NotApplicable`.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction

from worldgen import measures

from evaluation import degrees as estimator  # noqa: E402  (path set up by paths)

from audit.v05.estimator import estimate_support  # noqa: E402

from counting import checks

__all__ = ["NotApplicable", "from_checks", "from_s12"]


class NotApplicable(RuntimeError):
    """The second way does not give S-13 for this world. The message holds no value."""


def from_checks(adapted) -> dict:
    """{source: Fraction}, the first way."""
    held = {s: 0 for s in adapted.sources}
    total = {s: 0 for s in adapted.sources}
    for check in checks.by_truth_table(adapted):
        for owner in {m.owner for m in check.members} - {checks.CLASS_FACTS}:
            total[owner] += 1
            held[owner] += check.holds
    return {s: Fraction(held[s] + 1, total[s] + 2) for s in adapted.sources}


def _implicated(adapted) -> tuple:
    """The row ids S-12 implicates, by the frozen estimator.

    The local calculation where it covers the world, as `evaluation.arms` does; it refuses other worlds, and those take
    the general estimator (about 20 s for a world of the normal size)."""
    try:
        estimator.exact_degrees(adapted, "rules", "local")  # its guards: the normal theory and report schedule
        implicated, _ = measures.local_oracle(adapted.reports, measures.observed_classes(adapted.class_units))
        return tuple(implicated)
    except ValueError:
        _, record = estimate_support(adapted.reports, adapted.class_units, adapted.rules, adapted.vocabulary,
                                     adapted.sources)
        return tuple(record["implicated_row_ids"])


def from_s12(adapted) -> dict:
    """{source: Fraction}, the second way; `NotApplicable` if one of its three conditions fails."""
    found = checks.by_scan(adapted)
    times: Counter = Counter()
    for check in found:
        owners = [m.owner for m in check.members if m.report]
        if len(set(owners)) != len(owners):
            raise NotApplicable("a check holds two reports of one source")
        times.update(m.report for m in check.members if m.report)
    if any(n != 1 for n in times.values()):
        raise NotApplicable("a report stands in several checks")
    implicated = set(_implicated(adapted))
    if not implicated <= set(times):
        raise NotApplicable("an implicated report stands in no check")
    checked = {s: 0 for s in adapted.sources}
    wrong = {s: 0 for s in adapted.sources}
    for row in adapted.reports:
        checked[row.source] += row.row_id in times
        wrong[row.source] += row.row_id in implicated
    return {s: Fraction(checked[s] - wrong[s] + 1, checked[s] + 2) for s in adapted.sources}
