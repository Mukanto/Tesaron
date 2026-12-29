"""The first way, the recorded one: the checks of the truth table, m and h from the same-atom checks, P and the S-16
weights in exact fractions, the closed formulas of v0.8 with `math.fsum` in a scalar iteration."""

from __future__ import annotations

import math
from fractions import Fraction

from counting import checks, weighted

from sharing import common

__all__ = ["agreements", "expected_agreement", "iterate", "left_out_of", "run", "tail", "weight_s16", "weight_s17",
           "weighted_step"]


def agreements(found) -> dict:
    """{(s, t): (m, h)} from the same-atom checks among `found`."""
    out: dict = {}
    for check in found:
        if len(check.members) != 2:
            continue
        pair = tuple(sorted(member.owner for member in check.members))
        if pair[0] == pair[1]:
            raise ValueError("a same-atom check inside one source")
        m, h = out.get(pair, (0, 0))
        out[pair] = (m + 1, h + check.holds)
    return {pair: out[pair] for pair in sorted(out)}


def expected_agreement(q_s, q_t):
    """a: the share of agreement if both err independently; exact for fractions, in the order written for binary64."""
    return q_s * q_t + (1 - q_s) * (1 - q_t)


def tail(m: int, h: int, a: Fraction) -> Fraction:
    """P of at least h agreements among m without copying: the sum of the binomial terms."""
    return sum((math.comb(m, k) * a ** k * (1 - a) ** (m - k) for k in range(h, m + 1)), Fraction(0))


def left_out_of(m: int, h: int, a: Fraction) -> bool:
    return tail(m, h, a) < common.CUTOFF


def weight_s16(a: Fraction, m: int, h: int) -> Fraction:
    """min(1, odds of a / odds of k), k = h / (m + 2); h >= 1."""
    k = Fraction(h, m + 2)
    return min(Fraction(1), (a / (1 - a)) / (k / (1 - k)))


def weight_s17(q_s: float, q_t: float, m: int, h: int) -> float:
    """The same from the current q, binary64, in the order of the specification; h >= 1."""
    a = q_s * q_t + (1.0 - q_s) * (1.0 - q_t)
    k = h / (m + 2)
    return min(1.0, (a * (1.0 - k)) / ((1.0 - a) * k))


def weighted_step(found, weights, q: dict) -> dict:
    """All q of the next step: a membership in a check of weight v adds v (1 - w) above and v below."""
    above: dict = {name: [] for name in q}
    below: dict = {name: [] for name in q}
    for check, v in zip(found, weights, strict=True):
        values = [q[member.owner] for member in check.members]
        for j, member in enumerate(check.members):
            wrong = weighted.wrong_probability(values[j], values[:j] + values[j + 1:], check.holds)
            above[member.owner].append(v * (1.0 - wrong))
            below[member.owner].append(v)
    return {name: (math.fsum(above[name]) + 1.0) / (math.fsum(below[name]) + 2.0) for name in q}


def iterate(names, step) -> tuple:
    """(q, number of steps, at_limit): from the start until no q changes by TOLERANCE or more, or the step limit."""
    q = {name: common.START for name in names}
    for number in range(1, common.MAX_STEPS + 1):
        new = step(q)
        change = max(abs(new[name] - q[name]) for name in q)
        q = new
        if change < common.TOLERANCE:
            return q, number, False
    return q, common.MAX_STEPS, True


def _degrees(sources, q: dict) -> dict:
    return {s: Fraction(round(q[s] * common.SCALE), common.SCALE) for s in sources}


def _fixed(names, found, weights) -> tuple:
    return iterate(names, lambda q: weighted_step(found, weights, q))


def run(adapted, estimator: str) -> common.Outcome:
    """One of `common.ESTIMATORS` on the adapted system input of A."""
    if estimator not in common.ESTIMATORS:
        raise ValueError(f"unknown estimator {estimator!r}")
    found = checks.by_truth_table(adapted)
    of_pairs = agreements(found)
    names = (*adapted.sources, checks.CLASS_FACTS)
    rule_checks = [check for check in found if len(check.members) != 2]
    left_out: set = set()
    weight: dict = {}

    if estimator in ("s14r", "s15", "s16"):  # the anchor: S-14 on the rule checks alone
        anchor_q, anchor_steps, anchor_limit = _fixed(names, rule_checks, [1.0] * len(rule_checks))
        anchor = _degrees(adapted.sources, anchor_q)

    if estimator == "s14r":
        left_out = set(of_pairs)
        q, steps, at_limit = anchor_q, anchor_steps, anchor_limit
    elif estimator in ("s15", "s15c"):
        for (s, t), (m, h) in of_pairs.items():
            a = expected_agreement(anchor[s], anchor[t]) if estimator == "s15" else expected_agreement(
                Fraction(common.START), Fraction(common.START))
            if left_out_of(m, h, a):
                left_out.add((s, t))
        kept = [check for check in found if len(check.members) != 2
                or tuple(sorted(member.owner for member in check.members)) not in left_out]
        q, steps, at_limit = _fixed(names, kept, [1.0] * len(kept))
    elif estimator == "s16":
        weight = {(s, t): weight_s16(expected_agreement(anchor[s], anchor[t]), m, h)
                  for (s, t), (m, h) in of_pairs.items() if h}
        weights = [float(weight[tuple(sorted(member.owner for member in check.members))])
                   if len(check.members) == 2 and check.holds else 1.0 for check in found]
        q, steps, at_limit = _fixed(names, found, weights)
    else:  # s17: the weights of every step from the q of the step before
        def step(q: dict) -> dict:
            for (s, t), (m, h) in of_pairs.items():
                if h:
                    weight[s, t] = weight_s17(q[s], q[t], m, h)
            weights = [weight[tuple(sorted(member.owner for member in check.members))]
                       if len(check.members) == 2 and check.holds else 1.0 for check in found]
            return weighted_step(found, weights, q)

        q, steps, at_limit = iterate(names, step)

    tallies = tuple(common.Tally(pair, m, h, pair in left_out, weight.get(pair))
                    for pair, (m, h) in of_pairs.items())
    return common.Outcome(_degrees(adapted.sources, q), steps, at_limit, tallies,
                          anchor if estimator in ("s15", "s16") else None)
