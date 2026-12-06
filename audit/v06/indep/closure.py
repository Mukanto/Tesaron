"""F2, F3, F4 (PREREG_v0.6 section 6.1): an independent least fixed point of the two-channel rules.

Naive evaluation: in every round all substitutions of every rule over the facts present at the start of the round are
tried, with a hash index on the first already bound argument position; nothing is derived semi-naively and no derivation
record is kept. Facts are plain tuples (channel_name, pred, args) with channel_name "POS" or "NEG" and args a tuple of
entity names. Rules are read by attribute only (rule.id, rule.head, rule.body; a literal has .pred, .args and .channel,
whose .name is "POS" or "NEG"), so the world's own rule objects work; a variable is an argument that starts with an upper-case
letter.

This module imports nothing from the production code it verifies (see the independence boundary of PREREG_v0.6 Appendix A).
"""

from __future__ import annotations

from collections import defaultdict

__all__ = ["closure", "fact_key", "ground_instances", "is_variable"]


def is_variable(arg: str) -> bool:
    return arg[:1].isupper()


def fact_key(channel, atom) -> tuple:
    """(channel name, pred, args) of a production fact (channel enum, atom)."""
    return (channel.name, atom.pred, tuple(atom.args))


def _index(facts):
    by_literal = defaultdict(list)  # (channel, pred) -> [args]
    by_position = defaultdict(list)  # (channel, pred, position, value) -> [args]
    for ch, pred, args in facts:
        by_literal[(ch, pred)].append(args)
        for pos, value in enumerate(args):
            by_position[(ch, pred, pos, value)].append(args)
    return by_literal, by_position


def _unify(literal_args, fact_args, theta):
    if len(literal_args) != len(fact_args):
        return None
    new = dict(theta)
    for arg, value in zip(literal_args, fact_args):
        if is_variable(arg):
            if new.setdefault(arg, value) != value:
                return None
        elif arg != value:
            return None
    return new


def _substitutions(body, index):
    """Every substitution that makes all body literals present, by nested loops with a lookup on the first bound argument."""
    by_literal, by_position = index
    out = []

    def extend(i, theta):
        if i == len(body):
            out.append(theta)
            return
        lit = body[i]
        ch = lit.channel.name
        candidates = None
        for pos, arg in enumerate(lit.args):
            value = theta.get(arg) if is_variable(arg) else arg
            if value is not None:
                candidates = by_position.get((ch, lit.pred, pos, value), [])
                break
        if candidates is None:
            candidates = by_literal.get((ch, lit.pred), [])
        for args in candidates:
            nxt = _unify(lit.args, args, theta)
            if nxt is not None:
                extend(i + 1, nxt)

    extend(0, {})
    return out


def _ground(literal, theta) -> tuple:
    return (literal.channel.name, literal.pred, tuple(theta[a] if is_variable(a) else a for a in literal.args))


def closure(seed_facts, rules, vocab_keys) -> set:
    """The least fixed point of `rules` over `seed_facts` (tuples as above). `vocab_keys`: the set of (pred, args) of the
    vocabulary; a seed fact or a derived head outside it is dropped."""
    facts = {f for f in seed_facts if (f[1], f[2]) in vocab_keys}
    rules = sorted(rules, key=lambda r: r.id)
    while True:
        index = _index(facts)
        new = set()
        for rule in rules:
            for theta in _substitutions(rule.body, index):
                head = _ground(rule.head, theta)
                if (head[1], head[2]) in vocab_keys and head not in facts:
                    new.add(head)
        if not new:
            return facts
        facts |= new


def ground_instances(facts, rules, vocab_keys) -> list:
    """[(head fact, tuple of body facts)] for every rule and every substitution whose body lies in `facts` and whose head is in
    the vocabulary (duplicates over different rules are kept)."""
    index = _index(facts)
    out = []
    for rule in sorted(rules, key=lambda r: r.id):
        for theta in _substitutions(rule.body, index):
            head = _ground(rule.head, theta)
            if (head[1], head[2]) in vocab_keys:
                out.append((head, tuple(_ground(lit, theta) for lit in rule.body)))
    return out
