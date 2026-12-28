"""Pools and worlds of the gate (TASARIM_v0.8.md section 5). Pair seeds of experiment e are e N ... e N + N - 1.

| pool   | experiments | pair                                                                |
|--------|-------------|---------------------------------------------------------------------|
| n1     | 500         | `gates.n1_pair`: all sources equally reliable                       |
| twin   | 500         | a normal pair (A_1, B) and a second world A_2 for the same sources  |
| normal | 1           | `spec2.generate_pair`                                               |

The reliabilities of a twin pair are drawn once, from the streams of the pair; A_1 and B come from the same streams as
in a normal pair; A_2 is `generate_world(..., "A", ...)` with the same reliabilities from streams of the same seed under
the prefix of the twins followed by "second/". Given the reliabilities and B, A_1 and A_2 are independent and have the
same distribution. All three worlds carry the mode "N8" in their audit data, so that the study driver refuses them.
"""

from __future__ import annotations

from typing import NamedTuple

import paths  # noqa: F401  (the path to the frozen repository)

from worldgen import gates, spec2  # noqa: E402
from worldgen.streams import Streams  # noqa: E402

from evaluation import gate  # noqa: E402

__all__ = ["EXPERIMENTS", "G_SETTING", "J_SETTING", "MODE_TWIN", "N", "NAMESPACE", "POOLS", "PREFIXES", "SECOND",
           "Twin", "make_pair", "twin_pair"]

NAMESPACE = "gate"
G_SETTING, J_SETTING, N = gate.G_SETTING, gate.J_SETTING, gate.N
POOLS = ("normal", "n1", "twin")
EXPERIMENTS = {"normal": 1, "n1": 500, "twin": 500}
PREFIXES = {"normal": "v08-normal/", "n1": "v08-n1/", "twin": "v08-twin/"}
SECOND = "second/"  # behind the prefix of the twins: the streams of A_2
MODE_TWIN = "N8"


class Twin(NamedTuple):
    pair: object  # spec2.Pair: A_1, B and the reliabilities
    second: object  # A_2, a spec2.World


def twin_pair(seed: int, g: int, J: int, *, namespace: str, prefix: str, log: list | None = None) -> Twin:
    """The twin pair of `seed`. `log`, if given, receives the names of all requested streams, those of A_2 last."""
    pair = spec2.generate_pair(seed, g, J, namespace=namespace, prefix=prefix, log=log, mode=MODE_TWIN)
    streams = Streams(spec2.VERSION, seed, namespace, prefix + SECOND, log=log)
    return Twin(pair, spec2.generate_world(streams, "A", g, J, pair.reliabilities, mode=MODE_TWIN))


def make_pair(pool: str, seed: int, *, namespace: str = NAMESPACE, root: str = ""):
    """Pair `seed` of a pool: a `spec2.Pair`, for "twin" a `Twin`. The gate uses the namespace `gate` without a root;
    development puts its own prefix in front of the pool's and takes another namespace."""
    if pool not in POOLS:
        raise ValueError(f"unknown pool {pool!r}")
    where = {"namespace": namespace, "prefix": root + PREFIXES[pool]}
    if pool == "normal":
        return spec2.generate_pair(seed, G_SETTING, J_SETTING, **where)
    if pool == "n1":
        return gates.n1_pair(seed, G_SETTING, J_SETTING, **where)
    return twin_pair(seed, G_SETTING, J_SETTING, **where)
