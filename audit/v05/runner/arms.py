"""T-2's arms and the pooled quantities (PREREG_v0.5 sections 3.1 to 3.4).

Bands for B bands: for a statement of degree x, u = (2 L + E) / (2 n) (exact; `audit.v05.t2.midrank_u`), and the band is
floor(B u), i.e. the band k with k / B <= u < (k + 1) / B. For B = 3 this is `audit.v05.t2.bands_of`, and `bands_b` asserts it.
A world is defined for a population iff each of its B bands holds at least 20 statements; the outcome is HOLDS iff every
adjacent pair satisfies e_{b+1} <= e_b + tolerance (exact), FAILS if defined and not HOLDS, else UNDEFINED.

The arms (PREREG 3.4), each a (population, number of bands, tolerance):
  T2  all statements, 3 bands, 1/20          D  the derived statements, 3 bands, 1/20     L  the statements on relation atoms
  B2  all statements, 2 bands, 1/20          B5 all statements, 5 bands, 1/20             Z  all statements, 3 bands, 0
and C (the estimator without class facts), R (the given system) and U (undefined counted as FAILS), which are other systems
or other aggregations of the same outcomes. Functions that take `flags` need correctness; `band_sizes_of`, `size_record` and
`system_sizes` take degrees only (the development runner uses only those).

Spearman's correlation: average ranks for ties, Pearson on the ranks, undefined (None) if either list is constant.

Draft 3 adds exact (Fraction) helpers, no truth anywhere in them: the Poisson-binomial distribution (`poisson_binomial`,
`tail_at_least`, `quantile_95`) and the flat-profile benchmark of PREREG 3.4 (`flat_profile_probability`): the probability that T-2
HOLDS when the wrong statements are placed uniformly at random over the world's statements with the band sizes fixed.
"""

from __future__ import annotations

import math
from fractions import Fraction
from math import comb
from typing import Sequence

from audit.aggregate import WILSON_THRESHOLD, wilson_lower
from audit.v05 import t2

MIN_BAND = t2.MIN_BAND
TOLERANCE = t2.TOLERANCE
MIN_DEFINED = 16
HOLDS, FAILS, UNDEFINED = "HOLDS", "FAILS", "UNDEFINED"

#: arm name -> (population, number of bands, tolerance)
ARM_SPECS = {
    "T2": ("all", 3, TOLERANCE),
    "D": ("derived", 3, TOLERANCE),
    "L": ("relation", 3, TOLERANCE),
    "B2": ("all", 2, TOLERANCE),
    "B5": ("all", 5, TOLERANCE),
    "Z": ("all", 3, Fraction(0)),
}
SIDE_ARMS = ("D", "L", "B2", "B5", "Z")  # the arms computed for both the learned and the given system


