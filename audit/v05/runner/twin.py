"""NT2, the degree-reversal twin of T-2 (PREREG_v0.5 section 6.2).

Every statement's degree x is replaced by 1 - x before banding; the bands reverse, the correctness flags stay. Every degree of
a statement lies in [0.50, 1] (the floor of S-14 and the range of a Membership), and for x in [0.5, 1] the double 1 - x is
exact (Sterbenz), so the reversal is exact, strictly decreasing, and creates no tie that the degrees did not have.
"""

from __future__ import annotations

from typing import Sequence

from audit.v05.runner.arms import band_outcome, size_record
from audit.v05.t2 import TOLERANCE


def twin_degrees(degrees: Sequence) -> list:
    """1 - x for every degree; refuses a degree outside [0.5, 1] (where the subtraction would not be exact)."""
    out = []
    for x in degrees:
        if not 0.5 <= x <= 1.0:
            raise ValueError(f"a degree outside [0.5, 1]: {x!r}")
        out.append(1.0 - x)
    return out


def twin_outcome(degrees: Sequence, flags: Sequence) -> dict:
    """NT2's outcome of one world (the T-2 rule on the reversed degrees, the same flags)."""
    return band_outcome(twin_degrees(degrees), flags, 3, TOLERANCE)


def twin_size_record(degrees: Sequence) -> dict:
    """NT2's definedness (degrees only)."""
    return size_record(twin_degrees(degrees), 3)
