"""Exact agreement with records of the exploration (their worlds have the prefix "v08-explore/")."""

from __future__ import annotations

import json
import unittest
from fractions import Fraction
from pathlib import Path

from tests.common import SLOW

from claims import values

from worldgen import spec2

F = Fraction
RECORDS = Path(__file__).with_name("exploration_values.json")
ARMS = ("s12", "s13", "s14", "r")


class Exploration(unittest.TestCase):
    def test_values_of_the_records(self):
        records = json.loads(RECORDS.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(records), 5)
        chosen = records if SLOW else [r for r in records if r["index"] != 387]
        self.assertGreaterEqual(len(chosen), 5)
        for record in chosen:
            pair = spec2.generate_pair(record["seed"], record["g"], record["J"], namespace=record["namespace"],
                                       prefix=record["prefix"])
            got = values.evaluate(pair, ways="fast", direct_mean=False)
            self.assertTrue(got.eligible)
            r = got.arms["r"]
            for arm in ARMS:
                of, expected = got.arms[arm], record["values"][arm]
                computed = {"G": of.G, "M": of.M, "Delta": of.delta["Delta"], "C2": of.G - r.G / 2,
                            "C4": of.delta["Delta"] - r.delta["Delta"] / 2}
                wrong = [name for name, value in computed.items() if value != F(expected[name])]
                self.assertEqual(wrong, [], f"pair {record['index']}, {arm}")
            self.assertEqual((got.C2, got.C4), (F(record["values"]["s13"]["C2"]), F(record["values"]["s13"]["C4"])))
