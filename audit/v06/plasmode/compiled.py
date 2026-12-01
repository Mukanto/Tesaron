"""Compiled max-min evaluation of one evaluation fold (label-free; PLAN, designer's plasmode procedure, "Compiled max-min
evaluation").

Every support in (0, 1] gives the same initial fact set and therefore the same closure and the same ground rule instances (the
common-universe invariant of PLAN D2.3 C). `compile_fold` builds these instances ONCE per world and evaluation fold exactly as
`audit.v05.statements.survival_fixpoint` does (the closure of the initial facts at a constant support, the ground instances of
every rule in rule-id order, heads outside the vocabulary skipped; no rule may have an empty body), together with a fact index.
`evaluate` then computes the least max-min fixpoint for a whole batch of degree vectors at once (columns = arms): the initial
degree of a class fact (POS, class atom) is the class unit's degree of that column, the initial degree of a relation fact is the
max over its reporters (evaluation reports, same polarity) of the source degree of that column; a derived fact takes the max over
its ground rule instances of the min of the body degrees, iterated to the fixpoint. Max and min only select values, so the
result equals the frozen fixpoint EXACTLY (the guard `frozen_scores` / `assert_equal_frozen` checks this in every power-bank draw).

No truth, no label, no AUC here.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from audit.v04.diagnosis import KIND_CLS, closure_of, kind_of
from audit.v05.statements import survival_fixpoint
from audit.v06.plasmode.errors import PlasmodeError
from audit.v06.scores import initial_facts
from audit.v06.units import relation_units
from audit.v06.universe import evaluate_pass
from tesaron.decoder.datalog import ground_instances, instantiate
from tesaron.degrees import Membership
from tesaron.enums import Channel
from tesaron.meaning import MeaningUnit

__all__ = ["CompiledFold", "CompiledMismatch", "assert_equal_frozen", "compile_fold", "evaluate", "frozen_scores",
           "reassigned_class_units"]


class CompiledMismatch(PlasmodeError):
    """The compiled evaluation differs from the frozen max-min fixpoint, or from the universe of `evaluate_pass`."""


@dataclass(frozen=True)
class CompiledFold:
    claims: tuple  # the claim universe, sorted: the facts of the closure
    class_atoms: tuple  # the class atoms in sorted order
    class_rows: np.ndarray  # row of (POS, class atom k) in `claims`
    rel_rows: np.ndarray  # rows of the reported relation facts
    rep_src: np.ndarray  # reporters' source indices, grouped per reported fact
    rep_starts: np.ndarray  # start offset of each reported fact's reporters in `rep_src`
    heads: np.ndarray  # distinct head rows of the instances
    head_starts: np.ndarray  # start offset of each head's instances (instances are sorted by head)
    bodies: np.ndarray  # (n_instances, arity) body rows; padded with the sentinel row n_claims
    n_sources: int

    @property
    def n_claims(self) -> int:
        return len(self.claims)


def compile_fold(class_units: dict, eval_reports, rules, vocab, sources) -> CompiledFold:
    """Build the instances of one evaluation fold. `sources` is the sorted source tuple (the degree-matrix row order)."""
    for rule in rules:
        if not rule.body:
            raise CompiledMismatch("a rule with an empty body")
    sources = tuple(sources)
    src_index = {s: k for k, s in enumerate(sources)}
    const = {s: 1.0 for s in sources}
    units = {**class_units, **relation_units(eval_reports, const, vocab)}
    initial = initial_facts(units, vocab)
    closure = closure_of(initial, rules, vocab)
    claims = tuple(sorted(closure))
    row = {f: k for k, f in enumerate(claims)}
    # the claim set equals the one of the frozen evaluation pass at a constant support
    frozen_universe = frozenset(evaluate_pass(class_units, eval_reports, {"const": const}, rules, vocab)["const"])
    if frozen_universe != frozenset(claims):
        raise CompiledMismatch("the compiled claim set differs from the claim set of the frozen evaluation pass")
    class_atoms = tuple(sorted(a for a in class_units if kind_of(a) == KIND_CLS))
    try:
        class_rows = np.array([row[(Channel.POS, a)] for a in class_atoms], dtype=np.int64)
    except KeyError:
        raise CompiledMismatch("a class unit has no initial positive fact") from None
    reporters: dict = {}
    for r in sorted(eval_reports, key=lambda r: r.row_id):
        if r.atom not in vocab:
            continue
        reporters.setdefault(row[(r.polarity, r.atom)], []).append(src_index[r.source])
    rel_rows = np.array(sorted(reporters), dtype=np.int64)
    rep_src = np.array([k for fr in sorted(reporters) for k in reporters[fr]], dtype=np.int64)
    sizes = [len(reporters[fr]) for fr in sorted(reporters)]
    rep_starts = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int64) if sizes else np.zeros(0, dtype=np.int64)
    instances = []  # (head row, body rows)
    for rule in sorted(rules, key=lambda r: r.id):
        for theta in ground_instances(rule, closure):
            head = instantiate(rule.head, theta)
            if head not in vocab:
                continue
            instances.append((row[(rule.head.channel, head)],
                              tuple(row[(lit.channel, instantiate(lit, theta))] for lit in rule.body)))
    instances.sort(key=lambda t: t[0])  # stable: rule-id order inside a head
    n = len(claims)
    arity = max((len(b) for _, b in instances), default=1)
    bodies = np.full((len(instances), arity), n, dtype=np.int64)
    for k, (_, body) in enumerate(instances):
        bodies[k, :len(body)] = body
    heads_all = np.array([h for h, _ in instances], dtype=np.int64)
    if len(instances):
        heads, head_starts = np.unique(heads_all, return_index=True)
    else:
        heads, head_starts = np.zeros(0, dtype=np.int64), np.zeros(0, dtype=np.int64)
    return CompiledFold(claims=claims, class_atoms=class_atoms, class_rows=class_rows, rel_rows=rel_rows, rep_src=rep_src,
                        rep_starts=rep_starts, heads=heads.astype(np.int64), head_starts=head_starts.astype(np.int64),
                        bodies=bodies, n_sources=len(sources))


def evaluate(c: CompiledFold, class_deg: np.ndarray, source_deg: np.ndarray) -> np.ndarray:
    """Scores (n_claims, B) of a batch of B arms. `class_deg`: (n_class,) shared by all arms or (n_class, B); `source_deg`:
    (n_sources, B), every degree in (0, 1]. The result is the least max-min fixpoint, column by column."""
    source_deg = np.asarray(source_deg, dtype=float)
    if source_deg.ndim != 2 or source_deg.shape[0] != c.n_sources:
        raise ValueError("source degrees must be a matrix (n_sources, B)")
    batch = source_deg.shape[1]
    s = np.zeros((c.n_claims + 1, batch))
    s[c.n_claims] = np.inf  # the padding row of short bodies
    class_deg = np.asarray(class_deg, dtype=float)
    s[c.class_rows] = class_deg[:, None] if class_deg.ndim == 1 else class_deg
    if c.rel_rows.size:
        s[c.rel_rows] = np.maximum.reduceat(source_deg[c.rep_src], c.rep_starts, axis=0)
    if c.heads.size:
        cols = [c.bodies[:, j] for j in range(c.bodies.shape[1])]
        while True:
            cand = s[cols[0]]
            for col in cols[1:]:
                cand = np.minimum(cand, s[col])
            best = np.maximum.reduceat(cand, c.head_starts, axis=0)
            cur = s[c.heads]
            new = np.maximum(cur, best)
            if np.array_equal(new, cur):
                break
            s[c.heads] = new
    return s[:c.n_claims]


def reassigned_class_units(class_units: dict, class_atoms, degrees) -> dict:
    """The class units with their positive degree replaced (atoms in `class_atoms` order get `degrees`); for the frozen guard."""
    out = dict(class_units)
    for atom, v in zip(class_atoms, degrees):
        u = class_units[atom]
        out[atom] = MeaningUnit(atom=atom, mu_pos=Membership(float(v)), mu_neg=u.mu_neg, provenance=u.provenance,
                                status=u.status)
    return out


def frozen_scores(class_units: dict, eval_reports, support: dict, rules, vocab) -> dict:
    """{claim: score} by the frozen max-min fixpoint (`audit.v05.statements.survival_fixpoint`) for one arm."""
    units = {**class_units, **relation_units(eval_reports, support, vocab)}
    return survival_fixpoint(initial_facts(units, vocab), rules, vocab)


def assert_equal_frozen(c: CompiledFold, column: np.ndarray, frozen: dict) -> None:
    """The exactness guard: the compiled scores of one arm equal the frozen fixpoint's dict exactly."""
    if dict(zip(c.claims, column.tolist())) != frozen:
        raise CompiledMismatch("the compiled evaluation differs from the frozen max-min fixpoint")
