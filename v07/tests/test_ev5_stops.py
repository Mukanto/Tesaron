"""Task test 4: the stops. Each is made by patching one thing; the run then holds `DURDU.json` without a value and refuses
every further command."""

from __future__ import annotations

import contextlib
import json
import shutil
import unittest
from types import SimpleNamespace
from unittest import mock

from araclar import kosu
from worldgen import verify

from evaluation import arms, learn_process, pair as pairs, scoring, study
from tests import test_ev5_common as common

MARKER = "0.918273645"


def raising(error):
    def fail(*_args, **_kwargs):
        raise error

    return fail


def unusable_a():
    return mock.patch.object(study, "as_adapted", lambda _: SimpleNamespace(fit=SimpleNamespace(usable=False)))


def unusable_b():
    original = pairs._adapted

    def adapted(system_input, name):
        if name == "B":
            raise pairs.UnusableFit("the class fit of B is not usable")
        return original(system_input, name)

    return mock.patch.object(pairs, "_adapted", adapted)


def other_scores():
    return mock.patch.object(scoring, "general", lambda *_: {})


def refused_admission():
    return mock.patch.object(verify, "verify_normal_pair", raising(verify.AdmissionError([f"A: {MARKER}"])))


def other_tables():
    return mock.patch.object(study, "_second_tables", lambda *_: {"A": {}, "B": {}})


def other_child_degrees():
    original = learn_process.learn_separately

    def learn(system_input_A, **kwargs):
        out = original(system_input_A, **kwargs)
        return {**out, "rules": arms.Degrees({s: d / 2 for s, d in out["rules"].values.items()}, "learned")}

    return mock.patch.object(learn_process, "learn_separately", learn)


def error_in_the_evaluation():
    return mock.patch.object(pairs, "_values", raising(ValueError(f"secret {MARKER}")))


def error_in_the_learning():
    return mock.patch.object(learn_process, "learn_separately", raising(RuntimeError(f"secret {MARKER}")))


CASES = (  # (name, patch, reason, step, error)
    ("unusable fit of A", unusable_a, "a class fit is unusable", "learning", "UnusableFit"),
    ("unusable fit of B", unusable_b, "a class fit is unusable", "evaluation", "UnusableFit"),
    ("two ways differ", other_scores, "two ways of computing differ", "evaluation", "WaysDiffer"),
    ("admission refused", refused_admission, "admission refused", "admission", "AdmissionError"),
    ("tables differ", other_tables, "the tables of the two generators differ", "tables", None),
    ("degrees differ", other_child_degrees, "the degrees of the separate process differ", "learning", None),
    ("error in the evaluation", error_in_the_evaluation, "the step 'evaluation' failed", "evaluation",
     "SealedFailure"),
    ("error in the learning", error_in_the_learning, "the step 'learning' failed", "learning", "RuntimeError"),
)


