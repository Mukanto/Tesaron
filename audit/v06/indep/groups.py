"""F4 (PREREG_v0.6 section 6.1): the groups OC, OR and D written again, and the second mandatory test of R1-5: OC, OR and D are
mutually exclusive and exhaustive, and unchanged when the degrees change.

OC: positive class claims whose class unit has status OBSERVED and mu+ > 0. OR: relation claims with at least one report of the
same atom and polarity in the evaluation fold. D: every other claim of the universe. Membership depends on no score and no arm.
"""

from __future__ import annotations

from audit.v06.indep.closure import fact_key

__all__ = ["GROUPS", "assign", "compare_pass", "memberships"]

GROUPS = ("OC", "OR", "D")


def _key(atom) -> tuple:
    return (atom.pred, tuple(atom.args))


def _is_oc(fact, unit_of) -> bool:
    ch, pred, args = fact
    unit = unit_of.get((pred, args)) if pred.startswith("c") else None
    return ch == "POS" and unit is not None and unit.status.name == "OBSERVED" and unit.mu_pos.value > 0.0


def _is_or(fact, reported) -> bool:
    return not fact[1].startswith("c") and fact in reported


def memberships(fact, class_units, eval_reports) -> list:
    """The groups whose condition the claim meets (D = meets neither of the other two); exactly one for every claim."""
    unit_of = {_key(a): u for a, u in class_units.items()}
    reported = {(r.polarity.name, *_key(r.atom)) for r in eval_reports}
    return _memberships(fact, unit_of, reported)


def _memberships(fact, unit_of, reported) -> list:
    oc, rel = _is_oc(fact, unit_of), _is_or(fact, reported)
    return [g for g, hit in (("OC", oc), ("OR", rel), ("D", not oc and not rel)) if hit]


def assign(universe, class_units, eval_reports) -> dict:
    """{fact key: group} for every fact key of `universe` (keys are (channel name, pred, args))."""
    unit_of = {_key(a): u for a, u in class_units.items()}
    reported = {(r.polarity.name, *_key(r.atom)) for r in eval_reports}
    out = {}
    for fact in universe:
        hit = _memberships(fact, unit_of, reported)
        if len(hit) != 1:
            raise ValueError("a claim does not belong to exactly one group")
        out[fact] = hit[0]
    return out


def compare_pass(universes_by_arm: dict, production_groups: dict, class_units, eval_reports) -> list:
    """`universes_by_arm`: {arm: set of fact keys}; `production_groups`: {claim: group}. Test (2): the groups of the production
    universe equal the independent groups, partition it exactly (one valid group per claim) and are the same when computed from
    the universe of any other arm."""
    problems = []
    theirs = {fact_key(*c): g for c, g in production_groups.items()}
    for arm, universe in universes_by_arm.items():
        try:
            mine = assign(universe, class_units, eval_reports)
        except ValueError:
            problems.append(f"test (2): the groups of arm {arm} are not mutually exclusive and exhaustive")
            continue
        if set(theirs) != set(mine):
            problems.append(f"arm {arm}: the grouped claim set differs from the production groups")
        elif any(theirs[k] != mine[k] for k in mine):
            problems.append(f"arm {arm}: {sum(1 for k in mine if theirs[k] != mine[k])} group(s) differ")
    return problems
