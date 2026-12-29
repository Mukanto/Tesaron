"""The second way: the checks of the direct scan, m and h directly from the reports, the S-16 weights from the copied share
c, and NumPy iterations.

For a class check and each state of its fact (right, wrong) the error patterns of its two reports that give the outcome
are listed and summed. The evidence of the checks of a fact is added as logarithms, and pi follows from the difference of
the two sums. The other checks go through `sharing.second._Arrays`.

The anchor q^RF, the S-14RF degrees rounded to 1e-9, is computed here by `anchor_of`, independently of the first way, and
reported in the outcome of S-16F. If `run` is handed an anchor (that of the first way, in `ways="both"`), the weights are
computed from the handed one: the caller has to compare the two."""

from __future__ import annotations

from itertools import product

import numpy as np

from counting import checks

from sharing.second import _Arrays, _degrees, _iterate, agreements, weight_s16

from facts import common

__all__ = ["System", "anchor_of", "facts_of", "run"]

_STATES = (0, 1)  # of a fact: right, wrong
# [parity of the number of wrong reports][pattern][report]: 1 = that report is wrong
_OF_TWO = np.array([[bits for bits in product((0, 1), repeat=2) if sum(bits) % 2 == odd] for odd in (0, 1)],
                   dtype=np.intp)


def facts_of(found, adapted) -> dict:
    """{entity: [(source, source, violated)]} of the class facts that stand in a check, sorted by entity, the checks in
    their order."""
    admitted: set = set()
    for atom, unit in adapted.class_units.items():
        if len(atom.args) == 1 and unit.status.name == "OBSERVED" and unit.mu_pos.value >= 0.7:
            if atom.args[0] in admitted:
                raise common.FactError(f"two admitted class facts for {atom.args[0]}")
            admitted.add(atom.args[0])
    rows = {row.row_id: row for row in adapted.reports}
    out: dict = {}
    for check in found:
        if len(check.members) != 3 or all(member.report for member in check.members):
            continue
        said = [member for member in check.members if member.report]
        entities = [rows[member.report].atom.args[0] for member in said]
        if len(said) != 2 or entities[0] != entities[1]:
            raise common.FactError("the reports of a class check name different entities")
        out.setdefault(entities[0], []).append((said[0].owner, said[1].owner, int(not check.holds)))
    return {entity: out[entity] for entity in sorted(out)}


class System:
    """The checks of one run: the checks without a class fact (with weights) and the class checks of every fact."""

    def __init__(self, others, facts: dict, names: tuple):
        """`names`: the sources, then the parameter of the class facts."""
        self.names = names
        self.others = _Arrays(others, names)
        index = {name: i for i, name in enumerate(names)}
        rows = [(index[i], index[j], violated, f)
                for f, its in enumerate(facts.values()) for i, j, violated in its]
        i, j, violated, self.fact = np.array(rows, dtype=np.intp).reshape(-1, 4).T
        self.reporters = np.stack((i, j))  # [report][check]
        self.facts = len(facts)
        # [state][pattern][report][check]: 1 = the report is wrong. A violated check or a wrong fact flips the parity
        self.wrong = np.stack([_OF_TWO[violated ^ state].transpose(1, 2, 0) for state in _STATES])

    def posterior(self, q: np.ndarray) -> tuple:
        """(pi of every fact, [report][check] the probability that the report is right)."""
        own = q[self.reporters]  # [report][check]
        chance = np.where(self.wrong == 1, 1.0 - own, own)  # [state][pattern][report][check]
        pattern = chance[:, :, 0, :] * chance[:, :, 1, :]
        evidence = pattern.sum(axis=1)  # [state][check]
        of_fact = np.stack([np.bincount(self.fact, weights=np.log(evidence[state]), minlength=self.facts)
                            for state in _STATES])
        q_c = q[-1]
        difference = (np.log(1.0 - q_c) + of_fact[1]) - (np.log(q_c) + of_fact[0])
        smaller = np.exp(-np.abs(difference))
        pi = np.where(difference >= 0, 1.0 / (1.0 + smaller), smaller / (1.0 + smaller))
        right = ((self.wrong == 0) * pattern[:, :, None, :]).sum(axis=1) / evidence[:, None, :]  # [state][report][check]
        fact = pi[self.fact]
        return pi, (1.0 - fact) * right[0] + fact * right[1]

    def step(self, q: np.ndarray, v: np.ndarray) -> tuple:
        """(all q of the next step, pi of every fact), with the weight v of every check without a class fact."""
        others = self.others
        below = np.bincount(others.member_owner, weights=v[others.member_check], minlength=others.size)[:-1]
        above = others.step(q, v) * (below + 2.0) - 1.0
        pi, right = self.posterior(q)
        owners = self.reporters.ravel()
        above = above + np.bincount(owners, weights=right.ravel(), minlength=len(self.names))
        below = below + np.bincount(owners, minlength=len(self.names))
        new = (above + 1.0) / (below + 2.0)
        new[-1] = ((1.0 - pi).sum() + 1.0) / (self.facts + 2)
        return new, pi


