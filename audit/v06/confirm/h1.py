"""A22 (PREREG_v0.6 section 3.2, A.8 T2 and T3; the author's pinned threshold, Q3): H1's one-sided one-sample t-test with the
zero-variance convention.

Inputs are exact Fractions (the world values M_w); the mean, the sample variance and whether the variance is zero are decided in
exact arithmetic, never by a float comparison or a library default. This module does NOT use `audit.v06.ttest.t_test_one_sided`
(which rejects on t > crit and detects zero spread in floats), and it does not call `t_crit_95` at all: the critical value of
the decision is the pinned binary64 constant T_CRIT_29 = float.fromhex("0x1.b2f9fd22b609ap+0") (= 3826093921775693 /
2251799813685248 = 1.6991270265334948), the recorded output of `t_crit_95(29)`. Only the distribution function `t_cdf` is taken
from `audit.v06.ttest`, for p.

    t = (mean - 0.50) / (s / sqrt(N)), df = N - 1.
    Reject iff t >= t_crit; the comparison is exact: mean > 0.50 and N (mean - 0.50)^2 >= t_crit^2 s^2 with t_crit taken as the
    exact rational value of the pinned binary64 number, so a t exactly at the critical value rejects and no rounding of t enters.
    p = P(T_df >= t) = t_cdf(-t, df), the upper tail from the unrounded t (equal to 1 - F(t) by symmetry); the decision never
    uses p.
    Zero variance (all values equal), decided on the Fractions: mean > 0.50 gives t = +inf, p = 0, rejection; mean < 0.50 gives
    t = -inf, p = 1, no rejection; mean = 0.50 gives t = 0, p = 0.5, no rejection (a prespecified convention for the 0/0 case).

Only df = 29 (N = 30, the protocol's sample) has a pinned threshold. Another df (tests, the descriptive recomputations that make no
decision) needs `crit=` explicitly; `statistic` gives t, p and the degenerate flag without any threshold.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from audit.v06.ttest import t_cdf

__all__ = ["H1Result", "PINNED_CRIT", "REFERENCE", "Statistic", "T_CRIT_29", "critical_value", "h1_test", "statistic"]

REFERENCE = Fraction(1, 2)
T_CRIT_29 = float.fromhex("0x1.b2f9fd22b609ap+0")
PINNED_CRIT = {29: T_CRIT_29}


@dataclass(frozen=True)
class Statistic:
    n: int
    df: int
    mean: Fraction
    variance: Fraction  # the sample variance (n - 1 in the denominator), exact
    t_squared: Fraction | None  # exact; None when the variance is zero
    t: float  # may be +inf, -inf or 0.0 in the degenerate cases
    p: float
    degenerate: bool  # all world values equal (zero variance)


@dataclass(frozen=True)
class H1Result:
    n: int
    df: int
    mean: Fraction
    variance: Fraction
    t: float
    p: float
    crit: float  # the threshold used in the decision
    reject: bool
    degenerate: bool


def _exact(v) -> Fraction:
    if isinstance(v, bool) or not isinstance(v, (Fraction, int)):
        raise TypeError("the world values must be exact Fractions")
    return Fraction(v)


def critical_value(df: int) -> float:
    """The pinned critical value of `df` degrees of freedom (only 29 is pinned)."""
    if df not in PINNED_CRIT:
        raise ValueError("no pinned critical value for this number of degrees of freedom")
    return PINNED_CRIT[df]


def statistic(values, reference: Fraction = REFERENCE) -> Statistic:
    vals = [_exact(v) for v in values]
    n = len(vals)
    if n < 2:
        raise ValueError("a t test needs at least two values")
    reference = _exact(reference)
    df = n - 1
    mean = sum(vals, Fraction(0)) / n
    variance = sum(((v - mean) ** 2 for v in vals), Fraction(0)) / df
    diff = mean - reference
    if variance == 0:
        t, p = (math.inf, 0.0) if diff > 0 else (-math.inf, 1.0) if diff < 0 else (0.0, 0.5)
        return Statistic(n, df, mean, variance, None, t, p, True)
    t_squared = n * diff * diff / variance
    t = math.sqrt(float(t_squared))
    t = t if diff >= 0 else -t
    return Statistic(n, df, mean, variance, t_squared, t, t_cdf(-t, df), False)


def h1_test(values, reference: Fraction = REFERENCE, *, crit: float | None = None) -> H1Result:
    """The statistic and the decision. `crit`: the threshold; None takes the pinned constant of df = N - 1 (ValueError if it is
    not pinned)."""
    st = statistic(values, reference)
    crit = critical_value(st.df) if crit is None else crit
    diff = st.mean - _exact(reference)
    if st.degenerate:
        reject = diff > 0
    else:
        reject = diff > 0 and st.t_squared >= Fraction(crit) ** 2
    return H1Result(st.n, st.df, st.mean, st.variance, st.t, st.p, crit, reject, st.degenerate)
