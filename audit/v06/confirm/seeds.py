"""A1 (PREREG_v0.6 section 7): the 193 confirmatory seeds from the frozen core hash and the post-freeze salt.

Pre-image (UTF-8, no other character): f"{core}|{salt}|{role}|{i}" for k = 0 and f"{core}|{salt}|{role}|{i}|{k}" for k >= 1; the
hash is SHA-256, h = its first 8 bytes read as an unsigned big-endian integer, seed = 2,000,000,000 + h mod 1,000,000,000. The
pairs (role, i) are processed in the order world 0..63, encoding 0..63, split 0..63, bootstrap 0; for each pair k starts at 0 and
increases while the seed equals a seed accepted for an earlier pair. At the end all accepted seeds are checked to be pairwise
distinct.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

__all__ = ["BASE", "MODULUS", "N_ATTEMPTS", "ROLES", "SeedRecord", "SeedTable", "derive_all", "pairs", "preimage", "seed_from_text"]

BASE = 2_000_000_000
MODULUS = 1_000_000_000
N_ATTEMPTS = 64
ROLES = ("world", "encoding", "split", "bootstrap")
_HEX64 = re.compile(r"[0-9a-f]{64}")


@dataclass(frozen=True)
class SeedRecord:
    role: str
    index: int
    k: int
    seed: int


def _check_hex(name: str, value) -> None:
    if not isinstance(value, str) or not _HEX64.fullmatch(value):
        raise ValueError(f"{name} must be 64 lower-case hexadecimal characters")


def preimage(core: str, salt: str, role: str, i: int, k: int = 0) -> str:
    """The exact text hashed for the pair (role, i) at suffix counter k."""
    _check_hex("core", core)
    _check_hex("salt", salt)
    if role not in ROLES:
        raise ValueError("unknown role")
    for name, v in (("i", i), ("k", k)):
        if isinstance(v, bool) or not isinstance(v, int) or v < 0:
            raise ValueError(f"{name} must be a non-negative integer")
    base = f"{core}|{salt}|{role}|{i}"
    return base if k == 0 else f"{base}|{k}"


def seed_from_text(text: str) -> int:
    """seed = 2,000,000,000 + (first 8 bytes of SHA-256(UTF-8 text), big-endian, unsigned) mod 1,000,000,000."""
    h = int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big", signed=False)
    return BASE + h % MODULUS


def pairs() -> list:
    """The 193 (role, index) pairs in the fixed processing order."""
    return ([("world", i) for i in range(N_ATTEMPTS)] + [("encoding", i) for i in range(N_ATTEMPTS)]
            + [("split", i) for i in range(N_ATTEMPTS)] + [("bootstrap", 0)])


def derive_all(core: str, salt: str) -> list:
    """[SeedRecord] in the canonical order, with the collision loop applied; refuses if the final seeds are not distinct."""
    _check_hex("core", core)
    _check_hex("salt", salt)
    accepted: dict = {}
    out = []
    for role, i in pairs():
        k = 0
        seed = seed_from_text(preimage(core, salt, role, i, k))
        while seed in accepted:
            k += 1
            seed = seed_from_text(preimage(core, salt, role, i, k))
        accepted[seed] = (role, i)
        out.append(SeedRecord(role, i, k, seed))
    if len({r.seed for r in out}) != len(out) or len(out) != 3 * N_ATTEMPTS + 1:
        raise ValueError("the derived seeds are not pairwise distinct")
    return out


class SeedTable:
    """The 193 derived seeds by role and index."""

    def __init__(self, records):
        self.records = tuple(records)
        self._by = {(r.role, r.index): r for r in self.records}
        if len(self._by) != 3 * N_ATTEMPTS + 1:
            raise ValueError("a seed table needs the 193 role-index pairs")

    @classmethod
    def from_salt(cls, core: str, salt: str) -> "SeedTable":
        return cls(derive_all(core, salt))

    def seed(self, role: str, i: int) -> int:
        return self._by[(role, i)].seed

    def world(self, i: int) -> int:
        return self.seed("world", i)

    def encoding(self, i: int) -> int:
        return self.seed("encoding", i)

    def split(self, i: int) -> int:
        return self.seed("split", i)

    @property
    def bootstrap(self) -> int:
        return self.seed("bootstrap", 0)
