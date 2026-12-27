"""The only module of the package that reads scoring data (design sections 1, 2 and 3): labels, accuracies, the
reliability vector and eligibility.

A `world` is anything with `system_input` and `scoring_data`: a generated world of either version or the hand-made one of
`evaluation.pair`. Labels and accuracies are those of the world that is given. No message of this module holds a value.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction

from worldgen import adapter
from worldgen import serialize as ser

from tesaron.enums import Channel  # noqa: E402  (path set up by the adapter)

from evaluation import as_adapted, forms

__all__ = ["accuracies", "eligible", "labels", "reliabilities"]


def _true_atoms(world) -> frozenset:
    return frozenset(adapter.atom(a) for a in world.scoring_data.true_atoms)


def _is_correct(channel: Channel, in_truth: bool) -> bool:
    """A POS statement is correct iff its atom is true, a NEG statement iff it is false."""
    return in_truth if channel is Channel.POS else not in_truth


def labels(world, *, adapted=None, closed=None) -> dict:
    """{(component, Channel, Atom): bool}, the keys of `evaluation.scoring`, OC included.

    The claims of the closure do not depend on any degree: OC are the positive class memberships, OR and D the
    statements of `forms.build`. `adapted` and `closed`, if given, are the adapted system input of this world and the
    forms built from it."""
    adapted = as_adapted(world.system_input) if adapted is None else adapted
    true = _true_atoms(world)
    keys = [("OC", *claim) for claim in forms.class_memberships(adapted)]
    keys += list((forms.build(adapted) if closed is None else closed).statements)
    return {key: _is_correct(key[1], key[2] in true) for key in keys}


def accuracies(world) -> dict:
    """{source name: correct reports / all reports} of the world, exact. Reports and true atoms are compared as the
    system input writes them."""
    true = frozenset(world.scoring_data.true_atoms)
    total, correct = Counter(), Counter()
    for r in world.system_input.reports:
        if r.polarity not in (ser.POS, ser.NEG):
            raise ValueError("a report has no polarity")
        source = ser.source_str(r.source)
        total[source] += 1
        correct[source] += (r.atom in true) == (r.polarity == ser.POS)
    return {s: Fraction(correct[s], total[s]) for s in sorted(total)}


def _named(vector) -> dict:
    return {ser.source_str(s): Fraction(v, 1000) for s, v in enumerate(vector)}


def reliabilities(pair) -> dict:
    """{source name: reliability}. It raises if the vectors of A, of B and of the pair are not the same by name."""
    of_a = _named(pair.A.scoring_data.reliabilities)
    of_b = _named(pair.B.scoring_data.reliabilities)
    of_pair = _named(pair.reliabilities)
    if of_a != of_b or of_a != of_pair:
        raise ValueError("A, B and the pair do not carry the same reliability vector by source name")
    return of_pair


def eligible(labels: dict) -> bool:
    """OR and D each hold a correct and a wrong statement."""
    seen = {(key[0], label) for key, label in labels.items()}
    return all((component, label) in seen for component in ("OR", "D") for label in (True, False))
