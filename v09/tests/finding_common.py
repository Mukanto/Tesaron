"""Helpers of the tests of `finding`: the hand-made pair, generated pairs and made-up values (no test of its own).

Generated pairs lie in the namespace "diagnostic" under the prefix "v09-code4/". No value of a learned degree of such a
pair is printed or put into a message.
"""

from __future__ import annotations

import json
import os
import sys
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
for _path in (ROOT, TESTS):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import locate  # noqa: E402,F401

from worldgen import serialize as ser  # noqa: E402
from worldgen import spec2  # noqa: E402

from evaluation import pair as evaluation_pair  # noqa: E402

from worlds import spec3  # noqa: E402

from finding import values  # noqa: E402

__all__ = ["EXAMPLE", "F", "NAMESPACE", "NAMES", "PREFIX", "SLOW", "SOURCE_PAIRS", "WANTED", "as_spec3_pair",
           "example_pair", "generated", "made_pairs", "made_results", "noise", "result", "slow"]

F = Fraction
NAMESPACE, PREFIX = "diagnostic", "v09-code4/"
NAMES = tuple(f"s{i}" for i in range(8))
SLOW = os.environ.get("TESARON_SLOW") == "1"
WANTED = json.loads((TESTS / "ORNEK_AB_v09.json").read_text(encoding="utf-8"))
EXAMPLE = json.loads((locate.REPOSITORY / "v07" / "tests" / "ornek_ab.json").read_text(encoding="utf-8"))
SOURCE_PAIRS = tuple(tuple(f"s{k}" for k in members) for members in WANTED["source_pairs"])


def slow(test):
    import unittest

    return unittest.skipUnless(SLOW, "slow: set TESARON_SLOW=1")(test)


# ------------------------------------------------------------------------------------------------ the hand-made pair
def _atom(entry) -> ser.AtomId:
    family, index, *args = entry
    return ser.AtomId(ser.CLASS if family == "c" else ser.RELATION, index, tuple(args))


def _system_input(reports) -> spec2.SystemInput:
    features = tuple(ser.FeatureRec(f"F{len(row) * x + t:03d}", x, (quarters,))
                     for x, row in enumerate(EXAMPLE["features_quarters"]) for t, quarters in enumerate(row))
    records = tuple(ser.ReportRec(f"R{n:04d}", source, _atom(a), polarity)
                    for n, (source, polarity, a) in enumerate(reports))
    prototypes = tuple(tuple(p) for p in EXAMPLE["prototypes_quarters"])
    return spec2.SystemInput(features, prototypes, EXAMPLE["sigma_quarters"], records, spec2.RULES)


def example_pair(*, reports_b=None, true_atoms=None):
    """A = the A_reports of ORNEK_AB_v09.json; B, features, prototypes, reliabilities and true atoms of
    v07/tests/ornek_ab.json."""
    reports_b = EXAMPLE["B_reports"] if reports_b is None else reports_b
    true_atoms = EXAMPLE["B_true_atoms"] if true_atoms is None else true_atoms
    return evaluation_pair.hand_pair(_system_input(WANTED["A_reports"]), _system_input(reports_b),
                                     true_atoms_B=tuple(_atom(a) for a in true_atoms),
                                     reliabilities=EXAMPLE["reliabilities_thousandths"])


