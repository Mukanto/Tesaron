"""The complete set and the judgement, on made-up records."""

from __future__ import annotations

import copy
import math
import unittest
from fractions import Fraction

from tests.gate_common import F, LINES, N1_WHAT, N1_ZERO, N8_WHAT, N8_ZERO, made_record, made_set

from gatecheck import judge


def changed(records: list, pool: str, number: int, edit) -> list:
    """The records with a copy of one of them edited."""
    out = list(records)
    at = next(i for i, r in enumerate(out) if (r["pool"], r["experiment"]) == (pool, number))
    out[at] = copy.deepcopy(out[at])
    edit(out[at])
    return out


POOL_OF = {"T": "normal", "N6": "normal", "P2": "normal", "N1": "n1", "N8": "twin"}


class Judgement(unittest.TestCase):
    def setUp(self):
        self.records = made_set()

    def failed(self, records) -> list:
        found = judge.judge(records)
        lines = [(line["condition"], line["kind"], line["what"]) for line in found["lines"] if not line["ok"]]
        self.assertIs(found["passed"], not lines)
        return lines

    def test_every_line_is_there_and_is_met(self):
        judge.check_set(self.records)
        found = judge.judge(self.records)
        self.assertEqual([(x["condition"], x["kind"], x["what"]) for x in found["lines"]], LINES)
        self.assertEqual(self.failed(self.records), [])
        self.assertEqual(len(LINES), 36)
        self.assertEqual([sum(line[1] == kind for line in LINES) for kind in
                          ("false_passes", "drift", "identity", "required", "slow_way")], [14, 10, 2, 7, 3])

    def passing(self, pool: str, condition: str, what: str, k: int) -> list:
        out = list(self.records)
        for number in range(k):
            out = changed(out, pool, number, lambda r: r["conditions"][condition]["passes"].update({what: True}))
        return out

    def test_38_false_passes_pass_and_39_fail(self):
        for condition, names in (("N1", N1_WHAT), ("N8", N8_WHAT)):
            for what in names:
                pool = POOL_OF[condition]
                self.assertEqual(self.failed(self.passing(pool, condition, what, 38)), [], what)
                self.assertEqual(self.failed(self.passing(pool, condition, what, 39)),
                                 [(condition, "false_passes", what)])

    def test_an_experiment_without_a_verdict_fails_the_line(self):
        for condition, what in (("N1", "D4"), ("N8", "both_s13"), ("N1", "second")):
            records = changed(self.records, POOL_OF[condition], 17,
                              lambda r: r["conditions"][condition]["passes"].update({what: None}))
            self.assertEqual(self.failed(records), [(condition, "false_passes", what)])

    def test_drift_just_below_and_above_four_standard_errors(self):
        n = 500_000  # values of square 1: mean m has mean / standard error = m sqrt(n - 1) / sqrt(1 - m m)
        for condition, names in (("N1", N1_ZERO), ("N8", N8_ZERO)):
            for what in names:
                for factor, ok in ((0.999999, True), (1.000001, False)):
                    m = Fraction(4 / math.sqrt(n - 1 + 16) * factor)
                    for sign in (1, -1):
                        records = self.records
                        for number in range(500):
                            records = changed_fast(records, POOL_OF[condition], number, condition, what,
                                                   [str(sign * 1000 * m), "1000"])
                        self.assertEqual(self.failed(records), [] if ok else [(condition, "drift", what)])

    def test_drift_without_spread(self):
        records = self.records
        for number in range(500):
            records = changed_fast(records, "n1", number, "N1", "D2", ["0", "0"])
        self.assertEqual(self.failed(records), [])
        for number in range(500):
            records = changed_fast(records, "n1", number, "N1", "D2", ["1000", "1000"])
        self.assertEqual(self.failed(records), [("N1", "drift", "D2")])

    def test_a_broken_identity(self):
        for condition in ("T", "N6"):
            records = changed(self.records, "normal", 0,
                              lambda r: r["conditions"][condition].update(identity=False))
            self.assertEqual(self.failed(records), [(condition, "identity", "identity")])

    def test_each_required_line(self):
        for condition, what, wrong in (("T", "C2", False), ("T", "C4", False), ("N6", "C2", True),
                                       ("N6", "C4", True), ("N6", "C4_mean_negative", False), ("P2", "G", False),
                                       ("P2", "Delta", False)):
            for found in (wrong, None):
                records = changed(self.records, "normal", 0,
                                  lambda r: r["conditions"][condition]["passes"].update({what: found}))
                self.assertEqual(self.failed(records), [(condition, "required", what)])

    def test_the_two_ways(self):
        for pool in ("normal", "n1", "twin"):
            for found in (False, None):
                records = changed(self.records, pool, 0, lambda r: r.update(slow_way_agrees=found))
                self.assertEqual(self.failed(records), [(pool, "slow_way", "slow_way")])

    def test_a_missing_pool_or_condition_fails_the_gate(self):
        for pool in ("normal", "n1", "twin"):
            rest = [r for r in self.records if r["pool"] != pool]
            self.assertFalse(judge.judge(rest)["passed"], pool)
        records = changed(self.records, "normal", 0, lambda r: r["conditions"].pop("P2"))
        self.assertFalse(judge.judge(records)["passed"])


