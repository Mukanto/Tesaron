"""Two label-free estimators of the source degrees from world A (v0.8, step 0): S-13 `simple_count`, S-14 `weighted`.

Both read the adapted system input of A and nothing else: no truth, no reliabilities.

A statement is a report or an admitted class fact (the admission of S-12). Each speaks about one boolean variable: a
relation atom, or the class of an entity (the two classes are complementary). A check is
(i)  an unordered pair of reports on the same relation atom; it holds if the two values are equal;
(ii) one statement for each of the three variables of a grounded exclusive-or constraint of the rules; it holds if the
     three values can be true together.
The constraints are derived from the rules of the system input by a truth table; a rule set that is not exactly a set of
exclusive-or constraints of three atoms is refused.

Importing this module sets up the path to the frozen repository, which is only read.
"""

from __future__ import annotations

import math
import os
import sys
from fractions import Fraction
from itertools import combinations, product
from typing import NamedTuple

REPOSITORY = r"E:\Claude Projects\Tesaron"
os.environ["TESARON_FROZEN"] = REPOSITORY  # read by worldgen.adapter at its import
sys.dont_write_bytecode = True
if os.path.join(REPOSITORY, "v07") not in sys.path:
    sys.path.insert(0, os.path.join(REPOSITORY, "v07"))

from worldgen import measures  # noqa: E402

from audit.v04.diagnosis import KIND_CLS, kind_of  # noqa: E402  (path set up by the adapter)
from tesaron.atoms import class_pred  # noqa: E402
from tesaron.decoder.datalog import is_variable  # noqa: E402
from tesaron.enums import Channel  # noqa: E402

__all__ = ["CLASS_FACTS", "KINDS", "Check", "Constraint", "NotConverged", "RuleSetError", "Slot", "Statement",
           "checks_of", "simple_count", "weighted", "weighted_step", "wrong_probability", "xor_constraints"]

CLASSES = (class_pred(0), class_pred(1))  # the value of a class variable is the position of the class here
CLASS = "class"  # the predicate of a class variable
CLASS_FACTS = "class_facts"  # the owner of the class facts: the ninth parameter of S-14
KINDS = ("pair", "with_class_fact", "three_reports")

START = 0.75
TOLERANCE = 1e-12
MAX_STEPS = 200_000  # a numerical guard, not part of the definition (plan, note of 2026-12-28)
SCALE = 10 ** 9


class RuleSetError(ValueError):
    """The rules are not a set of exclusive-or constraints of three atoms."""


class NotConverged(RuntimeError):
    """S-14 did not converge within MAX_STEPS steps."""


class Slot(NamedTuple):
    pred: str  # a relation predicate, or CLASS
    args: tuple  # variables


class Constraint(NamedTuple):
    slots: tuple  # three Slot
    parity: int  # the three values can be true together iff their sum has this parity


class Statement(NamedTuple):
    owner: str  # the source, or CLASS_FACTS
    report: str | None  # the row id, None for a class fact
    value: int


class Check(NamedTuple):
    kind: str
    members: tuple  # of Statement
    holds: bool


# ------------------------------------------------------------------------------------------------ the rules
def _slot_value(literal) -> tuple:
    """(Slot, value the literal asserts)."""
    if not all(is_variable(a) for a in literal.args):
        raise RuleSetError("a rule names a constant")
    positive = 1 if literal.channel is Channel.POS else 0
    if literal.pred in CLASSES:
        index = CLASSES.index(literal.pred)
        return Slot(CLASS, literal.args), index if positive else 1 - index
    return Slot(literal.pred, literal.args), positive


def xor_constraints(rules) -> tuple:
    """The constraints of the rules, each from the truth table of the rules over its three variables."""
    groups: dict = {}
    for rule in rules:
        if len(rule.body) != 2:
            raise RuleSetError("a rule does not have two body literals")
        literals = [_slot_value(literal) for literal in (*rule.body, rule.head)]
        slots = frozenset(slot for slot, _ in literals)
        if len({slot.pred for slot in slots}) != 3 or len(slots) != 3:
            raise RuleSetError("a rule does not join three different atoms")
        forbidden = dict(literals[:2])  # the assignment the rule excludes: body true, head false
        head, value = literals[2]
        forbidden[head] = 1 - value
        groups.setdefault(slots, []).append(forbidden)
    out = []
    for group, excluded in groups.items():
        slots = tuple(sorted(group))
        allowed = [values for values in product((0, 1), repeat=3)
                   if not any(all(values[i] == e[slot] for i, slot in enumerate(slots)) for e in excluded)]
        parities = {sum(values) % 2 for values in allowed}
        if len(excluded) != 4 or len(allowed) != 4 or len(parities) != 1:
            raise RuleSetError("the rules of three atoms do not form an exclusive-or constraint")
        out.append(Constraint(slots, parities.pop()))
    return tuple(sorted(out))


