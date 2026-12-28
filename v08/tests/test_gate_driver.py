"""The driver `run_gate.py`: resumption, refusals, the merge, exit codes and what it prints.

Experiments from 1 on do not hold the first pairs of their pool, so no slow way runs. In the tests of the merge the code
hashes are one value for all calls, so that another test module's files do not change them under way.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from unittest import mock

from tests.common import slow
from tests.gate_common import F, made_set

import run_gate
import paths
from gatecheck import experiments, worlds
from claims import values

HASHES = {"v08/x.py": "0" * 64}
V08 = Path(run_gate.__file__).resolve().parent


def call(*arguments) -> tuple:
    """(exit code, what was printed)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = run_gate.main([str(a) for a in arguments])
    return code, out.getvalue() + err.getvalue()


def contents(folder: Path) -> dict:
    """{file: bytes} without the one line that holds the time."""
    return {p.name: b"\n".join(x for x in p.read_bytes().split(b"\n") if not x.startswith(b' "seconds": '))
            for p in sorted(folder.iterdir())}


class Folder(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)


class Header(unittest.TestCase):
    def test_code_files(self):
        found = run_gate.code_files()
        for name in ("v07/worldgen/spec2.py", "v07/evaluation/gate.py", "v07/evaluation/texts.json",
                     "v07/araclar/kapi.py", "audit/v06/ttest.py", "tesaron/enums.py"):
            self.assertIn(name, found)
        self.assertEqual({n for n in found if n.startswith("v08/")}, {f"v08/{n}" for n in run_gate.OWN_FILES})
        self.assertFalse([n for n in found if "__pycache__" in n])
        self.assertEqual(found["v08/run_gate.py"], V08 / "run_gate.py")
        hashes = run_gate.code_hashes()
        for name in ("v08/gatecheck/judge.py", "v07/evaluation/gate.py"):
            self.assertEqual(hashes[name], hashlib.sha256(found[name].read_bytes()).hexdigest())

    def test_setting_and_places(self):
        self.assertEqual(run_gate.setting(False), {"g": 2, "J": 40, "namespace": "gate", "root": ""})
        self.assertEqual(run_gate.setting(True), {"g": 2, "J": 40, "namespace": "diagnostic", "root": "v08-code3/"})
        header = run_gate.header(True, 2)
        self.assertEqual((header["kind"], header["trial"], header["N"]), ("record", True, 2))
        self.assertEqual(header["versions"]["record"], 1)

    def test_a_real_part_takes_no_setting(self):
        """The real run: N = 1,000 in the namespace "gate"; nothing is computed here."""
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(experiments, "experiment", side_effect=KeyboardInterrupt) as made:
            with self.assertRaises(KeyboardInterrupt):
                call("part", "--pool", "n1", "--experiments", "0:1", "--out", folder)
        made.assert_called_once_with("n1", 0, n=1000, namespace="gate", root="")


# run in a fresh process: trial parts of every pool, a merge, and then the files of all loaded modules
CHILD = """
import json, sys
sys.path.insert(0, sys.argv[1])
import run_gate
from gatecheck import experiments
out, normal_slow = sys.argv[2], sys.argv[3] == "1"
codes = []
for pool in ("n1", "twin", "normal"):
    experiments.SLOW_PAIRS = 2 if pool != "normal" or normal_slow else 0
    codes.append(run_gate.main(["part", "--pool", pool, "--experiments", "0:1", "--out", out, "--trial", "1"]))
codes.append(run_gate.main(["merge", "--out", out, "--trial", "1"]))
files = [getattr(module, "__file__", None) for module in list(sys.modules.values())]
print(json.dumps({"codes": codes, "files": [f for f in files if f]}))
"""