def _solve(system: System, v: np.ndarray) -> tuple:
    """(q, steps, at_limit, pi of the last step)."""
    last: list = [None]

    def step(q: np.ndarray) -> np.ndarray:
        new, last[0] = system.step(q, v)
        return new

    q, steps, at_limit = _iterate(len(system.names), step)
    return q, steps, at_limit, last[0]


def anchor_of(adapted, found, facts: dict) -> tuple:
    """(q^RF {source: Fraction}, the solution of S-14RF): the rule checks alone."""
    names = (*adapted.sources, checks.CLASS_FACTS)
    three_reports = [c for c in found if len(c.members) == 3 and all(member.report for member in c.members)]
    system = System(three_reports, facts, names)
    solved = _solve(system, np.ones(len(three_reports)))
    return _degrees(adapted.sources, solved[0]), solved


def run(adapted, estimator: str, anchor=None) -> common.Outcome:
    """One of `common.ESTIMATORS` on the adapted system input of A. `anchor`: a q^RF to use in S-16F in place of this
    way's own, which is computed and reported in either case."""
    if estimator not in common.ESTIMATORS:
        raise ValueError(f"unknown estimator {estimator!r}")
    of_pairs = agreements(adapted)
    found = checks.by_scan(adapted)
    facts = facts_of(found, adapted)
    names = (*adapted.sources, checks.CLASS_FACTS)
    weight: dict = {}
    own = None

    if estimator in ("s14rf", "s16f"):
        own, solved = anchor_of(adapted, found, facts)

    if estimator in ("s14f", "s16f"):
        others = [c for c in found if len(c.members) == 2 or all(member.report for member in c.members)]
        v = np.ones(len(others))
        if estimator == "s16f":
            used = own if anchor is None else anchor
            weight = {(s, t): weight_s16(used[s] * used[t] + (1 - used[s]) * (1 - used[t]), m, h)
                      for (s, t), (m, h) in of_pairs.items() if h}
            for c, check in enumerate(others):
                if len(check.members) == 2 and check.holds:
                    v[c] = float(weight[tuple(sorted(member.owner for member in check.members))])
        solved = _solve(System(others, facts, names), v)

    q, steps, at_limit, pi = solved
    pairs = tuple(common.Pair(pair, m, h, weight.get(pair)) for pair, (m, h) in of_pairs.items())
    listed = tuple(common.Fact(entity, len(its), float(pi[f])) for f, (entity, its) in enumerate(facts.items()))
    return common.Outcome(_degrees(adapted.sources, q), steps, at_limit, pairs,
                          own if estimator == "s16f" else None, listed,
                          {name: float(q[i]) for i, name in enumerate(names)})
