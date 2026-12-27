"""Shared helpers of the tests of part 3 (no tests of its own)."""

from __future__ import annotations

from contextlib import contextmanager
from fractions import Fraction
from unittest import mock

from evaluation import critical


def crit(alpha: float, df: int) -> Fraction:
    return critical.critical_value(alpha, df)


def with_t(t, n: int, at: int = 0) -> list:
    """n values with mean t and sample variance n, so that the t statistic is exactly t: one value t + n - 1 (at
    position `at`), all others t - 1."""
    t = Fraction(t)
    out = [t - 1] * n
    out[at] = t + n - 1
    return out


@contextmanager
def test_table(dfs, alphas=critical.ALPHAS):
    """Extra entries of the critical table, for tests only: computed by the tool function."""
    extra = {(a, df): float(critical.by_integral(a, df)).hex() for a in alphas for df in dfs}
    with mock.patch.dict(critical.TABLE, extra):
        yield


test_table.__test__ = False  # a helper, not a test
