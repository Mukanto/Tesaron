"""Student's t, intervals, ratio bounds and number formats written for the tests, apart from the code under test."""

from __future__ import annotations

import math
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_EVEN, Decimal, localcontext
from fractions import Fraction
from functools import lru_cache


def upper_tail(t: float, df: int) -> float:
    """P(T >= t) by Simpson's rule over the density."""
    if t < 0:
        return 1.0 - upper_tail(-t, df)
    constant = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi)

    def density(x):
        return constant * math.exp(-(df + 1) / 2 * math.log1p(x * x / df))

    width = 1.0
    while density(t + width) > 1e-18 * density(t):
        width *= 2.0
    steps = 4000
    h = width / steps
    total = density(t) + density(t + width)
    total += sum((4 if k % 2 else 2) * density(t + k * h) for k in range(1, steps))
    return total * h / 3


@lru_cache(maxsize=None)
def critical(alpha: float, df: int) -> Fraction:
    low, high = 0.0, 5.0
    for _ in range(55):
        middle = (low + high) / 2
        low, high = (middle, high) if upper_tail(middle, df) > alpha else (low, middle)
    return Fraction(low)


def moments(values: list) -> tuple:
    """(mean, sample variance), exact, over one common denominator."""
    n = len(values)
    common = math.lcm(*{v.denominator for v in values})
    whole = [v.numerator * (common // v.denominator) for v in values]
    mean = Fraction(sum(whole), n * common)
    total = sum(whole)
    spread = sum((n * a - total) ** 2 for a in whole)
    return mean, Fraction(spread, n * n * common * common * (n - 1))


def passes(values: list, alpha: float) -> bool:
    n = len(values)
    mean, variance = moments(values)
    return variance != 0 and mean > 0 and n * mean * mean >= critical(alpha, n - 1) ** 2 * variance


def p_value(values: list) -> float | None:
    n = len(values)
    mean, variance = moments(values)
    if not variance:
        return None
    return upper_tail(math.copysign(math.sqrt(n * mean * mean / variance), mean), n - 1)


def _decimal(value: Fraction) -> Decimal:
    return Decimal(value.numerator) / Decimal(value.denominator)


def number(value: Fraction, digits: int = 6, rounding=ROUND_HALF_EVEN) -> str:
    with localcontext() as context:
        context.prec = 80
        out = _decimal(value).quantize(Decimal(1).scaleb(-digits), rounding=rounding)
    if out == 0:
        out = abs(out)
    return f"{out:f}".replace(".", ",")


def interval(values: list) -> tuple:
    """(mean, lower end rounded down, upper end rounded up) of the two-sided 95% interval, as printed."""
    n = len(values)
    mean, variance = moments(values)
    with localcontext() as context:
        context.prec = 80
        half = _decimal(critical(0.025, n - 1)) * (_decimal(variance) / n).sqrt()
        ends = (_decimal(mean) - half, _decimal(mean) + half)
    low, high = (number(Fraction(e), rounding=r) for e, r in zip(ends, (ROUND_FLOOR, ROUND_CEILING)))
    return number(mean), low, high


def ratio_bound(x: list, y: list, alpha: float = 0.04) -> str:
    """The largest multiple of 1/10,000 in [-10, 10] at which x - theta y passes, as printed."""

    def at(step):
        return passes([a - Fraction(step, 10_000) * b for a, b in zip(x, y)], alpha)

    low, high = -100_000, 100_001
    assert at(low) and not at(high)
    while high - low > 1:
        middle = (low + high) // 2
        low, high = (middle, high) if at(middle) else (low, middle)
    return number(Fraction(low, 10_000), 4)