class LoadedModules(Folder):
    """The v08 files of `run_gate.OWN_FILES` against what a gate process loads."""

    def run_child(self, normal_slow: bool) -> None:
        header = run_gate.header(True, 1)
        records = made_set(n=1, **{k: header[k] for k in ("trial", "setting", "versions", "code_sha256")})
        for r in records:
            if r["experiment"] != 0:  # experiment 0 of every pool is computed by the process
                path = self.folder / f"{r['pool']}_deney_{r['experiment']:04d}.json"
                path.write_text(json.dumps(r), encoding="utf-8")
        environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", paths.VARIABLE: str(paths.REPOSITORY)}
        done = subprocess.run([sys.executable, "-B", "-c", CHILD, str(V08), str(self.folder), str(int(normal_slow))],
                              cwd=self.folder, capture_output=True, text=True, env=environment, timeout=600)
        self.assertEqual(done.returncode, 0, done.stderr)
        found = json.loads(done.stdout.splitlines()[-1])
        # three parts done; the merge reaches a judgement (with one pair there is no verdict, so the gate fails)
        self.assertEqual(found["codes"], [0, 0, 0, 1], done.stderr)
        self.assertTrue((self.folder / "GATE.json").is_file())
        loaded = [Path(name).resolve() for name in found["files"]]
        own = {p.relative_to(V08).as_posix() for p in loaded if p.is_relative_to(V08)}
        self.assertEqual(own - set(run_gate.OWN_FILES), set(), "loaded and not in the list")
        self.assertEqual(set(run_gate.OWN_FILES) - own, set(), "in the list and not loaded")
        repository = paths.REPOSITORY.resolve()
        frozen = {p.relative_to(repository).as_posix() for p in loaded
                  if p.is_relative_to(repository) and not p.is_relative_to(V08)}
        self.assertIn("v07/araclar/kapi.py", frozen)
        self.assertEqual(frozen - set(run_gate.code_files()), set(), "loaded from the repository and not hashed")

    def test_a_gate_process_loads_the_listed_files(self):
        self.run_child(normal_slow=False)

    @slow
    def test_with_the_slow_way_of_the_normal_pool(self):
        self.run_child(normal_slow=True)


