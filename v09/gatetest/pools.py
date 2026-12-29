"""The pools of the gate, their pairs, and the vectors and random draws that the gate makes itself.

A pool is a family of pairs, an experiment the pairs with the seeds N e ... N e + N - 1 of its pool:

    n1      500 experiments   equal personal reliabilities (775), copying on
    normal  500 experiments   normal pairs; N3 and N7
    one       1 experiment    normal pairs; T, N6, the identities, the hand-made examples and the reported lines

The real run lies in the namespace `gate` with the prefix of the pool. A trial run lies in `diagnostic` with
`TRIAL_ROOT` in front of every prefix and stream name. The pairs come from `worlds.spec3.generate_pair`, the only public function
that takes a prefix: the audit data of an N1 pair therefore name the mode NORMAL, which no computation of the gate
reads.
"""

from __future__ import annotations

from fractions import Fraction

import locate  # noqa: F401

from worldgen import adapter  # noqa: E402
from worldgen.streams import Streams  # noqa: E402

from evaluation import gate  # noqa: E402

from worlds import spec3

__all__ = ["CONDITIONS", "EXPERIMENTS", "G_SETTING", "J_SETTING", "LABEL", "N", "N7_ROOT", "NAMESPACE", "POOLS",
           "PREFIXES", "SLOW_PAIRS", "STARTS", "TRIAL_NAMESPACE", "TRIAL_ROOT", "draw_n7", "draw_starts",
           "equal_vector", "make_pair", "n6_vector", "place", "rho_of"]

N = 1000  # pairs per experiment
POOLS = ("n1", "normal", "one")
EXPERIMENTS = {"n1": 500, "normal": 500, "one": 1}
PREFIXES = {"n1": "v09-n1/", "normal": "v09-normal/", "one": "v09-one/"}
CONDITIONS = {"n1": ("N1",), "normal": ("N3", "N7"),
              "one": ("T", "N6", "identities", "examples", "differences", "start", "limits")}
NAMESPACE = "gate"
TRIAL_NAMESPACE, TRIAL_ROOT = "diagnostic", "v09-code6/"
G_SETTING, J_SETTING = spec3.G, spec3.J
SLOW_PAIRS = 2  # the first pairs of every pool that are also computed both ways
N7_ROOT = "v09-"  # in front of the frozen stream names of N7
LABEL = "TESARON-V09-GATE"  # the version label of the gate's own streams (the random starts)
STARTS = ("0.55", "0.95", "draw1", "draw2")  # the starts of S-16F that are tried in place of 3/4
_FIXED = {"0.55": 0.55, "0.95": 0.95}
_GRID = 10 ** 9  # the random starts are multiples of 1e-9
_PARAMETERS = 9  # eight sources and the class facts


def place(trial: bool) -> dict:
    """The namespace and the root prefix of the pools."""
    return ({"namespace": TRIAL_NAMESPACE, "root": TRIAL_ROOT} if trial
            else {"namespace": NAMESPACE, "root": ""})


def make_pair(pool: str, seed: int, *, namespace: str, root: str):
    """Pair `seed` of a pool, with its version without copying."""
    if pool not in POOLS:
        raise ValueError(f"unknown pool {pool!r}")
    reliabilities = spec3.EQUAL_RELIABILITY if pool == "n1" else None
    return spec3.generate_pair(seed, namespace, root + PREFIXES[pool], reliabilities)


def rho_of(pair) -> dict:
    """{source: Fraction}: the true reliability of the version with copying."""
    return dict(zip(adapter.SOURCES, pair.reference_on, strict=True))


def n6_vector(rho: dict) -> dict:
    """rho with the order of its distinct values reversed: the largest becomes the smallest and so on; sources with
    equal values keep equal values."""
    values = sorted(set(rho.values()))
    other = dict(zip(values, reversed(values)))
    return {source: other[value] for source, value in rho.items()}


def equal_vector() -> dict:
    return {source: Fraction(1, 2) for source in adapter.SOURCES}


def draw_n7(seed: int, *, namespace: str, root: str) -> tuple:
    """(coin, order) of the frozen gate under the prefix of v0.9."""
    return gate.draw_n7(seed, namespace=namespace, root=root + N7_ROOT)


def draw_starts(seed: int, *, namespace: str, root: str) -> dict:
    """{name of STARTS: nine start values}. A random one comes from its own stream of the pair and the trial."""
    out = {}
    for name in STARTS:
        if name in _FIXED:
            out[name] = (_FIXED[name],) * _PARAMETERS
            continue
        stream = Streams(LABEL, seed, namespace).stream(f"{root}{PREFIXES['one']}start/{name}")
        low, width = 55 * _GRID // 100, 40 * _GRID // 100  # [0.55, 0.95]
        out[name] = tuple((low + stream.uniform_below(width + 1)) / _GRID for _ in range(_PARAMETERS))
    return out
