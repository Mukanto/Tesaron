"""Source degrees learned from rule consistency (SPEC_v0.5 S-12).

`estimate_support(derive_reports, units, rules, vocab, sources, alpha_e=0.7)` takes the `D_derive` report rows, the
encoding's units, the rules, the vocabulary and the source names. It takes no `World`, no truth, no base facts, no
reliabilities, no support degrees and no `D_validate` row. Evidence F = the report facts plus the class facts (OBSERVED
class units with mu_pos >= alpha_e); C(X) = the atoms with both channels in the pass-1 closure of X; a report is
implicated iff its fact is supplied by it alone and C(F minus that fact) differs from C(F); d_s = (n_s - c_s + 1) /
(n_s + 2) as an exact fraction.

Two computations of the implicated reports exist and must agree (tests/test_v05_estimator.py):
  - "brute": the definition, one closure per singly supplied report;
  - "cone" (the default): the same, but a report whose fact is not in the backward cone of the conflict facts is skipped
    without a closure. The cone is the set of closure facts that are a conflict fact (either channel of a conflict atom)
    or a premise of a ground rule instance, over the closure of F, whose head is in the cone. Removing a fact outside the
    cone cannot remove any cone fact: by induction over a derivation, every cone fact has a derivation whose premises are
    all cone facts, so the removed fact is not used. Every conflict fact is a cone fact, so C is unchanged.

`derive_reports_of` and `reencode` are the outer loop's helpers (they hold the `World`); the estimator itself never does.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from fractions import Fraction

from audit.v04.diagnosis import KIND_CLS, check, closure_of, kind_of
from audit.v04.prestudy import conflict_atoms
from tesaron.decoder.datalog import ground_instances, instantiate
from tesaron.degrees import Membership
from tesaron.encoder import encode
from tesaron.enums import Channel, EpistemicStatus

__all__ = ["ALPHA_E", "derive_reports_of", "estimate_support", "implicated_brute", "implicated_cone", "reencode"]

ALPHA_E = 0.7


# ============================================================================================ the estimator
def _evidence(derive_reports, units, alpha_e):
    """(supply, class_facts): supply maps each fact to its supply count (reports giving it, plus 1 if it is a class
    fact); class_facts is the set of class facts (S-12 steps 1-3)."""
    supply: dict = defaultdict(int)
    for r in derive_reports:
        supply[(r.polarity, r.atom)] += 1
    class_facts = set()
    for atom in sorted(units):
        unit = units[atom]
        if kind_of(atom) != KIND_CLS or unit.status is not EpistemicStatus.OBSERVED:
            continue
        if unit.mu_pos >= alpha_e:
            fact = (Channel.POS, atom)
            class_facts.add(fact)
            supply[fact] += 1
    return dict(supply), frozenset(class_facts)


def _closure_conflicts(facts, rules, vocab) -> tuple:
    closure = closure_of(facts, rules, vocab)
    return closure, conflict_atoms(closure)


def implicated_brute(derive_reports, supply, rules, vocab) -> tuple:
    """(implicated row ids, closure of F, C(F)): S-12 step 5 literally. One closure per singly supplied report."""
    facts = frozenset(supply)
    closure, base = _closure_conflicts(facts, rules, vocab)
    out = []
    for r in derive_reports:
        fact = (r.polarity, r.atom)
        if supply[fact] != 1:
            continue
        if conflict_atoms(closure_of(facts - {fact}, rules, vocab)) != base:
            out.append(r.row_id)
    return tuple(sorted(out)), closure, base


def _cone(closure, base, rules, vocab) -> frozenset:
    """The backward cone of the conflict facts over the ground rule instances of `closure` (see the module docstring)."""
    parents: dict = defaultdict(list)  # head fact -> list of body-fact tuples
    for rule in sorted(rules, key=lambda r: r.id):
        for theta in ground_instances(rule, closure):
            head = instantiate(rule.head, theta)
            if head not in vocab:
                continue
            body = tuple((lit.channel, instantiate(lit, theta)) for lit in rule.body)
            parents[(rule.head.channel, head)].append(body)
    cone = {(ch, a) for a in base for ch in (Channel.POS, Channel.NEG)}
    stack = list(cone)
    while stack:
        f = stack.pop()
        for body in parents.get(f, ()):
            for b in body:
                if b not in cone:
                    cone.add(b)
                    stack.append(b)
    return frozenset(cone)


def implicated_cone(derive_reports, supply, rules, vocab) -> tuple:
    """Same result as `implicated_brute`; the reports outside the cone are skipped without a closure."""
    facts = frozenset(supply)
    closure, base = _closure_conflicts(facts, rules, vocab)
    if not base:
        return (), closure, base
    cone = _cone(closure, base, rules, vocab)
    out = []
    for r in derive_reports:
        fact = (r.polarity, r.atom)
        if supply[fact] != 1 or fact not in cone:
            continue
        if conflict_atoms(closure_of(facts - {fact}, rules, vocab)) != base:
            out.append(r.row_id)
    return tuple(sorted(out)), closure, base


def estimate_support(derive_reports, units, rules, vocab, sources, alpha_e: float = ALPHA_E, *, method: str = "cone"):
    """(support, record) of S-12. support = {source: Membership(float(d_s))}; record holds, per source, n_s, c_s and d_s
    (a Fraction), plus the number of conflict atoms |C(F)|, the number of facts with supply count 1 and the implicated row
    ids. `method` selects the computation of the implicated reports ("cone" or "brute"); both give the same result."""
    derive_reports = tuple(derive_reports)
    sources = tuple(sources)
    unknown = sorted({r.source for r in derive_reports} - set(sources))
    if unknown:
        raise ValueError(f"reports of sources outside `sources`: {unknown}")
    supply, _ = _evidence(derive_reports, units, alpha_e)
    find = {"cone": implicated_cone, "brute": implicated_brute}[method]
    implicated, _, conflicts = find(derive_reports, supply, rules, vocab)
    implicated_set = set(implicated)
    n = {s: 0 for s in sources}
    c = {s: 0 for s in sources}
    for r in derive_reports:
        n[r.source] += 1
        if r.row_id in implicated_set:
            c[r.source] += 1
    d = {s: Fraction(n[s] - c[s] + 1, n[s] + 2) for s in sources}
    support = {s: Membership(float(d[s])) for s in sources}
    record = {
        "sources": {s: {"n_s": n[s], "c_s": c[s], "d_s": d[s]} for s in sources},
        "n_conflict_atoms": len(conflicts),
        "n_singly_supplied": sum(1 for v in supply.values() if v == 1),
        "implicated_row_ids": implicated,
    }
    return support, record


# ===================================================================================== the outer loop's helpers
def derive_reports_of(world, encoding) -> tuple:
    """The report rows of `world` whose row id is in `encoding.derive_ids`, sorted by row id. Outer loop only.
    Stops if a report names an atom outside the vocabulary (the estimator counts every such row in n_s, while the
    encoder gives it no unit)."""
    ids = set(encoding.derive_ids)
    rows = tuple(sorted((r for r in world.report_rows if r.row_id in ids), key=lambda r: r.row_id))
    check(all(r.atom in world.vocabulary for r in rows), "a D_derive report names an atom outside the vocabulary")
    return rows


def _assert_same_encoding(given, learned, context) -> None:
    check(learned.selected_ids == given.selected_ids, "re-encoding changed selected_ids")
    check(learned.derive_ids == given.derive_ids, "re-encoding changed derive_ids")
    check(learned.validate_ids == given.validate_ids, "re-encoding changed validate_ids")
    gf, lf = given.fit, learned.fit
    check(gf.centers == lf.centers, "re-encoding changed the PCM centers")
    check(gf.n_iter == lf.n_iter, "re-encoding changed the PCM iteration count")
    check(gf.converged == lf.converged and gf.degenerate == lf.degenerate, "re-encoding changed the PCM flags")
    for name in ("units", "validation_units"):
        gu, lu = getattr(given, name), getattr(learned, name)
        check(list(gu) == list(lu), f"re-encoding changed the atoms of {name}")
        for atom in gu:
            a, b = gu[atom], lu[atom]
            if kind_of(atom) == KIND_CLS:
                check(a == b, f"re-encoding changed the class unit {atom} of {name}")
            else:
                check(a.provenance == b.provenance and a.status == b.status,
                      f"re-encoding changed provenance or status of the relation unit {atom} of {name}")


def reencode(world, context, given_encoding, support):
    """The encoding with `support` instead of the context's: `encode(world, replace(context, support=support))`.
    Asserts S-12's identities: selected, derive and validate row ids, the PCM fit (centers, iterations, flags) and every
    class unit are identical to `given_encoding`; relation units keep their atoms, provenance and status (only their
    degrees may differ). Outer loop only."""
    check(set(support) == set(context.support), "the estimated support must have the context's source names")
    learned = encode(world, replace(context, support=dict(support)))
    _assert_same_encoding(given_encoding, learned, context)
    return learned
