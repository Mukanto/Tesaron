"""Student t test and Wilson bound without scipy (scipy is not in requirements-lock; CI has none).

`t_cdf(x, df)`: the Student t distribution function through the regularized incomplete beta function (the continued fraction of
the standard Lentz algorithm). `t_crit_95(df)`: the one-sided 95% critical value t_{0.95, df} by bisection on the CDF.
`t_test_one_sided(values, mu0)`: the one-sided one-sample t test (reject iff t > t_{0.95, n-1}). `wilson_lcb(k, n)`: the
one-sided 95% Wilson lower confidence bound of a binomial proportion (z = 1.6448536269514722).

Generic and label-free: pure Python and numpy, no I/O.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

__all__ = ["Z95", "t_cdf", "t_crit_95", "t_stat", "t_test_one_sided", "wilson_lcb", "wilson_ucb"]

Z95 = 1.6448536269514722  # the one-sided 95% quantile of the standard normal distribution
_EPS = 1e-16
_TINY = 1e-300


def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction of the incomplete beta function (modified Lentz)."""
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = _TINY if abs(d) < _TINY else d
    d = 1.0 / d
    h = d
    for m in range(1, 10000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = _TINY if abs(d) < _TINY else d
        c = 1.0 + aa / c
        c = _TINY if abs(c) < _TINY else c
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = _TINY if abs(d) < _TINY else d
        c = 1.0 + aa / c
        c = _TINY if abs(c) < _TINY else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < _EPS:
            return h
    raise ArithmeticError("the incomplete beta continued fraction did not converge")


def _betai(a: float, b: float, x: float) -> float:
    """The regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    ln_front = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    front = math.exp(ln_front)
    if x < (a + 1.0) / (a + b + 2.0):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1.0 - x) / b


def t_cdf(x: float, df: float) -> float:
    """P(T <= x) for T ~ Student t with df degrees of freedom.

    For |x| <= 1 with x*x <= df the complementary form is used: with y = x*x/(df + x*x), P = 1/2 +- I_y(1/2, df/2)/2. The other form takes df/(df + x*x),
    which near x = 0 is almost 1: the small difference 1 - df/(df + x*x) is then lost and the result is wrong by far more than 1e-12 (PREREG_v0.6 section 9,
    the repair round after K4). y is computed as written, never as 1 minus the other argument. Every other x takes the form of the upper tail."""
    if not df > 0:
        raise ValueError("the degrees of freedom must be positive")
    if x == 0.0:
        return 0.5
    square = x * x
    if abs(x) <= 1.0 and square <= df:
        half = 0.5 * _betai(0.5, df / 2.0, square / (df + square))  # P(0 < T <= |x|)
        return 0.5 + half if x > 0 else 0.5 - half
    tail = 0.5 * _betai(df / 2.0, 0.5, df / (df + x * x))  # P(T > |x|)
    return 1.0 - tail if x > 0 else tail


@lru_cache(maxsize=None)
def t_crit_95(df: int) -> float:
    """t_{0.95, df}: the one-sided 95% critical value (bisection on `t_cdf`, 200 halvings)."""
    if isinstance(df, bool) or not isinstance(df, int) or df < 1:
        raise ValueError("the degrees of freedom must be an int >= 1")
    lo, hi = 0.0, 1.0
    while t_cdf(hi, df) < 0.95:
        hi *= 2.0
        if hi > 1e12:
            raise ArithmeticError("no critical value found")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if t_cdf(mid, df) < 0.95:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def t_stat(values, mu0: float) -> tuple:
    """(t, df) of the one-sample t statistic of a 1-D sequence against mu0 (t = +-inf for zero spread, 0 for 0/0)."""
    x = np.asarray(values, dtype=float)
    n = x.size
    if n < 2:
        raise ValueError("a t test needs at least two values")
    mean, sd = float(x.mean()), float(x.std(ddof=1))
    if sd == 0.0:
        diff = mean - mu0
        return (math.copysign(math.inf, diff) if diff != 0.0 else 0.0), n - 1
    return (mean - mu0) / (sd / math.sqrt(n)), n - 1


def t_test_one_sided(values, mu0: float) -> bool:
    """One-sided one-sample t test of H0: mean <= mu0 against H1: mean > mu0 at the 5% level: reject iff t > t_{0.95, n-1}."""
    t, df = t_stat(values, mu0)
    return bool(t > t_crit_95(df))


def wilson_ucb(k: int, n: int) -> float:
    """The one-sided 95% Wilson UPPER confidence bound of k successes in n trials (177/2000 -> 0.09951, 178/2000 -> 0.10004)."""
    if not (isinstance(k, (int, np.integer)) and isinstance(n, (int, np.integer)) and 0 <= k <= n and n > 0):
        raise ValueError("wilson_ucb needs 0 <= k <= n and n > 0")
    k, n = int(k), int(n)
    z2 = Z95 * Z95
    p = k / n
    centre = p + z2 / (2.0 * n)
    spread = Z95 * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n))
    return min(1.0, (centre + spread) / (1.0 + z2 / n))


def wilson_lcb(k: int, n: int) -> float:
    """The one-sided 95% Wilson lower confidence bound of k successes in n trials."""
    if not (isinstance(k, (int, np.integer)) and isinstance(n, (int, np.integer)) and 0 <= k <= n and n > 0):
        raise ValueError("wilson_lcb needs 0 <= k <= n and n > 0")
    k, n = int(k), int(n)
    z2 = Z95 * Z95
    p = k / n
    centre = p + z2 / (2.0 * n)
    spread = Z95 * math.sqrt(p * (1.0 - p) / n + z2 / (4.0 * n * n))
    return max(0.0, (centre - spread) / (1.0 + z2 / n))
