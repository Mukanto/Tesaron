"""The rule of SPEC_v0.9_S16F section 4 and the statistics on invented records; no pair is generated.

The values are built so that a t value is hit exactly, as in `test_explore_summary`.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

from sharing_common import F, PREFIX

from test_explore_summary import BASE, CRITICAL, N, R, TINY, at, better, flat, plus

from choice import records, run, summary

HALF = R / 2  # half of rho's G and Delta
MEASURES = ("G", "Delta")


def columns(**changed) -> dict:
    """{vector: (G values, Delta values)}; by default every estimator equals BASE and rho is R."""
    out = {name: (flat(BASE), flat(BASE)) for name in records.VECTORS}
    out[records.REFERENCE] = (flat(R), flat(R))
    out.update(changed)
    return out


def entry(table: dict, i: int) -> dict:
    return {"values": {name: {"G": str(g[i]), "M": "1/2", "Delta": str(d[i]), "delta_or": str(d[i]),
                              "delta_d": str(d[i])} for name, (g, d) in table.items()}}


def rows_of(table: dict, eligible: int = N) -> list:
    return [entry(table, i) for i in range(eligible)]


def version(table: dict, i: int) -> dict:
    degrees = {name: {"s0": "1/2", "s1": "3/4"} for name in records.VECTORS if name != records.REFERENCE}
    degrees["s16f"] = {"s0": "1/4" if i < 7 else "3/4", "s1": "3/4"}
    degrees[records.REFERENCE] = {"s0": "1/4", "s1": "3/4"}
    pairs = [{"sources": ["s0", "s1"], "m": 40, "h": 30, "active": True, "c": "0.6", "quarter": 2,
              "weight": {"s16": "1/4", "s16f": "1/8", "s17": 0.5}},
             {"sources": ["s2", "s3"], "m": 40, "h": 0, "active": False, "c": None, "quarter": None,
              "weight": {"s16": None, "s16f": None, "s17": None}},
             {"sources": ["s4", "s5"], "m": 40, "h": 20, "active": False, "c": None, "quarter": None,
              "weight": {"s16": "1", "s16f": "3/4", "s17": 1.0}}]
    steps = {name: (10 + (i % 3) if name != "s13" else None) for name in records.ESTIMATORS}
    steps[records.OWN] = None
    limits = {name: (i < 2 and name == "s16f" if name != "s13" else None) for name in records.ESTIMATORS}
    limits[records.OWN] = None
    facts = [{"entity": "e00", "checks": 14, "pi": "0.75", "wrong": True},
             {"entity": "e01", "checks": 14, "pi": "0.125", "wrong": False},
             {"entity": "e02", "checks": 14, "pi": "0.375", "wrong": False}]
    return {"eligible": True, **entry(table, i), "degrees": degrees, "accuracies": {}, "steps": steps,
            "at_limit": limits, "checks": {}, "pairs": pairs, "facts": facts,
            "below_low": {name: int(name == "s15") for name in records.VECTORS}}


def record(i: int, on: dict, off: dict, code=None) -> dict:
    return {"index": i, "seed": i, "namespace": records.NAMESPACE, "prefix": PREFIX, "code_sha256": code or {"x": "1"},
            "on": version(on, i), "off": version(off, i)}


class Rule(unittest.TestCase):
    def rule(self, s16=None, s16f=None) -> dict:
        changed = {}
        if s16 is not None:
            changed["s16"] = s16
        if s16f is not None:
            changed["s16f"] = s16f
        return summary.rule(rows_of(columns(**changed)))

    def test_s16f_takes_the_place_or_not(self):
        base = flat(BASE)
        same = self.rule((base, base), (base, base))
        self.assertEqual((same["holder"], same["takes_the_place"], same["other"]), ("s16", False, "s16f"))
        clear = better(base, 10)
        found = self.rule(s16f=(clear, clear))
        self.assertEqual((found["holder"], found["takes_the_place"], found["other"]), ("s16f", True, "s16"))

    def test_one_measure_is_not_enough(self):
        yes, no = better(flat(BASE), 10), better(flat(BASE), 1)
        for table in ((yes, no), (no, yes)):
            found = self.rule(s16f=table)
            self.assertEqual(found["holder"], "s16")
            self.assertEqual(sorted(found["tests"][q]["passed"] for q in MEASURES), [False, True])
        self.assertEqual(self.rule(s16f=(yes, yes))["holder"], "s16f")

    def test_exactly_at_the_critical_value(self):
        exact = better(flat(BASE), CRITICAL)
        below = [v - TINY for v in exact]
        self.assertEqual(self.rule(s16f=(exact, exact))["holder"], "s16f")
        self.assertEqual(self.rule(s16f=(exact, below))["holder"], "s16")
        self.assertEqual(self.rule(s16f=(below, exact))["holder"], "s16")

    def test_the_margin_of_one_per_cent_of_rho(self):
        """The difference itself is clear, but smaller than 1/100 of rho's value (0.002)."""
        small = plus(flat(BASE), at(10, F(1, 100_000)))  # mean 0.0001
        self.assertEqual(self.rule(s16f=(small, small))["holder"], "s16")

    def test_the_holder_keeps_and_passes_or_fails_the_second_step(self):
        three = plus(flat(HALF), at(3))
        below = [v - TINY for v in three]
        low = flat(F(1, 100))  # S-16F far worse: S-16 keeps the place
        for table, decision in (((three, three), "enter"), ((three, below), "stop"), ((below, three), "stop"),
                                ((below, below), "stop")):
            found = self.rule(table, (low, low))
            self.assertEqual((found["holder"], found["decision"]), ("s16", decision))

    def test_s16f_takes_the_place_and_passes_or_fails_the_second_step(self):
        low = flat(F(1, 100))
        for t, decision in ((3, "enter"), (10, "enter"), (1, "stop")):
            table = plus(flat(HALF), at(t))
            found = self.rule((low, low), (table, table))
            self.assertEqual((found["holder"], found["decision"]), ("s16f", decision), t)
        three = plus(flat(HALF), at(3))
        short = [v - TINY for v in three]
        for table in ((three, short), (short, three)):
            found = self.rule((low, low), table)
            self.assertEqual((found["holder"], found["decision"]), ("s16f", "stop"))

    def test_the_t_values_of_the_other_one_have_no_influence(self):
        """S-16 keeps the place and fails; S-16F, which does not take it, would pass."""
        short = plus(flat(HALF), at(1))  # mean 0.001, t = 1
        high = plus(flat(HALF), at(10, F(1, 10_000)))  # mean 0.001, t = 10; less than rho / 100 above `short`
        found = self.rule((short, short), (high, high))
        self.assertEqual((found["holder"], found["decision"]), ("s16", "stop"))
        self.assertEqual(found["other"], "s16f")
        for q in MEASURES:
            self.assertEqual(F(found["holder_minus_half_rho"][q]["mean"]), F(1, 1000))
            self.assertAlmostEqual(found["holder_minus_half_rho"][q]["t"], 1.0, places=9)
            self.assertAlmostEqual(found["other_minus_half_rho"][q]["t"], 10.0, places=9)

    def test_number_of_pairs_outside_the_table(self):
        found = summary.rule(rows_of(columns(), eligible=989))
        self.assertEqual((found["holder"], found["decision"]), (None, None))
        self.assertIn("no_verdict", found)
        self.assertEqual(summary.rule(rows_of(columns(), eligible=990))["holder"], "s16")


