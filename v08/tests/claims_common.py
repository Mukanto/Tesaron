"""Pairs and made-up pair values for the tests of `claims` (no test of its own).

Generated pairs lie in the namespace "diagnostic" under the prefix "v08-code2/". No assertion message of a generated
pair gives a degree or an estimate.
"""

from __future__ import annotations

import json
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

from claims import values  # noqa: F401  (the path to the frozen repository)

import paths

from worldgen import serialize as ser
from worldgen import spec2

from evaluation import pair as pairs

PREFIX = "v08-code2/"
EXAMPLE = json.loads((paths.REPOSITORY / "v07" / "tests" / "ornek_ab.json").read_text(encoding="utf-8"))
EXPECTED = json.loads(Path(__file__).with_name("ORNEK_AB_v08.json").read_text(encoding="utf-8"))
CASES = {"as_given": tuple(range(8)), "rename_only_A": tuple(EXAMPLE["rename_only_A"]["new_name_of_source"])}
F = Fraction


@lru_cache(maxsize=None)
def generated(seed: int):
    return spec2.generate_pair(seed, 2, 40, namespace="diagnostic", prefix=PREFIX)


# ------------------------------------------------------------------------------------------------ the hand-made pair
def _atom(entry) -> ser.AtomId:
    family, index, *args = entry
    return ser.AtomId(ser.CLASS if family == "c" else ser.RELATION, index, tuple(args))


def _system_input(reports, rename=tuple(range(8))) -> spec2.SystemInput:
    features = tuple(ser.FeatureRec(f"F{len(row) * x + t:03d}", x, (quarters,))
                     for x, row in enumerate(EXAMPLE["features_quarters"]) for t, quarters in enumerate(row))
    records = tuple(ser.ReportRec(f"R{n:04d}", rename[source], _atom(a), polarity)
                    for n, (source, polarity, a) in enumerate(reports))
    prototypes = tuple(tuple(p) for p in EXAMPLE["prototypes_quarters"])
    return spec2.SystemInput(features, prototypes, EXAMPLE["sigma_quarters"], records, spec2.RULES)


def example_pair(case: str = "as_given", *, reports_b=None, true_atoms=None):
    reports_b = EXAMPLE["B_reports"] if reports_b is None else reports_b
    true_atoms = EXAMPLE["B_true_atoms"] if true_atoms is None else true_atoms
    return pairs.hand_pair(_system_input(EXAMPLE["A_reports"], CASES[case]), _system_input(reports_b),
                           true_atoms_B=tuple(_atom(a) for a in true_atoms),
                           reliabilities=EXAMPLE["reliabilities_thousandths"])


def ineligible_pair():
    """B holds eight direct r2 reports and nothing that a rule joins: D is empty."""
    reports = [[s, "POS", ["r", 2, s % 4, (s + 1 + s // 4) % 4]] for s in range(8)]
    return example_pair(reports_b=reports, true_atoms=[a for _, _, a in reports[:5]])


# ------------------------------------------------------------------------------------------------ made-up values
def noise(i: int, step: int) -> Fraction:
    """A small number that differs between pairs and between quantities."""
    return F((i * step) % 101 - 50, 10_000)


def made_values(n: int = 990, shift=(F(1, 50), F(1, 50), F(1, 50), F(1, 50)), dropped: int = 3) -> dict:
    """The arguments of `report.report`. `shift` = the parts of C2, C4, D2, D4 that are the same in every pair: the
    sign of a shift decides whether its test passes (positive: it does; negative or zero: it does not)."""
    c2, c4, d2, d4 = shift
    out = {key: [] for key in ("c2", "c4", "d2", "d4", "g_s13", "g_s14", "g_r", "delta_s13", "delta_s14", "delta_r",
                               "delta_or_s13", "delta_d_s13", "delta_or_s14", "delta_d_s14", "delta_or_r",
                               "delta_d_r")}
    for i in range(n):
        g_r = F(3, 20) + noise(i, 7)
        g_13 = g_r / 2 + c2 + noise(i, 13)
        g_14 = g_13 + d2 + noise(i, 29)
        or_r, d_r = F(1, 10) + noise(i, 3), F(7, 50) + noise(i, 5)
        delta_r = (or_r + d_r) / 2
        half_part = noise(i, 11)
        or_13 = or_r / 2 + c4 + noise(i, 17) + half_part
        d_13 = d_r / 2 + c4 + noise(i, 17) - half_part + F(1, 100)
        d_13 -= F(1, 100)
        delta_13 = (or_13 + d_13) / 2
        or_14, d_14 = or_13 + d4 + noise(i, 19) + F(1, 200), d_13 + d4 + noise(i, 19) - F(1, 200)
        delta_14 = (or_14 + d_14) / 2
        row = {"c2": g_13 - g_r / 2, "c4": delta_13 - delta_r / 2, "d2": g_14 - g_13, "d4": delta_14 - delta_13,
               "g_s13": g_13, "g_s14": g_14, "g_r": g_r, "delta_s13": delta_13, "delta_s14": delta_14,
               "delta_r": delta_r, "delta_or_s13": or_13, "delta_d_s13": d_13, "delta_or_s14": or_14,
               "delta_d_s14": d_14, "delta_or_r": or_r, "delta_d_r": d_r}
        for key, value in row.items():
            out[key].append(value)
    return {**out, "dropped": dropped}


def made_result(i: int, eligible: bool = True):
    """Something with the attributes of a `values.Result`, for the tables."""
    if not eligible:
        return SimpleNamespace(eligible=False, steps=None, at_limit=None, arms=None)
    arms = {}
    for k, arm in enumerate(values.ARMS):
        degrees = {"s0": F(1, 2), "s1": F(2, 3)}
        if (i * (k + 3)) % 17 < k:
            degrees["s0"] = F(2, 5)
        if arm == "equal":
            degrees = {"s0": F(1, 2), "s1": F(1, 2)}
        delta = {name: F(k + 1, 40) + noise(i, 3 + 2 * k + j)
                 for j, name in enumerate(("auc_or", "auc_d", "delta_or", "delta_d", "Delta"))}
        arms[arm] = SimpleNamespace(G=F(k + 2, 50) + noise(i, 31 + k), M=F(1, 2) + noise(i, 41 + k), delta=delta,
                                    degrees=degrees)
    return SimpleNamespace(eligible=True, arms=arms, steps=100 + (i * 37) % 501, at_limit=i % 97 == 0)
