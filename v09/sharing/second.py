"""The second way: the checks of the direct scan, m and h directly from the reports, P by a recursion on the number of
common atoms in exact integers, the copied share c of every pair, and NumPy iterations in which the posterior of a
check is the sum over its error patterns.

The anchor q^R, the S-14R degrees rounded to 1e-9, is computed here by `anchor_of`, independently of the first way, and
reported in the outcome of S-15 and S-16. If `run` is handed an anchor (that of the first way, in `ways="both"`), the
rest of S-15 and S-16 (a, P, v) is computed from the handed one: the caller has to compare the two."""

from __future__ import annotations

from fractions import Fraction
from itertools import product

import numpy as np

from counting import checks

from sharing import common

__all__ = ["agreements", "anchor_of", "copied_share", "left_out_of", "run", "tail_counts", "weight_s16"]

_MEMBERS = 3  # the largest check; a same-atom check gets a third member that is never wrong
_PATTERNS = np.array([[bits for bits in product((0, 1), repeat=_MEMBERS) if sum(bits) % 2 == odd] for odd in (0, 1)],
                     dtype=np.intp)  # [violated][pattern][member]: 1 = that member is wrong


def agreements(adapted) -> dict:
    """{(s, t): (m, h)} from the reports: the atoms that both report, and those on which they say the same."""
    by_atom: dict = {}
    for row in adapted.reports:
        by_atom.setdefault((row.atom.pred, *row.atom.args), []).append((row.source, row.polarity))
    out: dict = {}
    for said in by_atom.values():
        for i, (first, one) in enumerate(said):
            for second, other in said[i + 1:]:
                if first == second:
                    raise ValueError("a same-atom check inside one source")
                pair = (first, second) if first < second else (second, first)
                m, h = out.get(pair, (0, 0))
                out[pair] = (m + 1, h + (one == other))
    return {pair: out[pair] for pair in sorted(out)}


def tail_counts(m: int, h: int, a: Fraction) -> tuple:
    """(numerator, denominator) of P over the common denominator of a to the m: the distribution of the number of
    agreements, built up one common atom at a time."""
    yes, whole = a.numerator, a.denominator
    ways = [1]  # ways[k]: the numerator of k agreements among the atoms so far
    for _ in range(m):
        ways = [(ways[k] if k < len(ways) else 0) * (whole - yes) + (ways[k - 1] if k else 0) * yes
                for k in range(len(ways) + 1)]
    return sum(ways[h:]), whole ** m


def left_out_of(m: int, h: int, a: Fraction) -> bool:
    numerator, denominator = tail_counts(m, h, a)
    return numerator * common.CUTOFF.denominator < denominator * common.CUTOFF.numerator


def copied_share(a, k):
    """c = max(0, (k - a) / (1 - a)): the share of common atoms that copying explains."""
    return max(0, (k - a) / (1 - a))


def weight_s16(a: Fraction, m: int, h: int) -> Fraction:
    """The probability that an agreement was independent, from c; h >= 1."""
    c = copied_share(a, Fraction(h, m + 2))
    return (1 - c) * a / (c + (1 - c) * a)


class _Arrays:
    """A list of checks as index arrays. A pattern of a check has the position pattern * checks + check."""

    def __init__(self, found, names: tuple):
        index = {name: i for i, name in enumerate(names)}
        never_wrong = len(names)
        self.size = never_wrong + 1
        self.checks = len(found)
        members = np.full((self.checks, _MEMBERS), never_wrong, dtype=np.intp)
        violated = np.zeros(self.checks, dtype=np.intp)
        for c, check in enumerate(found):
            for j, member in enumerate(check.members):
                members[c, j] = index[member.owner]
            violated[c] = not check.holds
        wrong = _PATTERNS[violated].transpose(1, 0, 2)  # [pattern][check][member]
        owners = np.broadcast_to(members, wrong.shape)
        self.factors = owners + self.size * wrong  # where the factor of a member stands in (q, 1, 1 - q, 0)
        right = (wrong == 0) & (owners != never_wrong)
        check_of = np.broadcast_to(np.arange(self.checks).reshape(1, -1, 1), wrong.shape)
        pattern = np.broadcast_to(np.arange(4 * self.checks).reshape(4, self.checks, 1), wrong.shape)
        self.right_pattern, self.right_owner, self.right_check = pattern[right], owners[right], check_of[right]
        real = members != never_wrong
        self.member_owner = members[real]
        self.member_check = np.broadcast_to(np.arange(self.checks).reshape(-1, 1), members.shape)[real]

    def step(self, q: np.ndarray, v: np.ndarray) -> np.ndarray:
        """All q of the next step, with the weight v of every check."""
        value = np.concatenate((q, (1.0,), 1.0 - q, (0.0,)))
        probability = value[self.factors[:, :, 0]] * value[self.factors[:, :, 1]] * value[self.factors[:, :, 2]]
        probability = (probability / probability.sum(axis=0)).ravel()
        above = np.bincount(self.right_owner, weights=v[self.right_check] * probability[self.right_pattern],
                            minlength=self.size)[:-1]
        below = np.bincount(self.member_owner, weights=v[self.member_check], minlength=self.size)[:-1]
        return (above + 1.0) / (below + 2.0)


