"""The first way, the recorded one: the checks of the truth table, m and h from the same-atom checks, the S-16 weights in
exact fractions, the formulas of the specification in their order with products and `math.fsum` in a scalar iteration.

All values of a step come from the q of the step before. The products R_f and W_f are taken in the order of the checks,
starting from 1.0.
"""

from __future__ import annotations

import math

from counting import checks, weighted
from worldgen import measures

from sharing.first import _degrees, agreements, expected_agreement, iterate, weight_s16

from facts import common

__all__ = ["fact_probabilities", "fact_step", "facts_of", "member_wrong", "run"]


def facts_of(found, adapted) -> dict:
    """{entity: [class checks]} of the class facts that stand in a check, sorted by entity, the checks in their order.

    A check does not name the entity of its class fact: it is the first argument of the atoms of its two reports."""
    for entity, preds in measures.observed_classes(adapted.class_units).items():
        if len(preds) > 1:
            raise common.FactError(f"two admitted class facts for {entity}")
    entity_of = {row.row_id: row.atom.args[0] for row in adapted.reports}
    out: dict = {}
    for check in found:
        if check.kind != "with_class_fact":
            continue
        named = {entity_of[member.report] for member in check.members if member.report}
        if len(named) != 1:
            raise common.FactError("the reports of a class check name different entities")
        out.setdefault(named.pop(), []).append(check)
    return {entity: out[entity] for entity in sorted(out)}


def _reporters(check) -> tuple:
    """The two sources of a class check."""
    one, two = (member.owner for member in check.members if member.report)
    return one, two


def _signed(value: float, holds: bool) -> float:
    """z times value."""
    return value if holds else -value


def fact_probabilities(its_checks, q: dict) -> tuple:
    """(R, W, pi) of one class fact from all its checks."""
    right_product = wrong_product = 1.0
    for check in its_checks:
        i, j = _reporters(check)
        p = _signed((2.0 * q[i] - 1.0) * (2.0 * q[j] - 1.0), check.holds)
        right_product *= 1.0 + p
        wrong_product *= 1.0 - p
    q_c = q[checks.CLASS_FACTS]
    wrong = (1.0 - q_c) * wrong_product
    return right_product, wrong_product, wrong / (wrong + q_c * right_product)


def member_wrong(q_i: float, q_j: float, holds: bool, pi: float) -> float:
    """w: the probability that i is wrong in a class check with j, given pi of the fact."""
    t_i, t_j = 2.0 * q_i - 1.0, 2.0 * q_j - 1.0
    p = _signed(t_i * t_j, holds)
    z_t_j = _signed(t_j, holds)
    return ((1.0 - pi) * (1.0 - q_i) * (1.0 - z_t_j) / (1.0 + p)
            + pi * (1.0 - q_i) * (1.0 + z_t_j) / (1.0 - p))


def fact_step(others, weights, facts: dict, q: dict) -> tuple:
    """(all q of the next step, {entity: pi}). `others` are the checks without a class fact, each with its weight;
    `facts` is {entity: [class checks]}. A membership of weight v adds v (1 - w) above and v below; a membership in a
    class check has the weight 1."""
    above: dict = {name: [] for name in q if name != checks.CLASS_FACTS}
    below: dict = {name: [] for name in above}
    for check, v in zip(others, weights, strict=True):
        values = [q[member.owner] for member in check.members]
        for j, member in enumerate(check.members):
            wrong = weighted.wrong_probability(values[j], values[:j] + values[j + 1:], check.holds)
            above[member.owner].append(v * (1.0 - wrong))
            below[member.owner].append(v)
    pi: dict = {}
    for entity, its_checks in facts.items():
        pi[entity] = fact_probabilities(its_checks, q)[2]
        for check in its_checks:
            i, j = _reporters(check)
            for member, other in ((i, j), (j, i)):
                above[member].append(1.0 - member_wrong(q[member], q[other], check.holds, pi[entity]))
                below[member].append(1.0)
    new = {name: (math.fsum(above[name]) + 1.0) / (math.fsum(below[name]) + 2.0) for name in above}
    new[checks.CLASS_FACTS] = (math.fsum(1.0 - value for value in pi.values()) + 1.0) / (len(pi) + 2)
    return new, pi


def _solve(names, others, weights, facts: dict) -> tuple:
    """(q, steps, at_limit, {entity: pi of the last step})."""
    last: dict = {}

    def step(q: dict) -> dict:
        new, pi = fact_step(others, weights, facts, q)
        last.update(pi)
        return new

    q, steps, at_limit = iterate(names, step)
    return q, steps, at_limit, last


def run(adapted, estimator: str) -> common.Outcome:
    """One of `common.ESTIMATORS` on the adapted system input of A."""
    if estimator not in common.ESTIMATORS:
        raise ValueError(f"unknown estimator {estimator!r}")
    found = checks.by_truth_table(adapted)
    of_pairs = agreements(found)
    facts = facts_of(found, adapted)
    names = (*adapted.sources, checks.CLASS_FACTS)
    three_reports = [check for check in found if check.kind == "three_reports"]
    weight: dict = {}
    anchor = None

    if estimator in ("s14rf", "s16f"):  # S-14RF: the rule checks alone
        solved = _solve(names, three_reports, [1.0] * len(three_reports), facts)

    if estimator in ("s14f", "s16f"):
        if estimator == "s16f":  # S-14RF is the anchor
            anchor = _degrees(adapted.sources, solved[0])
            weight = {(s, t): weight_s16(expected_agreement(anchor[s], anchor[t]), m, h)
                      for (s, t), (m, h) in of_pairs.items() if h}
        others = [check for check in found if check.kind != "with_class_fact"]
        weights = [float(weight.get(tuple(sorted(member.owner for member in check.members)), 1))
                   if check.kind == "pair" and check.holds else 1.0 for check in others]
        solved = _solve(names, others, weights, facts)

    q, steps, at_limit, pi = solved
    pairs = tuple(common.Pair(pair, m, h, weight.get(pair)) for pair, (m, h) in of_pairs.items())
    listed = tuple(common.Fact(entity, len(its_checks), pi[entity]) for entity, its_checks in facts.items())
    return common.Outcome(_degrees(adapted.sources, q), steps, at_limit, pairs, anchor, listed, q)
