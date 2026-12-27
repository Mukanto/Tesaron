"""The statistical procedures of S1 section 7 and S2 section 7 (numpy only).

The reference stream of the permutation tests is an analysis-only PCG64 stream with a fixed seed, outside every
generator stream.
"""

from __future__ import annotations

import itertools
import math

import numpy as np

REFERENCE_SEED = 20261225  # fixed before any run; never changed after a result
REPLICATES = 9999


def fisher_two_sided(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher exact test of [[a, b], [c, d]] (sum of the probabilities not above the observed one)."""
    row1, col1, n = a + b, a + c, a + b + c + d
    low, high = max(0, row1 + col1 - n), min(row1, col1)
    if low == high:
        return 1.0
    k = np.arange(low, high, dtype=float)
    step = np.log(row1 - k) + np.log(col1 - k) - np.log(k + 1) - np.log(n - row1 - col1 + k + 1)
    log_p = np.concatenate(([0.0], np.cumsum(step)))
    log_p -= log_p.max()
    p = np.exp(log_p)
    p /= p.sum()
    return float(min(1.0, p[p <= p[a - low] * (1 + 1e-7)].sum()))


def holm_rejections(p_values, level: float) -> list:
    """Indices rejected by Holm's step-down procedure at familywise level `level`."""
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    out = []
    for rank, i in enumerate(order):
        if p_values[i] > level / (len(p_values) - rank):
            break
        out.append(i)
    return out


def assignment_test(assignments, replicates: int = REPLICATES, seed: int = REFERENCE_SEED) -> tuple:
    """(Pearson statistic, p) for uniformity of the 8 x 8 table of one-to-one assignments.

    `assignments[w][i]` is the class (stratum or slot) of item i (source name or stratum) in world w. Each reference
    replicate replaces every world's assignment by an independent uniform permutation."""
    observed = np.asarray(assignments, dtype=np.int64)
    n = len(observed)
    offsets = 8 * np.arange(8)
    expected = n / 8

    def statistic(rows) -> float:
        table = np.bincount((rows + offsets).ravel(), minlength=64)
        return float(((table - expected) ** 2).sum() / expected)

    permutations = np.array(list(itertools.permutations(range(8))), dtype=np.int64)
    rng = np.random.Generator(np.random.PCG64(seed))
    value = statistic(observed)
    at_least = sum(statistic(permutations[rng.integers(0, len(permutations), n)]) >= value - 1e-9
                   for _ in range(replicates))
    return value, (1 + at_least) / (1 + replicates)


def pearson_independence(table) -> tuple:
    """(statistic, degrees of freedom, upper-tail p) of a k x 2 table after removing empty rows; k is 2 or 3."""
    rows = np.array([r for r in table if sum(r) > 0], dtype=float)
    k = len(rows)
    expected = rows.sum(axis=1, keepdims=True) * rows.sum(axis=0, keepdims=True) / rows.sum()
    statistic = float(((rows - expected) ** 2 / expected).sum())
    if k == 2:
        p = math.erfc(math.sqrt(statistic / 2))
    elif k == 3:
        p = math.exp(-statistic / 2)
    else:
        raise ValueError("the reporter count takes two or three values")
    return statistic, k - 1, p
