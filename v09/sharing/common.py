"""Names, constants and the form of a result, for both ways. No arithmetic."""

from __future__ import annotations

from fractions import Fraction
from typing import NamedTuple

from counting import weighted  # noqa: E402  (path set up by locate)

__all__ = ["CUTOFF", "ESTIMATORS", "MAX_STEPS", "Outcome", "SCALE", "START", "TOLERANCE", "Tally"]

ESTIMATORS = ("s14r", "s15", "s15c", "s16", "s17")

START = weighted.START  # 3/4, of every q; also the q of S-15C, exact in binary64
TOLERANCE = weighted.TOLERANCE
MAX_STEPS = weighted.MAX_STEPS
SCALE = weighted.SCALE
CUTOFF = Fraction(1, 100)  # S-15 and S-15C leave a pair out if P is below this


class Tally(NamedTuple):
    """What an estimator did with one pair of sources that have common atoms."""

    sources: tuple  # two names, sorted
    m: int  # same-atom checks
    h: int  # of those, the ones that hold
    left_out: bool  # its same-atom checks do not enter the last iteration
    weight: object  # of an agreement: Fraction (s16), float of the last step (s17), None if there is none


class Outcome(NamedTuple):
    degrees: dict  # {source: Fraction}
    steps: int
    at_limit: bool  # the last allowed step still changed some q by TOLERANCE or more
    pairs: tuple  # of Tally, sorted by the source names
    anchor: object = None  # s15 and s16: {source: Fraction}, the q^R this way computed; None otherwise
