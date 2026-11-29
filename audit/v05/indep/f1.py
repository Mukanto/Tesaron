"""F1: the estimator of SPEC_v0.5 S-12 by its definition, over the brute-force closure (PREREG_v0.5 section 6.1).

One closure per singly supplied report, no cone, no tesaron.decoder: the closure is `audit.indep.h_closure.brute_force_closure`
(every rule applied to every assignment of entities until nothing changes). Evidence F = the report facts of the D_derive rows
plus the class facts (a unit of a class atom, i.e. a predicate that starts with "c", with status OBSERVED and mu_pos >=
alpha_e); a fact's supply count is the number of reports that give it plus 1 if it is a class fact; C(X) = the atoms with both
channels in the closure of X; a report is implicated iff its fact has supply count 1 and C(F minus that fact) differs from C(F);
d_s = (n_s - c_s + 1) / (n_s + 2) as an exact Fraction.
"""

from __future__ import annotations

from fractions import Fraction

from audit.indep.h_closure import brute_force_closure

ALPHA_E = 0.7


def _key(atom) -> tuple:
    return (atom.pred, tuple(atom.args))


def _conflicts(closure) -> frozenset:
    pos = {(pred, args) for ch, pred, args in closure if ch == "POS"}
    neg = {(pred, args) for ch, pred, args in closure if ch == "NEG"}
    return frozenset(pos & neg)


def independent_estimate(derive_reports, units, rules, vocab_atoms, entities, sources, alpha_e: float = ALPHA_E,
                         use_class_facts: bool = True) -> dict:
    """{"sources": {s: {"n_s", "c_s", "d_s"}}, "implicated_row_ids", "n_conflict_atoms", "n_singly_supplied"}.
    `use_class_facts=False` leaves the class facts out of F (arm C of PREREG 3.4, by definition)."""
    supply: dict = {}
    for r in derive_reports:
        fact = (r.polarity.name, r.atom.pred, tuple(r.atom.args))
        supply[fact] = supply.get(fact, 0) + 1
    if use_class_facts:
        for atom, unit in units.items():
            if atom.pred.startswith("c") and unit.status.name == "OBSERVED" and unit.mu_pos.value >= alpha_e:
                fact = ("POS", atom.pred, tuple(atom.args))
                supply[fact] = supply.get(fact, 0) + 1
    facts = frozenset(supply)

    def conflicts_of(fs) -> frozenset:
        return _conflicts(brute_force_closure(fs, rules, vocab_atoms, entities))

    base = conflicts_of(facts)
    implicated = []
    for r in sorted(derive_reports, key=lambda x: x.row_id):
        fact = (r.polarity.name, r.atom.pred, tuple(r.atom.args))
        if supply[fact] != 1:
            continue
        if conflicts_of(facts - {fact}) != base:
            implicated.append(r.row_id)
    imp = set(implicated)
    n = {s: 0 for s in sources}
    c = {s: 0 for s in sources}
    for r in derive_reports:
        n[r.source] += 1
        if r.row_id in imp:
            c[r.source] += 1
    return {
        "sources": {s: {"n_s": n[s], "c_s": c[s], "d_s": Fraction(n[s] - c[s] + 1, n[s] + 2)} for s in sources},
        "implicated_row_ids": tuple(implicated),
        "n_conflict_atoms": len(base),
        "n_singly_supplied": sum(1 for v in supply.values() if v == 1),
    }


def compare_estimate(independent: dict, record: dict) -> list:
    """Disagreements, as strings, between `independent_estimate` and the system's support record (n_s, c_s, d_s per source,
    the implicated row ids, |C(F)| and the number of singly supplied facts); empty if they are exactly equal."""
    problems = []
    for s in sorted(set(independent["sources"]) | set(record["sources"])):
        a, b = independent["sources"].get(s), record["sources"].get(s)
        if a is None or b is None or any(a[k] != b[k] for k in ("n_s", "c_s", "d_s")):
            problems.append(f"source {s}: {a} against {b}")
    if tuple(independent["implicated_row_ids"]) != tuple(record["implicated_row_ids"]):
        problems.append("the implicated row ids differ")
    for key in ("n_conflict_atoms", "n_singly_supplied"):
        if independent[key] != record[key]:
            problems.append(f"{key}: {independent[key]} against {record[key]}")
    return problems
