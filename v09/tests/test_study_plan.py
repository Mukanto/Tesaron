"""The study mode without a single pair: preparing from a manifest, the plan from two copies of the code, the values of
N1 from the result of the gate, the refusals.

Small copies of the repository stand in a temporary folder, with invented documents and an invented result of the gate.
Only `prepare`, `merge` and, on a stopped folder, the other commands are called: none of them makes a pair. Salts are
invented.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import unittest
from fractions import Fraction
from unittest import mock

from study_common import (SALT, V09, call, changed, forbid_study, invented_gate, make_repository, on_copy, patch,
                          temporary)

import run_study
from course import driver, manifest, schedule

from evaluation import study

ROOT = A = B = SALT_FILE = None  # the temporary folder, two copies of the repository, the invented salt
PRINTED = {}  # {copy: what `freeze.py write` and `prepare` printed}


def run_program(repository, *argv) -> subprocess.CompletedProcess:
    """A program of the copy of v09 in `repository`, in a process of its own."""
    environment = {**os.environ, "TESARON_FROZEN": str(repository), "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run([sys.executable, "-B", *map(str, argv)], cwd=repository / "v09", env=environment,
                          capture_output=True, text=True, encoding="utf-8", timeout=600)


def setUpModule():
    global ROOT, A, B, SALT_FILE
    ROOT = temporary(unittest.addModuleCleanup)
    A = make_repository(ROOT / "first_clone")
    B = shutil.copytree(A, ROOT / "another" / "clone_of_it")
    SALT_FILE = ROOT / "salt.txt"
    SALT_FILE.write_bytes((SALT + "\n").encode())
    for root in (A, B):
        printed = []
        for argv in (("freeze.py", "write"), ("run_study.py", "prepare", "--salt", SALT_FILE, "--out", out_of(root))):
            done = run_program(root, *argv)
            if done.returncode != 0:
                raise AssertionError(f"{argv[0]} ended with {done.returncode}: {done.stderr}")
            printed.append(done.stdout + done.stderr)
        PRINTED[root] = "".join(printed)


def out_of(root):
    return root.parent / f"run_of_{root.name}"


class Plan(unittest.TestCase):
    def test_the_same_bytes_from_two_copies(self):
        data = (out_of(A) / "PLAN.json").read_bytes()
        self.assertTrue(data == (out_of(B) / "PLAN.json").read_bytes())
        self.assertTrue((A / manifest.NAME).read_bytes() == (B / manifest.NAME).read_bytes())
        self.assertNotIn(b"\r", data)
        for place in ("first_clone", "clone_of_it", ROOT.name):
            self.assertNotIn(place.encode(), data)

    def test_what_the_plan_holds(self):
        data = (out_of(A) / "PLAN.json").read_bytes()
        plan, frozen = json.loads(data), json.loads((A / manifest.NAME).read_bytes())
        self.assertEqual(sorted(plan), ["J", "N", "code_sha256", "core_sha256", "frozen_sha256", "g", "gate",
                                        "gate_sha256", "manifest", "manifest_sha256", "mod", "salt", "seeds",
                                        "versions"])
        self.assertEqual((plan["mod"], plan["N"], plan["g"], plan["J"]), ("study", 1000, 2, 40))
        self.assertEqual(plan["manifest"], "prereg/v09/FREEZE_v0.9.json")
        self.assertEqual(plan["manifest_sha256"], hashlib.sha256((A / manifest.NAME).read_bytes()).hexdigest())
        self.assertEqual(plan["gate"], "prereg/v09/evidence/GATE.json")
        self.assertEqual(plan["gate_sha256"], hashlib.sha256((A / manifest.GATE).read_bytes()).hexdigest())
        self.assertEqual(plan["core_sha256"], frozen["core_sha256"])
        self.assertEqual((plan["code_sha256"], plan["frozen_sha256"]), (frozen["files"], frozen["frozen"]))
        self.assertTrue(plan["salt"] == SALT)
        core = plan["core_sha256"]
        expected = [str(int(hashlib.sha256(f"TESARON-V09-STUDY|{core}|{SALT}|pair|{i}".encode()).hexdigest()[:32], 16))
                    for i in range(1000)]
        self.assertTrue(plan["seeds"] == expected)

    def test_the_salt_is_in_the_plan_alone(self):
        for root in (A, B):
            self.assertNotIn(SALT, PRINTED[root])
            out = out_of(root)
            self.assertIn(f"{out / 'PLAN.json'} ", PRINTED[root])
            holding = [p.name for p in out.rglob("*") if p.is_file() and SALT.encode() in p.read_bytes()]
            self.assertEqual(holding, ["PLAN.json"])


class OnCopy(unittest.TestCase):
    """Calls inside this process, with `course.manifest` pointed at the first copy."""

    def setUp(self):
        forbid_study(self)
        on_copy(self, A)
        patch(self, manifest.kosu, "check_loaded_modules", lambda: None)  # the loaded ones are of the real repository
        self.out = out_of(A)

    def command(self, expected: int, *argv) -> str:
        code, out, err = call(run_study.main, *argv)
        self.assertEqual(code, expected, err)
        self.assertNotIn(SALT, out + err)
        return out + err

    def refused(self) -> str:
        """`merge` of the prepared folder is refused: it makes no pair in any case."""
        return self.command(2, "merge", "--out", self.out)

    def passes_the_checks(self):
        self.assertIn("1000 pair records are missing", self.refused())


class N1(OnCopy):
    def test_the_values_come_from_the_result_of_the_gate(self):
        run = driver.Run(self.out)
        self.assertEqual(driver._n1_delta(run), (Fraction(-3, 10_000), 0.0001, 499_000))
        path = A / manifest.GATE
        with changed(path, invented_gate(A, pools={})):
            with self.assertRaisesRegex(driver.Refused, "not the one of the plan"):
                driver._n1_delta(run)

    def test_a_rehearsal_takes_made_up_values(self):
        run = driver.Run(self.out)
        run.rehearsal = True
        with changed(A / manifest.GATE, None):
            self.assertEqual(driver._n1_delta(run), driver.REHEARSAL_N1_DELTA)


class Refusals(OnCopy):
    def test_the_prepared_folder_passes(self):
        self.passes_the_checks()

    def test_a_changed_file(self):
        for name in ("v09/finding/verdict.py", "v09/find_copies.py", "v09/course/record.py", "v08/claims/values.py",
                     "v08/studyrun/schedule.py", "v07/evaluation/verdict.py", "v07/araclar/kosu.py",
                     "v07/araclar/kapi.py", "audit/freeze.py", "tesaron/atoms.py"):
            with changed(A / name, (A / name).read_bytes() + b"# more\n"):
                found = self.refused()
            self.assertIn("differs from that of the plan", found, name)
            self.assertIn(name, found)
        self.passes_the_checks()

    def test_a_changed_manifest_document_or_gate(self):
        path = A / manifest.NAME
        frozen = json.loads(path.read_bytes())
        for data, shown in ((study.to_bytes({**frozen, "core_sha256": "0" * 64}), "core_sha256: differs"),
                            (path.read_bytes() + b"\n", "not in its written form"),
                            (None, "no manifest")):
            with changed(path, data):
                self.assertIn(shown, self.refused())
        with changed(A / "prereg/PREREG_v0.9.md", b"another\n"):
            self.assertIn("documents: changed: prereg/PREREG_v0.9.md", self.refused())
        with changed(A / manifest.GATE, invented_gate(A, passed=False)):
            found = self.refused()
            self.assertIn("documents: changed: prereg/v09/evidence/GATE.json", found)
            self.assertIn("gate: the gate did not pass", found)
        with changed(A / manifest.V07_MANIFEST, b"{}"):
            self.assertIn("v07 freeze: cannot be read", self.refused())
        self.passes_the_checks()

    def test_a_manifest_written_again_is_another(self):
        """Code and manifest may agree with each other and still not be those of the plan."""
        document = A / "prereg/PREREG_v0.9.md"
        with changed(document, b"another\n"):
            with changed(A / manifest.NAME, study.to_bytes(manifest.manifest_of())):
                self.assertIn("differs from the one of this run in: manifest_sha256", self.refused())

    def test_byte_code_in_the_code_folders(self):
        cache = A / "v09" / "finding" / "__pycache__" / "x.pyc"
        with changed(cache, b"x"):
            self.assertIn("byte code lies in the code folders", self.refused())
            self.assertIn("byte code lies", self.command(2, "prepare", "--salt", SALT_FILE, "--out", ROOT / "never"))
        cache.parent.rmdir()
        self.passes_the_checks()

    def test_another_version(self):
        with mock.patch.object(manifest.kosu, "versions", lambda: {"python": "3.14.3", "numpy": "2.4.1"}):
            self.assertIn("the run needs Python 3.14.2", self.refused())
            self.assertIn("the run needs Python 3.14.2",
                          self.command(2, "prepare", "--salt", SALT_FILE, "--out", ROOT / "never"))
        self.assertFalse((ROOT / "never").exists())

    def test_wrong_salt_files(self):
        out = ROOT / "never"
        path = ROOT / "wrong_salt.txt"
        self.addCleanup(path.unlink, True)
        for data in (SALT[:-2], SALT + "00", SALT.upper(), SALT + "\n\n", SALT + "\r\n\r\n"):
            path.write_bytes(data.encode())
            found = self.command(2, "prepare", "--salt", path, "--out", out)
            self.assertIn("the salt must be 64 lower-case hexadecimal characters", found)
            self.assertFalse(out.exists())
        for given in (ROOT / "no_such_file", SALT):
            found = self.command(2, "prepare", "--salt", given, "--out", out)
            self.assertIn("there is no salt file at the path given", found)
            self.assertFalse(out.exists())

    def test_an_excluded_seed(self):
        excluded = min(schedule.excluded_seeds())
        real = schedule._seed
        with mock.patch.object(schedule, "_seed", lambda c, s, i: excluded if i == 999 else real(c, s, i)):
            found = self.command(2, "prepare", "--salt", SALT_FILE, "--out", ROOT / "never")
        self.assertIn("an excluded seed appears in the schedule", found)
        self.assertFalse((ROOT / "never").exists())

    def test_the_commands_of_a_stopped_folder(self):
        out = shutil.copytree(self.out, ROOT / "stopped")
        self.addCleanup(shutil.rmtree, out, True)
        study.write_stop(out, "study", study.StudyStop("an invented stop", 0, "generation"))
        for argv in (("part", "--out", out, "--pairs", "0:1"), ("merge", "--out", out),
                     ("repeat", "--out", out, "--new", ROOT / "never")):
            self.assertIn("the run has stopped", self.command(2, *argv))
        self.assertIn("exists already", self.command(2, "prepare", "--salt", SALT_FILE, "--out", out))


class Outside(unittest.TestCase):
    def test_v09_outside_the_repository(self):
        forbid_study(self)
        if manifest.V09.resolve() == (manifest.REPOSITORY / "v09").resolve():
            patch(self, manifest, "V09", temporary(self.addCleanup) / "v09")
        out = temporary(self.addCleanup) / "out"
        code, text, err = call(run_study.main, "prepare", "--salt", V09 / "locate.py", "--out", out)
        self.assertEqual(code, driver.REFUSED, err)
        self.assertIn("v09 does not lie inside the repository", err)
        self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
