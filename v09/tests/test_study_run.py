"""The whole path on rehearsal pairs with a small N: the records, the results, resumption and repetition, and the check
of a record against itself. In the usual suite the pairs are evaluated quickly (`study_common.quick_evaluate`); with
TESARON_SLOW=1 the last class rehearses them again with every way and a new process for every pair."""

from __future__ import annotations

import hashlib
import json
import shutil
import unittest
from fractions import Fraction
from unittest import mock

from study_common import (NAMESPACE, PREFIX, REAL_APART, REAL_EVALUATE, SLOW, V09, call, changed, copy_code, forbidden,
                          json_of, learned_apart, patch, quick_evaluate, slow, small, temporary)
from study_values import check_values

import finding_common

import run_study
from course import driver, learn_process, manifest, record, schedule
from course.text import decode, encode
from finding import report, tables, values
from second import generator
from worlds import spec3

from evaluation import study

F = Fraction
N = 4
NORMAL_SEED = 5
RECORDS = tuple(f"kayit/cift_{i:04d}.json" for i in range(N))
SAME = ("PLAN.json", "RESULT.json", "REPORT.txt", *RECORDS)
DEFAULTS = (schedule.N, record.DIRECT_MEAN_PAIRS)
ROOT = None  # the temporary folder of the module
FIRST = None  # the folder of the first rehearsal
PRINTED = None  # what it printed
EVALUATIONS = None  # its results in pair order
NORMAL = None  # the record content of a pair of unequally reliable sources


def _normal_record() -> dict:
    """A record as of the study of a pair of "v09-code7/", whose sources are not equally reliable."""
    def generate(seed, rehearsal):
        return spec3.generate_pair(seed, NAMESPACE, PREFIX)

    def second_tables(seed, rehearsal):
        return generator.tables(seed, NAMESPACE, PREFIX)

    with mock.patch.object(record, "_generate", generate), mock.patch.object(record, "_second_tables", second_tables):
        content, _ = record.compute_pair(0, NORMAL_SEED, rehearsal=False)
    return {"mod": "study", "plan_sha256": "0" * 64, "core_sha256": "0" * 64, "code_sha256": "0" * 64, **content}


def setUpModule():
    """A rehearsal of N pairs and one record of a normal pair. The code that is listed is a copy of v09, so that a test
    may change a file of it."""
    global ROOT, FIRST, PRINTED, EVALUATIONS, NORMAL
    ROOT = temporary(unittest.addModuleCleanup)
    results = []

    def noted(made, **arguments):
        result = quick_evaluate(made, **arguments)
        results.append(result)
        return result

    for patcher in (*forbidden(), *small(N, direct=1), mock.patch.object(manifest, "V09", copy_code(ROOT / "code")),
                    mock.patch.object(values, "evaluate", quick_evaluate),
                    mock.patch.object(learn_process, "learn_separately", learned_apart)):
        patcher.start()
        unittest.addModuleCleanup(patcher.stop)
    FIRST = ROOT / "first"
    with mock.patch.object(values, "evaluate", noted):
        code, out, err = call(run_study.main, "rehearse", "--out", FIRST)
    if code != 0:
        raise AssertionError(f"the rehearsal ended with {code}: {err}")
    PRINTED, EVALUATIONS = out + err, results
    NORMAL = _normal_record()


def read(folder, index: int) -> dict:
    return json_of(folder / RECORDS[index])


def made_pair(index: int):
    """Pair `index` of the rehearsal, made here from its record's seed."""
    return spec3.generate_pair(int(read(FIRST, index)["seed"]), "diagnostic", "v09-rehearsal/", (775,) * 8)


