"""Pinned upper critical values of Student's t (design sections 3 and 8) and the tool that recomputes them.

`critical_value(alpha, df)` is the only thing a decision uses: the exact rational value of a binary64 constant of `TABLE`.
Nothing is computed at run time. The table holds alpha = 0.01, 0.04 and 0.05 (one-sided tests) and 0.025 (two-sided 95%
intervals) for df = 989 ... 999, that is N = 1,000 proposed pairs with at most ten of them ineligible. Any other df gives
`NoVerdict`.

Every constant is the binary64 number nearest to the critical value of the decimal alpha, as `by_integral` computes it.
Two tool functions recompute the values in different ways:

* `by_bisection`: bisection on `audit.v06.ttest.t_cdf` of the frozen repository (incomplete beta function, continued
  fraction, `math.lgamma`, binary64). It is the less exact of the two: `math.lgamma` differences near df = 1,000 cancel.
  Measured distance to the constants: at most 1.9e-13 relative for alpha = 0.01, 0.025 and 0.04, but up to 1.83e-12 for
  alpha = 0.05 (above 1e-12 at df = 989, 992, 995 and 997).
* `by_integral`: the density integrated term by term in `decimal` arithmetic. With a = (df + 1) / 2 and
  z = t^2 / (df + t^2),

      integral_0^t (1 + u^2/df)^(-a) du = t (1 + t^2/df)^(-a) sum_{k >= 0} (a)_k / (3/2)_k z^k.

  All terms are positive and the neglected tail is bounded by a geometric series. The normalising constant comes from
  exact factorials, a square root and (odd df) pi. The root is found by Newton's method. At the default 50 digits the
  result is good to more than 40 digits.
"""

from __future__ import annotations

import math
from decimal import Decimal, localcontext
from fractions import Fraction

from audit.v06.ttest import t_cdf

__all__ = ["ALPHAS", "DFS", "NoVerdict", "TABLE", "by_bisection", "by_integral", "critical_value", "upper_tail"]

ALPHAS = (0.01, 0.025, 0.04, 0.05)
DFS = range(989, 1000)

TABLE: dict = {  # (alpha, df) -> float.hex
    (0.01, 989): "0x1.2a41832ae957fp+1",
    (0.01, 990): "0x1.2a41631e865b5p+1",
    (0.01, 991): "0x1.2a414322b8ba9p+1",
    (0.01, 992): "0x1.2a4123377399ep+1",
    (0.01, 993): "0x1.2a41035caa2aap+1",
    (0.01, 994): "0x1.2a40e3924fab9p+1",
    (0.01, 995): "0x1.2a40c3d857689p+1",
    (0.01, 996): "0x1.2a40a42eb4ba7p+1",
    (0.01, 997): "0x1.2a4084955b072p+1",
    (0.01, 998): "0x1.2a40650c3dc1ap+1",
    (0.01, 999): "0x1.2a40459350698p+1",
    (0.025, 989): "0x1.f65d965b01773p+0",
    (0.025, 990): "0x1.f65d6d9bbbaa3p+0",
    (0.025, 991): "0x1.f65d44f189a6fp+0",
    (0.025, 992): "0x1.f65d1c5c5b170p+0",
    (0.025, 993): "0x1.f65cf3dc1fb4ep+0",
    (0.025, 994): "0x1.f65ccb70c74bcp+0",
    (0.025, 995): "0x1.f65ca31a41b7cp+0",
    (0.025, 996): "0x1.f65c7ad87ee54p+0",
    (0.025, 997): "0x1.f65c52ab6ed17p+0",
    (0.025, 998): "0x1.f65c2a930189fp+0",
    (0.025, 999): "0x1.f65c028f272c8p+0",
    (0.04, 989): "0x1.c0a2f98be3f77p+0",
    (0.04, 990): "0x1.c0a2daffb1a60p+0",
    (0.04, 991): "0x1.c0a2bc834bc5bp+0",
    (0.04, 992): "0x1.c0a29e16a6182p+0",
    (0.04, 993): "0x1.c0a27fb9b46bap+0",
    (0.04, 994): "0x1.c0a2616c6a9afp+0",
    (0.04, 995): "0x1.c0a2432ebc8d7p+0",
    (0.04, 996): "0x1.c0a225009e36fp+0",
    (0.04, 997): "0x1.c0a206e20397ap+0",
    (0.04, 998): "0x1.c0a1e8d2e0bbfp+0",
    (0.04, 999): "0x1.c0a1cad329bcap+0",
    (0.05, 989): "0x1.a57a31e8461e5p+0",
    (0.05, 990): "0x1.a57a17bf7f6bep+0",
    (0.05, 991): "0x1.a579fda43fde1p+0",
    (0.05, 992): "0x1.a579e3967cf93p+0",
    (0.05, 993): "0x1.a579c9962c4c7p+0",
    (0.05, 994): "0x1.a579afa34371cp+0",
    (0.05, 995): "0x1.a57995bdb80ddp+0",
    (0.05, 996): "0x1.a5797be57fcfdp+0",
    (0.05, 997): "0x1.a579621a9071bp+0",
    (0.05, 998): "0x1.a579485cdfb7ep+0",
    (0.05, 999): "0x1.a5792eac63716p+0",
}


