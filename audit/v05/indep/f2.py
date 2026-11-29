"""F2: survival degrees, statements and bands by the max-min fixpoint over the brute-force closure (PREREG_v0.5 section 6.1).

Written again from SPEC_v0.5 S-14 and PREREG 3.1, without audit.v05.statements, audit.v05.t2 or tesaron.decoder:
  - initial facts: the units' degrees on a channel that are >= 0.50 (a NOT_COMPUTED unit gives none), as IEEE doubles;
  - the 0.50 closure: `audit.indep.h_closure.brute_force_closure` of the initial facts;
  - s(f) = max over the ways to obtain f: its own initial degree, or, for a rule instance with head f over the closure, the
    minimum of the premises' s values; iterated to the fixpoint (instances enumerated by brute force over the entities);
  - statement of an atom: (T, s+) if s+ > s-, (F, s-) if s- > s+, none if equal (each 0 if absent); derived iff mu+ < s and
    mu- < s, with both 0 for an atom without a computed unit;
  - bands: u = (2 L + E) / (2 n) as an exact Fraction, L the statements of degree < x, E those of degree = x; band 0 if
    u < 1/3, 1 if u < 2/3, else 2.
"""

from __future__ import annotations

import itertools
from fractions import Fraction

from audit.indep.h_closure import brute_force_closure

FLOOR = 0.50
THIRD, TWO_THIRDS = Fraction(1, 3), Fraction(2, 3)


def _key(atom) -> tuple:
    return (atom.pred, tuple(atom.args))


def _is_var(arg: str) -> bool:
    return arg[:1].isupper()


def _ground(literal, theta) -> tuple:
    return (literal.channel.name, literal.pred, tuple(theta[a] if _is_var(a) else a for a in literal.args))


def independent_initial_degrees(units, vocab_atoms, floor: float = FLOOR) -> dict:
    """{(channel name, pred, args): degree} of the interface facts at `floor` (equality counts), as plain floats."""
    vocab = {_key(a) for a in vocab_atoms}
    out = {}
    for atom, unit in units.items():
        if unit.status.name == "NOT_COMPUTED" or _key(atom) not in vocab:
            continue
        if unit.mu_pos.value >= floor:
            out[("POS", *_key(atom))] = unit.mu_pos.value
        if unit.mu_neg.value >= floor:
            out[("NEG", *_key(atom))] = unit.mu_neg.value
    return out


def independent_survival(initial: dict, rules, vocab_atoms, entities) -> dict:
    """{fact: s(fact)} for the facts of the closure of `initial` with s > 0, by the max-min fixpoint."""
    if not initial:
        return {}
    vocab = {_key(a) for a in vocab_atoms}
    top = max(initial.values())
    closure = brute_force_closure(set(initial), rules, vocab_atoms, entities)
    instances = []
    for rule in rules:
        variables = sorted({a for lit in (rule.head, *rule.body) for a in lit.args if _is_var(a)})
        for values in itertools.product(list(entities), repeat=len(variables)):
            theta = dict(zip(variables, values))
            body = tuple(_ground(lit, theta) for lit in rule.body)
            head = _ground(rule.head, theta)
            if all(b in closure for b in body) and (head[1], head[2]) in vocab:
                instances.append((head, body))
    s = {f: initial.get(f, 0.0) for f in closure}
    changed = True
    while changed:
        changed = False
        for head, body in instances:
            cand = min((s[b] for b in body), default=top)
            if cand > s[head]:
                s[head] = cand
                changed = True
    return {f: v for f, v in s.items() if v > 0.0}


def independent_statements(survival: dict, units) -> dict:
    """{(pred, args): (value "T" or "F", degree, derived)} of every atom with a statement."""
    own = {}
    for atom, unit in units.items():
        own[_key(atom)] = (0.0, 0.0) if unit.status.name == "NOT_COMPUTED" else (unit.mu_pos.value, unit.mu_neg.value)
    out = {}
    for pred, args in sorted({(f[1], f[2]) for f in survival}):
        s_pos = survival.get(("POS", pred, args), 0.0)
        s_neg = survival.get(("NEG", pred, args), 0.0)
        if s_pos == s_neg:
            continue
        value, degree = ("T", s_pos) if s_pos > s_neg else ("F", s_neg)
        mu_pos, mu_neg = own.get((pred, args), (0.0, 0.0))
        out[(pred, args)] = (value, degree, mu_pos < degree and mu_neg < degree)
    return out


def independent_bands(degrees: list) -> list:
    """The band (0, 1 or 2) of every degree of the list, in order, by the u rule above."""
    n = len(degrees)
    out = []
    for x in degrees:
        below = sum(1 for y in degrees if y < x)
        equal = sum(1 for y in degrees if y == x)
        u = Fraction(2 * below + equal, 2 * n)
        out.append(0 if u < THIRD else 1 if u < TWO_THIRDS else 2)
    return out


def compare_system(units, rules, vocab_atoms, entities, system_survival: dict, system_statements: list,
                   system_bands: list) -> list:
    """Disagreements, as strings, between the independent survival map, statements and bands of an encoding's units and the
    system's. `system_survival` is {(Channel, Atom): degree}; `system_statements` a list of objects with .atom, .value (a
    Belnap with .name), .degree and .derived; `system_bands` the system's band of each statement, in the same order."""
    problems = []
    initial = independent_initial_degrees(units, vocab_atoms)
    mine = independent_survival(initial, rules, vocab_atoms, entities)
    theirs = {(ch.name, *_key(atom)): d for (ch, atom), d in system_survival.items()}
    if mine != theirs:
        extra = sorted(set(theirs) - set(mine))[:2]
        missing = sorted(set(mine) - set(theirs))[:2]
        differ = sorted(f for f in set(mine) & set(theirs) if mine[f] != theirs[f])[:2]
        problems.append(f"survival map: extra in the system {extra}, missing {missing}, different degree {differ}")
    stm = independent_statements(mine, units)
    got = {_key(s.atom): (s.value.name, s.degree, s.derived) for s in system_statements}
    if len(got) != len(system_statements):
        problems.append("the system lists an atom twice")
    if stm != got:
        diff = sorted(k for k in set(stm) | set(got) if stm.get(k) != got.get(k))[:3]
        problems.append(f"statements differ at {diff}")
    mine_bands = dict(zip(sorted(stm), independent_bands([stm[k][1] for k in sorted(stm)])))
    their_bands = {_key(s.atom): b for s, b in zip(system_statements, system_bands)}
    if mine_bands != their_bands:
        diff = sorted(k for k in set(mine_bands) | set(their_bands) if mine_bands.get(k) != their_bands.get(k))[:3]
        problems.append(f"bands differ at {diff}")
    return problems