def copy_of(value):
    return json.loads(json.dumps(value))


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
    def test_the_default_sizes(self):
        self.assertEqual(DEFAULTS, (1000, 50))

    def test_the_plan(self):
        plan = json_of(FIRST / "PLAN.json")
        self.assertEqual(sorted(plan), ["J", "N", "code_sha256", "core_sha256", "frozen_sha256", "g", "mod", "salt",
                                        "seeds", "versions"])
        self.assertEqual((plan["mod"], plan["N"], plan["g"], plan["J"]), ("rehearsal", N, 2, 40))
        self.assertEqual([int(s) for s in plan["seeds"]],
                         list(schedule.pair_seeds(schedule.REHEARSAL_CORE, schedule.REHEARSAL_SALT, N)))
        names = plan["code_sha256"]
        self.assertTrue(all(name.startswith(("v07/", "v08/", "v09/")) for name in names))
        for name in ("v09/run_study.py", "v09/tests/study_common.py", "v09/finding/texts.json",
                     "v09/second/generator.py", "v07/evaluation/texts.json", "v07/araclar/kosu.py",
                     "v07/araclar/kapi.py", "v08/claims/values.py", "v08/studyrun/schedule.py", "v08/find_copies.py"):
            self.assertIn(name, names)
        self.assertFalse(any(name.startswith("v07/second/") for name in names))
        text = (FIRST / "PLAN.json").read_text(encoding="utf-8")
        for place in (str(ROOT), str(V09), str(manifest.REPOSITORY)):
            self.assertNotIn(json.dumps(place)[1:-1], text)

    def test_the_result_files(self):
        result = json_of(FIRST / "RESULT.json")
        plan = json_of(FIRST / "PLAN.json")
        self.assertEqual(result["plan_sha256"], hashlib.sha256((FIRST / "PLAN.json").read_bytes()).hexdigest())
        self.assertEqual(result["plan"], {k: v for k, v in plan.items() if k not in ("salt", "seeds")})
        self.assertEqual(result["pairs"], [read(FIRST, i) for i in range(N)])
        self.assertIsNone(result["verdict"])  # N lies outside the table of critical values
        self.assertEqual(result["n1_delta"], {"mean": "1/1000", "se": 0.0001, "n": 12345, "made_up": True})
        lines = (FIRST / "REPORT.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[:2] + lines[-1:], [driver.REHEARSAL_FIRST, driver.REHEARSAL_N1, driver.REHEARSAL_LAST])
        listing = json_of(FIRST / "LISTING.json")["files"]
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

    def test_every_table_is_hashed(self):
        one, made = read(FIRST, 0), made_pair(0)
        hashes = {v: {W: {name: hashlib.sha256(data).hexdigest() for name, data in
                          spec3.public_tables(getattr(getattr(made, v), W)).items()} for W in ("A", "B")}
                  for v in ("on", "off")}
        hashes["private"] = {name: hashlib.sha256(data).hexdigest()
                             for name, data in spec3.private_tables(made).items()}
        self.assertEqual(one["tables_sha256"], hashes)
        self.assertEqual(sorted(hashes["on"]["A"]), sorted(record.PUBLIC_TABLES))


class Ways(Folders):
    def test_both_ways_and_the_first_fifty(self):
        seen = []

        def note(made, **arguments):
            seen.append(arguments)
            return "result"

        with mock.patch.object(values, "evaluate", note):
            for index in (0, 49, 50, 999):
                with mock.patch.object(record, "DIRECT_MEAN_PAIRS", DEFAULTS[1]):
                    self.assertEqual(record._evaluate("pair", index), "result")
        self.assertEqual(seen, [{"ways": "both", "direct_mean": d} for d in (True, True, False, False)])

    def test_an_ineligible_pair(self):
        made = finding_common.as_spec3_pair(finding_common.ineligible_pair())
        seen, real = [], study._check_ineligible

        def general(pair, counts, index):
            seen.append(pair)
            real(pair, counts, index)

        stand_ins = (mock.patch.object(record, "_generate", lambda seed, rehearsal: made),
                     mock.patch.object(record.check, "check_pair", lambda pair: None),
                     mock.patch.object(record, "_check_tables", lambda *arguments: {}))
        for patcher in stand_ins:
            patcher.start()
            self.addCleanup(patcher.stop)
        with mock.patch.object(study, "_check_ineligible", general):
            content, _ = record.compute_pair(0, 1, rehearsal=True)
        self.assertEqual(seen, [made.on, made.off])
        self.assertIs(content["eligible"], False)
        for version in ("on", "off"):
            self.assertEqual(sorted(content[version]), ["counts"])
            self.assertEqual(content[version]["counts"]["D"], [0, 0])

        def wrong(pair, counts, index):
            real(pair, {**counts, "OR": (counts["OR"][0] + 1, counts["OR"][1])}, index)

        with mock.patch.object(study, "_check_ineligible", wrong):
            with self.assertRaises(study.StudyStop) as found:
                record.compute_pair(0, 1, rehearsal=True)
        self.assertEqual((found.exception.reason, found.exception.step),
                         ("two ways of computing differ", "eligibility"))

    def test_the_record_of_an_ineligible_pair(self):
        one = copy_of(NORMAL)
        one["eligible"] = False
        for version in ("on", "off"):
            counts = one[version]["counts"]
            one[version] = {"counts": {**counts, "D": [counts["D"][0], 0]}}
        record.check_record(one, 0)
        result = record.rebuild(one)
        self.assertEqual((result.eligible, result.on.arms, result.off.eligible), (False, None, False))
        self.assertEqual(tables.build([result, record.rebuild(NORMAL)])["dropped"], 1)
        for version in ("on", "off"):
            broken = copy_of(one)
            broken[version]["counts"]["D"] = [1, 1]
            with self.assertRaises(study.StudyStop):
                record.check_record(broken, 0)


class Values(Folders):
    def test_every_value_against_an_independent_computation(self):
        for index in range(N if SLOW else 1):
            check_values(self, read(FIRST, index), made_pair(index))

    def test_every_value_of_a_pair_of_unequal_sources(self):
        self.assertGreater(len(set(NORMAL["on"]["degrees"]["own"].values())), 1)
        self.assertNotEqual(NORMAL["on"]["degrees"]["rho"], NORMAL["off"]["degrees"]["rho"])
        check_values(self, NORMAL, spec3.generate_pair(NORMAL_SEED, NAMESPACE, PREFIX))

    def test_a_value_is_read_back_as_it_was(self):
        for value in (F(3, 4), F(1), F(-7, 3), 0.75, 1.0, 1e-300, 0.1 + 0.2, None):
            back = decode(encode(value))
            self.assertEqual((type(back), back), (type(value), value))
        self.assertEqual(len(encode(0.1).split("e")[0].replace(".", "")), 17)
        for value in (True, "1/2"):
            with self.assertRaises(TypeError):
                encode(value)

    def test_report_and_tables_are_those_of_the_results(self):
        self.assertEqual(len(EVALUATIONS), N)
        rebuilt = [record.rebuild(read(FIRST, i)) for i in range(N)]
        for found, wanted in zip(rebuilt, EVALUATIONS):
            for version in ("on", "off"):
                one, other = getattr(found, version), getattr(wanted, version)
                for field in values.Version.__dataclass_fields__:
                    if field not in ("arms", "source_pairs"):
                        self.assertTrue(getattr(one, field) == getattr(other, field), field)
                for name in values.ARMS:
                    a, b = one.arms[name], other.arms[name]
                    self.assertTrue((dict(a.degrees), a.G, a.M, dict(a.delta))
                                    == (dict(b.degrees), b.G, b.M, dict(b.delta)), name)
                for a, b in zip(one.source_pairs, other.source_pairs, strict=True):
                    self.assertTrue((a.sources, a.m, a.h, a.weight, dict(a.others), a.copier, a.c)
                                    == (b.sources, b.m, b.h, b.weight, dict(b.others), b.copier, b.c))
        printed = report.report(**report.report_arguments(EVALUATIONS), n1_delta=driver.REHEARSAL_N1_DELTA)
        built = tables.build(EVALUATIONS)
        expected = (f"{driver.REHEARSAL_FIRST}\n{driver.REHEARSAL_N1}\n\n{printed}\n\n{tables.render(built)}\n\n"
                    f"{driver.REHEARSAL_LAST}\n").encode("utf-8")
        self.assertEqual((FIRST / "REPORT.txt").read_bytes(), expected)
        self.assertEqual(json_of(FIRST / "RESULT.json")["tables"], tables.as_json(built))

    def test_with_a_number_of_pairs_that_gives_a_verdict(self):
        n = 990
        records = [{**read(FIRST, i % N), "index": i} for i in range(n)]
        results = [EVALUATIONS[i % N] for i in range(n)]
        plan = {**json_of(FIRST / "PLAN.json"), "N": n, "mod": "study"}
        n1 = (F(-3, 10_000), 0.0001, 499_000)
        result, text = driver.outputs(plan, list(reversed(records)), n1)
        printed = report.report(**report.report_arguments(results), n1_delta=n1)
        self.assertEqual(text, f"{printed}\n\n{tables.render(tables.build(results))}\n".encode("utf-8"))
        data = json.loads(result)
        self.assertEqual(data["n1_delta"], {"mean": "-3/10000", "se": 0.0001, "n": 499_000, "made_up": False})
        found = data["verdict"]
        self.assertEqual(sorted(found), ["C2", "C4", "alpha", "holds", "intervals", "ratio_bounds"])
        self.assertEqual((found["C2"]["n"], found["alpha"]), (n, 0.04))
        self.assertEqual([p["index"] for p in data["pairs"]], list(range(n)))
        with self.assertRaisesRegex(driver.Refused, "do not agree"):
            driver.outputs(plan, records[:-1], n1)

    def test_the_verdict_values(self):
        made = finding_common.made_pairs()
        del made["dropped"]
        found = driver._verdict_values(made)
        self.assertIs(found["holds"], True)
        self.assertEqual(F(found["C4"]["mean"]), sum(made["c4"], F(0)) / len(made["c4"]))
        self.assertEqual(F(found["C2"]["mean"]), sum(made["c2"], F(0)) / len(made["c2"]))
        self.assertEqual(sorted(found["intervals"]),
                         ["c2", "c4", "c4_p", "delta_rho", "delta_s16f", "delta_s16f_minus_s14f",
                          "delta_s16f_minus_s14rf", "g_rho", "g_s16f", "g_s16f_minus_s14f", "g_s16f_minus_s14rf"])
        difference = [a - b for a, b in zip(made["g_s16f"], made["g_s14rf"])]
        self.assertEqual(F(found["intervals"]["g_s16f_minus_s14rf"]["mean"]), sum(difference, F(0)) / len(difference))
        self.assertEqual(found["ratio_bounds"]["G"]["status"], "value")


class Checks(Folders):
    """Every identity that the check of a record recomputes, broken once."""

    def test_the_records_of_the_run_are_sound(self):
        for i in range(N):
            record.check_record(read(FIRST, i), i)
        record.check_record(copy_of(NORMAL), 0)

    def test_each_identity(self):
        sound = copy_of(NORMAL)
        on = sound["on"]
        copiers = [e["copier"] for e in on["source_pairs"] if e["copier"]]
        others = [s for s in on["degrees"]["rho"] if s not in copiers]
        plus = lambda text: str(F(text) + F(1, 1000))  # noqa: E731

        def edit(*path, value=plus, version="on"):
            def change(one):
                one = one[version] if version else one
                for key in path[:-1]:
                    one = one[key]
                one[path[-1]] = value(one[path[-1]])
            return change

        def both(*changes):
            return lambda one: [change(one) for change in changes]

        def first_pair(key, value, copying=True):
            def change(one):  # in both versions, so that only the check of the pair itself can see it
                for version in ("on", "off"):
                    entry = next(e for e in one[version]["source_pairs"] if (e["copier"] is not None) is copying)
                    entry[key] = value(entry)
            return change

        def third_copier(one):
            for version in ("on", "off"):
                entry = next(e for e in one[version]["source_pairs"] if e["copier"] is None)
                entry["copier"], entry["c"] = entry["sources"][0], "0"

        def share_of_one_version(one):
            entry = next(e for e in one["off"]["source_pairs"] if e["copier"] is not None)
            entry["c"] = str(F(entry["c"]) / 2)
            one["off"]["copy_sum"] = str(sum(F(e["c"]) for e in one["off"]["source_pairs"] if e["c"] is not None))

        def copier_of_one_version(one):
            entry = next(e for e in one["off"]["source_pairs"] if e["copier"] is not None)
            entry["copier"] = next(s for s in entry["sources"] if s != entry["copier"])

        reversed_of = lambda d: {s: str(1 - F(v)) for s, v in d.items()}  # noqa: E731
        changes = {
            "a degree": edit("degrees", "s13", value=reversed_of),
            "an accuracy": edit("accuracies", value=reversed_of),
            "an accuracy of the other version": edit("accuracies", value=reversed_of, version="off"),
            "G": edit("G", "s17"), "G without copying": edit("G", "s16f", version="off"), "M": edit("M", "count"),
            **{f"delta {key}": edit("delta", "equal", key) for key in ("auc_or", "auc_d", "M", "mean_or", "mean_d",
                                                                      "mean_m", "delta_or", "delta_d", "Delta")},
            "M and its copy": both(edit("M", "s15"), edit("delta", "s15", "M")),
            "Delta and its part": both(edit("delta", "s14", "Delta"), edit("delta", "s14", "delta_or")),
            "method": edit("delta", "s16", "method", value=lambda m: "other"),
            **{f"delta_p {key}": edit("delta_p", "rho", key)
               for key in ("mean_or", "mean_d", "mean_m", "delta_or", "delta_d", "Delta")},
            "C2": edit("C2"), "C4": edit("C4"), "C4_P": edit("C4_P"),
            "C4_P without copying": edit("C4_P", version="off"),
            "rho of a copier": edit("degrees", "rho", copiers[0]),
            "rho of another source": edit("degrees", "rho", others[0]),
            "rho without copying": edit("degrees", "rho", copiers[0], version="off"),
            "the report count": edit("degrees", "count", others[0]),
            "the equal degrees": edit("degrees", "equal", value=lambda d: {s: encode(0.5) for s in d}),
            "a share": first_pair("c", lambda e: str(F(e["c"]) / 2)),
            "more agreements than atoms": first_pair("h", lambda e: 41),
            "no weight": first_pair("weight", lambda e: None),
            "a weight above 1": first_pair("weight", lambda e: "3/2"),
            "a weight of 0": first_pair("weight", lambda e: "0"),
            "other common atoms": first_pair("m", lambda e: 39),
            "a copier outside its pair": first_pair("copier", lambda e: others[0]
                                                   if others[0] not in e["sources"] else others[2]),
            "a share without a copier": first_pair("c", lambda e: "1/2", copying=False),
            "three copiers": third_copier,
            "the sum of the shares": both(edit("copy_sum"), edit("copy_sum", version="off")),
            "a share of one version": share_of_one_version,
            "another copier in one version": copier_of_one_version,
            "a source pair less": both(edit("source_pairs", value=lambda v: v[1:]),
                                       edit("source_pairs", value=lambda v: v[1:], version="off")),
            "a report count": edit("reports", value=lambda d: {**d, "s0": d["s0"] + 1}, version=None),
            "a source without reports": edit("reports", value=lambda d: dict(list(d.items())[1:]), version=None),
            "steps 0": edit("steps", "s16f", value=lambda s: 0),
            "steps beyond the limit": edit("steps", "s15", value=lambda s: 50_001),
            "steps as text": edit("steps", "s14", value=str),
            "steps of a count": edit("steps", "s13", value=lambda s: 1),
            "at the limit too early": edit("at_limit", "s16", value=lambda v: True),
            "at_limit as a number": edit("at_limit", "s17", value=int),
            "nine degrees below": edit("below_low", value=lambda v: 9),
            "no flag of the second way": edit("second_differs", value=lambda v: None),
            "a count": edit("counts", "D", value=lambda c: [c[0], 0]),
            "a part of the counts": edit("counts", value=lambda c: {k: v for k, v in c.items() if k != "ALL"}),
            "not eligible": edit("eligible", value=lambda v: False, version=None),
            "a hash": edit("tables_sha256", "on", "A", value=lambda d: {k: v[:-1] for k, v in d.items()},
                           version=None),
            "a table less": edit("tables_sha256", "private", version=None,
                                 value=lambda d: {k: v for k, v in d.items() if k != "A/own.tsv"}),
            "an arm less": edit("degrees", value=lambda d: {k: v for k, v in d.items() if k != "count"}),
            "a source less": edit("degrees", "count", value=lambda d: dict(list(d.items())[1:])),
            "a field of a version less": lambda one: one["off"].pop("C4_P"),
            "a field of a version more": lambda one: one["on"].update(K="0"),
            "a field less": lambda one: one.pop("reports"), "a field more": lambda one: one.update(K="0"),
            "no fraction": edit("C2", value=lambda v: 0),
            "a float for a fraction": edit("C4", value=lambda v: encode(float(F(v)))),
        }
        for name, change in changes.items():
            one = copy_of(sound)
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
        self.assertIn(f"{N - 1} pair records are missing, the first is 1", self.command(2, "merge", "--out", out))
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

    def test_a_difference_is_seen_and_stops_the_repetition(self):
        first = self.copy_of_first()
        digest = read(first, 1)["tables_sha256"]["on"]["B"]["reports"]
        data = (first / RECORDS[1]).read_bytes()
        other = ("0" if digest[0] != "0" else "1") + digest[1:]
        (first / RECORDS[1]).write_bytes(data.replace(digest.encode(), other.encode(), 1))  # one byte, a sound record
        new = self.folder("new")
        printed = self.command(1, "repeat", "--out", first, "--new", new)
        self.assertIn("differs:", printed)
        self.assertIn("cift_0001.json", printed)
        self.assertFalse((new / "RESULT.json").exists())
        self.assertEqual(json_of(new / "DURDU.json")["reason"],
                         "the repetition differs from the first computation")
        self.assertTrue((new / "DURDU.txt").is_file())
        self.assertIn("the run has stopped", self.command(2, "repeat", "--out", first, "--new", new))
        self.assertFalse((first / "DURDU.json").exists())

    def test_what_cannot_be_repeated(self):
        self.assertIn("outside the first", self.command(2, "repeat", "--out", FIRST, "--new", FIRST / "inside"))
        empty = self.folder("empty")
        self.command(0, "repeat", "--out", FIRST, "--new", empty, "--prepare-only")
        self.assertIn("no result to repeat", self.command(2, "repeat", "--out", empty, "--new", self.folder("x")))
        self.assertIn("not a repetition", self.command(2, "repeat", "--out", FIRST, "--new", ROOT / "code"))


class Refusals(Folders):
    def test_a_changed_byte_in_a_record_stops(self):
        out = self.copy_of_first()
        value = read(out, 1)["on"]["G"]["s13"]
        data = (out / RECORDS[1]).read_bytes()
        wrong = value[:-1] + ("7" if value[-1] != "7" else "3")
        self.assertIn(f'"s13": "{value}"'.encode(), data)
        (out / RECORDS[1]).write_bytes(data.replace(f'"s13": "{value}"'.encode(), f'"s13": "{wrong}"'.encode(), 1))
        (out / "RESULT.json").unlink()
        self.assertIn("stopped:", self.command(3, "merge", "--out", out))
        self.assert_stopped(out, "a pair record is inconsistent")
        self.assertFalse((out / "RESULT.json").exists())

    def assert_stopped(self, out, reason: str):
        self.assertEqual(json_of(out / "DURDU.json")["reason"], reason)
        text = (out / "DURDU.txt").read_text(encoding="utf-8")
        self.assertEqual(text, f"{driver.REHEARSAL_FIRST}\n\n{report.stopped(reason)}\n\n{driver.REHEARSAL_LAST}\n")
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
        plan = json_of(FIRST / "PLAN.json")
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
        target = manifest.V09 / "finding" / "tables.py"
        with changed(target, target.read_bytes() + b"# more\n"):
            self.assertIn("the code differs from that of the plan: v09/finding/tables.py",
                          self.command(2, "merge", "--out", out))
        with changed(manifest.V09 / "one_more.py", b""):
            self.assertIn("v09/one_more.py", self.command(2, "merge", "--out", out))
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


@slow
class Slow(Folders):
    def test_the_whole_path_with_every_way(self):
        patch(self, values, "evaluate", REAL_EVALUATE)
        patch(self, learn_process, "learn_separately", REAL_APART)
        out = self.folder("slow")
        self.command(0, "rehearse", "--out", out)
        self.assertTrue((out / "PLAN.json").read_bytes() == (FIRST / "PLAN.json").read_bytes())
        for index in range(N):
            one, quick = read(out, index), read(FIRST, index)
            for version in ("on", "off"):
                differs = one[version].pop("second_differs")
                self.assertIs(type(differs), bool)
                del quick[version]["second_differs"]
            self.assertTrue(one == quick, index)


if __name__ == "__main__":
    unittest.main()
