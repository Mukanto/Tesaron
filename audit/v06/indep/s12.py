"""F2 (PREREG_v0.6 section 6.1): the S-12 estimator by its brute-force definition, over an independent closure.

Evidence F = the report facts (polarity, atom) plus the class facts (POS, a) of the class units whose status is OBSERVED and
mu+ >= alpha_e. The supply count of a fact is the number of reports that give it, plus one if it is a class fact. C(X) = the atoms
with both channels in the closure of X. A report is implicated iff its fact has supply count 1 and C(F minus that fact) differs
from C(F); one full closure per such report, no cone shortcut. n_s = the reports of s, c_s = its implicated reports, d_s =
(n_s - c_s + 1) / (n_s + 2) as an exact fraction. M_s = the reports of s whose fact has supply count 1 (class facts counted).

Inputs are plain data: reports (row_id, source, atom, polarity), class units (atom keyed; status .name, mu_pos .value), rules, the
vocabulary. Nothing here imports the production estimator, diagnosis or closure code.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction

from audit.v06.indep.closure import closure

__all__ = ["ALPHA_E", "conflicts", "estimate", "evidence", "opportunity_counts"]

ALPHA_E = 0.7


def _key(atom) -> tuple:
    return (atom.pred, tuple(atom.args))


def vocab_keys(vocab) -> frozenset:
    return frozenset(_key(a) for a in vocab)


def evidence(reports, class_units) -> Counter:
    """{(channel name, pred, args): supply count}."""
    supply = Counter()
    for r in reports:
        supply[(r.polarity.name, *_key(r.atom))] += 1
    for atom, unit in class_units.items():
        if atom.pred.startswith("c") and unit.status.name == "OBSERVED" and unit.mu_pos.value >= ALPHA_E:
            supply[("POS", *_key(atom))] += 1
    return supply


def conflicts(facts, rules, vkeys) -> frozenset:
    """C(facts): the (pred, args) keys with both channels in the closure."""
    cl = closure(facts, rules, vkeys)
    pos = {(p, a) for ch, p, a in cl if ch == "POS"}
    neg = {(p, a) for ch, p, a in cl if ch == "NEG"}
    return frozenset(pos & neg)


def estimate(reports, class_units, rules, vocab, sources) -> dict:
    """{"sources": {s: {"n_s", "c_s", "d_s"}}, "implicated": sorted row ids, "n_conflict_atoms": int, "M": {s: M_s}}."""
    reports = list(reports)
    vkeys = vocab_keys(vocab)
    supply = evidence(reports, class_units)
    facts = frozenset(supply)
    base = conflicts(facts, rules, vkeys)
    implicated = []
    for r in reports:
        fact = (r.polarity.name, *_key(r.atom))
        if supply[fact] == 1 and conflicts(facts - {fact}, rules, vkeys) != base:
            implicated.append(r.row_id)
    hit = set(implicated)
    out = {s: {"n_s": 0, "c_s": 0} for s in sources}
    for r in reports:
        out[r.source]["n_s"] += 1
        out[r.source]["c_s"] += r.row_id in hit
    for v in out.values():
        v["d_s"] = Fraction(v["n_s"] - v["c_s"] + 1, v["n_s"] + 2)
    return {"sources": out, "implicated": sorted(implicated), "n_conflict_atoms": len(base),
            "M": opportunity_counts(reports, class_units, sources)}


def opportunity_counts(reports, class_units, sources) -> dict:
    """{s: M_s}."""
    supply = evidence(reports, class_units)
    return {s: sum(1 for r in reports if r.source == s and supply[(r.polarity.name, *_key(r.atom))] == 1) for s in sources}
