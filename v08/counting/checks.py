"""The checks of a world, found in two ways that share no code; only the form of a result is common.

A statement is a report or an admitted class fact (the admission of S-12). Each speaks about one boolean variable: a
relation atom, or the class of an entity (the two classes are complementary). A check is
(i)  an unordered pair of reports on the same relation atom; it holds if the two values are equal;
(ii) one statement for each of the three atoms of a grounded exclusive-or constraint, x != y; it holds if the three
     values can be true together.

`by_truth_table` derives the constraints from the rules of the system input; a rule set that is not exactly a set of
exclusive-or constraints of three atoms is refused. `by_scan` has the two constraints of the specification written out
and refuses any rules but the eight that say the same.

Canonical form of both: a sorted tuple of `Check`, the members of a check sorted; a class fact has the report id "".
"""

from __future__ import annotations

from itertools import combinations, permutations, product
from typing import NamedTuple

from worldgen import measures

from audit.v04.diagnosis import KIND_CLS, kind_of  # noqa: E402  (path set up by the adapter)
from tesaron.atoms import class_pred  # noqa: E402
from tesaron.decoder.datalog import is_variable  # noqa: E402
from tesaron.enums import Channel, EpistemicStatus  # noqa: E402

__all__ = ["CLASS_FACTS", "KINDS", "Check", "Constraint", "RuleSetError", "Slot", "Statement", "by_scan",
           "by_truth_table", "same_checks", "xor_constraints"]

CLASS_FACTS = "class_facts"  # the owner of the class facts
KINDS = ("pair", "with_class_fact", "three_reports")


class RuleSetError(ValueError):
    """The rules are not the exclusive-or constraints the way at hand covers."""


class Statement(NamedTuple):
    report: str  # the row id, "" for a class fact
    owner: str  # the source, or CLASS_FACTS
    value: int  # of the variable; of a class variable it is the position of the class


class Check(NamedTuple):
    members: tuple  # of Statement, sorted
    holds: bool

    @property
    def kind(self) -> str:
        if len(self.members) == 2:
            return "pair"
        return "three_reports" if self.members[0].report else "with_class_fact"  # a class fact sorts first


def same_checks(first: tuple, second: tuple) -> bool:
    """Two canonical results name the same checks, each as often."""
    return first == second


# ================================================================================ first way: from the rules
CLASSES = (class_pred(0), class_pred(1))  # the value of a class variable is the position of the class here
CLASS = "class"  # the predicate of a class variable


class Slot(NamedTuple):
    pred: str  # a relation predicate, or CLASS
    args: tuple  # variables


class Constraint(NamedTuple):
    slots: tuple  # three Slot
    parity: int  # the three values can be true together iff their sum has this parity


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


def _statements(adapted) -> dict:
    """{(predicate or CLASS, entities): [Statement]} of the reports and the admitted class facts."""
    if {a.pred for a in adapted.vocabulary if kind_of(a) == KIND_CLS} != set(CLASSES):
        raise ValueError("the estimators cover two complementary classes only")
    out: dict = {}
    for r in adapted.reports:
        if kind_of(r.atom) == KIND_CLS:
            raise ValueError("a report names a class atom")
        value = 1 if r.polarity is Channel.POS else 0
        out.setdefault((r.atom.pred, r.atom.args), []).append(Statement(r.row_id, r.source, value))
    for entity, preds in measures.observed_classes(adapted.class_units).items():  # membership >= 0.7, as S-12
        out[CLASS, (entity,)] = [Statement("", CLASS_FACTS, CLASSES.index(pred)) for pred in preds]
    return out


