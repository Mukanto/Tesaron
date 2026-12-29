"""The rules of choice and the statistics on invented records; no pair is generated.

The values are built so that a t value is hit exactly: with e a list of 1,000 integers that sum to 0 and whose squares
sum to 1000 * 999, the values s (t + e_i) have the mean s t and the variance s^2 1000, so their t is exactly t.
"""

from __future__ import annotations

import json
import math
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

from sharing_common import F, PREFIX

from evaluation import critical

from explore import records, run, summary

N = 1000
R = F(1, 5)  # G and Delta of rho in every invented pair
BASE = F(1, 10)  # G and Delta of s15
TINY = F(1, 10 ** 9)
CRITICAL = critical.critical_value(0.05, N - 1)


def spread() -> list:
    """+d and -d j times, +f and -f once, zeros: j d^2 + f^2 = 999 * 1000 / 2."""
    half = N * (N - 1) // 2
    for d in range(1, 100):
        for j in range((N - 2) // 2, 0, -1):
            rest = half - j * d * d
            if rest >= 0 and math.isqrt(rest) ** 2 == rest:
                f = math.isqrt(rest)
                return [d, -d] * j + [f, -f] + [0] * (N - 2 * j - 2)
    raise AssertionError("no such list")


E = spread()


def at(t, s=F(1, 1000)) -> list:
    """1,000 values with the t value `t` and the mean s t."""
    return [s * (t + e) for e in E]


def plus(*lists) -> list:
    return [sum(values, F(0)) for values in zip(*lists, strict=True)]


def flat(value) -> list:
    return [F(value)] * N


def better(holder: list, t, s=F(1, 1000)) -> list:
    """holder + 1/100 of rho + values with that t: what the choice sees has exactly the t value."""
    return plus(holder, flat(R / 100), at(t, s))


def columns(**changed) -> dict:
    """{vector: (G values, Delta values)}; by default every estimator equals s15."""
    out = {name: (flat(BASE), flat(BASE)) for name in records.ESTIMATORS}
    out[records.REFERENCE] = (flat(R), flat(R))
    out.update(changed)
    return out


def rows_of(table: dict, eligible: int = N) -> list:
    out = []
    for i in range(eligible):
        values = {name: {"G": str(g[i]), "M": "1/2", "Delta": str(d[i]), "delta_or": str(d[i]), "delta_d": str(d[i])}
                  for name, (g, d) in table.items()}
        out.append({"values": values})
    return out


def version(table: dict, i: int) -> dict:
    values = {name: {"G": str(g[i]), "M": "1/2", "Delta": str(d[i]), "delta_or": str(d[i]), "delta_d": str(d[i])}
              for name, (g, d) in table.items()}
    pairs = [{"sources": ["s0", "s1"], "m": 40, "h": 30, "active": True, "c": "0.6", "quarter": 2,
              "left_out": {"s15": True, "s15c": False}, "weight": {"s16": "1/4", "s17": 0.5}},
             {"sources": ["s2", "s3"], "m": 40, "h": 0, "active": False, "c": None, "quarter": None,
              "left_out": {"s15": False, "s15c": False}, "weight": {"s16": None, "s17": None}}]
    return {"eligible": True, "values": values, "pairs": pairs, "degrees": {}, "accuracies": {}, "steps": {},
            "checks": {}, "at_limit": {name: i == 0 and name == "s17" for name in records.ESTIMATORS},
            "below_low": {name: int(name == "s15") for name in records.VECTORS}}


def record(i: int, on: dict, off: dict, code=None) -> dict:
    return {"index": i, "seed": i, "namespace": records.NAMESPACE, "prefix": PREFIX, "code_sha256": code or {"x": "1"},
            "on": version(on, i), "off": version(off, i)}


class Construction(unittest.TestCase):
    def test_t_is_exact(self):
        for t in (CRITICAL, F(3), F(7, 4)):
            mean, of_mean = summary.moments(at(t))
            self.assertEqual(mean ** 2, t ** 2 * of_mean)
            self.assertEqual(mean, t / 1000)


class Choice(unittest.TestCase):
    def chosen(self, **table) -> str:
        return summary.choose(rows_of(columns(**table)))["chosen"]

    def test_no_candidate_takes_over(self):
        found = summary.choose(rows_of(columns()))
        self.assertEqual(found["chosen"], "s15")
        self.assertEqual([step["holder"] for step in found["steps"]], ["s15", "s15", "s15"])
        self.assertEqual([step.get("against") for step in found["steps"]], [None, "s15", "s15"])

    def test_only_s16(self):
        s16 = better(flat(BASE), 10)
        self.assertEqual(self.chosen(s16=(s16, s16)), "s16")

    def test_only_s17_over_s15(self):
        s17 = better(flat(BASE), 10)
        found = summary.choose(rows_of(columns(s17=(s17, s17))))
        self.assertEqual([step["holder"] for step in found["steps"]], ["s15", "s15", "s17"])
        self.assertEqual(found["steps"][2]["against"], "s15")

    def test_s16_then_s17(self):
        s16 = better(flat(BASE), 10)
        s17 = better(s16, 10)
        found = summary.choose(rows_of(columns(s16=(s16, s16), s17=(s17, s17))))
        self.assertEqual([step["holder"] for step in found["steps"]], ["s15", "s16", "s17"])
        self.assertEqual(found["steps"][2]["against"], "s16")

    def test_s17_is_compared_with_the_holder(self):
        """Clearly better than s15 but not than s16, which holds the place."""
        s16 = better(flat(BASE), 10)
        s17 = better(s16, F(1, 2))
        self.assertEqual(self.chosen(s16=(s16, s16), s17=(s17, s17)), "s16")
        self.assertEqual(self.chosen(s17=(s17, s17)), "s17")

    def test_one_measure_is_not_enough(self):
        yes, no = better(flat(BASE), 10), better(flat(BASE), 1)
        for table in ((yes, no), (no, yes)):
            found = summary.choose(rows_of(columns(s16=table)))
            self.assertEqual(found["chosen"], "s15")
            tests = found["steps"][1]["tests"]
            self.assertEqual(sorted(tests[q]["passed"] for q in ("G", "Delta")), [False, True])
        self.assertEqual(self.chosen(s16=(yes, yes)), "s16")

    def test_exactly_at_the_critical_value(self):
        exact = better(flat(BASE), CRITICAL)
        below = [v - TINY for v in exact]
        self.assertEqual(self.chosen(s16=(exact, exact)), "s16")
        self.assertEqual(self.chosen(s16=(exact, below)), "s15")
        self.assertEqual(self.chosen(s16=(below, exact)), "s15")

    def test_the_margin_of_one_per_cent_of_rho(self):
        """The difference itself is clear, but smaller than 1/100 of rho's value (0.002)."""
        small = plus(flat(BASE), at(10, F(1, 100_000)))  # mean 0.0001
        self.assertEqual(self.chosen(s16=(small, small)), "s15")

    def test_numbers_of_the_test(self):
        s16 = better(flat(BASE), 10)
        tests = summary.choose(rows_of(columns(s16=(s16, s16))))["steps"][1]["tests"]["G"]
        self.assertEqual((tests["n"], F(*map(int, tests["mean"].split("/")))), (N, F(1, 100)))
        self.assertAlmostEqual(tests["t"], 10.0, places=9)
        self.assertEqual(tests["critical"], float(CRITICAL))

    def test_number_of_pairs_outside_the_table(self):
        with self.assertRaises(summary.verdict.NoVerdict):
            summary.choose(rows_of(columns(), eligible=989))
        self.assertEqual(summary.choose(rows_of(columns(), eligible=990))["chosen"], "s15")


class Claims(unittest.TestCase):
    def test_main_claim(self):
        three, more = at(3), at(10)
        below = [v - TINY for v in three]
        low = at(F(7, 4))
        above_low = [v + TINY for v in low]
        self.assertEqual(summary.main_claim(three, three), "enter")
        self.assertEqual(summary.main_claim(three, below), "ask")
        self.assertEqual(summary.main_claim(below, more), "ask")
        self.assertEqual(summary.main_claim(above_low, above_low), "ask")
        self.assertEqual(summary.main_claim(low, more), "stop")
        self.assertEqual(summary.main_claim(more, low), "stop")
        self.assertEqual(summary.main_claim(at(-10), more), "stop")

    def test_second_claim(self):
        three = at(3)
        below = [v - TINY for v in three]
        self.assertEqual(summary.second_claim([three] * 6), "enter")
        for place in range(6):
            self.assertEqual(summary.second_claim([three] * place + [below] + [three] * (5 - place)), "drop")
        with self.assertRaises(ValueError):
            summary.second_claim([three] * 4)

    def test_main_claim_takes_half_of_rho(self):
        half = plus(flat(R / 2), at(3))
        found = summary.claims(rows_of(columns(s16=(half, half))), "s16")
        self.assertEqual(found["main_claim"], "enter")
        short = [v - TINY for v in half]
        self.assertEqual(summary.claims(rows_of(columns(s16=(half, short))), "s16")["main_claim"], "ask")

    def test_second_claim_has_no_margin_and_its_three_competitors(self):
        top = flat(F(1, 2))
        under = plus(top, [-v for v in at(3)])
        table = {name: (under, under) for name in ("s14", "s14r", "s15c")}
        found = summary.claims(rows_of(columns(s16=(top, top), **table)), "s16")
        self.assertEqual(found["second_claim"], "enter")
        self.assertEqual(sorted(found["second_claim_values"]), ["s16-s14", "s16-s14r", "s16-s15c"])
        for name in ("s14", "s14r", "s15c"):
            changed = dict(table)
            changed[name] = (under, [v + TINY for v in under])
            self.assertEqual(summary.claims(rows_of(columns(s16=(top, top), **changed)), "s16")["second_claim"],
                             "drop")


class Whole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        s16, s17 = better(flat(BASE), 10), better(flat(BASE), 10)
        cls.records = [record(i, columns(s16=(s16, s16)), columns(s17=(s17, s17))) for i in range(N)]
        cls.summary = summary.summarise(cls.records)

    def test_choice_is_on_copying_on(self):
        self.assertEqual(self.summary["selection"]["chosen"], "s16")
        self.assertEqual(self.summary["on"]["estimators"]["s16"]["G"]["mean"], str(BASE + R / 100 + F(1, 100)))
        self.assertEqual(self.summary["off"]["estimators"]["s16"]["G"]["mean"], str(BASE))

    def test_estimators_and_differences(self):
        entry = self.summary["on"]["estimators"]["s16"]
        mean = BASE + R / 100 + F(1, 100)
        self.assertEqual(entry["ratio_G"], str(mean / R))
        self.assertEqual(entry["G_minus_half_rho"]["mean"], str(mean - R / 2))
        self.assertEqual(entry["Delta_minus_half_rho"]["mean"], str(mean - R / 2))
        self.assertEqual(entry["delta_or"]["mean"], str(mean))
        of_mean = F(1000, 1000 ** 2) / N  # variance of the values / n
        self.assertEqual(entry["G"]["variance_of_mean"], str(of_mean))
        self.assertAlmostEqual(entry["G"]["se"], 0.001, places=12)
        self.assertEqual(self.summary["on"]["estimators"]["s15"]["G"]["t"], None)
        self.assertEqual(len(self.summary["on"]["differences"]), 21)
        self.assertEqual(self.summary["on"]["differences"]["s16-s15"]["G"]["mean"], str(mean - BASE))
        self.assertEqual(sorted(self.summary["on"]["estimators"]), sorted(records.VECTORS))

    def test_source_pairs(self):
        found = self.summary["on"]["source_pairs"]
        self.assertEqual(found["active"]["left_out"], {"s15": N, "s15c": 0})
        self.assertEqual(found["active"]["mean_weight"], {"s16": {"pairs": N, "mean": "1/4", "mean_float": 0.25},
                                                          "s17": {"pairs": N, "mean": "1/2", "mean_float": 0.5}})
        self.assertEqual(found["other"]["mean_weight"]["s16"], {"pairs": 0, "mean": None, "mean_float": None})
        self.assertEqual([g["pairs"] for g in found["active_by_quarter"].values()], [0, 0, N, 0])
        self.assertEqual(self.summary["on"]["at_limit"]["s17"], 1)
        self.assertEqual(self.summary["on"]["degrees_below_a_low_class_membership"]["s15"], N)

    def test_ineligible_pairs_stay_out(self):
        changed = [dict(r) for r in self.records]
        for r in changed[:4]:
            r["on"] = {**r["on"], "eligible": False}
        found = summary.summarise(changed)
        self.assertEqual((found["on"]["eligible"], found["on"]["dropped"]), (N - 4, 4))
        self.assertEqual(found["off"]["eligible"], N)
        self.assertEqual(found["selection"]["steps"][1]["tests"]["G"]["n"], N - 4)
        for r in changed[:11]:
            r["on"] = {**r["on"], "eligible": False}
        self.assertIsNone(summary.summarise(changed)["selection"]["chosen"])

    def test_text(self):
        text = summary.render({**self.summary, "prefix": PREFIX, "code_sha256": {"a.py": "0"}})
        for line in ("chosen: s16", "main_claim: ", "second_claim: ", "step 1: s15 holds the place",
                     "=== copying off: eligible 1000, dropped 0 ==="):
            self.assertIn(line, text)


class Command(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        table = columns()
        for i in range(N):
            self.put(record(i, table, table))

    def put(self, entry: dict):
        records.record_path(self.folder, entry["index"]).write_text(json.dumps(entry), encoding="utf-8")

    def summarise(self):
        with mock.patch("builtins.print"):
            return run.main(["summary", "--out", str(self.folder), "--prefix", PREFIX])

    def test_writes_both_files(self):
        self.assertEqual(self.summarise(), 0)
        written = json.loads((self.folder / "SUMMARY.json").read_text(encoding="utf-8"))
        self.assertEqual((written["records"], written["selection"]["chosen"], written["prefix"]), (N, "s15", PREFIX))
        self.assertIn("chosen: s15", (self.folder / "SUMMARY.txt").read_text(encoding="utf-8"))

    def test_needs_exactly_the_records(self):
        records.record_path(self.folder, 500).unlink()
        with self.assertRaisesRegex(records.Refused, "1 missing"):
            self.summarise()
        table = columns()
        self.put(record(500, table, table))
        records.record_path(self.folder, 1000).write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(records.Refused, "1 too many"):
            self.summarise()

    def test_refuses_mixed_code_prefix_and_incomplete(self):
        table = columns()
        for index, change, message in ((7, {"code_sha256": {"x": "2"}}, "other code"),
                                       (0, {"code_sha256": {"x": "2"}}, "other code"),
                                       (7, {"prefix": "v09-test/other/"}, "other code"),
                                       (7, {"on": {}}, "not complete")):
            self.put({**record(index, table, table), **change})
            with self.subTest(index=index, change=change), self.assertRaisesRegex(records.Refused, message):
                self.summarise()
            self.put(record(index, table, table))


if __name__ == "__main__":
    unittest.main()
