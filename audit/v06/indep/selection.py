"""F8 (PREREG_v0.6 section 6.1 and 8 step 11): eligibility of every attempt and the selection of the first N eligible worlds,
written again from the universes, the groups and the labels.

An attempt record is read by attribute: `generation_failed` (bool), `valid` (bool, ignored if generation failed) and `folds`, a
list of (groups, labels) per evaluation fold (dicts keyed by claim), needed for valid attempts. A valid world is eligible iff in
every fold each of OC, OR and D holds at least one correct and one wrong claim. Attempts are processed in order; every attempt
counts against the maximum; the run stops at the N-th eligible world, otherwise after `max_attempts` attempts.
"""

from __future__ import annotations

__all__ = ["GROUPS", "compare", "eligible", "replay"]

GROUPS = ("OC", "OR", "D")


def eligible(folds) -> tuple:
    """(eligible?, [(fold index, group) that lack a correct or a wrong claim])."""
    failures = []
    for f, (groups, labels) in enumerate(folds):
        for g in GROUPS:
            flags = [labels[k] for k in groups if groups[k] == g]
            if not any(flags) or all(flags):
                failures.append((f, g))
    return not failures, failures


def replay(attempts, n_required: int, max_attempts: int) -> dict:
    """{"status": [one of generation_failed, invalid, ineligible, eligible, one per attempt], "selected": [attempt indices]}.
    Raises ValueError if more attempts were made than allowed or if attempts continue after the N-th eligible world."""
    attempts = list(attempts)
    if len(attempts) > max_attempts:
        raise ValueError("more attempts than the maximum")
    status, selected = [], []
    for i, a in enumerate(attempts):
        if len(selected) == n_required:
            raise ValueError("attempts continue after the last required eligible world")
        if a.generation_failed:
            status.append("generation_failed")
        elif not a.valid:
            status.append("invalid")
        elif eligible(a.folds)[0]:
            status.append("eligible")
            selected.append(i)
        else:
            status.append("ineligible")
    if len(selected) < n_required and len(attempts) != max_attempts:
        raise ValueError("the run stopped before the maximum number of attempts without enough eligible worlds")
    return {"status": status, "selected": selected}


def compare(production_status, production_selected, attempts, n_required: int, max_attempts: int) -> list:
    """Disagreements between the production statuses and selection and the replay. Empty = identical."""
    try:
        mine = replay(attempts, n_required, max_attempts)
    except ValueError as exc:
        return [str(exc)]
    problems = []
    if list(production_status) != mine["status"]:
        problems.append("the attempt statuses differ from the replay")
    if list(production_selected) != mine["selected"]:
        problems.append("the selection of eligible worlds differs from the replay")
    return problems