# ------------------------------------------------------------------------------------------------ the checks
def _statements(adapted) -> dict:
    """{(predicate or CLASS, entities): [Statement]} of the reports and the admitted class facts."""
    if {a.pred for a in adapted.vocabulary if kind_of(a) == KIND_CLS} != set(CLASSES):
        raise ValueError("the estimators cover two complementary classes only")
    out: dict = {}
    for r in adapted.reports:
        if kind_of(r.atom) == KIND_CLS:
            raise ValueError("a report names a class atom")
        value = 1 if r.polarity is Channel.POS else 0
        out.setdefault((r.atom.pred, r.atom.args), []).append(Statement(r.source, r.row_id, value))
    for entity, preds in measures.observed_classes(adapted.class_units).items():  # membership >= 0.7, as S-12
        out[CLASS, (entity,)] = [Statement(CLASS_FACTS, None, CLASSES.index(pred)) for pred in preds]
    return out


def checks_of(adapted) -> tuple:
    """Every check of the adapted system input."""
    constraints = xor_constraints(adapted.rules)
    statements = _statements(adapted)
    out = []
    for (pred, _), found in statements.items():
        if pred != CLASS:
            out += [Check("pair", (a, b), a.value == b.value) for a, b in combinations(found, 2)]
    for constraint in constraints:
        variables = sorted({v for slot in constraint.slots for v in slot.args})
        for entities in product(adapted.entities, repeat=len(variables)):
            theta = dict(zip(variables, entities))
            found = [statements.get((slot.pred, tuple(theta[v] for v in slot.args)), ()) for slot in constraint.slots]
            for members in product(*found):
                kind = "with_class_fact" if any(m.report is None for m in members) else "three_reports"
                out.append(Check(kind, members, sum(m.value for m in members) % 2 == constraint.parity))
    return tuple(out)


# ------------------------------------------------------------------------------------------------ S-13
def simple_count(adapted) -> tuple:
    """({source: (H + 1) / (T + 2)}, {source: T}); a check counts once for a source."""
    held = {s: 0 for s in adapted.sources}
    total = {s: 0 for s in adapted.sources}
    for check in checks_of(adapted):
        for owner in {m.owner for m in check.members} - {CLASS_FACTS}:
            total[owner] += 1
            held[owner] += check.holds
    return {s: Fraction(held[s] + 1, total[s] + 2) for s in adapted.sources}, total


# ------------------------------------------------------------------------------------------------ S-14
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


def weighted_step(checks, q: dict) -> dict:
    """All q of the next step from the q of the step before."""
    right: dict = {name: [] for name in q}
    for check in checks:
        values = [q[m.owner] for m in check.members]
        for j, member in enumerate(check.members):
            wrong = wrong_probability(values[j], values[:j] + values[j + 1:], check.holds)
            right[member.owner].append(1.0 - wrong)
    return {name: (math.fsum(terms) + 1.0) / (len(terms) + 2) for name, terms in right.items()}


def weighted(adapted) -> tuple:
    """({source: q rounded to 1e-9, as a Fraction}, number of steps).

    It stops when the largest change of a q is below TOLERANCE and raises `NotConverged` after MAX_STEPS steps."""
    checks = checks_of(adapted)
    q = {name: START for name in (*adapted.sources, CLASS_FACTS)}
    for step in range(1, MAX_STEPS + 1):
        new = weighted_step(checks, q)
        change = max(abs(new[name] - q[name]) for name in q)
        q = new
        if change < TOLERANCE:
            return {s: Fraction(round(q[s] * SCALE), SCALE) for s in adapted.sources}, step
    raise NotConverged("S-14 did not converge")