def _iterate(size: int, step) -> tuple:
    """(q, number of steps, at_limit)."""
    q = np.full(size, common.START)
    for number in range(1, common.MAX_STEPS + 1):
        new = step(q)
        change = np.abs(new - q).max()
        q = new
        if change < common.TOLERANCE:
            return q, number, False
    return q, common.MAX_STEPS, True


def _degrees(sources, q: np.ndarray) -> dict:
    return {s: Fraction(round(float(q[i]) * common.SCALE), common.SCALE) for i, s in enumerate(sources)}


def _fixed(size: int, arrays: _Arrays, v: np.ndarray) -> tuple:
    return _iterate(size, lambda q: arrays.step(q, v))


def _pair_of(check) -> tuple:
    return tuple(sorted(member.owner for member in check.members))


def anchor_of(adapted, found) -> tuple:
    """(q^R {source: Fraction}, the unrounded q of all parameters, number of steps, at_limit): S-14 on the rule checks
    among `found` alone."""
    names = (*adapted.sources, checks.CLASS_FACTS)
    rules = _Arrays([check for check in found if len(check.members) == 3], names)
    q, steps, at_limit = _fixed(len(names), rules, np.ones(rules.checks))
    return _degrees(adapted.sources, q), q, steps, at_limit


def run(adapted, estimator: str, anchor=None) -> common.Outcome:
    """One of `common.ESTIMATORS` on the adapted system input of A. `anchor`: a q^R to use in S-15 and S-16 in place of
    this way's own, which is computed and reported in either case."""
    if estimator not in common.ESTIMATORS:
        raise ValueError(f"unknown estimator {estimator!r}")
    of_pairs = agreements(adapted)
    found = checks.by_scan(adapted)
    names = (*adapted.sources, checks.CLASS_FACTS)
    index = {name: i for i, name in enumerate(names)}
    size = len(names)
    left_out: set = set()
    weight: dict = {}

    own = used = None
    if estimator in ("s14r", "s15", "s16"):  # the anchor, computed by this way itself
        own, anchor_q, anchor_steps, anchor_limit = anchor_of(adapted, found)
        used = own if anchor is None else anchor

    def agreement(s, t) -> Fraction:
        q_s, q_t = (used[s], used[t]) if estimator != "s15c" else (Fraction(3, 4), Fraction(3, 4))
        return q_s * q_t + (1 - q_s) * (1 - q_t)

    if estimator == "s14r":
        left_out = set(of_pairs)
        q, steps, at_limit = anchor_q, anchor_steps, anchor_limit
    elif estimator in ("s15", "s15c"):
        left_out = {(s, t) for (s, t), (m, h) in of_pairs.items() if left_out_of(m, h, agreement(s, t))}
        kept = _Arrays([check for check in found if len(check.members) == 3 or _pair_of(check) not in left_out], names)
        q, steps, at_limit = _fixed(size, kept, np.ones(kept.checks))
    else:
        arrays = _Arrays(found, names)
        listed = list(of_pairs)
        position = {pair: i for i, pair in enumerate(listed)}
        agreeing = [c for c, check in enumerate(found) if len(check.members) == 2 and check.holds]
        of_check = np.array([position[_pair_of(found[c])] for c in agreeing], dtype=np.intp)
        agreeing = np.array(agreeing, dtype=np.intp)

        def weights(of_pair: np.ndarray) -> np.ndarray:
            v = np.ones(arrays.checks)
            v[agreeing] = of_pair[of_check]
            return v

        if estimator == "s16":
            weight = {pair: weight_s16(agreement(*pair), *of_pairs[pair]) for pair in listed if of_pairs[pair][1]}
            fixed = weights(np.array([float(weight.get(pair, 1)) for pair in listed]))
            q, steps, at_limit = _fixed(size, arrays, fixed)
        else:  # s17
            s = np.array([index[pair[0]] for pair in listed], dtype=np.intp)
            t = np.array([index[pair[1]] for pair in listed], dtype=np.intp)
            m = np.array([of_pairs[pair][0] for pair in listed])
            h = np.array([of_pairs[pair][1] for pair in listed])
            k = h / (m + 2)
            used = np.ones(len(listed))

            def step(q: np.ndarray) -> np.ndarray:
                a = q[s] * q[t] + (1.0 - q[s]) * (1.0 - q[t])
                c = np.maximum(0.0, (k - a) / (1.0 - a))
                used[:] = (1.0 - c) * a / (c + (1.0 - c) * a)
                return arrays.step(q, weights(used))

            q, steps, at_limit = _iterate(size, step)
            weight = {pair: float(used[i]) for i, pair in enumerate(listed) if of_pairs[pair][1]}

    tallies = tuple(common.Tally(pair, m, h, pair in left_out, weight.get(pair))
                    for pair, (m, h) in of_pairs.items())
    return common.Outcome(_degrees(adapted.sources, q), steps, at_limit, tallies,
                          own if estimator in ("s15", "s16") else None)
