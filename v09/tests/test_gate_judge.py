"""The judgement on made-up records: the limits, the complete set, every binding line on its own and the large tests."""

from __future__ import annotations

import unittest
from fractions import Fraction

import gate_common as gc
from gate_common import F, column, failing, judged, made_set, of_pool

from gatetest import experiments, judge, pools, report  # noqa: E402

FOUR = (("n1", "N1", "G"), ("normal", "N3", "G"), ("normal", "N7", "C2"), ("normal", "N7", "C4"))


def passing(records, pool, condition, name, count):
    for record in of_pool(records, pool)[:count]:
        column(record, condition, name)["passes"] = True
    return records


def drifting(records, pool, condition, name, total, squares=None):
    """The whole sum and a variance of exactly one over all 500,000 values (unless `squares` is given)."""
    chosen = of_pool(records, pool)
    values = sum(column(r, condition, name)["n"] for r in chosen)
    squares = F(values - 1) + F(total) ** 2 / values if squares is None else F(squares)
    for i, record in enumerate(chosen):
        of = column(record, condition, name)
        of["sum"], of["squares"] = (str(total), str(squares)) if i == 0 else ("0", "0")
    return records


class Limits(unittest.TestCase):
    def test_all_met(self):
        result = judged(made_set())
        self.assertEqual(failing(result), [])
        self.assertTrue(result["passed"])

    def test_38_and_39_false_passes(self):
        for pool, condition, name in FOUR:
            result = judged(passing(made_set(), pool, condition, name, 38))
            self.assertTrue(result["passed"], (condition, name))
            result = judged(passing(made_set(), pool, condition, name, 39))
            self.assertEqual(failing(result), [(condition, "false_passes", name)])
            self.assertFalse(result["passed"])
            line = [x for x in result["lines"] if (x["condition"], x["what"]) == (condition, name)][0]
            self.assertEqual((line["passes"], line["experiments"], line["limit"]), (39, 500, 38))

    def test_no_decision_fails(self):
        for pool, condition, name in FOUR:
            records = made_set()
            column(of_pool(records, pool)[7], condition, name)["passes"] = None
            self.assertEqual(failing(judged(records)), [(condition, "false_passes", name)])

    def test_drift_at_the_limit(self):
        for pool, condition, name in FOUR:
            for sign in (1, -1):  # 2828^2 / 500000 < 16 < 2829^2 / 500000
                result = judged(drifting(made_set(), pool, condition, name, sign * 2828))
                self.assertTrue(result["passed"], (condition, name))
                result = judged(drifting(made_set(), pool, condition, name, sign * 2829))
                self.assertEqual(failing(result), [(condition, "drift", name)])

    def test_zero_variance(self):
        for pool, condition, name in FOUR:
            records = drifting(made_set(), pool, condition, name, 0, squares=0)
            self.assertTrue(judged(records)["passed"])
            records = made_set()
            for record in of_pool(records, pool):  # every value 1: the standard error is zero
                of = column(record, condition, name)
                of["sum"], of["squares"] = str(of["n"]), str(of["n"])
            self.assertEqual(failing(judged(records)), [(condition, "drift", name)])

    def test_the_mean_of_raw_delta(self):
        for condition, pool in (("N1", "n1"), ("N3", "normal")):
            for mean, marked in ((F(11, 10_000), False), (F(12, 10_000), False), (F(13, 10_000), True)):
                for sign in (1, -1):
                    records = made_set()
                    for record in of_pool(records, pool):
                        of = column(record, condition, "Delta")
                        of["sum"], of["squares"] = str(sign * mean * of["n"]), str(mean * mean * of["n"])
                    result = judged(records)
                    self.assertTrue(result["passed"])  # not binding
                    found = result["reported"]["raw_delta"][condition]
                    self.assertEqual((found["to_author"], Fraction(found["mean"]), found["n"]),
                                     (marked, sign * mean, 500_000))

    def test_the_joint_decision_is_not_binding(self):
        records = made_set()
        for record in of_pool(records, "normal"):
            record["conditions"]["N7"]["joint"] = True
        result = judged(records)
        self.assertTrue(result["passed"])
        self.assertEqual(result["reported"]["n7_joint"], {"passes": 500, "experiments": 500, "no_verdict": 0})