class Part(Folder):
    def test_an_interrupted_run_resumed_gives_the_same_records(self):
        arguments = ("part", "--pool", "n1", "--experiments", "1:4", "--trial", "2", "--out")
        whole, broken = self.folder / "whole", self.folder / "broken"
        self.assertEqual(call(*arguments, whole)[0], 0)
        real = experiments.experiment

        def stops_at_two(pool, number, **named):
            if number == 2:
                raise KeyboardInterrupt
            return real(pool, number, **named)

        with mock.patch.object(experiments, "experiment", stops_at_two), self.assertRaises(KeyboardInterrupt):
            call(*arguments, broken)
        self.assertEqual([p.name for p in broken.iterdir()], ["n1_deney_0001.json"])
        before = (broken / "n1_deney_0001.json").read_bytes()
        with mock.patch.object(experiments, "experiment", wraps=real) as resumed:
            code, printed = call(*arguments, broken)
        self.assertEqual(code, 0)
        self.assertEqual([c.args for c in resumed.call_args_list], [("n1", 2), ("n1", 3)])
        self.assertIn("n1 1: there already", printed)
        self.assertEqual((broken / "n1_deney_0001.json").read_bytes(), before)
        self.assertEqual(sorted(p.name for p in broken.iterdir()), [f"n1_deney_000{k}.json" for k in (1, 2, 3)])
        self.assertEqual(contents(broken), contents(whole))

    def test_a_record_of_another_run_is_refused(self):
        arguments = ("part", "--pool", "n1", "--experiments", "1:2", "--out", self.folder, "--trial")
        self.assertEqual(call(*arguments, "2")[0], 0)
        path = self.folder / "n1_deney_0001.json"
        for key, other in (("code_sha256", {"v08/x.py": "1"}), ("N", 3), ("trial", False), ("setting", {}),
                           ("experiment", 5)):
            good = path.read_bytes()
            path.write_text(json.dumps({**json.loads(good), key: other}), encoding="utf-8")
            with mock.patch.object(experiments, "experiment", side_effect=AssertionError("computed again")):
                code, printed = call(*arguments, "2")
            self.assertEqual(code, 2, key)
            self.assertIn("belongs to another run", printed)
            path.write_bytes(good)
        self.assertEqual(call(*arguments, "3")[0], 2)
        path.write_bytes(b"{")  # an unreadable file is computed again
        self.assertEqual(call(*arguments, "2")[0], 0)
        self.assertEqual(json.loads(path.read_bytes())["N"], 2)

    def test_wrong_ranges(self):
        for pool, text in (("n1", "0:501"), ("twin", "3:3"), ("normal", "0:2")):
            code, printed = call("part", "--pool", pool, "--experiments", text, "--out", self.folder, "--trial", "2")
            self.assertEqual(code, 2)
            self.assertIn("experiments", printed)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_the_stops(self):
        arguments = ("part", "--pool", "n1", "--experiments", "1:2", "--out", self.folder, "--trial", "2")
        for error in (values.WaysDiffer("the degrees of s14"), values.UnusableFit("the class fit of A is not usable"),
                      values.NotApplicable("a check holds two reports of one source"),
                      values.EvaluationFailed("the evaluation failed (ValueError); its message is withheld")):
            with mock.patch.object(experiments, "experiment", side_effect=error):
                code, printed = call(*arguments)
            self.assertEqual(code, 3, type(error).__name__)
            self.assertIn(f"stopped: n1 1: {type(error).__name__}", printed)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_two_ways_that_differ_stop_the_run_after_the_record(self):
        with mock.patch.object(experiments, "slow_agrees", return_value=False):
            code, printed = call("part", "--pool", "n1", "--experiments", "0:2", "--out", self.folder, "--trial", "2")
        self.assertEqual(code, 3)
        self.assertIn("the slow way differs", printed)
        self.assertEqual([p.name for p in self.folder.iterdir()], ["n1_deney_0000.json"])
        self.assertIs(json.loads((self.folder / "n1_deney_0000.json").read_bytes())["slow_way_agrees"], False)

    def test_an_error_of_the_normal_pool_prints_no_value(self):
        with mock.patch.object(experiments, "learn", side_effect=ValueError("degree 0.123456789")):
            code, printed = call("part", "--pool", "normal", "--experiments", "0:1", "--out", self.folder,
                                 "--trial", "2")
        self.assertEqual(code, 3)
        self.assertNotIn("0.123456789", printed)

    def test_the_command_line(self):
        environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", paths.VARIABLE: str(paths.REPOSITORY)}
        out = self.folder / "records"

        def run(*arguments):
            return subprocess.run([sys.executable, "-B", str(V08 / "run_gate.py"), *arguments], cwd=self.folder,
                                  capture_output=True, text=True, env=environment, timeout=300)

        done = run("part", "--pool", "n1", "--experiments", "1:2", "--out", str(out), "--trial", "2")
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout, "")
        self.assertRegex(done.stderr, r"^n1 1: 2 eligible, 0 dropped, [0-9.]+ s\n$")
        self.assertEqual(run("merge", "--out", str(out), "--trial", "2").returncode, 2)
        self.assertEqual(run("part", "--pool", "n9", "--experiments", "0:1", "--out", str(out)).returncode, 2)


