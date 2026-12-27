"""From B's system input and a mapping source name -> degree to {(component, Channel, atom): score}.

"general": the frozen `relation_units`, `initial_facts`, `claim_scores` and `assign_groups`, for OC, OR and D.
"fast": the closed forms of `evaluation.forms`, for OR and D.
"""

from __future__ import annotations

from worldgen import adapter  # noqa: F401  (sets up the path of the frozen package)

from audit.v06.groups import GROUPS, assign_groups  # noqa: E402
from audit.v06.scores import claim_scores, initial_facts  # noqa: E402
from audit.v06.units import relation_units  # noqa: E402

from evaluation import as_adapted, check_degrees, forms

__all__ = ["COMPONENTS", "fast", "general"]

COMPONENTS = GROUPS  # ("OC", "OR", "D")


def _theory(adapted) -> tuple:
    """The rules B's scorer applies: those of the world, for every arm."""
    return adapted.rules


def general(world, degrees: dict) -> dict:
    """{(component, channel, atom): score} of every claim of the closure."""
    adapted = as_adapted(world)
    check_degrees({r.source for r in adapted.reports}, degrees)
    units = {**adapted.class_units, **relation_units(adapted.reports, degrees, adapted.vocabulary)}
    scores = claim_scores(initial_facts(units, adapted.vocabulary), _theory(adapted), adapted.vocabulary)
    groups = assign_groups(frozenset(scores), adapted.class_units, adapted.reports)
    return {(groups[claim], *claim): score for claim, score in scores.items()}


def fast(world, degrees: dict) -> dict:
    """{(component, channel, atom): score} of OR and D."""
    return forms.evaluate(forms.build(world), degrees)
