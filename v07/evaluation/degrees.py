"""Source degrees of one world from its system input (design sections 1, 2 and 7; S2 sections 4.4 and 9).

Arms: "rules" (L), "no_rules" (0), "no_class" (rules on, class facts withheld), "count" (n/(n+1), n = the source's
number of reports) and "equal" (every source gets the median of the "rules" degrees, as the equal arm of v0.6).

The three learned arms can be computed three ways: "general", the frozen `estimate_support`; "local", from the observed
signs and the observed classes (S2 section 4.4); "topicwise", the definition of S-12 applied piece by piece. The local
way with rules holds for the normal theory and the normal report schedule only and refuses anything else; without rules
it holds for every input. The topicwise way makes no assumption about the theory beyond this: no report names a class
atom and no rule concludes one.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction

from worldgen import adapter, measures
from worldgen import serialize as ser

from audit.v04.diagnosis import KIND_CLS, kind_of  # noqa: E402  (path set up by the adapter)
from audit.v05.estimator import ALPHA_E, estimate_support  # noqa: E402
from audit.v06.estimate import equal_c  # noqa: E402
from tesaron.decoder.datalog import instantiate, is_variable  # noqa: E402
from tesaron.degrees import Membership  # noqa: E402
from tesaron.enums import Channel, EpistemicStatus  # noqa: E402

from evaluation import as_adapted

__all__ = ["ARMS", "LEARNED_ARMS", "METHODS", "NORMAL_RULES", "degrees", "exact_degrees", "system_number"]

LEARNED_ARMS = ("rules", "no_rules", "no_class")
ARMS = (*LEARNED_ARMS, "count", "equal")
METHODS = ("general", "local", "topicwise")

NORMAL_RULES = adapter.rules_of(tuple(ser.parse_rule(text) for text in (  # S2 section 4.1
    "POS r1(X,Y) <- POS c0(X), POS r0(X,Y)",
    "NEG r1(X,Y) <- POS c0(X), NEG r0(X,Y)",
    "NEG r1(X,Y) <- POS c1(X), POS r0(X,Y)",
    "POS r1(X,Y) <- POS c1(X), NEG r0(X,Y)",
    "NEG r4(X,Y) <- NEG r2(X,Y), NEG r3(X,Y)",
    "POS r4(X,Y) <- NEG r2(X,Y), POS r3(X,Y)",
    "POS r4(X,Y) <- POS r2(X,Y), NEG r3(X,Y)",
    "NEG r4(X,Y) <- POS r2(X,Y), POS r3(X,Y)",
)))


def system_number(degree: Fraction) -> float:
    """A degree as the scorer receives it: the conversion of v0.6 (`Membership(float(d_s)).value`)."""
    return Membership(float(degree)).value


# ------------------------------------------------------------------------------------------------ the two ways
def _general(adapted, class_units: dict, rules) -> dict:
    _, record = estimate_support(adapted.reports, class_units, rules, adapted.vocabulary, adapted.sources)
    return {s: record["sources"][s]["d_s"] for s in adapted.sources}


def _theory(rules) -> set:
    return {(r.head, r.body) for r in rules}


def _check_schedule(reports) -> None:
    """The local oracle assumes the normal topics: {r0, r1}, {r2, r3, r4} (one report each) or one to two r2 reports."""
    topics: dict = {}
    for r in reports:
        family = "C" if r.atom.pred in ("r0", "r1") else "RE"
        topics.setdefault((family, r.atom.args), Counter())[r.atom.pred] += 1
    for (family, _), count in topics.items():
        if family == "C":
            normal = count == {"r0": 1, "r1": 1}
        else:
            normal = count == {"r2": 1, "r3": 1, "r4": 1} or (set(count) == {"r2"} and count["r2"] <= 2)
        if not normal:
            raise ValueError("the local calculation covers the normal report schedule only")


def _direct_disagreements(reports) -> tuple:
    """Without rules a report is implicated iff it alone supplies its sign of an atom that is reported with both."""
    supply = Counter((r.polarity, r.atom) for r in reports)
    signs: dict = {}
    for r in reports:
        signs.setdefault(r.atom, set()).add(r.polarity)
    return tuple(sorted(r.row_id for r in reports if len(signs[r.atom]) == 2 and supply[(r.polarity, r.atom)] == 1))


def _local(adapted, class_units: dict, rules) -> dict:
    if not rules:
        implicated = _direct_disagreements(adapted.reports)
    else:
        if _theory(rules) != _theory(NORMAL_RULES):
            raise ValueError("the local calculation covers the normal eight-rule theory only")
        _check_schedule(adapted.reports)
        implicated, _ = measures.local_oracle(adapted.reports, measures.observed_classes(class_units))
    return measures.degrees(adapted.reports, implicated, adapted.sources)


# ------------------------------------------------------------------------------------------------ piece by piece
def _instances(rules, facts, vocab) -> set:
    """{(concluded fact, premise facts)} of the ground rule instances whose premises all lie in `facts`."""
    index: dict = {}
    for channel, atom in facts:
        index.setdefault((channel, atom.pred), set()).add(atom.args)
    out = set()
    for rule in rules:
        partial = [{}]
        for literal in rule.body:
            known = index.get((literal.channel, literal.pred), ())
            extended = []
            for theta in partial:
                args = tuple(theta.get(a, a) for a in literal.args)
                if not any(is_variable(a) for a in args):
                    if args in known:
                        extended.append(theta)
                    continue
                for fact_args in known:
                    new = dict(theta)
                    if len(fact_args) == len(literal.args) and all(
                            new.setdefault(a, v) == v if is_variable(a) else a == v
                            for a, v in zip(literal.args, fact_args)):
                        extended.append(new)
            partial = extended
        for theta in partial:
            head = instantiate(rule.head, theta)
            if head in vocab:
                body = tuple((lit.channel, instantiate(lit, theta)) for lit in rule.body)
                out.add(((rule.head.channel, head), body))
    return out


def _least_closure(initial, instances) -> set:
    facts = set(initial)
    grown = True
    while grown:
        grown = False
        for head, body in instances:
            if head not in facts and all(fact in facts for fact in body):
                facts.add(head)
                grown = True
    return facts


def _conflicting(facts) -> set:
    positive = {atom for channel, atom in facts if channel is Channel.POS}
    return {atom for channel, atom in facts if channel is Channel.NEG and atom in positive}


def _supply(reports, class_facts) -> Counter:
    """How often each fact is supplied: once per report, and once more if it is a class fact."""
    supply = Counter((r.polarity, r.atom) for r in reports)
    supply.update(class_facts)
    return supply


def _link(parent: dict, first, second) -> None:
    """Puts two atoms into one piece."""
    parent[_piece(parent, first)] = _piece(parent, second)


def _piece(parent: dict, atom):
    """The representative of the piece of an atom."""
    while parent.setdefault(atom, atom) != atom:
        parent[atom] = parent.setdefault(parent[atom], parent[atom])
        atom = parent[atom]
    return atom


def _topicwise(adapted, class_units: dict, rules) -> dict:
    """S-12: a report is implicated iff it alone supplies its fact and the conflicting atoms change without that fact.

    The closure is computed per connected piece: atoms joined by a rule instance over the closure of all the evidence.
    Class atoms join nothing; the class facts are given to every piece."""
    reports, vocab = adapted.reports, adapted.vocabulary
    if any(kind_of(r.atom) == KIND_CLS for r in reports):
        raise ValueError("a report names a class atom")
    if any(kind_of(rule.head) == KIND_CLS for rule in rules):
        raise ValueError("a rule concludes a class atom")
    class_facts = {(Channel.POS, atom) for atom, unit in class_units.items()
                   if kind_of(atom) == KIND_CLS and unit.status is EpistemicStatus.OBSERVED
                   and unit.mu_pos.value >= ALPHA_E}
    supply = _supply(reports, class_facts)
    evidence = {fact for fact in supply if fact[1] in vocab}

    closure = set(evidence)  # every instance that can ever fire: removing a fact only removes instances
    while True:
        instances = _instances(rules, closure, vocab)
        concluded = {head for head, _ in instances} - closure
        if not concluded:
            break
        closure |= concluded

    parent: dict = {}
    for head, body in instances:
        for _, atom in body:
            if kind_of(atom) != KIND_CLS:
                _link(parent, head[1], atom)
    fixed = {fact for fact in evidence if kind_of(fact[1]) == KIND_CLS}
    initial: dict = {}
    for fact in evidence - fixed:
        initial.setdefault(_piece(parent, fact[1]), set()).add(fact)
    of_piece: dict = {}
    for head, body in instances:
        of_piece.setdefault(_piece(parent, head[1]), []).append((head, body))

    conflicts: dict = {}  # {piece: its conflicting atoms with all its evidence}
    implicated = []
    for r in reports:
        fact = (r.polarity, r.atom)
        if supply[fact] != 1 or r.atom not in vocab:
            continue
        piece = _piece(parent, r.atom)
        own, rules_of_piece = initial.get(piece, set()), of_piece.get(piece, ())
        if piece not in conflicts:
            conflicts[piece] = _conflicting(_least_closure(own | fixed, rules_of_piece))
        if conflicts[piece] and _conflicting(_least_closure((own - {fact}) | fixed, rules_of_piece)) != conflicts[piece]:
            implicated.append(r.row_id)
    return measures.degrees(reports, implicated, adapted.sources)


# ------------------------------------------------------------------------------------------------ public
def exact_degrees(world, arm: str, method: str = "general") -> dict:
    """{source: Fraction} of a learned arm or of the count arm; `method` is ignored for the count arm."""
    if arm not in ARMS or arm == "equal":
        raise ValueError(f"no exact degrees for the arm {arm!r}")
    if method not in METHODS:
        raise ValueError(f"unknown method {method!r}")
    adapted = as_adapted(world)
    if arm == "count":
        n = Counter(r.source for r in adapted.reports)
        return {s: Fraction(n[s], n[s] + 1) for s in adapted.sources}
    class_units = {} if arm == "no_class" else adapted.class_units
    rules = () if arm == "no_rules" else adapted.rules
    way = {"general": _general, "local": _local, "topicwise": _topicwise}[method]
    return way(adapted, class_units, rules)


def degrees(world, arm: str, method: str = "general") -> dict:
    """{source: float}: the degrees of an arm as the scorer receives them."""
    if arm == "equal":
        learned = degrees(world, "rules", method)
        common = equal_c(learned)
        return {s: common for s in learned}
    return {s: system_number(d) for s, d in exact_degrees(world, arm, method).items()}