def ineligible_pair():
    """B holds eight direct r2 reports and nothing that a rule joins: D is empty."""
    reports = [[s, "POS", ["r", 2, s % 4, (s + 1 + s // 4) % 4]] for s in range(8)]
    return example_pair(reports_b=reports, true_atoms=[a for _, _, a in reports[:5]])


def as_spec3_pair(on, off=None, active=(), shares=()) -> spec3.Pair:
    """A `spec3.Pair` around hand-made pairs, for `values.evaluate`: the four source pairs of the example and, if
    `active` names pair numbers, the copying shares `shares` / spec3.L."""
    off = on if off is None else off
    rho = tuple(F(r, 1000) for r in EXAMPLE["reliabilities_thousandths"])
    shared = spec3.SharedStructure(tuple(tuple(m) for m in WANTED["source_pairs"]), (0,) * 8)
    pairs = shared.pairs
    habits = spec3.Habits(tuple(active), {b: pairs[b][0] for b in active}, {b: pairs[b][1] for b in active},
                          dict(zip(active, shares, strict=True)))
    return spec3.Pair(on, off, rho, rho, shared, habits, {})


# ------------------------------------------------------------------------------------------------ generated pairs
@lru_cache(maxsize=None)
def generated(seed: int):
    return spec3.generate_pair(seed, namespace=NAMESPACE, prefix=PREFIX)


@lru_cache(maxsize=None)
def result(seed: int, ways: str = "fast", direct_mean: bool = False):
    return values.evaluate(generated(seed), ways=ways, direct_mean=direct_mean)


# ------------------------------------------------------------------------------------------------ made-up values
def noise(i: int, step: int) -> Fraction:
    """A small number that differs between pairs and between quantities."""
    return F((i * step) % 101 - 50, 10_000)


def made_pairs(n: int = 990, c2=F(1, 50), c4=F(1, 50), dropped: int = 3, *, flat=False) -> dict:
    """The arguments of `report.report` but n1_delta. `c2`, `c4` are the parts of C2 and C4 that are the same in every
    pair: a positive one makes its test pass, a negative one or zero does not. With `flat` there is no noise."""
    def small(i, step):
        return F(0) if flat else noise(i, step)

    keys = ("c2", "c4", "g_s16f", "g_rho", "delta_s16f", "delta_rho", "delta_or_s16f", "delta_d_s16f",
            "delta_or_rho", "delta_d_rho", "g_s14rf", "delta_s14rf", "g_s14f", "delta_s14f", "delta_p_s16f",
            "delta_p_rho", "c4_p")
    out = {key: [] for key in keys}
    for i in range(n):
        g_rho = F(3, 20) + small(i, 7)
        g = g_rho / 2 + c2 + small(i, 13)
        or_rho, d_rho = F(1, 10) + small(i, 3), F(7, 50) + small(i, 5)
        delta_rho = (or_rho + d_rho) / 2
        split = small(i, 11)
        or_s = or_rho / 2 + c4 + small(i, 17) + split
        d_s = d_rho / 2 + c4 + small(i, 17) - split
        delta = (or_s + d_s) / 2
        p_s, p_rho = delta + small(i, 19), delta_rho + small(i, 23)
        row = {"c2": g - g_rho / 2, "c4": delta - delta_rho / 2, "g_s16f": g, "g_rho": g_rho, "delta_s16f": delta,
               "delta_rho": delta_rho, "delta_or_s16f": or_s, "delta_d_s16f": d_s, "delta_or_rho": or_rho,
               "delta_d_rho": d_rho, "g_s14rf": g - F(1, 100) + small(i, 29), "delta_s14rf": delta - F(1, 90)
               + small(i, 31), "g_s14f": g - F(1, 80) + small(i, 37), "delta_s14f": delta - F(1, 70) + small(i, 41),
               "delta_p_s16f": p_s, "delta_p_rho": p_rho, "c4_p": p_s - p_rho / 2}
        for key, value in row.items():
            out[key].append(value)
    return {**out, "dropped": dropped}


def _made_version(i: int, shift: int):
    arms = {}
    for k, arm in enumerate(values.ARMS):
        degrees = {name: F(1, 2) + F(j, 20) for j, name in enumerate(NAMES)}
        if arm == "s16f" and (i + shift) % 7 == 0:
            degrees["s0"] = F(2, 5)
        if arm == "equal":
            degrees = {name: F(1, 2) for name in NAMES}
        delta = {name: F(k + 1, 40) + noise(i, 3 + 2 * k + j + shift)
                 for j, name in enumerate(("auc_or", "auc_d", "delta_or", "delta_d", "Delta"))}
        arms[arm] = SimpleNamespace(degrees=degrees, G=F(k + 2, 50) + noise(i, 31 + k + shift),
                                    M=F(1, 2) + noise(i, 41 + k + shift), delta=delta)
    return arms


def made_results(n: int = 990, *, dropped: int = 2, copy_sum=None, source_pairs=None, flags: bool = True,
                 overrides=None) -> list:
    """Things with the attributes of a `values.Result` that the tables read, `dropped` of them ineligible. `copy_sum(i)`
    and `source_pairs(i)` replace the made-up ones; `overrides(i, version)` may change a version."""
    copy_sum = copy_sum or (lambda i: F(i % 13, 7))

    def pairs_of(i):
        out = []
        for j in range(4):
            h = 0 if (i + j) % 29 == 0 else 3 + (i * 5 + j) % 30
            weight = None if h == 0 else (F(1) if (i + j) % 3 == 0 else F(1 + (i * 7 + j) % 50, 60))
            out.append(SimpleNamespace(m=40, h=h, weight=weight, copier=j < 2, c=F(1, 3) if j < 2 else None))
        return out

    source_pairs = source_pairs or pairs_of
    out = []
    for i in range(n):
        on = SimpleNamespace(
            eligible=True, arms=_made_version(i, 0), source_pairs=source_pairs(i), copy_sum=copy_sum(i),
            steps={"s16f": 50 + (i * 37) % 501, "s14rf": 100 + (i * 41) % 301},
            at_limit={"s16f": i % 97 == 0, "s14rf": i % 89 == 0}, below_low=i % 5,
            second_differs=(i % 101 == 0) if flags else None)
        off = SimpleNamespace(eligible=True, arms=_made_version(i, 1))
        if overrides:
            overrides(i, on)
        out.append(SimpleNamespace(eligible=True, on=on, off=off))
    for _ in range(dropped):
        missing = SimpleNamespace(eligible=False, steps=None, source_pairs=None)
        out.append(SimpleNamespace(eligible=False, on=missing, off=missing))
    return out
