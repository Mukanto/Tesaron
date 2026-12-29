"""Two identities that need more than the values of a pair: the D claims of the two versions under the same degrees, and
S-16F with all weights set to 1."""

from __future__ import annotations

from fractions import Fraction

import locate  # noqa: F401

from evaluation import arms, as_adapted, forms, ranking, truth  # noqa: E402

from facts import first, second
from facts import learn as facts_learn
from gatetest.learning import replaced

__all__ = ["d_claims", "same_d", "weights_one"]


def d_claims(world, numbers: dict) -> tuple:
    """({D claim: (label, score)}, AUC_D or None) of one B world under the degrees `numbers` ({source: float})."""
    adapted = as_adapted(world.system_input)
    closed = forms.build(adapted)
    labels = truth.labels(world, adapted=adapted, closed=closed)
    scores = forms.evaluate(closed, numbers)
    claims = {key: (labels[key], scores[key]) for key in closed.statements if key[0] == "D"}
    sides = ([score for label, score in claims.values() if label is wanted] for wanted in (True, False))
    return claims, ranking.auc(*sides)


def same_d(pair, degrees: dict) -> bool:
    """Claims, labels, scores and AUC of D are the same with and without copying under these degrees."""
    numbers = arms.synthetic(dict(degrees)).numbers()
    return d_claims(pair.on.B, numbers) == d_claims(pair.off.B, numbers)


def _one(a, m: int, h: int) -> Fraction:
    return Fraction(1)


def weights_one(adapted, s14f: dict) -> bool:
    """S-16F with every weight 1 has the degrees of S-14F, by both ways of `facts`; `s14f` is {way: degrees of S-14F by
    that way}, the ways being "first" and "fast"."""
    with replaced(first, "weight_s16", _one), replaced(second, "weight_s16", _one):
        found = {way: facts_learn.learn(adapted, "s16f", way) for way in s14f}
    return all(dict(found[way].degrees) == dict(s14f[way]) for way in s14f)
