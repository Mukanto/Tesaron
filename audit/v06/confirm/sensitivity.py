"""A37 (PREREG_v0.6 section 3.3 "the >= 5/>= 5 sensitivity", R1-17; A.8 T6): the worlds in which every component of every evaluation fold
holds at least five correct and five wrong claims.

The subset is chosen by the label counts alone, never by a score or an AUC. The report states the number of remaining worlds and the
removals by component and fold (how many worlds fail the condition in that cell; a world can fail several cells). The threshold of five is
never lowered if too few worlds remain. On the subset: with N >= 2 the number of worlds N, the mean M, the sample SD s_M and
t = (M - 0.50) / (s_M / sqrt(N)) with the zero-variance convention of section 3.2 (`confirm.h1.statistic`); with N = 0 or 1, s_M and t
are not computable (M too with N = 0). NO p-value (the statistic's p is dropped here), no comparison with a critical value, no rejection
decision and no H1 verdict: t is a descriptive standardized size, never read as a confirmatory test.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from audit.v06.confirm import h1 as H1
from audit.v06.groups import GROUPS

__all__ = ["FiveFive", "MIN_EACH", "SubsetStat", "cell_counts", "failing_cells", "five_five", "world_cells"]

MIN_EACH = 5


def cell_counts(groups: dict, labels: dict) -> dict:
    """{group: (number of correct claims, number of wrong claims)} of one fold."""
    return {g: (sum(1 for c, grp in groups.items() if grp == g and labels[c]),
                sum(1 for c, grp in groups.items() if grp == g and not labels[c])) for g in GROUPS}


def world_cells(folds_groups, folds_labels) -> dict:
    """{(fold, group): (correct, wrong)} of one world over its four folds."""
    return {(f, g): cw for f, (groups, labels) in enumerate(zip(folds_groups, folds_labels))
            for g, cw in cell_counts(groups, labels).items()}


def failing_cells(cells: dict) -> list:
    """The (fold, group) cells with fewer than five correct or fewer than five wrong claims."""
    return sorted(key for key, (correct, wrong) in cells.items() if correct < MIN_EACH or wrong < MIN_EACH)


@dataclass(frozen=True)
class SubsetStat:
    n: int
    mean: Fraction | None  # None for N = 0
    sd: float | None  # None for N < 2
    t: float | None  # None for N < 2 (+inf, -inf or 0.0 under the zero-variance convention)
    degenerate: bool | None  # all world values equal; None for N < 2


@dataclass(frozen=True)
class FiveFive:
    n_planned: int
    kept: tuple  # the indices of the worlds that remain, in order
    removals: dict  # (fold, group) -> number of worlds that fail the condition in that cell
    stat: SubsetStat

    @property
    def n_remaining(self) -> int:
        return len(self.kept)

    @property
    def n_removed(self) -> int:
        return self.n_planned - len(self.kept)


def five_five(worlds_cells, world_values) -> FiveFive:
    """`worlds_cells`: per eligible world {(fold, group): (correct, wrong)}; `world_values`: the world values M_w of the learned arm,
    in the same order. Nothing here looks at a score."""
    worlds_cells, world_values = list(worlds_cells), list(world_values)
    if len(worlds_cells) != len(world_values):
        raise ValueError("one world value per world")
    removals = {(f, g): 0 for f in range(4) for g in GROUPS}
    kept = []
    for i, cells in enumerate(worlds_cells):
        failing = failing_cells(cells)
        for key in failing:
            removals[key] += 1
        if not failing:
            kept.append(i)
    values = [Fraction(world_values[i]) for i in kept]
    n = len(values)
    if n == 0:
        stat = SubsetStat(0, None, None, None, None)
    elif n == 1:
        stat = SubsetStat(1, values[0], None, None, None)
    else:
        st = H1.statistic(values)  # its p is not kept: no p-value here
        stat = SubsetStat(n, st.mean, math.sqrt(float(st.variance)), st.t, st.degenerate)
    return FiveFive(len(worlds_cells), tuple(kept), removals, stat)
