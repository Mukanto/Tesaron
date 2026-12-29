"""The learning apart, the stops of a pair and the interruptions that are not stops.

A rehearsal of two pairs, evaluated quickly. The tests of the separate process start real processes."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from dataclasses import replace
from fractions import Fraction
from unittest import mock

from study_common import (REAL_APART, REAL_EVALUATE, V09, call, copy_code, forbidden, json_of, learned, learned_apart,
                          patch, quick_evaluate, small, temporary)

import run_study
from course import driver, learn_process, manifest, record, schedule
from course.text import encode
from finding import values
from second import generator
from worlds import spec3

from evaluation import learn_process as frozen_process
from worldgen import verify

F = Fraction
N = 2
RECORDS = tuple(f"kayit/cift_{i:04d}.json" for i in range(N))
RESULTS = ("RESULT.json", "REPORT.txt", "LISTING.json")
MESSAGE = "0.123456789"  # stands for a value in the message of an error
CHILD = "from course import learn_process as m\n"
ROOT = FIRST = None


def setUpModule():
    global ROOT, FIRST
    ROOT = temporary(unittest.addModuleCleanup)
    for patcher in (*forbidden(), *small(N, direct=1), mock.patch.object(manifest, "V09", copy_code(ROOT / "code")),
                    mock.patch.object(values, "evaluate", quick_evaluate),
                    mock.patch.object(learn_process, "learn_separately", learned_apart)):
        patcher.start()
        unittest.addModuleCleanup(patcher.stop)
    FIRST = ROOT / "first"
    code, out, err = call(run_study.main, "rehearse", "--out", FIRST)
    if code != 0:
        raise AssertionError(f"the rehearsal ended with {code}: {err}")


def made_pair(index: int):
    seed = int(json_of(FIRST / RECORDS[index])["seed"])
    return spec3.generate_pair(seed, "diagnostic", "v09-rehearsal/", (775,) * 8)


def on_call(error):
    """A stand-in that raises `error`."""
    def call_(*args, **kwargs):
        raise error
    return call_


def child(code: str):
    """A stand-in for `learn_process.command`: a real process that runs `code`."""
    return mock.patch.object(learn_process, "command", lambda: [sys.executable, "-B", "-c", code])


class Folders(unittest.TestCase):
    def command(self, expected: int, *argv) -> str:
        code, out, err = call(run_study.main, *argv)
        self.assertEqual(code, expected, err)
        self.assertNotIn(schedule.REHEARSAL_SALT, out + err)
        return out + err

    def prepared(self, name: str = "out", keep: int = 0):
        """A copy of the first folder without results and with the first `keep` records."""
        out = shutil.copytree(FIRST, ROOT / f"{self.id().rsplit('.', 1)[-1]}_{name}")
        self.addCleanup(shutil.rmtree, out, True)
        for one in (*RECORDS[keep:], *RESULTS):
            (out / one).unlink()
        return out

    def stopped_at_the_first_pair(self, out, reason: str, step: str):
        stop = json_of(out / "DURDU.json")
        self.assertEqual((stop["reason"], stop["pair"], stop["step"]), (reason, 0, step))
        self.assertEqual(list((out / "kayit").iterdir()), [])
        self.assertIn("the run has stopped", self.command(2, "part", "--out", out, "--pairs", "0:1"))


class Apart(Folders):
    def test_the_process_receives_the_two_system_inputs_of_A_alone(self):
        patch(self, learn_process, "learn_separately", REAL_APART)
        out, real, seen = self.prepared(), subprocess.run, []

        def spy(command, **arguments):
            done = real(command, **arguments)
            seen.append((command, arguments, done))
            return done

        with mock.patch.object(learn_process.subprocess, "run", spy):
            self.command(0, "part", "--out", out, "--pairs", "0:1")
        (command, arguments, done), = seen
        made = made_pair(0)
        self.assertEqual(command, learn_process.command())
        self.assertEqual(command[1:], ["-B", "-m", "course.learn_process"])
        sent = arguments["input"]
        self.assertTrue(sent == json.dumps([frozen_process.dumps(made.on.A.system_input),
                                            frozen_process.dumps(made.off.A.system_input)]))
        for one in json.loads(sent):
            self.assertEqual(sorted(json.loads(one)),
                             ["features", "prototypes_quarters", "reports", "rules", "sigma_quarters"])
        self.assertNotIn(schedule.REHEARSAL_SALT, sent + " ".join(command) + repr(arguments["env"]))
        written = json_of(out / RECORDS[0])
        self.assertNotIn(written["seed"], sent + " ".join(command))
        # what the process gives back is what the record holds, for both versions and all ten estimators
        answer = json.loads(done.stdout)
        self.assertEqual(tuple(answer), ("on", "off"))
        for version, of in answer.items():
            self.assertEqual(tuple(of), values.LEARNED)
            for name, one in of.items():
                self.assertEqual(one["values"], written[version]["degrees"][name], name)
                self.assertEqual((one["steps"], one["at_limit"]),
                                 (written[version]["steps"][name], written[version]["at_limit"][name]), name)

    def test_the_process_learns_by_the_recorded_way(self):
        seen = []

        def one_way(*arguments):
            seen.append(arguments[-1])
            raise LookupError

        from facts import learn as facts_learn

        with mock.patch.object(facts_learn, "learn", one_way), self.assertRaises(LookupError):
            learn_process._learn(made_pair(0).on.A.system_input)
        self.assertEqual(seen, ["first"])

    def test_a_different_answer_stops(self):
        def degree(found, version, name):
            degrees = found[version][name][0]
            degrees[sorted(degrees)[0]] += F(1, 10 ** 9)

        def steps(found, version, name, at, value):
            entry = list(found[version][name])
            entry[at] = value(entry[at])
            found[version][name] = tuple(entry)

        def another_type(found):
            degrees = found["on"]["s13"][0]
            degrees.update({s: float(v) for s, v in degrees.items()})

        # a float and a fraction of the same value are not the same degree
        self.assertNotEqual(*(record._as_written({"on": {"s13": ({"s0": v}, None, None)}}) for v in (0.5, F(1, 2))))
        for name, change in (("a degree with copying", lambda found: degree(found, "on", "s16f")),
                             ("a degree without", lambda found: degree(found, "off", "s17")),
                             ("steps", lambda found: steps(found, "off", "s14", 1, lambda n: n + 1)),
                             ("limit", lambda found: steps(found, "on", "s15", 2, lambda v: not v)),
                             ("a float", another_type)):
            def answer(inputs, change=change):
                found = learned_apart(inputs)
                change(found)
                return found

            out = self.prepared(name)
            with mock.patch.object(learn_process, "learn_separately", answer):
                self.command(3, "part", "--out", out, "--pairs", "0:2")
            self.stopped_at_the_first_pair(out, "the degrees of the separate process differ", "learning")

    def test_the_evaluation_must_use_the_degrees_learned_apart(self):
        other = made_pair(1)
        result = quick_evaluate(other, ways="both", direct_mean=False)  # the result of another pair
        out = self.prepared()
        with mock.patch.object(values, "evaluate", lambda made, **arguments: result):
            self.command(3, "part", "--out", out, "--pairs", "0:1")
        self.stopped_at_the_first_pair(out, "the degrees of the separate process differ", "learning")

    def test_tables_of_the_second_generator_that_differ_stop(self):
        real = record._second_tables

        def changed_in(change):
            def tables(seed, rehearsal):
                found = real(seed, rehearsal)
                change(found)
                return found
            return tables

        def public(found):
            found["off"]["B"]["features"] += b"x"

        def private(found):
            found["private"]["B/common.tsv"] = found["private"]["B/common.tsv"][:-1]

        def reference(found):
            found["reference_on"] = [found["reference_on"][0] + F(1, 10 ** 12), *found["reference_on"][1:]]

        for name, change, reason in (
                ("public", public, "the tables of the two generators differ"),
                ("private", private, "the private tables of the two generators differ"),
                ("reference", reference, "the reference vectors of the two generators differ")):
            out = self.prepared(name)
            with mock.patch.object(record, "_second_tables", changed_in(change)):
                self.command(3, "part", "--out", out, "--pairs", "0:1")
            self.stopped_at_the_first_pair(out, reason, "tables")

    def test_another_pair_of_the_second_generator_stops(self):
        out, real = self.prepared(), generator.tables
        with mock.patch.object(generator, "tables", lambda seed, *rest: real(seed + 1, *rest)):
            self.command(3, "part", "--out", out, "--pairs", "0:1")
        self.stopped_at_the_first_pair(out, "the tables of the two generators differ", "tables")

    def test_a_refused_pair_stops(self):
        out, real = self.prepared(), record._generate

        def broken(seed, rehearsal):
            made = real(seed, rehearsal)
            return replace(made, habits=replace(made.habits, L=made.habits.L - 1))

        with mock.patch.object(record, "_generate", broken):
            self.command(3, "part", "--out", out, "--pairs", "0:1")
        self.stopped_at_the_first_pair(out, "admission refused", "admission")
        out = self.prepared("by the check")
        with mock.patch.object(record.check, "check_pair", on_call(verify.AdmissionError([MESSAGE]))):
            printed = self.command(3, "part", "--out", out, "--pairs", "0:1")
        self.assertNotIn(MESSAGE, printed + (out / "DURDU.json").read_text(encoding="utf-8"))

    def test_a_failure_of_a_step_keeps_no_message(self):
        out = self.prepared()
        with mock.patch.object(values, "evaluate", on_call(ZeroDivisionError(MESSAGE))):
            printed = self.command(3, "part", "--out", out, "--pairs", "0:1")
        data = (out / "DURDU.json").read_text(encoding="utf-8")
        self.assertNotIn(MESSAGE, data + printed + (out / "DURDU.txt").read_text(encoding="utf-8"))
        self.assertEqual(json.loads(data)["error"], "ZeroDivisionError")

    def test_a_child_that_fails_stops_without_its_message(self):
        patch(self, learn_process, "learn_separately", REAL_APART)
        out = self.prepared()
        with child(f"import sys; sys.stderr.write('{MESSAGE}'); sys.exit(1)"):
            printed = self.command(3, "part", "--out", out, "--pairs", "0:1")
        self.assertNotIn(MESSAGE, printed + (out / "DURDU.json").read_text(encoding="utf-8"))
        self.stopped_at_the_first_pair(out, "the step 'learning' failed", "learning")


    def test_an_unusable_class_fit_is_named(self):
        patch(self, learn_process, "learn_separately", REAL_APART)
        out = self.prepared()
        with child(f"import sys; sys.exit({learn_process.NO_FIT})"):
            self.command(3, "part", "--out", out, "--pairs", "0:1")
        self.stopped_at_the_first_pair(out, "a class fit is unusable", "learning")

    def test_the_child_tells_an_unusable_class_fit(self):
        code = CHILD + ("from counting.learn import UnusableFit\ndef none(inputs): raise UnusableFit('x')\n"
                        "m.learn_all = none\nm.main()\n")
        done = subprocess.run([sys.executable, "-B", "-c", code], input=json.dumps([]), capture_output=True, text=True,
                              cwd=V09, timeout=300)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (learn_process.NO_FIT, "", ""))


class Shortage(Folders):
    """A lack of memory interrupts; it does not stop. Afterwards the same call completes the run."""

    def interrupted(self, out, what: str, *patchers):
        """`part` with the stand-ins ends at pair 1 with `what` and nothing else, and then completes without them."""
        for patcher in patchers:
            patcher.start()
        try:
            printed = self.command(4, "part", "--out", out, "--pairs", f"0:{N}")
        finally:
            for patcher in reversed(patchers):
                patcher.stop()
        self.assertEqual(printed.splitlines()[-1], f"interrupted: {what} at pair 1")
        self.assertNotIn(MESSAGE, printed)
        self.assertFalse((out / "DURDU.json").exists() or (out / RECORDS[1]).exists())
        self.command(0, "part", "--out", out, "--pairs", f"0:{N}")
        self.command(0, "merge", "--out", out)
        for name in (*RECORDS, "RESULT.json", "REPORT.txt"):
            self.assertTrue((out / name).read_bytes() == (FIRST / name).read_bytes(), name)

    def test_in_generation(self):
        out = self.prepared(keep=1)
        self.interrupted(out, "out of memory",
                         mock.patch.object(record, "_generate", on_call(MemoryError(MESSAGE))))

    def test_in_the_evaluation(self):
        out = self.prepared(keep=1)
        self.interrupted(out, "out of memory", mock.patch.object(values, "evaluate", REAL_EVALUATE),
                         mock.patch.object(values, "_learn", learned),
                         mock.patch.object(values, "evaluate_version", on_call(MemoryError(MESSAGE))))

    def test_in_the_check_of_a_record(self):
        out = self.prepared(keep=N)
        with mock.patch.object(record, "_is_consistent", on_call(MemoryError(MESSAGE))):
            self.assertEqual(self.command(4, "merge", "--out", out).strip(), "interrupted: out of memory")
        self.assertFalse((out / "DURDU.json").exists())

    def test_in_the_separate_process(self):
        out = self.prepared(keep=1)
        self.interrupted(out, "out of memory", mock.patch.object(learn_process, "learn_separately", REAL_APART),
                         child(f"import sys; sys.exit({learn_process.NO_MEMORY})"))

    def test_the_child_tells_a_lack_of_memory(self):
        code = CHILD + f"def none(inputs): raise MemoryError('{MESSAGE}')\nm.learn_all = none\nm.main()\n"
        done = subprocess.run([sys.executable, "-B", "-c", code], input=json.dumps([]), capture_output=True, text=True,
                              cwd=V09, timeout=300)
        self.assertEqual((done.returncode, done.stdout, done.stderr), (learn_process.NO_MEMORY, "", ""))

    def test_a_process_that_cannot_be_started(self):
        out = self.prepared(keep=1)
        self.interrupted(out, "the learning process could not be started",
                         mock.patch.object(learn_process, "learn_separately", REAL_APART),
                         mock.patch.object(learn_process.subprocess, "run", on_call(OSError(MESSAGE))))


if __name__ == "__main__":
    unittest.main()
