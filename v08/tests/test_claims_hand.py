"""The hand-made pair against the values of `ORNEK_AB_v08.json`, which were computed without this code."""

from __future__ import annotations

import unittest
from fractions import Fraction
from functools import lru_cache

from tests.claims_common import CASES, EXPECTED, example_pair

from claims import values
from counting import checks

from evaluation import as_adapted

F = Fraction


@lru_cache(maxsize=None)
def result(case: str, ways: str):
    return values.evaluate(example_pair(case), ways=ways, direct_mean=ways == "both",
                           general_s12=ways == "both")


def degrees(arm) -> list:
    return [arm.degrees[f"s{i}"] for i in range(8)]


class Hand(unittest.TestCase):
    def test_checks(self):
        for case in CASES:
            found = checks.by_truth_table(as_adapted(example_pair(case).A.system_input))
            self.assertEqual((len(found), sum(c.holds for c in found)),
                             (EXPECTED[case]["checks"], EXPECTED[case]["held"]), case)

    def compare(self, case: str, ways: str):
        expected, got = EXPECTED[case], result(case, ways)
        self.assertTrue(got.eligible)
        self.assertEqual(degrees(got.arms["s13"]), [F(d) for d in expected["s13"]["degrees"]])
        for d, wanted in zip(degrees(got.arms["s14"]), expected["s14"]["degrees"], strict=True):
            self.assertLessEqual(abs(d - F(wanted)), F(1, 10 ** 8))
        for arm in ("s13", "s14"):
            of, wanted = got.arms[arm], {k: F(v) for k, v in expected[arm].items() if k != "degrees"}
            self.assertEqual(
                {"G": of.G, "AUC_OR": of.delta["auc_or"], "AUC_D": of.delta["auc_d"],
                 "mean_AUC_OR": of.delta["mean_or"], "mean_AUC_D": of.delta["mean_d"], "Delta": of.delta["Delta"]},
                wanted, arm)
        for name in ("C2", "C4", "D2", "D4"):
            self.assertEqual(getattr(got, name), F(expected[name]), name)
        self.assertEqual((got.steps, got.at_limit), (expected["s14_steps"], False))

    def test_as_given(self):
        self.compare("as_given", "both")
        self.compare("as_given", "fast")

    def test_rename_only_A(self):
        self.compare("rename_only_A", "both")
        self.compare("rename_only_A", "fast")

    def test_parts_add_up(self):
        for case in CASES:
            for arm, of in result(case, "both").arms.items():
                d = of.delta
                with self.subTest(case, arm=arm):
                    self.assertEqual(of.M, (d["auc_or"] + d["auc_d"]) / 2)
                    self.assertEqual((d["delta_or"], d["delta_d"]),
                                     (d["auc_or"] - d["mean_or"], d["auc_d"] - d["mean_d"]))
                    self.assertEqual(d["Delta"], (d["delta_or"] + d["delta_d"]) / 2)
