"""Shared helpers of the tests of part 4 (no test of its own): the development place of the gate's pools and records
written by hand.

Generated worlds lie in the namespace `diagnostic` under the prefix `evaluation-part4/` and belong to the experiments 0
and 1 of their pool (seeds below 2,000); the slow-way test alone uses the gate namespace, with the two development seeds.
"""

from __future__ import annotations

from functools import lru_cache

from araclar import kapi

KW = dict(namespace="diagnostic", root="evaluation-part4/")
ALL_POOLS = ("normal", "n1", "n5", "b1", "p1")
COUNTS = {"normal": 500, "n1": 500, "n5": 500, "b1": 1, "p1": 1}
ZERO_MEAN = {"N1": ("C2", "C4", "K"), "N2": ("G", "Delta"), "N3": ("G", "Delta"), "N5": ("K",), "N7": ("C2", "C4")}


@lru_cache(maxsize=None)
def _header() -> dict:
    return kapi.header(False, 1000)


def _zero(condition: str) -> dict:
    """Sum 0 and sum of squares 1000: a mean of zero with a positive standard error."""
    return {what: ["0", "1000"] for what in ZERO_MEAN[condition]}


def _conditions(pool: str) -> dict:
    """Decisions and identities with which every line of the table holds."""
    no = dict.fromkeys
    if pool == "n1":
        return {"N1": {"passes": no(("C2", "C4", "K", "main", "main_or_K"), False), "zero": _zero("N1")}}
    if pool == "n5":
        return {"N5": {"identity": True, "passes": {"K": False}, "zero": _zero("N5")}}
    if pool == "b1":
        return {"B1": {"identity": True, "passes": {"C2": True, "C4": True}}}
    if pool == "p1":
        return {"P1": {"passes": {"G": True, "K": True}}}
    return {"N2": {"passes": no(("G", "Delta"), False), "zero": _zero("N2")},
            "N3": {"passes": no(("G", "Delta"), False), "zero": _zero("N3")},
            "N7": {"passes": no(("C2", "C4", "main"), False), "zero": _zero("N7")},
            "T": {"identity": True, "passes": {"C2": True, "C4": True}, "sums": {"G_r": "250", "Delta_r": "100"}},
            "N6": {"identity": True, "passes": {"C2": False, "C4": False, "C4_mean_negative": True}}}


def record(pool: str, number: int) -> dict:
    """A record of the real run, written by hand."""
    return {**_header(), "pool": pool, "experiment": number, "seeds": [number * 1000, number * 1000 + 999],
            "eligible": 1000, "dropped": 0, "slow_way_agrees": True if number == 0 else None,
            "conditions": _conditions(pool), "seconds": 1.0}


def passing_set(counts: dict | None = None) -> list:
    """A complete set of records with which the gate passes."""
    counts = COUNTS if counts is None else counts
    return [record(pool, number) for pool in ALL_POOLS for number in range(counts[pool])]


def of_pool(records: list, pool: str) -> list:
    return [r for r in records if r["pool"] == pool]
