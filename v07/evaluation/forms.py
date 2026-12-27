"""The form of every OR and D statement, from the system input alone (design section 2; S2 section 4.3).

A statement's score is the maximum over its proofs of the minimum over what a proof uses: source degrees (a report) and
class memberships (a class fact). `build` lists those proofs for a theory of one stage (no rule head occurs in a rule
body); `evaluate` computes them for given degrees, in binary64, for any degree values.

If every degree lies strictly above every weak class membership and strictly below every strong one, a form reduces to
one of 233 shapes (`shape`): one degree, the larger of two, the smaller of two, max(head, min(two inputs)), or the weak
class score of a named entity (a constant under reassignment).
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass

from worldgen import adapter  # noqa: F401  (sets up the path of the frozen package)

from audit.v05.estimator import ALPHA_E  # noqa: E402
from audit.v04.diagnosis import KIND_CLS, kind_of  # noqa: E402
from tesaron.decoder.datalog import instantiate, is_variable  # noqa: E402
from tesaron.enums import Channel, ComputationalStatus  # noqa: E402

from evaluation import as_adapted, check_degrees

__all__ = ["Forms", "NotOneStage", "build", "class_memberships", "conjunction", "evaluate", "is_weak", "shape",
           "shape_list", "weak_value"]


class NotOneStage(ValueError):
    """The theory is outside what the closed forms cover."""


@dataclass(frozen=True)
class Forms:
    statements: dict  # {(component, Channel, Atom): proofs}; a proof is (sorted source names, sorted memberships)
    sources: frozenset  # the reporting sources
    class_values: tuple  # every positive class membership of the world, sorted


def is_weak(membership: float) -> bool:
    """A class membership below the admission threshold of A is weak, from it on strong."""
    return membership < ALPHA_E


def class_memberships(adapted) -> dict:
    """{(Channel, class atom): membership > 0}: the class facts B's scorer starts from."""
    out = {}
    for atom in sorted(adapted.class_units):
        unit = adapted.class_units[atom]
        if atom not in adapted.vocabulary or unit.status is ComputationalStatus.NOT_COMPUTED:
            continue
        for channel, degree in ((Channel.POS, unit.mu_pos), (Channel.NEG, unit.mu_neg)):
            if degree.value > 0.0:
                out[(channel, atom)] = degree.value
    return out


# ------------------------------------------------------------------------------------------------ one-stage closure
def _substitutions(body, index: dict):
    """(substitution, proofs of each premise) for every ground instance whose premises are all initial facts."""
    partial = [({}, ())]
    for literal in body:
        table = index.get((literal.channel, literal.pred), {})
        extended = []
        for theta, chosen in partial:
            args = tuple(theta.get(a, a) for a in literal.args)
            if not any(is_variable(a) for a in args):
                if args in table:
                    extended.append((theta, chosen + (table[args],)))
                continue
            for fact_args, proofs in table.items():
                new = dict(theta)
                if all(new.setdefault(a, v) == v if is_variable(a) else a == v
                       for a, v in zip(literal.args, fact_args)):
                    extended.append((new, chosen + (proofs,)))
        partial = extended
    return partial


def _join(premises) -> tuple:
    """The proof of a conclusion from one proof of each premise."""
    sources = sorted({s for proof in premises for s in proof[0]})
    values = sorted({v for proof in premises for v in proof[1]})
    return tuple(sources), tuple(values)