class NoVerdict(Exception):
    """No verdict may be given; the message is the reason."""


def critical_value(alpha: float, df: int) -> Fraction:
    """The pinned t with P(T_df >= t) = alpha, as the exact rational value of the binary64 constant."""
    if alpha not in ALPHAS:
        raise ValueError(f"alpha must be one of {ALPHAS}, got {alpha!r}")
    pinned = TABLE.get((alpha, df))
    if pinned is None:
        raise NoVerdict(f"no pinned critical value for {df} degrees of freedom")
    return Fraction(float.fromhex(pinned))


# ------------------------------------------------------------------------------------------------ the tool
def by_bisection(alpha: float, df: int) -> float:
    """The critical value by bisection on the frozen distribution function (the upper tail is `t_cdf(-t, df)`)."""
    lo, hi = 0.0, 1.0
    while t_cdf(-hi, df) > alpha:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if t_cdf(-mid, df) > alpha:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _arctan_of_inverse(x: int, smallest: Decimal) -> Decimal:
    power = total = Decimal(1) / x
    k = 0
    while power > smallest:
        k += 1
        power /= x * x
        term = power / (2 * k + 1)
        total += -term if k % 2 else term
    return total


def _normaliser(df: int, smallest: Decimal) -> Decimal:
    """Gamma((df + 1) / 2) / (sqrt(df pi) Gamma(df / 2)) from factorials."""
    m = df // 2
    if df % 2 == 0:
        return (Decimal(math.factorial(df))
                / (Decimal(4 ** m * math.factorial(m) * math.factorial(m - 1)) * Decimal(df).sqrt()))
    pi = 16 * _arctan_of_inverse(5, smallest) - 4 * _arctan_of_inverse(239, smallest)
    return Decimal(4 ** m * math.factorial(m) ** 2) / (Decimal(math.factorial(2 * m)) * pi * Decimal(df).sqrt())


def _density_and_mass(t: Decimal, df: int, normaliser: Decimal, smallest: Decimal) -> tuple:
    """(density at t, P(0 < T <= t)) for t >= 0."""
    square = t * t
    base = df / (df + square)  # (1 + t^2/df)^(-1)
    power = base ** ((df + 1) // 2)
    if (df + 1) % 2:
        power *= base.sqrt()
    z = square / (df + square)
    a = Decimal(df + 1) / 2
    term = total = Decimal(1)
    k = 0
    while True:
        ratio = (a + k) / (Decimal("1.5") + k) * z
        term *= ratio
        total += term
        k += 1
        bound = max(ratio, z)  # every later ratio is at most this
        if bound < 1 and term * bound / (1 - bound) < total * smallest:
            break
    return normaliser * power, normaliser * power * t * total


def upper_tail(t, df: int, digits: int = 50) -> Decimal:
    """P(T_df >= t) for t >= 0 as 1/2 minus the integral: the absolute error is about 10^-digits."""
    with localcontext() as context:
        context.prec = digits + 10
        smallest = Decimal(10) ** -(digits + 5)
        mass = _density_and_mass(Decimal(t), df, _normaliser(df, smallest), smallest)[1]
        return Decimal("0.5") - mass


def by_integral(alpha: float, df: int, digits: int = 50) -> Decimal:
    """The critical value of the decimal number alpha from the integrated density."""
    with localcontext() as context:
        context.prec = digits + 10
        smallest = Decimal(10) ** -(digits + 5)
        normaliser = _normaliser(df, smallest)
        target = Decimal("0.5") - Decimal(repr(alpha))
        t = Decimal(2)
        for _ in range(200):
            density, mass = _density_and_mass(t, df, normaliser, smallest)
            step = (target - mass) / density
            t += step
            if abs(step) < Decimal(10) ** -(digits - 5):
                return t
        raise ArithmeticError("Newton's method did not converge")
