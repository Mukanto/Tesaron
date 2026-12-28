"""The pair seeds of the study and of the rehearsal (TASARIM_v0.8.md section 3).

The excluded seeds are the two development seeds and the 1,000 seeds of the v0.7 study. Those are computed by the frozen
`study.pair_seeds` from the core and the salt that v0.7 published (`run\\v07\\run-f1a76a10\\PLAN.json`); neither of the
two constants is a secret.
"""

from __future__ import annotations

import hashlib
import re
from functools import lru_cache

import paths  # noqa: F401  (the path to the frozen repository)

from evaluation import study  # noqa: E402

__all__ = ["N", "REHEARSAL_CORE", "REHEARSAL_MODE", "REHEARSAL_NAMESPACE", "REHEARSAL_PREFIX", "REHEARSAL_SALT",
           "SCHEDULE_TEXT", "STUDY_MODE", "excluded_seeds", "pair_seeds"]

SCHEDULE_TEXT = "TESARON-V08-STUDY|{core}|{salt}|pair|{i}"
N = 1000
V07_CORE = "2b37ff4bb061d3680c37088b5664c287be67f3fa19b85c521a6da4e7c7a9ec51"
V07_SALT = "c59c85ccbff3da7d4042b63f0839e43276eece6192a0be07d38ece4578048872"
V07_N = 1000
STUDY_MODE, REHEARSAL_MODE = study.STUDY_MODE, "rehearsal"
REHEARSAL_NAMESPACE, REHEARSAL_PREFIX = "diagnostic", "v08-rehearsal/"
REHEARSAL_CORE = hashlib.sha256(b"TESARON-V08-REHEARSAL|core").hexdigest()  # invented test strings
REHEARSAL_SALT = hashlib.sha256(b"TESARON-V08-REHEARSAL|salt").hexdigest()
_HEX64 = re.compile(r"[0-9a-f]{64}")


@lru_cache(maxsize=None)
def excluded_seeds() -> frozenset:
    return frozenset((*study.DEV_SEEDS, *study.pair_seeds(V07_CORE, V07_SALT, V07_N)))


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