def build(world) -> Forms:
    adapted = as_adapted(world)
    heads = {r.head.pred for r in adapted.rules}
    if heads & {literal.pred for r in adapted.rules for literal in r.body}:
        raise NotOneStage("a rule head occurs in a rule body")
    if any(kind_of(a) == KIND_CLS for a in adapted.vocabulary if a.pred in heads):
        raise NotOneStage("a rule concludes a class atom")

    facts: dict = {}  # {(channel, atom): set of proofs}
    for r in adapted.reports:
        if r.atom not in adapted.vocabulary:
            continue
        if kind_of(r.atom) == KIND_CLS:
            raise NotOneStage("a report names a class atom")
        facts.setdefault((r.polarity, r.atom), set()).add(((r.source,), ()))
    reported = tuple(facts)
    memberships = class_memberships(adapted)
    for claim, value in memberships.items():
        if claim[0] is Channel.NEG:
            raise NotOneStage("a negative class fact")
        facts.setdefault(claim, set()).add(((), (value,)))

    index: dict = {}  # {(channel, predicate): {arguments: proofs}}
    for (channel, atom), proofs in facts.items():
        index.setdefault((channel, atom.pred), {})[atom.args] = tuple(proofs)

    derived: dict = {}
    for rule in adapted.rules:
        for theta, premises in _substitutions(rule.body, index):
            head = instantiate(rule.head, theta)
            if head not in adapted.vocabulary:
                continue
            target = derived.setdefault((rule.head.channel, head), set())
            for combination in itertools.product(*premises):
                target.add(_join(combination))

    statements = {}
    for claim in reported:
        statements[("OR", *claim)] = tuple(sorted(facts[claim] | derived.get(claim, set())))
    for claim, proofs in derived.items():
        if claim not in facts:
            statements[("D", *claim)] = tuple(sorted(proofs))
    return Forms(statements, frozenset(r.source for r in adapted.reports),
                 tuple(sorted(memberships.values())))


# ------------------------------------------------------------------------------------------------ evaluation
def conjunction(values) -> float:
    """The score of one proof: the minimum over what it uses."""
    return min(values)


def evaluate(forms: Forms, degrees: dict) -> dict:
    """{(component, channel, atom): score} of OR and D."""
    check_degrees(forms.sources, degrees)
    return {key: max(conjunction([*(degrees[s] for s in sources), *values]) for sources, values in proofs)
            for key, proofs in forms.statements.items()}


# ------------------------------------------------------------------------------------------------ the 233 shapes
def shape_list(n: int = 8) -> tuple:
    """Every shape over n sources (233 for n = 8), sources by position in sorted name order."""
    pairs = tuple(itertools.combinations(range(n), 2))
    return (*(("one", i) for i in range(n)),
            *(("max", i, j) for i, j in pairs),
            *(("min", i, j) for i, j in pairs),
            *(("maxmin", h, i, j) for h in range(n) for i, j in pairs if h not in (i, j)),
            ("weak",))


def _weak_proofs(proofs):
    return [values for _, values in proofs if any(is_weak(v) for v in values)]


def weak_value(proofs) -> float:
    """The score of a statement of shape ("weak",): the best of its weak memberships."""
    return max(min(values) for values in _weak_proofs(proofs))


def shape(proofs, position: dict):
    """The shape of a form if every degree lies strictly between the weak and the strong memberships, else None."""
    terms = set()
    weak = False
    for sources, values in proofs:
        if any(is_weak(v) for v in values):
            weak = True  # the proof scores its weak membership, below every degree
        elif sources:
            terms.add(frozenset(sources))
        else:
            return None  # a class fact alone
    if not terms:
        return ("weak",) if weak else None
    minimal = [t for t in terms if not any(other < t for other in terms)]  # absorption: max(a, min(a, b)) = a
    singles = sorted(position[next(iter(t))] for t in minimal if len(t) == 1)
    pairs = [tuple(sorted(position[s] for s in t)) for t in minimal if len(t) == 2]
    if len(singles) + len(pairs) != len(minimal):
        return None
    if len(minimal) == 1:
        return ("one", singles[0]) if singles else ("min", *pairs[0])
    if len(minimal) == 2 and len(singles) == 2:
        return ("max", *singles)
    if len(minimal) == 2 and len(singles) == 1:
        return ("maxmin", singles[0], *pairs[0])
    return None
