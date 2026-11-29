"""Degrees and statements (SPEC_v0.5 S-14).

Initial facts are `audit.v04.prestudy.fact_degrees(units, vocab, floor=0.50)`. The survival degree s(f) of a closure
fact is computed two ways that must agree:
  - cut sweep: for each distinct initial degree t, in descending order, the pass-1 closure of the facts with degree >= t;
    a closure fact gets the largest t whose closure contains it;
  - max-min fixpoint: s(f) = max over the ways to obtain f of the degree of that way (an initial fact: its own degree;
    a ground rule instance with head f: the minimum of its premises' s values), iterated to the fixpoint.
A fact not in the 0.50 closure has s = 0 (it is absent from both maps).

A statement of atom a: with s+ = s(POS, a) and s- = s(NEG, a), each 0 if absent, (T, s+) if s+ > s-, (F, s-) if s- > s+,
none if they are equal. It is derived iff mu+(a) < s and mu-(a) < s, both 0 for an atom with no unit.

Truth enters only through `correct`, which the later test run calls with a truth function; nothing else in this module
takes one.
"""

from __future__ import annotations

from dataclasses import dataclass

from audit.v04.diagnosis import check, closure_of
from audit.v04.prestudy import FLOOR, cut_facts, fact_degrees
from tesaron.atoms import Atom
from tesaron.decoder.datalog import ground_instances, instantiate
from tesaron.enums import Belnap, Channel, ComputationalStatus

__all__ = ["Statement", "assert_survival_equal", "correct", "initial_degrees", "statement_of", "statements",
           "statements_from_survival", "survival_cut_sweep", "survival_degrees", "survival_fixpoint"]


@dataclass(frozen=True)
class Statement:
    atom: Atom
    value: Belnap  # Belnap.T or Belnap.F
    degree: float  # s+ for T, s- for F; always > 0
    derived: bool


def initial_degrees(units, vocab) -> dict:
    """{fact: degree} of the initial facts with degree >= 0.50 (the interface facts at 0.50)."""
    return fact_degrees(units, vocab, FLOOR)


def survival_cut_sweep(degrees: dict, rules, vocab) -> dict:
    """{fact: s(fact)} by the cut sweep; facts with s = 0 are absent."""
    out: dict = {}
    for t in sorted(set(degrees.values()), reverse=True):
        for f in closure_of(cut_facts(degrees, t), rules, vocab):
            out.setdefault(f, t)
    return out


def survival_fixpoint(degrees: dict, rules, vocab) -> dict:
    """{fact: s(fact)} by the max-min fixpoint over the ground rule instances of the 0.50 closure; facts with s = 0 are
    absent. A rule instance with an empty body (no rule of the generator has one) is a way of degree max(degrees), the
    level of the first cut of the sweep."""
    if not degrees:
        return {}
    top = max(degrees.values())
    closure = closure_of(degrees, rules, vocab)
    instances = []  # (head fact, body facts)
    for rule in sorted(rules, key=lambda r: r.id):
        for theta in ground_instances(rule, closure):
            head = instantiate(rule.head, theta)
            if head not in vocab:
                continue
            instances.append(((rule.head.channel, head),
                              tuple((lit.channel, instantiate(lit, theta)) for lit in rule.body)))
    s = {f: degrees.get(f, 0.0) for f in closure}
    changed = True
    while changed:
        changed = False
        for head, body in instances:
            cand = min((s[b] for b in body), default=top)
            if cand > s[head]:
                s[head] = cand
                changed = True
    return {f: v for f, v in s.items() if v > 0.0}


def assert_survival_equal(by_sweep: dict, by_fixpoint: dict) -> None:
    """Stops if the two survival maps differ (same facts, same degrees)."""
    check(by_sweep.keys() == by_fixpoint.keys(), "the cut sweep and the max-min fixpoint reach different facts")
    check(all(by_sweep[f] == by_fixpoint[f] for f in by_sweep), "the cut sweep and the max-min fixpoint differ")


def survival_degrees(degrees: dict, rules, vocab, check_equal: bool = True) -> dict:
    """The survival map (by the cut sweep); with `check_equal` it is asserted equal to the max-min fixpoint."""
    by_sweep = survival_cut_sweep(degrees, rules, vocab)
    if check_equal:
        assert_survival_equal(by_sweep, survival_fixpoint(degrees, rules, vocab))
    return by_sweep


def statement_of(s_pos: float, s_neg: float):
    """(Belnap.T or Belnap.F, degree) of a statement, or None if s+ = s-."""
    if s_pos > s_neg:
        return Belnap.T, s_pos
    if s_neg > s_pos:
        return Belnap.F, s_neg
    return None


def _own_degrees(units, atom) -> tuple:
    unit = units.get(atom)
    if unit is None or unit.status is ComputationalStatus.NOT_COMPUTED:
        return 0.0, 0.0
    return unit.mu_pos.value, unit.mu_neg.value


def statements_from_survival(survival: dict, units) -> list:
    """The statements of every vocabulary atom that has one, sorted by atom."""
    atoms = sorted({a for _, a in survival})
    out = []
    for atom in atoms:
        got = statement_of(survival.get((Channel.POS, atom), 0.0), survival.get((Channel.NEG, atom), 0.0))
        if got is None:
            continue
        value, degree = got
        mu_pos, mu_neg = _own_degrees(units, atom)
        out.append(Statement(atom, value, degree, mu_pos < degree and mu_neg < degree))
    return out


def statements(units, rules, vocab, check_equal: bool = True) -> list:
    """The statements of an encoding (never needs truth)."""
    return statements_from_survival(survival_degrees(initial_degrees(units, vocab), rules, vocab, check_equal), units)


def correct(statement_value: Belnap, truth_fn, atom) -> bool:
    """True iff the statement's value equals W(atom). Test run only; never called by the density study."""
    check(statement_value in (Belnap.T, Belnap.F), "only T and F are statements")
    return bool(truth_fn(atom)) == (statement_value is Belnap.T)
