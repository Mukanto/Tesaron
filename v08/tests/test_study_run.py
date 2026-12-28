"""The whole path on rehearsal pairs with a small N: the records, the results, resumption, repetition, refusals, stops
and the learning apart. In the usual suite the evaluation and the learning apart of a pair are computed once
(`memo_evaluate`, `memo_apart`; the tests of the separate process start it anew); with V08_SLOW=1 the last test
rehearses six pairs with every way, computing everything again."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import unittest
from fractions import Fraction
from itertools import combinations
from unittest import mock

from tests.claims_common import example_pair, ineligible_pair, made_values
from tests.common import SLOW, slow
from tests.study_common import (REAL_APART, REAL_EVALUATE, V08, call, changed, copy_code, forbidden, memo_apart,
                                memo_evaluate, patch, small, temporary)

import run_study
from claims import report, tables, values
from counting.learn import learn
from studyrun import driver, learn_process, manifest, record, schedule

from evaluation import arms, as_adapted, forms, ranking, scoring, study
from evaluation import degrees as estimator_of_s12
from evaluation import learn_process as frozen_process
from evaluation import pair as pairs
from second import generator
from tesaron.enums import Channel
from worldgen import adapter, gates, spec2

import numpy as np

F = Fraction
N = 3
DEFAULTS = (schedule.N, record.DIRECT_MEAN_PAIRS, record.GENERAL_S12_PAIRS)
RECORDS = tuple(f"kayit/cift_{i:04d}.json" for i in range(N))
SAME = ("PLAN.json", "RESULT.json", "REPORT.txt", *RECORDS)
ROOT = None  # the temporary folder of the module
FIRST = None  # the folder of the first rehearsal
PRINTED = None  # what it printed
EVALUATIONS = None  # its results in pair order


def setUpModule():
    """A rehearsal of N pairs. The code that is listed is a copy of v08, so that a test may change a file of it."""
    global ROOT, FIRST, PRINTED, EVALUATIONS
    ROOT = temporary(unittest.addModuleCleanup)
    results = []

    def noted(made, **arguments):
        result = memo_evaluate(made, **arguments)
        results.append(result)
        return result

    for patcher in (*forbidden(), *small(N, direct=0, general=0),
                    mock.patch.object(manifest, "V08", copy_code(ROOT / "code")),
                    mock.patch.object(values, "evaluate", memo_evaluate),
                    mock.patch.object(learn_process, "learn_separately", memo_apart)):
        patcher.start()
        unittest.addModuleCleanup(patcher.stop)
    FIRST = ROOT / "first"
    with mock.patch.object(values, "evaluate", noted):
        code, out, err = call(run_study.main, "rehearse", "--out", FIRST)
    if code != 0:
        raise AssertionError(f"the rehearsal ended with {code}: {err}")
    PRINTED, EVALUATIONS = out + err, results


def read(folder, index: int) -> dict:
    return json.loads((folder / RECORDS[index]).read_text(encoding="utf-8"))


def made_pair(index: int):
    """Pair `index` of the rehearsal, made here from its record's seed."""
    return gates.n1_pair(int(read(FIRST, index)["seed"]), 2, 40, namespace="diagnostic", prefix="v08-rehearsal/")


class Folders(unittest.TestCase):
    def folder(self, name: str):
        path = ROOT / f"{self.id().rsplit('.', 1)[-1]}_{name}"
        self.addCleanup(shutil.rmtree, path, True)
        return path

    def copy_of_first(self, name: str = "copy"):
        return shutil.copytree(FIRST, self.folder(name))

    def same(self, one, other, names=SAME):
        for name in names:
            self.assertTrue((one / name).read_bytes() == (other / name).read_bytes(), name)

    def command(self, expected: int, *argv) -> str:
        code, out, err = call(run_study.main, *argv)
        self.assertEqual(code, expected, err)
        self.assertNotIn(schedule.REHEARSAL_SALT, out + err)
        return out + err