class EveryLine(unittest.TestCase):
    """Each binding line can be broken on its own, and each of them fails the gate."""

    def breakers(self):
        def one(change):
            records = made_set()
            change(of_pool(records, "one")[0]["conditions"])
            return records

        out = {}
        for condition, name, wanted in judge.REQUIRED:
            for found in (not wanted, None):
                out[condition, "required", name, found] = one(
                    lambda c, condition=condition, name=name, found=found: c[condition]["columns"][name].update(
                        passes=found))
        for condition in ("T", "N6"):
            out[condition, "identity", condition, "broken"] = one(
                lambda c, condition=condition: c[condition].update(broken=1))
            out[condition, "identity", condition, "not checked"] = one(
                lambda c, condition=condition: c[condition].update(checked=999))
        for name in experiments.IDENTITIES:
            out["identities", "identity", name, "broken"] = one(
                lambda c, name=name: c["identities"]["broken"].update({name: 1}))
            out["identities", "identity", name, "not checked"] = one(
                lambda c, name=name: c["identities"]["checked"].update({name: 999}))
        for name in ("weights", "one_check"):
            out["examples", "example", name, "false"] = one(
                lambda c, name=name: c["examples"]["holds"].update({name: False}))
            out["examples", "example", name, "missing"] = one(
                lambda c, name=name: c["examples"]["holds"].pop(name))
        for pool, condition, name in FOUR:
            out[condition, "false_passes", name, 39] = passing(made_set(), pool, condition, name, 39)
            out[condition, "drift", name, 2829] = drifting(made_set(), pool, condition, name, 2829)
        for pool in pools.POOLS:
            for found in (False, None):
                records = made_set()
                of_pool(records, pool)[0]["slow_way_agrees"] = found
                out[pool, "two_ways", "two_ways", found] = records
        return out

    def test_the_binding_lines(self):
        """Exactly the lines of the table of prereg section 6, with the two ways of every pool and the generator."""
        found = [(x["condition"], x["kind"], x["what"]) for x in judged(made_set())["lines"]]
        wanted = [(c, "false_passes", n) for _, c, n in FOUR] + [(c, "drift", n) for _, c, n in FOUR]
        wanted += [(c, "required", n) for c in ("T", "N6") for n in ("C2", "C4")]
        wanted += [(c, "identity", c) for c in ("T", "N6")]
        wanted += [("identities", "identity", n) for n in ("equal", "copying", "s14rf", "weights_one")]
        wanted += [("examples", "example", n) for n in ("weights", "one_check")]
        wanted += [(p, "two_ways", "two_ways") for p in ("n1", "normal", "one")]
        wanted.append(("generator", "generator", "large_tests"))
        self.assertEqual(sorted(found), sorted(wanted))
        required = {(x["condition"], x["what"]): x["wanted"] for x in judged(made_set())["lines"]
                    if x["kind"] == "required"}
        self.assertEqual(required, {("T", "C2"): True, ("T", "C4"): True, ("N6", "C2"): False, ("N6", "C4"): False})

    def test_every_single_line(self):
        seen = set()
        for key, records in self.breakers().items():
            result = judged(records)
            self.assertEqual(failing(result), [key[:3]], key)
            self.assertFalse(result["passed"], key)
            seen.add(key[:3])
        every = {(x["condition"], x["kind"], x["what"]) for x in judged(made_set())["lines"]}
        self.assertEqual(every - seen, {("generator", "generator", "large_tests")})


class Generator(unittest.TestCase):
    def fails(self, change):
        large = gc.large_file()
        change(large)
        result = judged(made_set(), large)
        self.assertEqual(failing(result), [("generator", "generator", "large_tests")])
        return result["lines"][-1]["problems"]

    def test_the_file_as_it_is(self):
        self.assertTrue(judged(made_set())["passed"])

    def test_result_and_entries(self):
        self.assertEqual(len(self.fails(lambda d: d.update(result="FAIL"))), 1)
        self.assertEqual(len(self.fails(lambda d: d["entries"][3].update(result="FAIL"))), 1)
        for item in range(1, 12):
            problems = self.fails(lambda d, item=item: d.update(
                entries=[e for e in d["entries"] if e["item"] != item]))
            self.assertEqual(problems, [f"missing items [{item}]"])

    def test_sizes(self):
        self.fails(lambda d: d["sizes"].update(worlds4=4))
        self.fails(lambda d: d["sizes"].pop("det10"))

    def test_the_files_of_worlds(self):
        self.fails(lambda d: d["files"].update({"worlds/spec3.py": "0" * 64}))
        self.fails(lambda d: d["files"].pop("worlds/check.py"))
        self.fails(lambda d: d["files"].update({"worlds/more.py": "0" * 64}))
        large = gc.large_file()
        large["files"]["tests/large_run.py"] = "0" * 64  # only worlds is compared with the records
        self.assertTrue(judged(made_set(), large)["passed"])

    def test_malformed(self):
        self.fails(lambda d: d.pop("entries"))
        self.fails(lambda d: d.pop("files"))


