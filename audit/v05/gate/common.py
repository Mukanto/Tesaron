"""Shared pieces of the v0.5 Layer-1 gate study for T-2 (PREREG_v0.5 section 6.3).

A gate study file is a single file that the Truth_Gate loads with its leak guard armed: no file may be opened while the study runs,
and a module that is not yet imported cannot be imported then (its source file would be opened). Everything the study uses is
therefore imported before the guard is armed, by `audit.v05.gate.certify`. Nothing in this module reads a file, starts a process or
uses the network; the only state is an in-process memo of pure functions.

The study runs on v0.5 development worlds at m = 4: the study rng draws the world seed from 930000..930199 and the encoder seed is
the world seed + 10000 (the development mapping of audit.v03.seeds). "No pilot" (PREREG section 2): the data hold the learned
system's statement DEGREES only (the `Work` of the runner's pipeline, built with no truth) and a SYNTHETIC correctness flag. No real
correctness of any statement is computed anywhere in this module; nothing here takes a truth function or reads the world's truth.

  plus : the degrees of a development world's statements (the learned system), with correctness "wrong iff u < 0.15", u being the
         statement's midrank position (S-14 / PREREG 3.1). Errors then fall in band 0 only, so T-2 holds by construction. A world on
         which T-2's bands are undefined is skipped (counted, definedness only).
  minus: plus with NT2 (every degree x replaced by 1 - x); the flags stay.
  judge: `judge_t2`, which calls `audit.v05.runner.arms.band_outcome` with the T2 arm's specification: the function that Layer 2
         (the runner) uses for every world, with the arrays collected and judged separately.
  control (K4): in plus, every statement of the top band is made wrong with probability 1/2.
  control low_rate_conflict (K4): plus's degrees with about 5% of the statements wrong, all among the highest degrees: the statements
         in degree order (a stable sort by degree, ties in the order of the collected arrays, which is the statements' atom order),
         the last ceil(0.05 n) wrong and all others correct (PREREG 6.3). It is a control, not a world: Truth_Gate v0.5.1 runs one
         minus world only. The rule "wrong iff u >= 0.95" would leave no statement wrong when the top tie group exceeds a tenth.
"""

from __future__ import annotations

from fractions import Fraction

import numpy as np

from audit.v05.estimator import derive_reports_of, estimate_support, reencode
from audit.v05.runner import arms as A
from audit.v05.runner import twin as TW
from audit.v05.runner.pipeline import SystemData
from audit.v05.runner.variants import class_units_of
from audit.v05.t2 import midrank_u
from audit.v05.worlds import build_v05, check_valid_v05
from tesaron.worlds import WorldGenerationError

M = 4
DEV_LOW, DEV_HIGH = 930000, 930200  # numpy integers(low, high): world seeds 930000..930199
ENC_OFFSET = 10000
WRONG_BELOW = Fraction(15, 100)  # the plus world: a statement is wrong iff u < 0.15
LOW_RATE = Fraction(5, 100)  # the low_rate_conflict control: the last ceil(0.05 n) statements in degree order are wrong
MAX_SKIPS = 500
COUNTS = {"accepted": 0, "skipped_undefined": 0}  # definedness only

_DEGREES: dict = {}  # world seed -> the learned system's statement degrees (None if the world is invalid)


def reset_counts() -> None:
    COUNTS.update(accepted=0, skipped_undefined=0)


def dev_degrees(world_seed: int):
    """The degrees of the learned system's statements on development world `world_seed` (m = 4), in statement order, or None if
    the world is invalid or cannot be generated. A pure function of the seed, memoised in process. No truth is read after
    validity (D5)."""
    if world_seed not in _DEGREES:
        try:
            world, ctx, enc = build_v05(world_seed, world_seed + ENC_OFFSET, M)
        except WorldGenerationError:
            _DEGREES[world_seed] = None
            return None
        if not check_valid_v05(world, ctx, enc)[0]:
            _DEGREES[world_seed] = None
            return None
        reports = derive_reports_of(world, enc)
        support, _ = estimate_support(reports, class_units_of(enc.units), ctx.rules, ctx.vocabulary, sorted(ctx.support))
        learned = reencode(world, ctx, enc, support)
        _DEGREES[world_seed] = SystemData.of(learned, ctx).degrees
    return _DEGREES[world_seed]