def by_truth_table(adapted) -> tuple:
    """Every check of the adapted system input of A."""
    constraints = xor_constraints(adapted.rules)
    statements = _statements(adapted)
    out = []
    for (pred, _), found in statements.items():
        if pred != CLASS:
            out += [Check(tuple(sorted(two)), two[0].value == two[1].value) for two in combinations(found, 2)]
    for constraint in constraints:
        variables = sorted({v for slot in constraint.slots for v in slot.args})
        for entities in permutations(adapted.entities, len(variables)):  # x != y
            theta = dict(zip(variables, entities))
            found = [statements.get((slot.pred, tuple(theta[v] for v in slot.args)), ()) for slot in constraint.slots]
            for members in product(*found):
                out.append(Check(tuple(sorted(members)), sum(m.value for m in members) % 2 == constraint.parity))
    return tuple(sorted(out))


# ============================================================================= second way: the direct scan
_X, _XY = ("X",), ("X", "Y")
_SIGN = (Channel.NEG, Channel.POS)  # the channel of the values 0 and 1
_ADMITTED = 0.7  # the membership from which a class fact is admitted


def _written_out() -> frozenset:
    """The eight rules that say r1(x,y) = r0(x,y) xor c1(x) and r4(x,y) = r2(x,y) xor r3(x,y)."""
    out = set()
    for a, b in product((0, 1), repeat=2):
        out.add((("r1", _XY, _SIGN[a ^ b]), frozenset({(f"c{b}", _X, Channel.POS), ("r0", _XY, _SIGN[a])})))
        out.add((("r4", _XY, _SIGN[a ^ b]), frozenset({("r2", _XY, _SIGN[a]), ("r3", _XY, _SIGN[b])})))
    return frozenset(out)


_RULES = _written_out()


def _require_the_two_constraints(rules) -> None:
    found = [((r.head.pred, r.head.args, r.head.channel),
              frozenset((lit.pred, lit.args, lit.channel) for lit in r.body)) for r in rules]
    if len(found) != len(_RULES) or frozenset(found) != _RULES or any(len(r.body) != 2 for r in rules):
        raise RuleSetError("the rules are not the eight rules of the two constraints of the specification")


def by_scan(adapted) -> tuple:
    """Every check of the adapted system input of A."""
    _require_the_two_constraints(adapted.rules)
    if {a.pred for a in adapted.vocabulary if len(a.args) == 1} != {"c0", "c1"}:
        raise ValueError("the estimators cover two complementary classes only")

    reported: dict = {}  # {(predicate, x, y): [Statement]}
    for row in adapted.reports:
        if len(row.atom.args) != 2:
            raise ValueError("a report names a class atom")
        statement = Statement(row.row_id, row.source, int(row.polarity is Channel.POS))
        reported.setdefault((row.atom.pred, *row.atom.args), []).append(statement)

    classes: dict = {}  # {entity: [Statement]}
    for atom, unit in adapted.class_units.items():
        admitted = unit.status is EpistemicStatus.OBSERVED and unit.mu_pos.value >= _ADMITTED
        if len(atom.args) == 1 and admitted:
            classes.setdefault(atom.args[0], []).append(Statement("", CLASS_FACTS, ("c0", "c1").index(atom.pred)))

    out = []
    for found in reported.values():
        for i, first in enumerate(found):
            for second in found[i + 1:]:
                pair = (first, second) if first < second else (second, first)
                out.append(Check(pair, first.value == second.value))
    for x in adapted.entities:
        for y in adapted.entities:
            if x == y:
                continue
            for fact in classes.get(x, ()):  # r1 = r0 xor c1
                for r0 in reported.get(("r0", x, y), ()):
                    for r1 in reported.get(("r1", x, y), ()):
                        out.append(Check(tuple(sorted((fact, r0, r1))), r1.value == r0.value ^ fact.value))
            for r2 in reported.get(("r2", x, y), ()):  # r4 = r2 xor r3
                for r3 in reported.get(("r3", x, y), ()):
                    for r4 in reported.get(("r4", x, y), ()):
                        out.append(Check(tuple(sorted((r2, r3, r4))), r4.value == r2.value ^ r3.value))
    out.sort()
    return tuple(out)