# ================================================================================================== bands and outcomes
def bands_b(degrees: Sequence, n_bands: int) -> list:
    """The band (0 .. n_bands - 1) of every degree, in order; u in [0, 1) so floor(n_bands * u) < n_bands."""
    if n_bands < 2:
        raise ValueError("at least two bands")
    out = []
    for u in t2.midrank_u(degrees):
        x = u * n_bands
        out.append(x.numerator // x.denominator)
    if n_bands == 3:
        assert out == t2.bands_of(degrees), "B = 3 must equal audit.v05.t2.bands_of"
    return out


def band_sizes_of(degrees: Sequence, n_bands: int) -> tuple:
    bands = bands_b(degrees, n_bands)
    return tuple(sum(1 for b in bands if b == k) for k in range(n_bands))


def size_record(degrees: Sequence, n_bands: int) -> dict:
    """The truth-free part of an outcome: {"n", "n_bands", "band_sizes", "defined"}."""
    sizes = band_sizes_of(degrees, n_bands) if len(degrees) else (0,) * n_bands
    return {"n": len(degrees), "n_bands": n_bands, "band_sizes": sizes, "defined": all(s >= MIN_BAND for s in sizes)}


def band_outcome(degrees: Sequence, flags: Sequence, n_bands: int = 3, tolerance: Fraction = TOLERANCE) -> dict:
    """{"n", "n_bands", "band_sizes", "defined", "errors", "outcome"} of one population; flags[i] is True iff statement i is
    correct. errors are exact Fractions (None for an empty band, and None altogether if undefined)."""
    if len(degrees) != len(flags):
        raise ValueError("degrees and flags must have the same length")
    rec = size_record(degrees, n_bands)
    if not rec["defined"]:
        return {**rec, "errors": None, "outcome": UNDEFINED}
    bands = bands_b(degrees, n_bands)
    errors = []
    for k in range(n_bands):
        n = sum(1 for b in bands if b == k)
        wrong = sum(1 for b, ok in zip(bands, flags) if b == k and not ok)
        errors.append(Fraction(wrong, n))
    holds = all(errors[k + 1] <= errors[k] + tolerance for k in range(n_bands - 1))
    return {**rec, "errors": tuple(errors), "outcome": HOLDS if holds else FAILS}


def pooled_band_counts(degrees: Sequence, flags: Sequence, n_bands: int = 3) -> list:
    """[(statements, wrong)] per band of one world (the 3-band main population), for the pooled error per band."""
    bands = bands_b(degrees, n_bands)
    return [(sum(1 for b in bands if b == k), sum(1 for b, ok in zip(bands, flags) if b == k and not ok))
            for k in range(n_bands)]


def pool(counts_per_world: Sequence, n_bands: int = 3) -> list:
    """Pooled error per band over worlds: [{"n", "wrong", "error" (Fraction or None)}]."""
    out = []
    for k in range(n_bands):
        n = sum(c[k][0] for c in counts_per_world)
        wrong = sum(c[k][1] for c in counts_per_world)
        out.append({"n": n, "wrong": wrong, "error": Fraction(wrong, n) if n else None})
    return out


# ============================================================================================================ populations
def population(statements: Sequence, kind: str) -> list:
    """Indices of the statements in a population: "all", "derived" (the derived flag) or "relation" (the atom is not a class
    atom: its predicate does not start with "c")."""
    if kind == "all":
        return list(range(len(statements)))
    if kind == "derived":
        return [i for i, s in enumerate(statements) if s.derived]
    if kind == "relation":
        return [i for i, s in enumerate(statements) if not s.atom.pred.startswith("c")]
    raise ValueError(f"unknown population {kind!r}")


def system_sizes(statements: Sequence) -> dict:
    """{arm: size_record} of the six arms of one system, from the statements' degrees alone (no correctness)."""
    out = {}
    for name, (kind, n_bands, _) in ARM_SPECS.items():
        idx = population(statements, kind)
        out[name] = size_record([statements[i].degree for i in idx], n_bands)
    return out


def system_outcomes(statements: Sequence, flags: Sequence) -> dict:
    """{arm: outcome} of the six arms of one system; flags[i] is the correctness of statements[i]."""
    out = {}
    for name, (kind, n_bands, tol) in ARM_SPECS.items():
        idx = population(statements, kind)
        out[name] = band_outcome([statements[i].degree for i in idx], [flags[i] for i in idx], n_bands, tol)
    return out


# ================================================================================================================ aggregation
def wilson_row(outcomes: Sequence) -> dict:
    """{"n_holds", "n_fails", "n_undefined", "n_defined", "wilson_lower" (float or None), "holds"}: the aggregate of one arm
    over worlds. "holds" is the T-2 rule: at least 16 defined worlds and a bound of at least 0.80 (no verdict for an arm)."""
    n_holds = sum(1 for o in outcomes if o == HOLDS)
    n_fails = sum(1 for o in outcomes if o == FAILS)
    n_undef = sum(1 for o in outcomes if o == UNDEFINED)
    if n_holds + n_fails + n_undef != len(outcomes):
        raise ValueError("every outcome must be HOLDS, FAILS or UNDEFINED")
    n_def = n_holds + n_fails
    bound = wilson_lower(n_holds, n_def) if n_def else None
    return {"n_holds": n_holds, "n_fails": n_fails, "n_undefined": n_undef, "n_defined": n_def, "wilson_lower": bound,
            "holds": n_def >= MIN_DEFINED and bound is not None and bound >= WILSON_THRESHOLD}


def undefined_as_fails_row(outcomes: Sequence) -> dict:
    """Arm U: the share over all worlds, an undefined world counting as FAILS."""
    mapped = [FAILS if o == UNDEFINED else o for o in outcomes]
    return wilson_row(mapped)


def twin_counts(t2_outcomes: Sequence, nt2_outcomes: Sequence) -> dict:
    """{"n_defined_t2", "n_nt2_holds_on_t2_defined", "n_both_hold"}: the worlds where T-2 is defined, those among them where the
    twin HOLDS, and the worlds where both HOLD (PREREG 4 and 6.2)."""
    pairs = list(zip(t2_outcomes, nt2_outcomes))
    return {"n_defined_t2": sum(1 for a, _ in pairs if a != UNDEFINED),
            "n_nt2_holds_on_t2_defined": sum(1 for a, b in pairs if a != UNDEFINED and b == HOLDS),
            "n_both_hold": sum(1 for a, b in pairs if a == HOLDS and b == HOLDS)}


# ====================================================================================================== Spearman correlation
def average_ranks(values: Sequence) -> list:
    """Ranks 1..n of the values, ties getting the mean of their ranks (exact Fractions)."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [Fraction(0)] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        mean = Fraction(i + 1 + j + 1, 2)
        for k in range(i, j + 1):
            ranks[order[k]] = mean
        i = j + 1
    return ranks


def spearman(xs: Sequence, ys: Sequence):
    """Spearman's rho of two equally long lists (average ranks), as a float; None if either list is constant (all equal)."""
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError("two lists of the same length, at least 2")
    rx, ry = average_ranks(xs), average_ranks(ys)
    n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    vx = sum((a - mx) ** 2 for a in rx)
    vy = sum((b - my) ** 2 for b in ry)
    if vx == 0 or vy == 0:
        return None
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    return float(cov) / math.sqrt(float(vx * vy))


def median_float(values: Sequence):
    """The median of a list of floats (the mean of the two middle values for an even count), None if empty."""
    if not values:
        return None
    v = sorted(values)
    mid = len(v) // 2
    return v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2


def spearman_summary(values: Sequence) -> dict:
    """{"median", "n_defined", "n_positive", "n_undefined"} of a list of per-world Spearman values (None = undefined)."""
    defined = [v for v in values if v is not None]
    return {"median": median_float(defined), "n_defined": len(defined), "n_positive": sum(1 for v in defined if v > 0),
            "n_undefined": len(values) - len(defined)}


# ================================================================================ draft 3: exact probabilities (PREREG 3.4)
def exact_double(x: Fraction) -> float:
    """The correctly rounded IEEE double of an exact fraction (Python's int / int true division is correctly rounded)."""
    return x.numerator / x.denominator


def flat_profile_probability(band_sizes: Sequence, wrong: int, tolerance: Fraction = TOLERANCE) -> Fraction:
    """P_w of PREREG 3.4: the exact probability that T-2 HOLDS (every adjacent pair e_{b+1} <= e_b + tolerance, exactly) when
    `wrong` wrong statements are placed uniformly at random on the n = sum(band_sizes) statements with the band sizes fixed: the
    sum over (w_0, ..., w_{B-1}), sum w_b = wrong and w_b <= n_b, of prod C(n_b, w_b) / C(n, wrong) over the vectors that HOLD."""
    sizes = tuple(int(n) for n in band_sizes)
    if len(sizes) < 2 or any(n < 1 for n in sizes):
        raise ValueError("at least two non-empty bands")
    n = sum(sizes)
    if not 0 <= wrong <= n:
        raise ValueError("the number of wrong statements must lie between 0 and n")
    total = 0

    def walk(b: int, left: int, ws: tuple, ways: int) -> None:
        nonlocal total
        if b == len(sizes) - 1:
            if left > sizes[b]:
                return
            ws = ws + (left,)
            errs = [Fraction(w, m) for w, m in zip(ws, sizes)]
            if all(errs[k + 1] <= errs[k] + tolerance for k in range(len(sizes) - 1)):
                total += ways * comb(sizes[b], left)
            return
        for w in range(0, min(sizes[b], left) + 1):
            walk(b + 1, left - w, ws + (w,), ways * comb(sizes[b], w))

    walk(0, wrong, (), 1)
    return Fraction(total, comb(n, wrong))


def poisson_binomial(probabilities: Sequence) -> list:
    """The exact distribution of the number of successes of independent trials with the given (Fraction) probabilities:
    pmf[k] = P(X = k), k = 0 .. len(probabilities)."""
    pmf = [Fraction(1)]
    for p in probabilities:
        p = Fraction(p)
        if not 0 <= p <= 1:
            raise ValueError("a probability must lie in [0, 1]")
        new = [Fraction(0)] * (len(pmf) + 1)
        for k, mass in enumerate(pmf):
            new[k] += mass * (1 - p)
            new[k + 1] += mass * p
        pmf = new
    return pmf


def tail_at_least(probabilities: Sequence, k: int) -> Fraction:
    """P(X >= k), exact, for X Poisson-binomial with the given probabilities."""
    pmf = poisson_binomial(probabilities)
    return sum(pmf[max(k, 0):], Fraction(0))


def quantile_95(probabilities: Sequence) -> int:
    """q_95: the smallest integer q with P(X <= q) >= 0.95, exact, for X Poisson-binomial with the given probabilities."""
    pmf = poisson_binomial(probabilities)
    cum = Fraction(0)
    for q, mass in enumerate(pmf):
        cum += mass
        if cum >= Fraction(95, 100):
            return q
    raise AssertionError("unreachable: the cumulative probability reaches 1")
