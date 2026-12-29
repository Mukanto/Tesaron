"""The pair seeds of the study and of the rehearsal (PREREG_v0.9, section 8).

The excluded seeds are the two development seeds and the 1,000 seeds of each of the studies of v0.7 and v0.8. The first
1,002 are those that `v08\\studyrun\\schedule.py` excludes; the seeds of v0.8 are computed by its `pair_seeds` from the
core and the salt that v0.8 published (`run\\v08\\run-7aa48276\\PLAN.json`); neither of the two constants is a secret.
"""

from __future__ import annotations

import hashlib
import re
from functools import lru_cache

import locate  # noqa: F401  (the path to the frozen repository)

from studyrun import schedule as earlier  # noqa: E402  (of v08)

from evaluation import study  # noqa: E402

__all__ = ["N", "REHEARSAL_CORE", "REHEARSAL_MODE", "REHEARSAL_NAMESPACE", "REHEARSAL_PREFIX", "REHEARSAL_SALT",
           "SCHEDULE_TEXT", "STUDY_MODE", "excluded_seeds", "pair_seeds"]

SCHEDULE_TEXT = "TESARON-V09-STUDY|{core}|{salt}|pair|{i}"
N = 1000
V08_CORE = "cd9ff2591487dddf5bbddd60bb16d7cda2537f4ce83f043c1ddb15305fba1b70"
V08_SALT = "66ef94f3c462a94950722154c1df9015c8cd7835996ebc7854d0e9199cedefb8"
V08_N = 1000
STUDY_MODE, REHEARSAL_MODE = study.STUDY_MODE, "rehearsal"
REHEARSAL_NAMESPACE, REHEARSAL_PREFIX = "diagnostic", "v09-rehearsal/"
REHEARSAL_CORE = hashlib.sha256(b"TESARON-V09-REHEARSAL|core").hexdigest()  # invented test strings
REHEARSAL_SALT = hashlib.sha256(b"TESARON-V09-REHEARSAL|salt").hexdigest()
_HEX64 = re.compile(r"[0-9a-f]{64}")


@lru_cache(maxsize=None)
def excluded_seeds() -> frozenset:
    return frozenset((*earlier.excluded_seeds(), *earlier.pair_seeds(V08_CORE, V08_SALT, V08_N)))


def _seed(core: str, salt: str, i: int) -> int:
    text = SCHEDULE_TEXT.format(core=core, salt=salt, i=i)
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:16], "big")


def pair_seeds(core: str, salt: str, n: int) -> tuple:
    """The pair seeds 0 ... n-1: pairwise different and none of the excluded ones. No message holds a value."""
    for name, value in (("core", core), ("salt", salt)):
        if not isinstance(value, str) or not _HEX64.fullmatch(value):
            raise study.ScheduleError(f"the {name} must be 64 lower-case hexadecimal characters")
    seeds = tuple(_seed(core, salt, i) for i in range(n))
    if len(set(seeds)) != len(seeds):
        raise study.ScheduleError("a seed appears twice in the schedule")
    if set(seeds) & excluded_seeds():
        raise study.ScheduleError("an excluded seed appears in the schedule")
    return seeds
