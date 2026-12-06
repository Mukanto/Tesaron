"""U4 (PREREG_v0.6 section 4, "Summary statistics"): the mean, SD, median and Q1-Q3 of world-level values, in one place so that the
H1 report, H3, H2, the contested-atom diagnostic (R1-15) and the sensitivity arms (T5) all use the same definitions.

The values are sorted ascending. The mean is the exact sum of the unrounded values divided by N (a Fraction). The SD is the sample
SD with denominator N - 1 (exact variance as a Fraction, SD as a float). The median is the middle value for odd N and the mean of
the two middle values for even N. Q1 and Q3 are inclusive Tukey hinges: for odd N the central value belongs to both halves, for
even N the sorted values are split into two equal halves; Q1 and Q3 are the medians of the lower and the upper half (N = 30:
Q1 = x_(8), Q3 = x_(23)). N = 0: nothing is computable (every field None). N = 1: the mean, the median and the hinges equal the
single value and the SD is undefined (None).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

__all__ = ["Summary", "median", "summarize"]


@dataclass(frozen=True)
class Summary:
    n: int
    mean: Fraction | None
    variance: Fraction | None  # exact sample variance (None for N < 2)
    sd: float | None
    median: Fraction | None
    q1: Fraction | None
    q3: Fraction | None

    @property
    def computable(self) -> bool:
        return self.n > 0


def median(sorted_values) -> Fraction:
    """Median of a non-empty ascending list."""
    n = len(sorted_values)
    mid = n // 2
    return sorted_values[mid] if n % 2 else (sorted_values[mid - 1] + sorted_values[mid]) / 2


def summarize(values) -> Summary:
    """The summary of `values` (exact Fractions or integers)."""
    xs = sorted(Fraction(v) for v in values)
    n = len(xs)
    if n == 0:
        return Summary(0, None, None, None, None, None, None)
    mean = sum(xs, Fraction(0)) / n
    variance = sum(((x - mean) ** 2 for x in xs), Fraction(0)) / (n - 1) if n >= 2 else None
    sd = math.sqrt(float(variance)) if variance is not None else None
    half = (n + 1) // 2  # odd N: the central value belongs to both halves; even N: two equal halves
    return Summary(n, mean, variance, sd, median(xs), median(xs[:half]), median(xs[n - half:]))