class Stops(common.Guarded):
    def check_stopped(self, out, reason, index, step):
        found = common.stop_of(out)
        self.assertEqual((found["reason"], found["pair"], found["step"]), (reason, index, step))
        text = (out / study.STOP).read_text(encoding="utf-8")
        for secret in (*common.secrets(), MARKER):
            self.assertNotIn(secret, text)
        with common.hand_made(out) as used:
            for command in (("parca", "--cikti", out, "--cift", "0:2"), ("birlestir", "--cikti", out),
                            ("yinele", "--cikti", out, "--yeni", out.parent / "again")):
                code, printed = common.run(*command)
                self.assertEqual(code, kosu.REFUSED, printed)
                self.assertIn("the run has stopped", printed)
        self.assertEqual(used.generated, [])
        self.assertFalse((out / kosu.RESULT_JSON).exists())
        self.assertFalse((out / kosu.REPORT).exists())
        self.assertEqual((out / study.STOP).read_text(encoding="utf-8"), text)

    def test_each_reason_of_a_pair(self):
        for name, patch, reason, step, error in CASES:
            with self.subTest(case=name):
                out = common.prepared(self.folder())
                with common.hand_made(out, ineligible=()), patch():
                    code, printed = common.run("parca", "--cikti", out, "--cift", "0:2")
                self.assertEqual(code, kosu.STOPPED, printed)
                self.assertEqual(printed, f"stopped: {out / study.STOP}\n")
                self.assertEqual(common.stop_of(out)["error"], error)
                self.assertEqual(common.records(out), {})
                self.check_stopped(out, reason, 0, step)

    def test_the_pair_of_the_stop_is_named(self):
        out = common.prepared(self.folder())
        original = study._check_tables

        def check(made, seed, rehearsal, index):
            if index == 1:
                raise study.StudyStop("the tables of the two generators differ", index, "tables")
            return original(made, seed, rehearsal, index)

        with common.hand_made(out, ineligible=()), mock.patch.object(study, "_check_tables", check):
            code, printed = common.run("parca", "--cikti", out, "--cift", "0:3")
        self.assertEqual(code, kosu.STOPPED, printed)
        self.assertEqual(list(common.records(out)), [study.record_name(0)])
        self.assertEqual(common.stop_of(out)["pair"], 1)

    def test_a_missing_record_stops_in_read_records(self):
        """The backstop behind the refusal of `birlestir`."""
        out = common.write_records(common.rehearsal_folder(self.folder()))
        (out / study.RECORDS / study.record_name(341)).unlink()
        checked = kosu.Run(out)
        with self.assertRaises(study.StudyStop) as caught:
            study.read_records(out, checked.header, checked.seeds)
        self.assertEqual((caught.exception.reason, caught.exception.index, caught.exception.step),
                         ("a pair record is missing", 341, "records"))

    def test_an_early_merge_is_refused_and_the_run_goes_on(self):
        out = common.write_records(common.rehearsal_folder(self.folder()))
        code, printed = common.run("birlestir", "--cikti", out)
        self.assertEqual(code, kosu.OK, printed)
        names = (kosu.RESULT_JSON, kosu.REPORT, kosu.LISTING)
        expected = {name: (out / name).read_bytes() for name in names}
        for name in names:
            (out / name).unlink()
        held = {i: (out / study.RECORDS / study.record_name(i)) for i in (341, 999)}
        kept = {i: path.read_bytes() for i, path in held.items()}
        for path in held.values():
            path.unlink()
        before = {p: p.read_bytes() for p in common.all_files(out)}
        code, printed = common.run("birlestir", "--cikti", out)
        self.assertEqual((code, printed), (kosu.REFUSED, "refused: 2 pair records are missing, the first is 341\n"))
        self.assertEqual({p: p.read_bytes() for p in common.all_files(out)}, before)  # nothing is written
        for i, path in held.items():
            path.write_bytes(kept[i])
        code, printed = common.run("birlestir", "--cikti", out)
        self.assertEqual(code, kosu.OK, printed)
        self.assertEqual({name: (out / name).read_bytes() for name in names}, expected)

    def test_a_doubled_record(self):
        out = common.write_records(common.rehearsal_folder(self.folder()))
        folder = out / study.RECORDS
        shutil.copy(folder / study.record_name(12), folder / "cift_0012 - copy.json")
        code, printed = common.run("birlestir", "--cikti", out)
        self.assertEqual(code, kosu.STOPPED, printed)
        self.check_stopped(out, "a pair record is doubled", 12, "records")

    def test_two_contents_for_one_pair_stop_and_the_first_stays(self):
        out = common.prepared(self.folder())
        path = out / study.RECORDS / study.record_name(0)
        original = study.compute_pair

        def another_worker_first(index, seed, **kwargs):
            path.write_bytes(b"written by another worker\n")
            return original(index, seed, **kwargs)

        with common.hand_made(out, ineligible=()), \
                mock.patch.object(study, "compute_pair", another_worker_first):
            code, printed = common.run("parca", "--cikti", out, "--cift", "0:1")
        self.assertEqual(path.read_bytes(), b"written by another worker\n")
        self.assertEqual(code, kosu.STOPPED, printed)
        self.assertEqual(common.stop_of(out)["reason"], "a pair record is doubled with another content")

    def test_the_first_reason_stays(self):
        out = self.folder()
        study.write_stop(out, "study", study.StudyStop("first", 1, "tables"))
        study.write_stop(out, "study", study.StudyStop("second", 2, "tables"))
        self.assertEqual(common.stop_of(out)["reason"], "first")
        self.assertEqual([p.name for p in out.iterdir()], [study.STOP])

    def test_a_stop_of_another_worker_ends_this_one(self):
        out = common.prepared(self.folder())
        original = study.compute_pair

        def stop_appears(index, seed, **kwargs):
            out_value = original(index, seed, **kwargs)
            study.write_stop(out, "study", study.StudyStop("another worker", 9, "tables"))
            return out_value

        with common.hand_made(out, ineligible=()), mock.patch.object(study, "compute_pair", stop_appears):
            code, printed = common.run("parca", "--cikti", out, "--cift", "0:3")
        self.assertEqual(code, kosu.STOPPED, printed)
        self.assertEqual(list(common.records(out)), [study.record_name(0)])
        self.assertEqual(json.loads((out / study.STOP).read_text(encoding="utf-8"))["pair"], 9)


if __name__ == "__main__":
    unittest.main()