class Whole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.higher = better(flat(BASE), 10)  # BASE + rho / 100 + values with t = 10
        on = columns(s16f=(cls.higher, cls.higher), s14rf=(cls.higher, flat(BASE)))
        off = columns(s16=(cls.higher, cls.higher))
        cls.records = [record(i, on, off) for i in range(N)]
        cls.summary = summary.summarise(cls.records)

    def test_the_rule_is_applied_to_copying_on(self):
        found = self.summary["rule"]
        self.assertEqual((found["holder"], found["takes_the_place"], found["decision"]), ("s16f", True, "enter"))

    def test_vectors(self):
        found = self.summary["on"]["vectors"]
        self.assertEqual(sorted(found), sorted(records.VECTORS))
        mean = BASE + R / 100 + F(1, 100)
        item = found["s16f"]
        self.assertEqual(item["G"]["mean"], str(mean))
        self.assertAlmostEqual(item["G"]["se"], 0.001, places=12)
        self.assertEqual(item["ratio_G"], str(mean / R))
        self.assertEqual(item["G_minus_half_rho"]["mean"], str(mean - HALF))
        self.assertEqual(item["ratio_G_minus_half_rho"], str((mean - HALF) / R))
        self.assertEqual(item["Delta_minus_half_rho"]["mean"], str(mean - HALF))
        self.assertEqual(item["delta_or"]["mean"], str(mean))
        self.assertEqual(found["own"]["G"]["mean"], str(BASE))
        self.assertEqual(self.summary["off"]["vectors"]["s16f"]["G"]["mean"], str(BASE))
        self.assertEqual(found["s14rf"]["Delta"]["mean"], str(BASE))

    def test_differences(self):
        found = self.summary["on"]["differences"]
        others = ["s13", "s14", "s14r", "s15", "s15c", "s16", "s17", "s14rf", "s14f", "own"]
        self.assertEqual(sorted(found), sorted([f"s16f-{n}" for n in others] + ["s14rf-s14r", "s14f-s14"]))
        mean = R / 100 + F(1, 100)
        self.assertEqual(found["s16f-s16"]["G"]["mean"], str(mean))
        self.assertEqual(found["s16f-s14rf"]["G"]["mean"], "0")
        self.assertEqual(found["s16f-s14rf"]["Delta"]["mean"], str(mean))
        self.assertEqual(found["s14rf-s14r"]["G"]["mean"], str(mean))
        self.assertEqual(found["s14f-s14"]["Delta"]["mean"], "0")

    def test_with_copying_minus_without(self):
        found = self.summary["on_minus_off"]
        self.assertEqual((found["estimator"], found["pairs"]), ("s16f", N))
        self.assertEqual(found["values"]["G"]["mean"], str(R / 100 + F(1, 100)))

    def test_weights(self):
        found = self.summary["on"]["source_pairs"]
        self.assertEqual((found["active"]["pairs"], found["other"]["pairs"]), (N, 2 * N))
        self.assertEqual(found["active"]["weight"]["s16"], {"count": N, "mean": "1/4", "mean_float": 0.25})
        self.assertEqual(found["active"]["weight"]["s16f"], {"count": N, "mean": "1/8", "mean_float": 0.125})
        self.assertEqual(found["other"]["weight"]["s16"]["count"], N)
        self.assertEqual(found["other"]["weight"]["s16f"]["mean"], "3/4")
        self.assertEqual([g["pairs"] for g in found["active_by_quarter"].values()], [0, 0, N, 0])
        self.assertIsNone(found["active_by_quarter"]["[0, 1/4)"]["weight"]["s16f"]["mean"])

    def test_degrees_below_half_steps_and_facts(self):
        found = self.summary["on"]
        below = found["pairs_with_a_degree_below_half"]
        self.assertEqual((below["s16f"], below["s16"], below["own"]), (7, 0, 0))  # exactly 1/2 is not below
        self.assertEqual(sorted(below), sorted(n for n in records.VECTORS if n != "rho"))
        self.assertEqual(found["degrees_below_a_low_class_membership"]["s15"], N)
        self.assertNotIn("s13", found["steps"])
        self.assertEqual(found["steps"]["s16f"], {"median": "11", "median_float": 11.0, "largest": 12, "at_limit": 2})
        self.assertEqual(found["facts"]["wrong"], {"count": N, "mean": "3/4", "mean_float": 0.75})
        self.assertEqual(found["facts"]["right"], {"count": 2 * N, "mean": "1/4", "mean_float": 0.25})

    def test_ineligible_pairs_stay_out(self):
        changed = [dict(r) for r in self.records]
        for r in changed[:4]:
            r["on"] = {**r["on"], "eligible": False}
        found = summary.summarise(changed)
        self.assertEqual((found["on"]["eligible"], found["on"]["dropped"]), (N - 4, 4))
        self.assertEqual((found["off"]["eligible"], found["on_minus_off"]["pairs"]), (N, N - 4))
        self.assertEqual(found["rule"]["tests"]["G"]["n"], N - 4)
        self.assertEqual(found["on"]["facts"]["wrong"]["count"], N - 4)
        for r in changed[:11]:
            r["on"] = {**r["on"], "eligible": False}
        self.assertIsNone(summary.summarise(changed)["rule"]["holder"])

    def test_text(self):
        text = summary.render({**self.summary, "prefix": PREFIX, "code_sha256": {"a.py": "0"}})
        for line in ("step 1: s16 holds the place", "holder: s16f", "step 2: enter", "without influence, s16:",
                     "=== copying off: eligible 1000, dropped 0 ===", "mean last pi of s16f"):
            self.assertIn(line, text)


