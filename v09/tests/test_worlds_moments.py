"""The moments of sections 7.1 to 7.3 on 400 diagnostic pairs (800 worlds) against their expectations.

Rule fixed beforehand: the observation is the mean of A and B of one pair (A and B share the habits and the reliabilities),
and |mean - expectation| <= 4.5 standard errors estimated from the 400 observations. A quantity without spread must equal
its expectation.
"""

from __future__ import annotations

import math
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from worlds_common import NAMESPACE, PREFIX, spec3  # noqa: E402

from worldgen import eligibility  # noqa: E402
from worldgen import serialize as ser  # noqa: E402

PAIRS = 400
SIGMAS = 4.5


def relation(p, x, y):
    return ser.AtomId(ser.RELATION, p, (x, y))


# name: (copying on, copying off)
EXPECTED = {
    "true reported atoms": (460, 460),
    "rows about true atoms": (540, 540),
    "correct reports": (837, 837),
    "wrong reports": (243, 243),
    "both correct": (102.850, 95.800),
    "both wrong": (14.850, 7.800),
    "disagreements": (42.300, 56.400),
    "agreements": (117.700, 103.600),
    "copies": (40.0, 0),
    "copies changing the sign": (14.100, 0),
    "OR correct": (734.150, 741.200),
    "OR wrong": (228.150, 235.200),
    "OR total": (962.300, 976.400),
    "OR correct POS": (734.150 / 2, 741.200 / 2),
    "OR wrong NEG": (228.150 / 2, 235.200 / 2),
    "D correct C near": (16.170, 16.170),
    "D wrong C near": (31.570, 31.570),
    "D correct C weak": (9.030, 9.030),
    "D wrong C weak": (55.230, 55.230),
    "D correct R": (24.822, 24.822),
    "D wrong R": (46.242, 46.242),
    "D correct": (50.022, 50.022),
    "D wrong": (133.042, 133.042),
    "D total": (183.064, 183.064),
    "D correct POS": (50.022 / 2, 50.022 / 2),
    "D wrong NEG": (133.042 / 2, 133.042 / 2),
    "direct conflicts": (42.300, 56.400),
    "C conflicts": (47.740, 47.740),
    "R conflicts": (71.064, 71.064),
    "conflict atoms": (161.104, 175.204),
    "singly supplied reports": (844.600, 872.800),
    "implicated without rules": (84.600, 112.800),
    "newly implicated through rules": (308.672, 308.672),
    "implicated with rules": (393.272, 421.472),
}


def statements(world, record, version: str) -> Counter:
    """The counts of one published world, from its reports, truth, flips and blocks."""
    out = Counter()
    truth = set(world.scoring_data.true_atoms)
    reports = world.system_input.reports
    sign = {(r.source, r.atom): int(r.polarity == ser.POS) for r in reports}
    correct = lambda atom, value: value == int(atom in truth)  # noqa: E731

    for atom in {r.atom for r in reports}:
        out["true reported atoms"] += atom in truth
    for r in reports:
        out["rows about true atoms"] += r.atom in truth
        out["correct reports" if correct(r.atom, sign[r.source, r.atom]) else "wrong reports"] += 1

    claims = {(r.atom, sign[r.source, r.atom]) for r in reports}  # OR: the reported signed atoms
    for atom, value in claims:
        right = correct(atom, value)
        out["OR correct" if right else "OR wrong"] += 1
        out["OR total"] += 1
        if right and value:
            out["OR correct POS"] += 1
        if not right and not value:
            out["OR wrong NEG"] += 1
    supply = Counter((r.atom, sign[r.source, r.atom]) for r in reports)
    out["singly supplied reports"] = sum(supply[r.atom, sign[r.source, r.atom]] == 1 for r in reports)

    by_id = {r.id: r for r in reports}
    own = {r.id: r for r in record.own}
    for row in record.common:
        low, high = by_id[row.low_report], by_id[row.high_report]
        a, b = correct(low.atom, sign[low.source, low.atom]), correct(high.atom, sign[high.source, high.atom])
        out["both correct"] += a and b
        out["both wrong"] += not a and not b
        out["disagreements"] += a != b
        out["agreements"] += a == b
        used = row.used_on if version == "on" else row.used_off
        out["copies"] += used
        out["copies changing the sign"] += used and own[row.low_report].polarity != own[row.high_report].polarity
    out["direct conflicts"] = sum(1 for atom in {r.atom for r in reports} if {(atom, 0), (atom, 1)} <= claims)
    out["implicated without rules"] = 2 * out["direct conflicts"]

    def derived(atom, value, arrangement):
        right = correct(atom, value)
        out["D correct" if right else "D wrong"] += 1
        out["D total"] += 1
        out[f"D {'correct' if right else 'wrong'} {arrangement}"] += 1
        if right and value:
            out["D correct POS"] += 1
        if not right and not value:
            out["D wrong NEG"] += 1

    for block in world.audit_data.blocks:
        if block[0] == "C":
            _, _, x, y, i, j = block
            observed = int(ser.AtomId(ser.CLASS, 1, (x,)) in truth) ^ world.audit_data.flips[x // 4]
            near = sign[i, relation(0, x, y)] ^ observed
            head = sign[j, relation(1, x, y)]
            out["C conflicts"] += near != head
            derived(relation(1, x, y), 1 - head, "C near" if near != head else "C weak")
        elif block[0] == "R":
            _, x, y, k, i, j, bit = block
            inferred = sign[i, relation(2 + bit, x, y)] ^ sign[j, relation(3 - bit, x, y)]
            if inferred != sign[k, relation(4, x, y)]:
                out["R conflicts"] += 1
                derived(relation(4, x, y), inferred, "R")
    out["conflict atoms"] = out["direct conflicts"] + out["C conflicts"] + out["R conflicts"]
    out["newly implicated through rules"] = 2 * out["C conflicts"] + 3 * out["R conflicts"]
    out["implicated with rules"] = out["implicated without rules"] + out["newly implicated through rules"]
    return out


class Moments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.observed = {"on": [], "off": []}
        cls.first = []
        for seed in range(PAIRS):
            p = spec3.generate_pair(seed, namespace=NAMESPACE, prefix=PREFIX + "moments/")
            for version in ("on", "off"):
                chosen = getattr(p, version)
                a = statements(chosen.A, p.records["A"], version)
                b = statements(chosen.B, p.records["B"], version)
                cls.observed[version].append({name: (a[name] + b[name]) / 2 for name in EXPECTED})
                if seed < 3:
                    cls.first.append((chosen, a, b))

    def test_expectations(self):
        for n, version in enumerate(("on", "off")):
            for name, expected in EXPECTED.items():
                values = [row[name] for row in self.observed[version]]
                mean = sum(values) / len(values)
                variance = sum((v - mean) ** 2 for v in values) / (len(values) - 1)
                error = math.sqrt(variance / len(values))
                with self.subTest(version=version, quantity=name):
                    if error == 0:
                        self.assertEqual(mean, expected[n])
                    else:
                        self.assertLessEqual(abs(mean - expected[n]), SIGMAS * error)

    def test_the_accounting_agrees_with_the_closure(self):
        for chosen, a, b in self.first:
            for world, counted in ((chosen.A, a), (chosen.B, b)):
                if world is chosen.A:
                    continue  # A admits one class fact per entity: its D differs from the B accounting
                closure = eligibility.closure_counts(world)
                self.assertEqual((closure.or_correct, closure.or_wrong, closure.d_correct, closure.d_wrong),
                                 (counted["OR correct"], counted["OR wrong"], counted["D correct"], counted["D wrong"]))


if __name__ == "__main__":
    unittest.main()