class CompleteSet(unittest.TestCase):
    def refused(self, records, word):
        with self.assertRaisesRegex(judge.IncompleteSet, word):
            judge.check_set(records)

    def test_complete(self):
        judge.check_set(made_set())

    def test_missing_doubled_foreign(self):
        for pool in pools.POOLS:
            records = made_set()
            records.remove(of_pool(records, pool)[0])
            self.refused(records, "missing")
        self.refused([], "no record")
        records = made_set()
        self.refused(records + [records[3]], "doubled")
        self.refused(records + [gc.made_record("n1", 500)], "foreign")
        self.refused(records + [{**gc.made_record("one", 0), "pool": "other"}], "foreign")
        records = made_set()
        records[4]["seeds"] = [0, 999]
        self.refused(records, "foreign")
        records = made_set()
        records[4]["conditions"] = {}
        self.refused(records, "foreign")
        records = made_set()
        del records[4]["versions"]
        self.refused(records, "malformed")

    def test_one_code_setting_n_and_versions(self):
        for key, value in (("code_sha256", {"v09/x.py": "1"}), ("setting", {"g": 3}), ("versions", {"record": 2}),
                           ("trial", True)):
            records = made_set()
            records[5][key] = value
            self.refused(records, f"another {key}")
        records = made_set()
        records[5] = gc.made_record(records[5]["pool"], records[5]["experiment"], n=999)
        self.refused(records, "another N")


class Printed(unittest.TestCase):
    def result(self, records):
        out = judged(records)
        of_pools = {p: {"experiments": 1, "eligible": 1, "dropped": 0, "seconds": 1.0} for p in pools.POOLS}
        return {"trial": False, "setting": {"g": 2, "J": 40}, "N": 1000, "pools": of_pools, **out}

    def test_the_report(self):
        text = report.markdown(self.result(made_set()))
        self.assertIn("# Kapı sonucu (v0.9)", text)
        self.assertIn("**KAPI GEÇTİ**", text)
        self.assertIn("## Bildirilen satırlar (bağlayıcı değildir)", text)
        self.assertNotIn("dondurmadan önce yazara**", text)
        binding = text.split("## Bildirilen")[0]
        self.assertEqual(sum(row.endswith("| geçti |") for row in binding.splitlines()),
                         len(judged(made_set())["lines"]))
        self.assertNotIn("birlikte", binding)
        records = passing(made_set(), "n1", "N1", "G", 39)
        for record in of_pool(records, "n1"):
            of = column(record, "N1", "Delta")
            of["sum"], of["squares"] = str(F(13, 10_000) * of["n"]), str(of["n"])
        text = report.markdown(self.result(records))
        self.assertIn("**KAPI KALDI**", text)
        self.assertEqual(text.count("| **kaldı** |"), 1)
        self.assertIn("39 / 500", text)
        self.assertIn("**dondurmadan önce yazara**", text)


class FormOfARecord(unittest.TestCase):
    """The made-up records have the form of real ones."""

    def test_keys(self):
        def shape(value):
            if isinstance(value, dict):
                return {key: shape(v) for key, v in value.items()}
            return None

        for pool, n in (("n1", 3), ("normal", 3), ("one", 2)):
            real = gc.trial_record(pool, n)["conditions"]
            made = gc.made_record(pool, 0, n)["conditions"]
            if pool == "one":
                real = {**real, "examples": {**real["examples"], "found": {}}}
            self.assertEqual(shape(real), shape(made), pool)


if __name__ == "__main__":
    unittest.main()
