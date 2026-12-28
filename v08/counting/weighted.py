"""S-14, the weighted count, in two ways.

Every source has a parameter q, all class facts together one more; all start at 3/4 and one step computes all new q
from the old ones, new q = (sum of P(right) + 1) / (n + 2) over the n memberships, errors independent. It stops after
the first step in which no q changes by 1e-12 or more, and at the latest after 50,000 steps; the q of that last step are
used in both cases, and the degree of a source is q rounded to 1e-9. The limit is a part of the definition: in rare
worlds q goes to its limit more slowly than geometrically and the first condition is never met.

First way: the closed formulas of the specification, `math.fsum`, over the checks of the truth table.
Second way: NumPy over the checks of the direct scan; the posterior is the sum over the error patterns of a check.
"""

from __future__ import annotations

import math
from fractions import Fraction
from itertools import product
from typing import NamedTuple

import numpy as np

from counting import checks

__all__ = ["MAX_STEPS", "Run", "SCALE", "START", "TOLERANCE", "arrays", "by_formula", "by_patterns", "formula_step",
           "pattern_step", "wrong_probability"]

START = 0.75
TOLERANCE = 1e-12
MAX_STEPS = 50_000  # part of the definition
SCALE = 10 ** 9


class Run(NamedTuple):
    degrees: dict  # {source: Fraction}
    steps: int
    at_limit: bool  # step MAX_STEPS still changed some q by TOLERANCE or more


def _names(adapted) -> tuple:
    return (*adapted.sources, checks.CLASS_FACTS)


# ================================================================================== first way: the formulas
def wrong_probability(q: float, others, holds: bool) -> float:
    """P(a member is wrong | the check holds or is violated); `q` is its probability of being right, `others` are those
    of the other members, errors independent. A check holds iff the number of wrong members is even."""
    product_of_others = 1.0
    for other in others:
        product_of_others *= 2.0 * other - 1.0
    t = 2.0 * q - 1.0
    if holds:
        return (1.0 - q) * (1.0 - product_of_others) / (1.0 + t * product_of_others)
    return (1.0 - q) * (1.0 + product_of_others) / (1.0 - t * product_of_others)


def formula_step(found, q: dict) -> dict:
    """All q of the next step from the q of the step before."""
    right: dict = {name: [] for name in q}
    for check in found:
        values = [q[m.owner] for m in check.members]
        for j, member in enumerate(check.members):
            wrong = wrong_probability(values[j], values[:j] + values[j + 1:], check.holds)
            right[member.owner].append(1.0 - wrong)
    return {name: (math.fsum(terms) + 1.0) / (len(terms) + 2) for name, terms in right.items()}


def by_formula(adapted) -> Run:
    """The degrees, the number of steps and whether the run ended at the limit, the first way."""
    found = checks.by_truth_table(adapted)
    q = {name: START for name in _names(adapted)}
    for step in range(1, MAX_STEPS + 1):
        new = formula_step(found, q)
        change = max(abs(new[name] - q[name]) for name in q)
        q = new
        if change < TOLERANCE:
            return Run({s: Fraction(round(q[s] * SCALE), SCALE) for s in adapted.sources}, step, False)
    return Run({s: Fraction(round(q[s] * SCALE), SCALE) for s in adapted.sources}, MAX_STEPS, True)


# ================================================================================= second way: the patterns
_MEMBERS = 3  # the largest check; a pair gets a third member that is never wrong
_PATTERNS = np.array([[bits for bits in product((0, 1), repeat=_MEMBERS) if sum(bits) % 2 == odd] for odd in (0, 1)],
                     dtype=np.intp)  # [violated][pattern][member]: 1 = that member is wrong


class Arrays(NamedTuple):
    """The checks of a world as index arrays. A pattern of a check has the position pattern * checks + check."""

    checks: int
    size: int  # the parameters and the member that is never wrong, the last
    factors: tuple  # for each member, where its factor of every pattern stands in (q, 1, 1 - q, 0)
    pattern: np.ndarray  # for every (pattern, member) that is right: the pattern ...
    owner: np.ndarray  # ... and the parameter of the member
    memberships: np.ndarray  # n of every parameter


def arrays(found, names: tuple) -> Arrays:
    index = {name: i for i, name in enumerate(names)}
    never_wrong = len(names)
    size = never_wrong + 1
    count = len(found)
    members = np.full((count, _MEMBERS), never_wrong, dtype=np.intp)
    violated = np.zeros(count, dtype=np.intp)
    for c, check in enumerate(found):
        for j, member in enumerate(check.members):
            members[c, j] = index[member.owner]
        violated[c] = not check.holds
    wrong = _PATTERNS[violated].transpose(1, 0, 2)  # [pattern][check][member]
    owners = np.broadcast_to(members, wrong.shape)
    factor = owners + size * wrong
    right = (wrong == 0) & (owners != never_wrong)
    pattern = np.broadcast_to(np.arange(wrong.shape[0] * count).reshape(wrong.shape[0], count, 1), wrong.shape)
    return Arrays(count, size, tuple(factor[:, :, j].ravel() for j in range(_MEMBERS)), pattern[right], owners[right],
                  np.bincount(members.ravel(), minlength=size)[:never_wrong])


def pattern_step(a: Arrays, q: np.ndarray) -> np.ndarray:
    """All q of the next step: the posterior of a check is the sum over its error patterns of the matching parity."""
    value = np.concatenate((q, (1.0,), 1.0 - q, (0.0,)))
    first, second, third = a.factors
    probability = value.take(first)
    probability *= value.take(second)
    probability *= value.take(third)
    of_patterns = probability.reshape(_PATTERNS.shape[1], a.checks)  # a view of `probability`
    of_patterns /= of_patterns[0] + of_patterns[1] + of_patterns[2] + of_patterns[3]
    right = np.bincount(a.owner, weights=probability.take(a.pattern), minlength=a.size)[:-1]
    return (right + 1.0) / (a.memberships + 2)


def by_patterns(adapted) -> Run:
    """The degrees, the number of steps and whether the run ended at the limit, the second way."""
    names = _names(adapted)
    a = arrays(checks.by_scan(adapted), names)
    q = np.full(len(names), START)
    for step in range(1, MAX_STEPS + 1):
        new = pattern_step(a, q)
        change = np.abs(new - q).max()
        q = new
        if change < TOLERANCE:
            degrees = {s: Fraction(round(float(q[i]) * SCALE), SCALE) for i, s in enumerate(adapted.sources)}
            return Run(degrees, step, False)
    return Run({s: Fraction(round(float(q[i]) * SCALE), SCALE) for i, s in enumerate(adapted.sources)}, MAX_STEPS, True)