class Merge(Folder):
    def setUp(self):
        super().setUp()
        patch = mock.patch.object(run_gate, "code_hashes", return_value=HASHES)
        patch.start()
        self.addCleanup(patch.stop)

    def write(self, records) -> None:
        for r in records:
            (self.folder / f"{r['pool']}_deney_{r['experiment']:04d}.json").write_text(json.dumps(r),
                                                                                       encoding="utf-8")

    def records(self, trial: bool = True, n: int = 4) -> list:
        return made_set(n=n, trial=trial, setting=run_gate.setting(trial), code_sha256=HASHES,
                        versions=run_gate.versions())

    def merge(self, *extra) -> tuple:
        return call("merge", "--out", self.folder, *(extra or ("--trial", "4")))

    def test_a_complete_set(self):
        records = self.records()
        records[5]["s14_at_limit"], records[5]["s14_max_steps"] = 2, 50_000
        records[5]["eligible"], records[5]["dropped"] = 3, 1
        self.write(records)
        code, printed = self.merge()
        self.assertEqual(code, 0, printed)
        self.assertIn("gate PASSED", printed)
        self.assertIn("n1: 2 of 2000 S-14 estimates ended at the step limit, largest number of steps 50000", printed)
        found = json.loads((self.folder / "GATE.json").read_bytes())
        self.assertEqual((found["kind"], found["trial"], found["passed"], found["N"], len(found["lines"])),
                         ("gate", True, True, 4, 36))
        self.assertEqual(found["pools"]["n1"], {
            "experiments": 500, "eligible": 1999, "dropped": 1, "seconds": 750.0, "s14_estimates": 2000,
            "s14_at_limit": 2, "s14_max_steps": 50_000})
        self.assertEqual((found["pools"]["normal"]["s14_estimates"], found["pools"]["normal"]["s14_max_steps"]),
                         (0, None))
        self.assertEqual(found["r_sums"], {"G_r": "150", "Delta_r": "100", "pairs": 4})
        self.assertEqual(found["code_sha256"], HASHES)
        text = (self.folder / "GATE.md").read_text(encoding="utf-8")
        for part in ("# DENEME — gerçek kapı değildir", "**KAPI GEÇTİ**", "g = 2, J = 40; deney başına N = 4",
                     "| Koşul | Satır | Gereken | Bulunan | Sonuç |", "| n1 | 500 | 1999 | 1 | 750 |",
                     "| n1 | 2000 | 2 | 50000 |", "| normal | 0 | 0 | — |",
                     "ortalama G = 37,5000, ortalama Δ = 25,0000",
                     "| N1 | S-13, ham G: yanlış geçme | en çok 38 | 0 / 500", "| P2 | S-13 − S-12, G (ilk deney) |"):
            self.assertIn(part, text)
        self.assertEqual(sum(line.endswith("| geçti |") for line in text.split("\n")), 36)
        first = (self.folder / "GATE.json").read_bytes()
        self.assertEqual(self.merge()[0], 0)  # the result file is not taken for a record
        self.assertEqual((self.folder / "GATE.json").read_bytes(), first)

    def test_a_failed_gate(self):
        records = self.records(trial=False, n=1000)
        for r in records:
            if r["pool"] == "twin" and r["experiment"] < 39:
                r["conditions"]["N8"]["passes"]["G_s14"] = True
        self.write(records)
        code, printed = self.merge("--out", self.folder)
        self.assertEqual(code, 1, printed)
        self.assertIn("gate FAILED\n  N8 false_passes G_s14", printed)
        text = (self.folder / "GATE.md").read_text(encoding="utf-8")
        for part in ("# Kapı sonucu (v0.8)", "**KAPI KALDI**", "39 / 500", "**kaldı**"):
            self.assertIn(part, text)

    def test_an_incomplete_set_is_refused(self):
        self.write(self.records()[:-1])
        code, printed = self.merge()
        self.assertEqual(code, 2)
        self.assertIn("missing experiments of twin: 1", printed)
        self.assertFalse((self.folder / "GATE.json").exists())

    def test_refusals(self):
        self.assertEqual(self.merge()[0], 2)  # no record
        records = self.records()
        self.write(records)
        for extra, words in ((("--trial", "5"), "N = 4, not 5"), (("--out", self.folder), "may not be mixed")):
            code, printed = self.merge(*extra)
            self.assertEqual(code, 2, words)
            self.assertIn(words, printed)
        for name, other, words in (("setting", run_gate.setting(False), "another setting"),
                                   ("code_hashes", {"v08/x.py": "1"}, "code differs")):
            with mock.patch.object(run_gate, name, return_value=other):
                code, printed = self.merge()
            self.assertEqual(code, 2, words)
            self.assertIn(words, printed)
        for name, data, words in (("note.json", "{}", "is not a record"), ("note.json", "{", "unreadable"),
                                  ("copy.json", json.dumps(records[0]), "doubled or foreign file")):
            (self.folder / name).write_text(data, encoding="utf-8")
            code, printed = self.merge()
            self.assertEqual(code, 2, words)
            self.assertIn(words, printed)
            (self.folder / name).unlink()

    def test_real_records_are_of_1000_pairs(self):
        self.write(self.records(trial=False, n=4))
        code, printed = self.merge("--out", self.folder)
        self.assertEqual(code, 2)
        self.assertIn("N = 4, not 1000", printed)
        code, printed = self.merge("--trial", "4")
        self.assertEqual(code, 2)
        self.assertIn("may not be mixed", printed)


if __name__ == "__main__":
    unittest.main()
