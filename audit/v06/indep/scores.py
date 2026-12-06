"""F3 (PREREG_v0.6 section 6.1, R1-5 B): claim scores by a max-min fixed point over an independent closure.

Initial facts: every channel of a unit with degree > 0; a unit whose status is NOT_COMPUTED gives none. Relation channel degree =
the largest support degree among the sources that report that (polarity, atom) in the evaluation fold. The closure of ALL
initial facts (positive degree, no threshold) gives the claim set; the score of a claim is the max-min fixed point: an initial
fact starts at its degree, every other claim at 0, and for every ground rule instance the head takes max(head, min(body)) until
nothing changes. Abduction does not exist here. Facts are tuples (channel name, pred, args).
"""

from __future__ import annotations

from audit.v06.indep.closure import closure, ground_instances

__all__ = ["claim_scores", "initial_degrees"]


def _key(atom) -> tuple:
    return (atom.pred, tuple(atom.args))


def initial_degrees(class_units, eval_reports, source_degree, vkeys) -> dict:
    """{fact: degree > 0}. `class_units` {atom: unit} (status .name, mu_pos / mu_neg with .value); `source_degree` {source: float}."""
    out = {}
    for atom, unit in class_units.items():
        if unit.status.name == "NOT_COMPUTED" or _key(atom) not in vkeys:
            continue
        for ch, degree in (("POS", unit.mu_pos.value), ("NEG", unit.mu_neg.value)):
            if degree > 0.0:
                out[(ch, *_key(atom))] = degree
    best = {}
    for r in eval_reports:
        fact = (r.polarity.name, *_key(r.atom))
        if _key(r.atom) not in vkeys:
            continue
        d = source_degree[r.source]
        d = getattr(d, "value", d)
        best[fact] = max(best.get(fact, 0.0), d)
    for fact, degree in best.items():
        if degree > 0.0:
            out[fact] = degree
    return out


def claim_scores(initial: dict, rules, vkeys) -> dict:
    """{fact: score} for every fact of the closure of `initial`."""
    cl = closure(initial, rules, vkeys)
    score = {f: initial.get(f, 0.0) for f in cl}
    instances = ground_instances(cl, rules, vkeys)
    changed = True
    while changed:
        changed = False
        for head, body in instances:
            cand = min((score[b] for b in body), default=0.0)
            if cand > score[head]:
                score[head] = cand
                changed = True
    return score
