"""Against records of the exploration (exploration_records.json, written by make_records_fixture.py): degrees and
steps only."""

from __future__ import annotations

import json
import unittest
from collections import Counter
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

from tests.common import adapted

from counting import checks, weighted
from counting.learn import CLOSE, learn

RECORDS = json.loads((Path(__file__).resolve().parent / "exploration_records.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def made(index: int):
    record = next(r for r in RECORDS if r["index"] == index)
    assert (record["namespace"], record["prefix"], record["g"], record["J"]) == ("diagnostic", "v08-explore/", 2, 40)
    return adapted(index, record["prefix"])


def recorded(record: dict, estimator: str) -> dict:
    return {s: Fraction(v) for s, v in record["degrees"][estimator].items()}


class Records(unittest.TestCase):
    def test_the_records(self):
        self.assertGreaterEqual(len({r["index"] for r in RECORDS}), 20)
        self.assertEqual(next(r["steps"] for r in RECORDS if r["index"] == 387), 12_153)

    def test_checks_s12_and_s13(self):
        for record in RECORDS:
            with self.subTest(record["index"]):
                world = made(record["index"])
                for way in (checks.by_truth_table, checks.by_scan):
                    counts = Counter(c.kind for c in way(world))
                    self.assertTrue({k: counts[k] for k in checks.KINDS} == record["checks"], way.__name__)
                self.assertTrue(dict(learn(world, "s13", "both").values) == recorded(record, "s13"), "s13")
                self.assertTrue(dict(learn(world, "s12", "fast").values) == recorded(record, "s12"), "s12")

    def test_s14_first_way(self):
        """About 14 s."""
        for record in RECORDS:
            with self.subTest(record["index"]):
                degrees, steps, at_limit = weighted.by_formula(made(record["index"]))
                self.assertEqual((steps, at_limit), (record["steps"], False))
                self.assertTrue(degrees == recorded(record, "s14"), "the degrees are those of the record")

    def test_s14_second_way(self):
        for record in RECORDS:
            with self.subTest(record["index"]):
                degrees, steps, at_limit = weighted.by_patterns(made(record["index"]))
                self.assertFalse(at_limit)
                # at the threshold the rounding of the two ways can differ by a step (record 10: 1.001e-12 for 1e-12)
                self.assertLessEqual(abs(steps - record["steps"]), 1)
                expected = recorded(record, "s14")
                self.assertTrue(set(degrees) == set(expected)
                                and all(abs(degrees[s] - expected[s]) <= CLOSE for s in degrees), "degrees")