def changed_fast(records: list, pool: str, number: int, condition: str, what: str, zero: list) -> list:
    """`changed` for one sum of one record; the records are in the order of `made_set`."""
    at = {"normal": 0, "n1": 1, "twin": 501}[pool] + number
    record = records[at]
    of = record["conditions"][condition]
    new = {**of, "zero": {**of["zero"], what: zero}}
    out = list(records)
    out[at] = {**record, "conditions": {**record["conditions"], condition: new}}
    return out


class CompleteSet(unittest.TestCase):
    def setUp(self):
        self.records = made_set()

    def refused(self, records, words: str) -> None:
        with self.assertRaisesRegex(judge.IncompleteSet, words):
            judge.check_set(records)

    def test_missing_doubled_foreign(self):
        self.refused([], "no record")
        for pool, number in (("normal", 0), ("n1", 499), ("twin", 250)):
            rest = [r for r in self.records if (r["pool"], r["experiment"]) != (pool, number)]
            self.refused(rest, f"missing experiments of {pool}: 1, the first is {number}")
        self.refused(self.records + [made_record("twin", 3)], "doubled experiment: twin 3")
        for record in (made_record("n1", 500), made_record("normal", 1), {**made_record("n1", 0), "pool": "n5"},
                       {**made_record("n1", 0), "experiment": -1}):
            self.refused(self.records + [record], "foreign experiment")

    def test_the_pairs_and_conditions_of_an_experiment(self):
        for edit in (lambda r: r.update(seeds=[0, 999]), lambda r: r.update(eligible=999),
                     lambda r: r.update(dropped=1), lambda r: r["conditions"].update(P2={})):
            self.refused(changed(self.records, "n1", 4, edit), "foreign experiment: n1 4")
        self.refused(changed(self.records, "normal", 0, lambda r: r["conditions"].pop("N6")),
                     "conditions of its pool")

    def test_one_code_one_setting_one_n_one_set_of_versions(self):
        for key, other in (("code_sha256", {"a": "c"}), ("setting", {"g": 3}), ("versions", {"record": 2})):
            self.refused(changed(self.records, "twin", 9, lambda r: r.update({key: other})),
                         f"twin 9: another {key}")
        records = changed(self.records, "n1", 1, lambda r: r.update(N=2, seeds=[2, 3], eligible=2))
        self.refused(records, "n1 1: another N")
        self.refused(changed(self.records, "n1", 1, lambda r: r.pop("seeds")), "malformed")

    def test_a_set_of_another_size(self):
        judge.check_set(made_set(n=7))
        self.assertEqual(sum(F(1) for _ in made_set(n=7)), 1001)


if __name__ == "__main__":
    unittest.main()