class Command(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        table = columns()
        self.table = table
        text = json.dumps(record(0, table, table))
        for i in range(N):
            records.record_path(self.folder, i).write_text(
                text.replace('"index": 0, "seed": 0', f'"index": {i}, "seed": {i}'), encoding="utf-8")

    def put(self, entry_: dict):
        records.record_path(self.folder, entry_["index"]).write_text(json.dumps(entry_), encoding="utf-8")

    def summarise(self):
        with mock.patch("builtins.print"):
            return run.main(["summary", "--out", str(self.folder), "--prefix", PREFIX])

    def test_writes_both_files(self):
        self.assertEqual(self.summarise(), 0)
        written = json.loads((self.folder / "SUMMARY.json").read_text(encoding="utf-8"))
        self.assertEqual((written["records"], written["rule"]["holder"], written["prefix"]), (N, "s16", PREFIX))
        self.assertEqual(written["code_sha256"], {"x": "1"})
        self.assertIn("facts/first.py", written["code_sha256_of_the_summary"])
        self.assertIn("holder: s16", (self.folder / "SUMMARY.txt").read_text(encoding="utf-8"))

    def test_needs_exactly_the_records_0_to_999(self):
        records.record_path(self.folder, 500).unlink()
        with self.assertRaisesRegex(records.Refused, "1 missing"):
            self.summarise()
        self.put(record(500, self.table, self.table))
        records.record_path(self.folder, 1000).write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(records.Refused, "1 too many"):
            self.summarise()

    def test_refuses_mixed_code_prefix_and_incomplete(self):
        for index, change, message in ((7, {"code_sha256": {"x": "2"}}, "other code"),
                                       (0, {"code_sha256": {"x": "2"}}, "other code"),
                                       (7, {"prefix": "v09-test/other/"}, "other code"),
                                       (7, {"on": {}}, "not complete")):
            self.put({**record(index, self.table, self.table), **change})
            with self.subTest(index=index, change=change), self.assertRaisesRegex(records.Refused, message):
                self.summarise()
            self.put(record(index, self.table, self.table))
        entry_ = record(7, self.table, self.table)
        del entry_["off"]["facts"]
        self.put(entry_)
        with self.assertRaisesRegex(records.Refused, "not complete"):
            self.summarise()


if __name__ == "__main__":
    unittest.main()