def synthetic_flags(degrees) -> list:
    """The plus world's correctness: statement i is correct iff its u is at least 0.15."""
    return [u >= WRONG_BELOW for u in midrank_u(degrees)]


def collect_t2(degrees, flags) -> dict:
    """The data of one T-2 sample: the degrees and the correctness flags as arrays."""
    return {"degree": np.array(degrees, dtype=float), "correct": np.array([1 if f else 0 for f in flags], dtype=np.int8)}


def well_formed(d) -> bool:
    """A sample is T-2 data only if its two arrays have the same length, every degree is a real number in (0, 1] (a statement
    always has a degree above 0, S-14, and a degree is a membership value) and every flag is 0 or 1. Anything else is not judged:
    FAILS, as v0.3's judges treat malformed data."""
    try:
        deg = np.asarray(d["degree"], dtype=float)
        cor = np.asarray(d["correct"], dtype=float)
    except (KeyError, TypeError, ValueError):
        return False
    if deg.ndim != 1 or deg.shape != cor.shape or deg.size == 0:
        return False
    return bool(np.all(np.isfinite(deg)) and np.all(deg > 0.0) and np.all(deg <= 1.0) and np.all((cor == 0.0) | (cor == 1.0)))


def judge_t2(d):
    """T-2 on one sample, the Layer-2 function: FAILS (False) for malformed data (`well_formed`); None if some band holds fewer
    than 20 statements; else HOLDS (True) or FAILS (False)."""
    if not well_formed(d):
        return False
    _, n_bands, tol = A.ARM_SPECS["T2"]
    degrees = [float(x) for x in np.asarray(d["degree"], dtype=float)]
    flags = [bool(x) for x in np.asarray(d["correct"], dtype=float) > 0.5]
    out = A.band_outcome(degrees, flags, n_bands, tol)
    if out["outcome"] == A.UNDEFINED:
        return None
    return out["outcome"] == A.HOLDS


def plus_data(rng: np.random.Generator) -> dict:
    """Draw development worlds until one has defined bands; return its degrees with the synthetic flags."""
    for _ in range(MAX_SKIPS + 1):
        degrees = dev_degrees(int(rng.integers(DEV_LOW, DEV_HIGH)))
        if degrees is not None and A.size_record(degrees, 3)["defined"]:
            COUNTS["accepted"] += 1
            return collect_t2(degrees, synthetic_flags(degrees))
        COUNTS["skipped_undefined"] += 1
    raise RuntimeError("no development world with defined T-2 bands found")


def minus_data(rng: np.random.Generator) -> dict:
    """NT2 applied to a plus sample: degrees x -> 1 - x, the flags unchanged."""
    d = plus_data(rng)
    return {"degree": np.array(TW.twin_degrees(d["degree"]), dtype=float), "correct": d["correct"].copy()}


def worsen_top_band(d: dict, rng: np.random.Generator) -> dict:
    """The K4 control: every statement of the top band becomes wrong with probability 1/2."""
    out = {k: np.array(v, copy=True) for k, v in d.items()}
    bands = A.bands_b([float(x) for x in out["degree"]], 3)
    for i, b in enumerate(bands):
        if b == 2 and rng.random() < 0.5:
            out["correct"][i] = 0
    return out


def low_rate_conflict(d: dict, rng: np.random.Generator) -> dict:
    """The low-rate-conflict control (PREREG 6.3): the statements in degree order, a stable sort by degree (ties stay in the order of
    the arrays, i.e. the statements' atom order); the last ceil(0.05 n) are wrong and all others correct. The rng is not used: the
    rule is deterministic given the degrees."""
    degrees = [float(x) for x in d["degree"]]
    n = len(degrees)
    k = -((-n * LOW_RATE.numerator) // LOW_RATE.denominator)  # ceil(0.05 n), exact integers
    order = sorted(range(n), key=lambda i: degrees[i])  # Python's sort is stable
    out = {key: np.array(v, copy=True) for key, v in d.items()}
    out["correct"][:] = 1
    for i in order[n - k:]:
        out["correct"][i] = 0
    return out
