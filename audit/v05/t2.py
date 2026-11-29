"""T-2 in a world and over worlds (prereg/v05/PLAN.md section 5).

Bands (truth-free, from the degrees alone): for a statement of degree x, u = (L + E/2) / n = (2L + E) / (2n) as an exact
Fraction, L the statements of degree < x, E those of degree = x, n all of them; band 0 if u < 1/3, 1 if 1/3 <= u < 2/3,
else 2. Ties stay in one band and the rule is invariant under a strictly increasing transform of all degrees. A world is
defined iff each band holds at least MIN_BAND = 20 statements.

Band error (needs correctness flags): the share of the band's statements that are wrong, an exact Fraction. HOLDS iff
e1 <= e0 + 1/20 and e2 <= e1 + 1/20. Aggregate: the one-sided 95% Wilson lower bound of the HOLDS share among the defined
worlds is at least 0.80 (T-1's rule, `audit.aggregate.wilson_lower`); the variant counts undefined worlds as FAILS.

The band and definedness functions take only degrees; the error and HOLDS functions take correctness flags.
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from fractions import Fraction
from typing import Sequence

from audit.aggregate import WILSON_THRESHOLD, wilson_lower

__all__ = ["MIN_BAND", "TOLERANCE", "aggregate", "band_errors", "band_sizes", "bands_of", "holds", "is_defined",
           "midrank_u", "world_bands", "world_outcome"]

MIN_BAND = 20
TOLERANCE = Fraction(1, 20)  # T-1's delta
THIRD, TWO_THIRDS = Fraction(1, 3), Fraction(2, 3)
HOLDS, FAILS, UNDEFINED = "HOLDS", "FAILS", "UNDEFINED"


def midrank_u(degrees: Sequence[float]) -> list:
    """u of every statement, as exact Fractions, in the order of `degrees`."""
    n = len(degrees)
    ordered = sorted(degrees)
    out = []
    for x in degrees:
        below = bisect_left(ordered, x)
        equal = bisect_right(ordered, x) - below
        out.append(Fraction(2 * below + equal, 2 * n))
    return out


def bands_of(degrees: Sequence[float]) -> list:
    """The band (0, 1 or 2) of every statement, in the order of `degrees`. Uses only the degrees."""
    return [0 if u < THIRD else 1 if u < TWO_THIRDS else 2 for u in midrank_u(degrees)]


def band_sizes(bands: Sequence[int]) -> tuple:
    return tuple(sum(1 for b in bands if b == k) for k in range(3))


def is_defined(sizes: Sequence[int]) -> bool:
    return len(sizes) == 3 and all(s >= MIN_BAND for s in sizes)


def world_bands(degrees: Sequence[float]) -> dict:
    """The truth-free part of T-2 in a world: {"n", "band_sizes", "defined"} (plus "bands", the band of each statement)."""
    bands = bands_of(degrees)
    sizes = band_sizes(bands)
    return {"n": len(degrees), "band_sizes": sizes, "defined": is_defined(sizes), "bands": bands}


def band_errors(bands: Sequence[int], flags: Sequence[bool]) -> tuple:
    """(e0, e1, e2): the share of statements whose flag (correct) is False in each band, exact Fractions; None for an
    empty band."""
    if len(bands) != len(flags):
        raise ValueError("bands and flags must have the same length")
    out = []
    for k in range(3):
        n = sum(1 for b in bands if b == k)
        wrong = sum(1 for b, ok in zip(bands, flags) if b == k and not ok)
        out.append(Fraction(wrong, n) if n else None)
    return tuple(out)


def holds(errors: Sequence) -> bool:
    """e1 <= e0 + 1/20 and e2 <= e1 + 1/20 (exact)."""
    e0, e1, e2 = errors
    return e1 <= e0 + TOLERANCE and e2 <= e1 + TOLERANCE


def world_outcome(degrees: Sequence[float], flags: Sequence[bool]) -> dict:
    """T-2 in one world: {"n", "band_sizes", "defined", "errors", "outcome"}; outcome is HOLDS, FAILS or UNDEFINED."""
    wb = world_bands(degrees)
    if not wb["defined"]:
        return {"n": wb["n"], "band_sizes": wb["band_sizes"], "defined": False, "errors": None, "outcome": UNDEFINED}
    errors = band_errors(wb["bands"], flags)
    return {"n": wb["n"], "band_sizes": wb["band_sizes"], "defined": True, "errors": errors,
            "outcome": HOLDS if holds(errors) else FAILS}


def aggregate(outcomes: Sequence[str]) -> dict:
    """The T-2 verdict over worlds from per-world outcomes (HOLDS, FAILS, UNDEFINED). HOLDS iff there is at least one
    defined world and the Wilson lower bound of holds / defined is >= 0.80; the variant counts undefined as FAILS."""
    n_holds = sum(1 for o in outcomes if o == HOLDS)
    n_fails = sum(1 for o in outcomes if o == FAILS)
    n_undef = sum(1 for o in outcomes if o == UNDEFINED)
    if n_holds + n_fails + n_undef != len(outcomes):
        raise ValueError("every outcome must be HOLDS, FAILS or UNDEFINED")
    n_def = n_holds + n_fails
    bound = wilson_lower(n_holds, n_def)
    bound_all = wilson_lower(n_holds, len(outcomes))
    return {
        "n_worlds": len(outcomes), "n_defined": n_def, "n_holds": n_holds, "n_fails": n_fails, "n_undefined": n_undef,
        "wilson_lower": bound, "holds": n_def > 0 and bound >= WILSON_THRESHOLD,
        "undefined_as_fails": {"n": len(outcomes), "n_holds": n_holds, "wilson_lower": bound_all,
                               "holds": len(outcomes) > 0 and bound_all >= WILSON_THRESHOLD},
    }