class Files(Folders):
    def test_the_plan(self):
        plan = json.loads((FIRST / "PLAN.json").read_bytes())
        self.assertEqual(sorted(plan), ["J", "N", "code_sha256", "core_sha256", "frozen_sha256", "g", "mod", "salt",
                                        "seeds", "versions"])
        self.assertEqual((plan["mod"], plan["N"], plan["g"], plan["J"]), ("rehearsal", N, 2, 40))
        self.assertEqual([int(s) for s in plan["seeds"]],
                         list(schedule.pair_seeds(schedule.REHEARSAL_CORE, schedule.REHEARSAL_SALT, N)))
        for name, digest in plan["code_sha256"].items():
            self.assertTrue(name.startswith(("v07/", "v08/")), name)
        self.assertIn("v08/run_study.py", plan["code_sha256"])
        self.assertIn("v08/tests/study_common.py", plan["code_sha256"])
        self.assertIn("v07/evaluation/texts.json", plan["code_sha256"])
        self.assertIn("v07/araclar/kosu.py", plan["code_sha256"])
        text = (FIRST / "PLAN.json").read_text(encoding="utf-8")
        for place in (str(ROOT), str(V08), str(manifest.REPOSITORY)):
            self.assertNotIn(json.dumps(place)[1:-1], text)

    def test_the_result_files(self):
        result = json.loads((FIRST / "RESULT.json").read_bytes())
        plan = json.loads((FIRST / "PLAN.json").read_bytes())
        self.assertEqual(result["plan_sha256"], hashlib.sha256((FIRST / "PLAN.json").read_bytes()).hexdigest())
        self.assertEqual(result["plan"], {k: v for k, v in plan.items() if k not in ("salt", "seeds")})
        self.assertEqual(result["pairs"], [read(FIRST, i) for i in range(N)])
        self.assertIsNone(result["verdict"])  # N lies outside the table of critical values
        lines = (FIRST / "REPORT.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual((lines[0], lines[-1]), (driver.REHEARSAL_FIRST, driver.REHEARSAL_LAST))
        listing = json.loads((FIRST / "LISTING.json").read_bytes())["files"]
        there = {p.relative_to(FIRST).as_posix() for p in FIRST.rglob("*") if p.is_file()} - {"LISTING.json"}
        self.assertEqual(set(listing), there)
        for name, digest in listing.items():
            self.assertEqual(digest, hashlib.sha256((FIRST / name).read_bytes()).hexdigest(), name)

    def test_the_salt_is_in_the_plan_alone(self):
        salt = schedule.REHEARSAL_SALT.encode()
        holding = [p.name for p in FIRST.rglob("*") if p.is_file() and salt in p.read_bytes()]
        self.assertEqual(holding, ["PLAN.json"])
        self.assertNotIn(schedule.REHEARSAL_SALT, PRINTED)
        printed = [line.split()[0] for line in PRINTED.splitlines()]
        self.assertEqual(printed, [str(FIRST / "LISTING.json"), *(f"{i + 1}/{N}" for i in range(N))])

    def test_the_header_of_a_record(self):
        plan = (FIRST / "PLAN.json").read_bytes()
        for i in range(N):
            one = read(FIRST, i)
            self.assertEqual((one["mod"], one["index"]), ("rehearsal", i))
            self.assertEqual(one["plan_sha256"], hashlib.sha256(plan).hexdigest())
            self.assertEqual(one["code_sha256"], manifest.kosu.core_hash(json.loads(plan)["code_sha256"]))
            self.assertEqual(one["seed"], json.loads(plan)["seeds"][i])


class Values(Folders):
    def test_every_value_against_an_independent_computation(self):
        for index in range(N if SLOW else 1):
            self.check_pair(index, read(FIRST, index))

    def check_pair(self, index: int, one: dict):
        made = made_pair(index)
        second = generator.n1_tables(int(one["seed"]), "diagnostic", "v08-rehearsal/", 2, 40)
        self.assertEqual(one["tables_sha256"],
                         {w: {k: hashlib.sha256(v).hexdigest() for k, v in second[w].items()} for w in "AB"})
        first, other = as_adapted(made.A.system_input), as_adapted(made.B.system_input)
        sources = sorted(first.sources)
        n_reports = {s: sum(r.source == s for r in first.reports) for s in sources}
        s14 = learn(first, "s14", "first")
        degrees = {"s13": dict(learn(first, "s13", "fast").values), "s14": dict(learn(first, "s14", "fast").values),
                   "r": {s: F(made.reliabilities[i], 1000) for i, s in enumerate(adapter.SOURCES)},
                   "s12": estimator_of_s12.exact_degrees(first, "rules", "local"),
                   "count": {s: F(n_reports[s], n_reports[s] + 1) for s in sources},
                   "equal": {s: F(1, 2) for s in sources}}
        true = {adapter.atom(a) for a in made.B.scoring_data.true_atoms}
        right = {s: [(r.polarity is Channel.POS) == (r.atom in true) for r in other.reports if r.source == s]
                 for s in sources}
        accuracy = {s: F(sum(v), len(v)) for s, v in right.items()}
        self.assertEqual({s: F(v) for s, v in one["accuracies"].items()}, accuracy)
        closed = forms.build(other)
        g, delta = {}, {}
        for arm, d in degrees.items():
            self.assertEqual({s: F(v) for s, v in one["degrees"][arm].items()}, d, arm)
            numbers = {s: float(v) for s, v in d.items()}
            total = sum(((numbers[i] > numbers[j]) - (numbers[i] < numbers[j])) * (accuracy[i] - accuracy[j])
                        for i, j in combinations(sources, 2))
            g[arm] = total / 28
            statements = scoring.general(other, numbers)
            labels = {key: (key[1] is Channel.POS) == (key[2] in true) for key in statements}
            labels.update({("OC", *claim): (claim[0] is Channel.POS) == (claim[1] in true)
                           for claim in forms.class_memberships(other)})
            auc = {}
            for part in ("OR", "D"):
                yes = [v for k, v in statements.items() if k[0] == part and labels[k]]
                no = [v for k, v in statements.items() if k[0] == part and not labels[k]]
                auc[part] = F(sum(2 * (a > b) + (a == b) for a in yes for b in no), 2 * len(yes) * len(no))
                self.assertEqual(one["counts"][part], [len(yes), len(no)])
            direct = ranking.delta(closed, labels, numbers, "direct")
            m = (auc["OR"] + auc["D"]) / 2
            delta[arm] = direct["Delta"]
            self.assertEqual((F(one["G"][arm]), F(one["M"][arm])), (g[arm], m), arm)
            found = {k: F(v) for k, v in one["delta"][arm].items() if k != "method"}
            self.assertEqual((found["auc_or"], found["auc_d"], found["M"]), (auc["OR"], auc["D"], m), arm)
            self.assertEqual(found, {k: v for k, v in direct.items() if k != "method"}, arm)
        self.assertEqual(F(one["C2"]), g["s13"] - g["r"] / 2)
        self.assertEqual(F(one["C4"]), delta["s13"] - delta["r"] / 2)
        self.assertEqual(F(one["D2"]), g["s14"] - g["s13"])
        self.assertEqual(F(one["D4"]), delta["s14"] - delta["s13"])
        self.assertEqual((one["steps"], one["at_limit"]), (s14.steps, s14.at_limit))

    def test_report_and_tables_are_those_of_the_results(self):
        self.assertEqual(len(EVALUATIONS), N)
        built = tables.build(EVALUATIONS)
        text = f"{report.report(**report.report_arguments(EVALUATIONS))}\n\n{tables.render(built)}"
        expected = f"{driver.REHEARSAL_FIRST}\n\n{text}\n\n{driver.REHEARSAL_LAST}\n".encode("utf-8")
        self.assertEqual((FIRST / "REPORT.txt").read_bytes(), expected)
        self.assertEqual(json.loads((FIRST / "RESULT.json").read_bytes())["tables"], tables.as_json(built))

    def test_with_a_number_of_pairs_that_gives_a_verdict(self):
        n = 990
        records = [{**read(FIRST, i % N), "index": i} for i in range(n)]
        results = [EVALUATIONS[i % N] for i in range(n)]
        plan = {**json.loads((FIRST / "PLAN.json").read_bytes()), "N": n}
        result, text = driver.outputs(plan, list(reversed(records)))
        printed = report.report(**report.report_arguments(results))
        self.assertIn(f"{printed}\n\n{tables.render(tables.build(results))}".encode("utf-8"), text)
        found = json.loads(result)["verdict"]
        self.assertEqual(sorted(found), ["C2", "C4", "D2", "D4", "intervals", "main", "ratio_bounds", "second",
                                         "second_alpha"])
        self.assertEqual(found["C2"]["n"], n)
        with self.assertRaisesRegex(driver.Refused, "do not agree"):
            driver.outputs(plan, records[:-1])

    def test_the_verdict_values(self):
        made = made_values()
        del made["dropped"]
        found = driver._verdict_values(made)
        self.assertEqual((found["main"], found["second"], found["second_alpha"]), (True, True, 0.05))
        self.assertEqual(F(found["D4"]["mean"]), sum(made["d4"], F(0)) / len(made["d4"]))
        self.assertEqual(F(found["C2"]["mean"]), sum(made["c2"], F(0)) / len(made["c2"]))
        self.assertEqual(sorted(found["intervals"]), ["c2", "c4", "d2", "d4", "delta_r", "delta_s13", "delta_s14",
                                                      "g_r", "g_s13", "g_s14"])
        self.assertEqual(found["ratio_bounds"]["G"]["status"], "value")


class Checks(Folders):
    """Every identity that the check of a record recomputes, broken once."""

    def test_the_records_of_the_run_are_sound(self):
        for i in range(N):
            record.check_record(read(FIRST, i), i)

    def test_each_identity(self):
        sound = read(FIRST, 0)
        self.assertNotEqual(F(sound["G"]["s13"]), 0)
        plus = lambda text: str(F(text) + F(1, 1000))  # noqa: E731

        def edit(*path, value=plus):
            def change(one):
                for key in path[:-1]:
                    one = one[key]
                one[path[-1]] = value(one[path[-1]])
            return change

        def drop(key):
            return lambda one: one.pop(key)

        changes = {
            "a degree": edit("degrees", "s13", value=lambda d: {s: str(1 - F(v)) for s, v in d.items()}),
            "an accuracy": edit("accuracies", value=lambda d: {s: str(1 - F(v)) for s, v in d.items()}),
            "G": edit("G", "s12"), "M": edit("M", "count"),
            **{f"delta {key}": edit("delta", "equal", key) for key in ("auc_or", "auc_d", "M", "mean_or", "mean_d",
                                                                      "mean_m", "delta_or", "delta_d", "Delta")},
            "M and its copy": lambda one: (edit("M", "r")(one), edit("delta", "r", "M")(one)),
            "Delta and its part": lambda one: (edit("delta", "s14", "Delta")(one),
                                               edit("delta", "s14", "delta_or")(one)),
            "method": edit("delta", "r", "method", value=lambda m: "other"),
            "C2": edit("C2"), "C4": edit("C4"), "D2": edit("D2"), "D4": edit("D4"),
            "steps 0": edit("steps", value=lambda s: 0),
            "steps beyond the limit": edit("steps", value=lambda s: 50_001),
            "steps as text": edit("steps", value=str),
            "at the limit too early": edit("at_limit", value=lambda v: True),
            "at_limit as a number": edit("at_limit", value=int),
            "a count": edit("counts", "D", value=lambda c: [c[0], 0]),
            "not eligible": edit("eligible", value=lambda v: False),
            "a hash": edit("tables_sha256", "A", value=lambda d: {k: v[:-1] for k, v in d.items()}),
            "an arm less": edit("degrees", value=lambda d: {k: v for k, v in d.items() if k != "count"}),
            "a source less": edit("degrees", "count", value=lambda d: dict(list(d.items())[1:])),
            "a field less": drop("D4"), "a field more": lambda one: one.update(K="0"),
            "no fraction": edit("C2", value=lambda v: 0),
        }
        for name, change in changes.items():
            one = json.loads(json.dumps(sound))
            change(one)
            self.assertNotEqual(json.dumps(one), json.dumps(sound), name)
            with self.assertRaises(study.StudyStop, msg=name) as found:
                record.check_record(one, 0)
            self.assertEqual((found.exception.reason, found.exception.index), ("a pair record is inconsistent", 0))


class Resumption(Folders):
    def test_interrupted_and_resumed(self):
        out, real = self.folder("out"), record.compute_pair

        def interrupted(index, seed, **arguments):
            if index == 1:
                raise KeyboardInterrupt
            return real(index, seed, **arguments)

        with mock.patch.object(record, "compute_pair", interrupted):
            self.assertIn("interrupted", self.command(4, "rehearse", "--out", out))
        self.assertEqual(sorted(p.name for p in (out / "kayit").iterdir()), ["cift_0000.json"])
        self.assertIn("2 pair records are missing, the first is 1", self.command(2, "merge", "--out", out))
        self.assertFalse((out / "RESULT.json").exists() or (out / "DURDU.json").exists())
        (out / RECORDS[1]).write_bytes(b'{"half a rec')  # a file that is not whole is computed again
        (out / "kayit" / "cift_0002.json.77.yazim").write_bytes(b"half")
        self.command(0, "part", "--out", out, "--pairs", "0:2")
        self.command(0, "part", "--out", out, "--pairs", f"0:{N}")
        self.command(0, "merge", "--out", out)
        self.same(FIRST, out)
        self.command(0, "merge", "--out", out)  # again: the same result files

    def test_a_record_is_never_written_over(self):
        out = self.copy_of_first()
        before = (out / RECORDS[0]).stat().st_mtime_ns
        with mock.patch.object(record, "compute_pair", side_effect=AssertionError("computed again")):
            self.command(0, "part", "--out", out, "--pairs", f"0:{N}")
        self.assertEqual((out / RECORDS[0]).stat().st_mtime_ns, before)

    def test_a_result_file_with_another_content(self):
        out = self.copy_of_first()
        (out / "REPORT.txt").write_bytes(b"other\n")
        self.assertIn("another content", self.command(2, "merge", "--out", out))

    def test_the_range(self):
        for pairs in ("0:0", f"0:{N + 1}", "2:1"):
            self.assertIn("a range lies within", self.command(2, "part", "--out", FIRST, "--pairs", pairs))


class Repetition(Folders):
    def test_whole(self):
        new = self.folder("new")
        self.command(0, "repeat", "--out", FIRST, "--new", new)
        self.same(FIRST, new)
        self.assertIn("holds a result already", self.command(2, "repeat", "--out", FIRST, "--new", new))

    def test_in_parts(self):
        new = self.folder("new")
        with mock.patch.object(record, "compute_pair", side_effect=AssertionError("computed")):
            self.command(0, "repeat", "--out", FIRST, "--new", new, "--prepare-only")
            self.command(0, "repeat", "--out", FIRST, "--new", new, "--prepare-only")
        self.assertEqual(sorted(p.name for p in new.iterdir()), ["PLAN.json", "REPETITION.json", "kayit", "sure"])
        self.command(0, "part", "--out", new, "--pairs", f"1:{N}")
        self.command(0, "part", "--out", new, "--pairs", "0:1")
        with mock.patch.object(record, "compute_pair", side_effect=AssertionError("computed again")):
            self.command(0, "repeat", "--out", FIRST, "--new", new)
        self.same(FIRST, new)

    def test_merge_refuses_a_repetition(self):
        new = self.folder("new")
        self.command(0, "repeat", "--out", FIRST, "--new", new, "--prepare-only")
        self.assertNotIn(schedule.REHEARSAL_SALT.encode(), (new / "REPETITION.json").read_bytes())
        self.command(0, "part", "--out", new, "--pairs", f"0:{N}")
        self.assertIn("call `repeat`", self.command(2, "merge", "--out", new))
        self.assertFalse((new / "RESULT.json").exists())
        self.command(0, "repeat", "--out", FIRST, "--new", new)
        self.same(FIRST, new)
        self.assertIn("call `repeat`", self.command(2, "merge", "--out", new))
        whole = self.folder("whole")  # a repetition in one call, interrupted
        with mock.patch.object(record, "compute_pair", side_effect=KeyboardInterrupt):
            self.command(4, "repeat", "--out", FIRST, "--new", whole)
        self.command(0, "part", "--out", whole, "--pairs", f"0:{N}")
        self.assertIn("call `repeat`", self.command(2, "merge", "--out", whole))

    def test_a_difference_is_seen(self):
        first = self.copy_of_first()
        one = read(first, 1)
        digest = one["tables_sha256"]["B"]["reports.jsonl" if "reports.jsonl" in one["tables_sha256"]["B"]
                                         else sorted(one["tables_sha256"]["B"])[0]]
        data = (first / RECORDS[1]).read_bytes()
        other = ("0" if digest[0] != "0" else "1") + digest[1:]
        (first / RECORDS[1]).write_bytes(data.replace(digest.encode(), other.encode()))  # one byte, a sound record
        new = self.folder("new")
        printed = self.command(1, "repeat", "--out", first, "--new", new)
        self.assertIn("differs:", printed)
        self.assertIn("cift_0001.json", printed)
        self.assertFalse((new / "RESULT.json").exists())

    def test_what_cannot_be_repeated(self):
        self.assertIn("outside the first", self.command(2, "repeat", "--out", FIRST, "--new", FIRST / "inside"))
        empty = self.folder("empty")
        self.command(0, "repeat", "--out", FIRST, "--new", empty, "--prepare-only")
        self.assertIn("no result to repeat", self.command(2, "repeat", "--out", empty, "--new", self.folder("x")))
        self.assertIn("not a repetition", self.command(2, "repeat", "--out", FIRST, "--new", ROOT / "code"))


class Refusals(Folders):
    def test_a_changed_byte_in_a_record_stops(self):
        out = self.copy_of_first()
        value = read(out, 1)["G"]["s13"]
        data = (out / RECORDS[1]).read_bytes()
        digit = value[-1]
        wrong = value[:-1] + ("7" if digit != "7" else "3")
        (out / RECORDS[1]).write_bytes(data.replace(f'"s13": "{value}"'.encode(), f'"s13": "{wrong}"'.encode(), 1))
        (out / "RESULT.json").unlink()
        self.assertIn("stopped:", self.command(3, "merge", "--out", out))
        self.assert_stopped(out, "a pair record is inconsistent")
        self.assertFalse((out / "RESULT.json").exists())

    def assert_stopped(self, out, reason: str):
        self.assertEqual(json.loads((out / "DURDU.json").read_bytes())["reason"], reason)
        for argv in (("part", "--out", out, "--pairs", "0:1"), ("merge", "--out", out),
                     ("repeat", "--out", out, "--new", self.folder("after"))):
            self.assertIn("the run has stopped", self.command(2, *argv))
        self.assertIn("exists already", self.command(2, "rehearse", "--out", out))

    def test_a_missing_record(self):
        out = self.copy_of_first()
        (out / RECORDS[2]).unlink()
        (out / "RESULT.json").unlink()
        self.assertIn("1 pair records are missing, the first is 2", self.command(2, "merge", "--out", out))
        self.assertFalse((out / "RESULT.json").exists() or (out / "DURDU.json").exists())

    def test_a_doubled_record_stops(self):
        out = self.copy_of_first()
        shutil.copyfile(out / RECORDS[1], out / "kayit" / "cift_0009.json")
        self.command(3, "merge", "--out", out)
        self.assert_stopped(out, "a pair record is doubled")

    def test_a_foreign_or_unreadable_record(self):
        for key, value in (("plan_sha256", "0" * 64), ("seed", "1"), ("index", 2), ("mod", "study")):
            out = self.copy_of_first(key)
            (out / RECORDS[1]).write_bytes(study.to_bytes({**read(out, 1), key: value}))
            found = self.command(2, "merge", "--out", out)
            self.assertIn("not a record of this run", found, key)
            self.assertIn("not a record of this run", self.command(2, "part", "--out", out, "--pairs", "1:2"), key)
        out = self.copy_of_first("unreadable")
        (out / "kayit" / "other").write_bytes(b"\x00")
        self.assertIn("unreadable record file", self.command(2, "merge", "--out", out))

    def test_a_changed_plan(self):
        plan = json.loads((FIRST / "PLAN.json").read_bytes())
        other = "ab" * 32
        for name, data, expected in (
                ("seeds", {**plan, "seeds": plan["seeds"][::-1]}, "differs from the one of this run in: seeds"),
                ("field", {**plan, "more": 1}, "differs from the one of this run in: more"),
                ("salt", {**plan, "salt": other}, "a rehearsal has the invented core and salt"),
                ("mode", {**plan, "mod": "other"}, "the plan is malformed"),
                ("form", plan, "its written form")):
            out = self.copy_of_first(name)
            text = json.dumps(data).encode() if name == "form" else study.to_bytes(data)
            (out / "PLAN.json").write_bytes(text)
            printed = self.command(2, "merge", "--out", out)
            self.assertIn(expected, printed, name)
            self.assertNotIn(other, printed)

    def test_a_changed_file_of_the_code_or_another_version(self):
        out = self.copy_of_first()
        target = manifest.V08 / "claims" / "tables.py"
        with changed(target, target.read_bytes() + b"# more\n"):
            self.assertIn("the code differs from that of the plan: v08/claims/tables.py",
                          self.command(2, "merge", "--out", out))
        with changed(manifest.V08 / "one_more.py", b""):
            self.assertIn("v08/one_more.py", self.command(2, "merge", "--out", out))
        frozen = manifest.frozen_hashes()
        with mock.patch.object(manifest, "frozen_hashes", lambda: {**frozen, "tesaron/atoms.py": "0" * 64}):
            self.assertIn("tesaron/atoms.py", self.command(2, "merge", "--out", out))
        with mock.patch.object(manifest.kosu, "versions", lambda: {"python": "3.14.2", "numpy": "9"}):
            self.assertIn("the run needs Python 3.14.2 and NumPy 2.4.1", self.command(2, "merge", "--out", out))

    def test_the_command_line_and_an_unexpected_error_show_nothing(self):
        for argv in (("rehearse", "--out", "x", schedule.REHEARSAL_SALT), (schedule.REHEARSAL_SALT,),
                     ("part", "--out", "x", "--pairs", schedule.REHEARSAL_SALT)):
            self.assertIn("not understood", self.command(2, *argv))
        with mock.patch.object(driver, "Run", side_effect=ValueError(schedule.REHEARSAL_SALT)):
            self.assertEqual(self.command(4, "merge", "--out", FIRST).strip(), "error: ValueError")
        with mock.patch.object(driver, "_plan", side_effect=KeyError(schedule.REHEARSAL_SALT)):
            self.assertEqual(self.command(4, "rehearse", "--out", self.folder("error")).strip(), "error: KeyError")


class Apart(Folders):
    def prepared(self):
        out = self.copy_of_first()
        for name in (*RECORDS, "RESULT.json", "REPORT.txt", "LISTING.json"):
            (out / name).unlink()
        return out

    def test_the_process_receives_the_system_input_of_A_alone(self):
        patch(self, learn_process, "learn_separately", REAL_APART)
        out, real, seen = self.prepared(), subprocess.run, []

        def spy(command, **arguments):
            seen.append((command, arguments))
            return real(command, **arguments)

        with mock.patch.object(learn_process.subprocess, "run", spy):
            self.command(0, "part", "--out", out, "--pairs", "0:2")
        self.assertEqual(len(seen), 2)
        for index, (command, arguments) in enumerate(seen):
            made = made_pair(index)
            self.assertEqual(command, learn_process.command())
            self.assertEqual(command[1:], ["-B", "-m", "studyrun.learn_process"])
            sent = arguments["input"]
            self.assertEqual(sorted(json.loads(sent)),
                             ["features", "prototypes_quarters", "reports", "rules", "sigma_quarters"])
            self.assertTrue(sent == frozen_process.dumps(made.A.system_input))
            self.assertTrue(sent != frozen_process.dumps(made.B.system_input))
            self.assertNotIn(schedule.REHEARSAL_SALT, sent + " ".join(command) + repr(arguments["env"]))
            self.assertNotIn(read(FIRST, index)["seed"], sent)

    def test_the_process_learns_the_same(self):
        patch(self, learn_process, "learn_separately", REAL_APART)
        system_input = made_pair(0).A.system_input
        here = learn_process.learn_all(system_input)
        self.assertEqual(tuple(here), ("s12", "s13", "s14"))
        self.assertEqual(learn_process.learn_separately(system_input), here)
        for name, (degrees, steps, at_limit) in here.items():
            self.assertEqual(degrees, {s: F(v) for s, v in read(FIRST, 0)["degrees"][name].items()}, name)
        self.assertEqual(here["s14"][1:], (read(FIRST, 0)["steps"], read(FIRST, 0)["at_limit"]))

    def test_a_different_answer_stops(self):
        real = learn_process.learn_separately

        def other_degree(found):
            degrees = found["s12"][0]
            degrees[sorted(degrees)[0]] += F(1, 10 ** 9)

        for name, change in (("degrees", other_degree),
                             ("steps", lambda found: found.update(s14=(found["s14"][0], found["s14"][1] + 1,
                                                                       found["s14"][2]))),
                             ("limit", lambda found: found.update(s14=(*found["s14"][:2], True)))):
            def answer(system_input, change=change):
                found = real(system_input)
                change(found)
                return found

            out = self.prepared_as(name)
            with mock.patch.object(learn_process, "learn_separately", answer):
                self.command(3, "part", "--out", out, "--pairs", "0:2")
            stop = json.loads((out / "DURDU.json").read_bytes())
            self.assertEqual((stop["reason"], stop["pair"], stop["step"]),
                             ("the degrees of the separate process differ", 0, "learning"), name)
            self.assertEqual(list((out / "kayit").iterdir()), [], name)
            self.assertIn("the run has stopped", self.command(2, "part", "--out", out, "--pairs", "0:1"))

    def prepared_as(self, name: str):
        out = self.copy_of_first(name)
        for one in (*RECORDS, "RESULT.json", "REPORT.txt", "LISTING.json"):
            (out / one).unlink()
        return out

    def test_the_evaluation_must_use_the_degrees_learned_apart(self):
        out, result = self.prepared(), EVALUATIONS[1]  # the result of another pair
        with mock.patch.object(values, "evaluate", lambda made, **arguments: result):
            self.command(3, "part", "--out", out, "--pairs", "0:1")
        stop = json.loads((out / "DURDU.json").read_bytes())
        self.assertEqual((stop["reason"], stop["step"]), ("the degrees of the separate process differ", "evaluation"))

    def test_tables_that_differ_stop(self):
        out, real = self.prepared(), generator.n1_tables
        with mock.patch.object(generator, "n1_tables", lambda seed, *rest: real(seed + 1, *rest)):
            self.command(3, "part", "--out", out, "--pairs", "0:1")
        self.assertEqual(json.loads((out / "DURDU.json").read_bytes())["reason"],
                         "the tables of the two generators differ")

    def test_a_failure_of_a_step_keeps_no_message(self):
        out = self.prepared()
        with mock.patch.object(values, "evaluate", side_effect=ZeroDivisionError("0.123456")):
            printed = self.command(3, "part", "--out", out, "--pairs", "0:1")
        data = (out / "DURDU.json").read_text(encoding="utf-8")
        self.assertNotIn("0.123456", data + printed)
        self.assertEqual(json.loads(data)["error"], "ZeroDivisionError")


MESSAGE = "0.123456789"  # stands for a value in the message of an error
CHILD = "from studyrun import learn_process as m\n"


def on_call(error):
    """A stand-in that raises `error`."""
    def call(*args, **kwargs):
        raise error
    return call


def child(code: str):
    """A stand-in for `learn_process.command`: a real process that runs `code`."""
    return mock.patch.object(learn_process, "command", lambda: [sys.executable, "-B", "-c", code])


class Shortage(Folders):
    """A lack of memory interrupts; it does not stop. Afterwards the same call completes the run."""

    def two_missing(self, name: str = "out"):
        out = self.copy_of_first(name)
        for one in (*RECORDS[1:], "RESULT.json", "REPORT.txt", "LISTING.json"):
            (out / one).unlink()
        return out

    def interrupted(self, out, what: str, *patchers):
        """`part` with the stand-ins ends at pair 1 with `what` and nothing else, and then completes without them."""
        for patcher in patchers:
            patcher.start()
        try:
            printed = self.command(4, "part", "--out", out, "--pairs", f"0:{N}")
        finally:
            for patcher in reversed(patchers):
                patcher.stop()
        self.assertEqual(printed, f"1/{N}\ninterrupted: {what} at pair 1\n")
        self.assertEqual(sorted(p.name for p in (out / "kayit").iterdir()), ["cift_0000.json"])
        self.assertFalse((out / "DURDU.json").exists())
        self.command(0, "part", "--out", out, "--pairs", f"0:{N}")
        self.command(0, "merge", "--out", out)
        self.same(FIRST, out)

    def test_in_generation(self):
        self.interrupted(self.two_missing(), "out of memory",
                         mock.patch.object(record, "_generate", on_call(MemoryError(MESSAGE))))

    def test_in_the_learning_of_the_main_process(self):
        self.interrupted(self.two_missing(), "out of memory",
                         mock.patch.object(learn_process, "learn_all", on_call(MemoryError(MESSAGE))))

    def test_in_the_evaluation(self):
        def too_large(*args, **kwargs):
            np.empty(2 ** 55)  # NumPy's own error, a kind of MemoryError

        self.interrupted(self.two_missing(), "out of memory", mock.patch.object(values, "evaluate", REAL_EVALUATE),
                         mock.patch.object(pairs, "evaluate_given_many", too_large))

    def test_in_the_separate_process(self):
        for name, code in (
                ("learning", CHILD + f"def f(x): raise MemoryError('{MESSAGE}')\nm.learn_all = f\nm.main()"),
                ("loading", "import sys\nclass F:\n def find_spec(self, name, path=None, target=None):\n"
                            "  if name == 'counting.learn': raise MemoryError\nsys.meta_path.insert(0, F())\n"
                            + CHILD + "m.main()")):
            self.interrupted(self.two_missing(name), "out of memory",
                             mock.patch.object(learn_process, "learn_separately", REAL_APART), child(code))

    def test_while_the_parent_takes_the_answer(self):
        self.interrupted(self.two_missing(), "out of memory",
                         mock.patch.object(learn_process, "learn_separately", on_call(MemoryError(MESSAGE))))

    def test_outside_the_steps(self):
        real = study.to_bytes

        def no_record(data):
            if "eligible" in data:
                raise MemoryError(MESSAGE)
            return real(data)

        self.interrupted(self.two_missing(), "out of memory", mock.patch.object(study, "to_bytes", no_record))

    def test_a_process_that_cannot_be_started(self):
        self.interrupted(self.two_missing(), "the learning process could not be started",
                         mock.patch.object(learn_process, "learn_separately", REAL_APART),
                         mock.patch.object(learn_process.subprocess, "run", on_call(OSError(12, MESSAGE))))

    def test_another_failure_of_the_process_stops(self):
        out = self.two_missing()
        with mock.patch.object(learn_process, "learn_separately", REAL_APART), \
                child(CHILD + "def f(x): raise ValueError\nm.learn_all = f\nm.main()"):
            self.command(3, "part", "--out", out, "--pairs", f"0:{N}")
        stop = json.loads((out / "DURDU.json").read_bytes())
        self.assertEqual((stop["step"], stop["error"]), ("learning", "RuntimeError"))

    def test_in_the_check_of_a_record(self):
        out = self.copy_of_first()
        (out / "RESULT.json").unlink()
        with mock.patch.object(record, "_values_agree", on_call(MemoryError(MESSAGE))):
            self.assertEqual(self.command(4, "part", "--out", out, "--pairs", f"0:{N}"),
                             "interrupted: out of memory at pair 0\n")
            self.assertEqual(self.command(4, "merge", "--out", out), "interrupted: out of memory\n")
        self.assertFalse((out / "RESULT.json").exists() or (out / "DURDU.json").exists())
        self.command(0, "merge", "--out", out)
        self.same(FIRST, out)

    def test_in_the_checks_of_the_folder(self):
        with mock.patch.object(manifest, "code_hashes", on_call(MemoryError(MESSAGE))):
            self.assertEqual(self.command(4, "merge", "--out", FIRST), "interrupted: out of memory\n")

    def test_the_evaluation_passes_it_on_bare(self):
        for target in ("_degrees", "_compute"):
            with mock.patch.object(values, target, on_call(MemoryError(MESSAGE))):
                with self.assertRaises(MemoryError) as found:
                    REAL_EVALUATE(example_pair(), ways="fast", direct_mean=False)
            error = found.exception
            self.assertEqual((type(error), error.args, error.__context__, error.__cause__),
                             (MemoryError, (), None, None), target)
            frames, trace = [], error.__traceback__
            while trace is not None:
                frames.append(trace.tb_frame.f_code.co_name)
                trace = trace.tb_next
            self.assertNotIn("call", frames, target)  # the frame that raised is gone


class Nested(unittest.TestCase):
    """`claims.values._withholding` around itself, as the gate uses it."""

    def twice(self, error):
        with self.assertRaises(Exception) as found:
            values._withholding(lambda: values._withholding(on_call(error)))
        out = found.exception
        self.assertEqual((out.__context__, out.__cause__), (None, None))
        return out

    def test_the_first_type_is_named_and_its_text_is_not(self):
        out = self.twice(ValueError(MESSAGE))
        self.assertIs(type(out), values.EvaluationFailed)
        self.assertEqual(str(out), "the evaluation failed (ValueError); its message is withheld")

    def test_a_lack_of_memory_stays_one(self):
        out = self.twice(MemoryError(MESSAGE))
        self.assertEqual((type(out), out.args), (MemoryError, ()))


class Ways(Folders):
    def test_both_ways_and_the_first_fifty(self):
        self.assertEqual(DEFAULTS, (1000, 50, 50))
        patch(self, record, "DIRECT_MEAN_PAIRS", 50)
        patch(self, record, "GENERAL_S12_PAIRS", 50)
        with mock.patch.object(values, "evaluate") as spy:
            for index in (0, 49, 50, 999):
                record._evaluate("a pair", index)
        self.assertEqual([c.kwargs for c in spy.call_args_list],
                         [{"ways": "both", "direct_mean": first, "general_s12": first}
                          for first in (True, True, False, False)])

    def test_the_study_generates_by_the_frozen_functions(self):
        with mock.patch.object(study, "_generate", return_value="made") as made:
            self.assertEqual(record._generate(5, False), "made")
        made.assert_called_once_with(5, False)
        with mock.patch.object(study, "_admit", return_value="taken") as admit:
            self.assertEqual(record._admit("made", 5, False), "taken")
        admit.assert_called_once_with("made", 5, False)
        with mock.patch.object(study, "_second_tables", return_value={}) as second, \
                mock.patch.object(study, "_first_tables", return_value={}):
            self.assertEqual(record._check_tables("made", 5, False, 0), {})
        second.assert_called_once_with(5, False)

    def test_an_ineligible_pair(self):
        pair = ineligible_pair()
        patch(self, record, "_generate", lambda seed, rehearsal: pair)
        patch(self, record, "_admit", lambda made, seed, rehearsal: made)
        patch(self, record, "_check_tables",
              lambda *a: {w: {name: "0" * 64 for name in generator.TABLES} for w in "AB"})
        content, seconds = record.compute_pair(0, 1, rehearsal=True)
        self.assertEqual(sorted(content), ["counts", "eligible", "index", "seed", "tables_sha256"])
        self.assertFalse(content["eligible"])
        self.assertIn("eligibility", seconds)
        header = {key: read(FIRST, 0)[key] for key in ("mod", "plan_sha256", "core_sha256", "code_sha256")}
        one = json.loads(json.dumps({**header, **content}))
        record.check_record(one, 0)
        back = record.rebuild(one)
        self.assertEqual((back.eligible, back.arms), (False, None))
        self.assertEqual(dict(back.counts)["D"], tuple(content["counts"]["D"]))
        self.assertEqual(tables.build([back])["dropped"], 1)
        with self.assertRaises(study.StudyStop):
            record.check_record({**one, "C2": "0"}, 0)
        with mock.patch.object(study, "_check_ineligible",
                               side_effect=study.StudyStop("two ways of computing differ", 0, "eligibility")):
            with self.assertRaisesRegex(study.StudyStop, "two ways"):
                record.compute_pair(0, 1, rehearsal=True)


@slow
class Slow(unittest.TestCase):
    def test_six_pairs_with_every_way_twice(self):
        folder = temporary(self.addCleanup)
        for patcher in small(6, direct=50, general=50):
            patcher.start()
            self.addCleanup(patcher.stop)
        patch(self, values, "evaluate", REAL_EVALUATE)  # no memory: the repetition computes everything again
        patch(self, learn_process, "learn_separately", REAL_APART)
        first, second = folder / "first", folder / "second"
        code, out, err = call(run_study.main, "rehearse", "--out", first)
        self.assertEqual(code, 0, err)
        code, out, err = call(run_study.main, "repeat", "--out", first, "--new", second)
        self.assertEqual(code, 0, out + err)
        for name in ("PLAN.json", "RESULT.json", "REPORT.txt",
                     *(f"kayit/cift_{i:04d}.json" for i in range(6))):
            self.assertTrue((first / name).read_bytes() == (second / name).read_bytes(), name)
