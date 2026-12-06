"""A24 (PREREG_v0.6 section 3.4, 7; A.8 T1 and T4): the world-level percentile bootstrap.

One call `numpy.random.Generator(numpy.random.PCG64(seed)).integers(0, N, size=(10000, N))`; row b is resample b of the worlds
(never folds or claims), so paired arms carried through the same rows stay paired. The replicate statistic is the mean of the
resampled values, computed exactly. With b_1 <= ... <= b_10000 the sorted replicate statistics (1-based, no interpolation):
the one-sided 95% lower bound is b_[500]; the two-sided 95% interval is (b_[250], b_[9750]). Every bootstrap quantity is secondary
or descriptive and never changes a verdict.
"""

from __future__ import annotations

import math
from fractions import Fraction

import numpy as np

__all__ = ["B", "interval", "interval_from_replicates", "lower_bound", "lower_from_replicates", "replicates", "resamples"]

B = 10000
LOWER_RANK = 500
INTERVAL_RANKS = (250, 9750)


def resamples(seed: int, n: int) -> np.ndarray:
    """The (10000, N) index array of the world-level bootstrap: exactly one call of the generator."""
    return np.random.Generator(np.random.PCG64(seed)).integers(0, n, size=(B, n))


def replicates(values, index: np.ndarray) -> list:
    """The 10,000 replicate statistics (exact means of the resampled values), unsorted, in row order."""
    vals = [Fraction(v) for v in values]
    n = len(vals)
    if index.shape != (B, n):
        raise ValueError("the resample array must have shape (10000, N)")
    denom = math.lcm(*(v.denominator for v in vals))
    ints = [(v * denom).numerator for v in vals]  # exact: denom is a common denominator
    return [Fraction(sum(ints[j] for j in row), denom * n) for row in index.tolist()]


def lower_from_replicates(reps) -> Fraction:
    """The 500th smallest of exactly 10,000 replicate statistics (1-based, no interpolation)."""
    reps = sorted(reps)
    if len(reps) != B:
        raise ValueError("the bootstrap needs exactly 10,000 replicates")
    return reps[LOWER_RANK - 1]


def interval_from_replicates(reps) -> tuple:
    """(b_[250], b_[9750]) of exactly 10,000 replicate statistics."""
    reps = sorted(reps)
    if len(reps) != B:
        raise ValueError("the bootstrap needs exactly 10,000 replicates")
    return reps[INTERVAL_RANKS[0] - 1], reps[INTERVAL_RANKS[1] - 1]


def lower_bound(values, index: np.ndarray) -> Fraction:
    """L_0.95 = b_[500] of the replicate means of `values` under the resample array `index`."""
    return lower_from_replicates(replicates(values, index))


def interval(values, index: np.ndarray) -> tuple:
    """The two-sided 95% percentile interval (b_[250], b_[9750]) of the replicate means of `values`."""
    return interval_from_replicates(replicates(values, index))
