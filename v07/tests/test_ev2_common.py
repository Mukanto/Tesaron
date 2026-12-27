"""Shared helpers of the tests of part 2 (no test of its own): the hand-made pair of `ornek_ab.json`, its changes, and
the diagnostic pairs.

The hand-made pair holds the content of `v07_plan/ORNEK_AB.json` with LF line ends. The rules of its system inputs
are the eight normal rules and both worlds have its one feature table (the file holds no other).

Generated worlds lie in the namespace `diagnostic` under the prefix `evaluation-part2/`, g = 2, J = 40. On normal ones no
value that joins learned degrees with scoring data is computed openly, and no assertion message holds a value.
"""

from __future__ import annotations

import hashlib
import json
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from worldgen import gates, spec1, spec2
from worldgen import serialize as ser

from evaluation import pair as P

EXAMPLE_PATH = Path(__file__).with_name("ornek_ab.json")
EXAMPLE_SHA256 = "b92da7317bfb5e39d9023d966d2bf7ea2a49483aea5bf8044b5b4538fe25a1ec"
EXAMPLE = json.loads(EXAMPLE_PATH.read_text(encoding="utf-8"))
EXPECTED = EXAMPLE["expected"]
IDENTITY = tuple(range(8))
KW = dict(namespace="diagnostic", prefix="evaluation-part2/")
G_SETTING, J_SETTING = 2, 40


def example_sha256() -> str:
    return hashlib.sha256(EXAMPLE_PATH.read_bytes()).hexdigest()


def atom(entry) -> ser.AtomId:
    family, index, *args = entry
    return ser.AtomId(ser.CLASS if family == "c" else ser.RELATION, index, tuple(args))


def system_input(reports, rename=IDENTITY) -> spec2.SystemInput:
    """A system input from [source number, polarity, atom] rows; source s is renamed to rename[s]."""
    features = tuple(ser.FeatureRec(f"F{len(row) * x + t:03d}", x, (quarters,))
                     for x, row in enumerate(EXAMPLE["features_quarters"]) for t, quarters in enumerate(row))
    records = tuple(ser.ReportRec(f"R{n:04d}", rename[source], atom(a), polarity)
                    for n, (source, polarity, a) in enumerate(reports))
    prototypes = tuple(tuple(p) for p in EXAMPLE["prototypes_quarters"])
    return spec2.SystemInput(features, prototypes, EXAMPLE["sigma_quarters"], records, spec2.RULES)


def moved(values, rename) -> tuple:
    """A vector indexed by source after the renaming s -> rename[s]."""
    out = [None] * len(rename)
    for old, new in enumerate(rename):
        out[new] = values[old]
    return tuple(out)


def true_atoms_b() -> tuple:
    return tuple(atom(a) for a in EXAMPLE["B_true_atoms"])


def example_pair(*, rename_a=IDENTITY, rename_b=IDENTITY, reports_b=None, true_atoms=None, reliabilities=None,
                 true_atoms_a=()) -> P.HandPair:
    """The hand-made pair; `rename_b` renames B's reports and the reliability vector with them."""
    reliabilities = EXAMPLE["reliabilities_thousandths"] if reliabilities is None else reliabilities
    return P.hand_pair(
        system_input(EXAMPLE["A_reports"], rename_a),
        system_input(EXAMPLE["B_reports"] if reports_b is None else reports_b, rename_b),
        true_atoms_B=true_atoms_b() if true_atoms is None else true_atoms,
        reliabilities=moved(reliabilities, rename_b), true_atoms_A=true_atoms_a)


def ineligible_pair() -> P.HandPair:
    """B holds eight direct r2 reports and nothing that a rule joins: D is empty."""
    reports = [[s, "POS", ["r", 2, s % 4, (s + 1 + s // 4) % 4]] for s in range(8)]
    return example_pair(reports_b=reports, true_atoms=tuple(atom(a) for _, _, a in reports[:5]))


def permuted_reliabilities_pair() -> P.HandPair:
    """B carries the vector of A and of the pair in reversed source order."""
    hand = example_pair()
    scoring_data = hand.B.scoring_data._replace(reliabilities=tuple(reversed(hand.reliabilities)))
    return hand._replace(B=hand.B._replace(scoring_data=scoring_data))


def like_a_generated_pair(hand: P.HandPair, namespace: str, mode: str = "NORMAL") -> P.StudyPair:
    """THE TEST HELPER for the seal: hand-made content that looks like a generated pair of a namespace. Never to be used
    on a generated world."""
    A, B = (world._replace(audit_data=world.audit_data._replace(mode=mode)) for world in (hand.A, hand.B))
    return P.StudyPair(A, B, hand.reliabilities, namespace)


@lru_cache(maxsize=None)
def example_result() -> P.Result:
    """The hand-made pair through the study's call."""
    return P.evaluate(example_pair(), ways="both", direct_mean=True)


def fast(pair):
    return P.evaluate(pair, ways="fast", direct_mean=False)


def fractions(values) -> list:
    return [Fraction(v) for v in values]


def by_name(values) -> dict:
    """{source name: value} of a list indexed by source."""
    return {ser.source_str(s): v for s, v in enumerate(values)}


# ------------------------------------------------------------------------------------------------ diagnostic pairs
@lru_cache(maxsize=None)
def normal_pair(seed: int):
    return spec2.generate_pair(seed, G_SETTING, J_SETTING, **KW)


@lru_cache(maxsize=None)
def n1_pair(seed: int):
    return gates.n1_pair(seed, G_SETTING, J_SETTING, **KW)


@lru_cache(maxsize=None)
def n5_pair(seed: int):
    return gates.n5_pair(seed, G_SETTING, J_SETTING, **KW)


@lru_cache(maxsize=None)
def b1_pair(seed: int):
    return gates.b1_pair(seed, G_SETTING, J_SETTING, **KW)


@lru_cache(maxsize=None)
def p1_pair(seed: int):
    return spec1.generate_pair(seed, spec1.DEFAULT_L, spec1.DEFAULT_J, mode="P1", **KW)
