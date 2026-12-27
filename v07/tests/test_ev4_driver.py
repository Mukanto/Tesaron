"""Task test 5: `araclar/kapi.py`, the driver of the gate run.

Runs are trial runs (`--deneme`: the diagnostic namespace under `evaluation-part4/`) of the normal pool with three pairs
per experiment, so they lie in experiment 0 of the full size; the gate's judgement through the driver is read from records
written by hand. WORLDGEN_FULL=1 adds a trial run of all five pools.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from araclar import kapi
from evaluation import gate, pair
from tests import test_ev4_common as common
from tests.helpers import full_only

ROOT = Path(__file__).resolve().parent.parent
TEMPORARY = ROOT / "_gecici6"
N = 3
SMALL = {"normal": 3, "n1": 2, "n5": 2, "b1": 1, "p1": 1}

TOP = {"tur", "deneme", "N", "setting", "versions", "code_sha256", "pool", "experiment", "seeds", "eligible", "dropped",
       "slow_way_agrees", "conditions", "seconds"}
OF_CONDITION = {"passes", "identity", "zero", "sums"}
DECISIONS = {"C2", "C4", "K", "main", "main_or_K", "G", "Delta", "C4_mean_negative"}


def run(*argv) -> tuple:
    """(exit code, what was printed)."""
    out = io.StringIO()
    with contextlib.redirect_stderr(out), contextlib.redirect_stdout(out):
        code = kapi.main([str(a) for a in argv])
    return code, out.getvalue()


def part(out: Path, deney: str, pool: str = "normal", n: int = N) -> tuple:
    return run("parca", "--havuz", pool, "--deney", deney, "--cikti", out, "--deneme", n)


def remove_temporary(base) -> None:
    shutil.rmtree(base, ignore_errors=True)
    with contextlib.suppress(OSError):  # not empty: somebody else's files stay
        TEMPORARY.rmdir()


def records(folder: Path) -> dict:
    return {p.name: p.read_bytes() for p in sorted(folder.glob("*_deney_*.json"))}


class Folder(unittest.TestCase):
    def folder(self) -> Path:
        return Path(tempfile.mkdtemp(prefix="ev4-", dir=self.base))

    @classmethod
    def setUpClass(cls):
        TEMPORARY.mkdir(exist_ok=True)
        cls.base = tempfile.mkdtemp(prefix="ev4-", dir=TEMPORARY)
        cls.addClassCleanup(remove_temporary, cls.base)


class Parts(Folder):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.whole = Path(cls.base) / "whole"
        with mock.patch.object(kapi, "clock", lambda: 0.0):
            code, printed = part(cls.whole, "0:3")
        assert code == 0, printed
        cls.expected = records(cls.whole)

    def test_three_records_with_their_seeds(self):
        self.assertEqual(list(self.expected), [f"normal_deney_{e:04d}.json" for e in range(3)])
        made = [json.loads(data) for data in self.expected.values()]
        self.assertEqual([r["seeds"] for r in made], [[0, 2], [3, 5], [6, 8]])
        self.assertEqual([r["slow_way_agrees"] for r in made], [True, None, None])
        self.assertEqual(made[0]["setting"], {"g": 2, "J": 40, "p1_L": 12, "p1_J": 3, "namespace": "diagnostic",
                                              "root": "evaluation-part4/"})
        self.assertEqual({"evaluation/gate.py", "araclar/kapi.py", "worldgen/spec2.py"} - set(made[0]["code_sha256"]),
                         set())

    def test_interrupted_and_resumed_gives_the_same_bytes(self):
        out = self.folder()
        original, calls = gate.experiment, []

        def interrupted(pool, number, **kwargs):
            if number == 1:
                raise KeyboardInterrupt
            return original(pool, number, **kwargs)

        def counted(pool, number, **kwargs):
            calls.append(number)
            return original(pool, number, **kwargs)

        with mock.patch.object(kapi, "clock", lambda: 0.0):
            with mock.patch.object(gate, "experiment", interrupted), self.assertRaises(KeyboardInterrupt):
                part(out, "0:3")
            self.assertEqual(list(records(out)), ["normal_deney_0000.json"])
            (out / "normal_deney_0001.json.999.yazim").write_bytes(b"{ half")  # left over by a killed write
            (out / "normal_deney_0002.json").write_bytes(b'{"tur": "kayit", ')  # not a complete record
            with mock.patch.object(gate, "experiment", counted):
                self.assertEqual(part(out, "0:3")[0], 0)
        self.assertEqual(calls, [1, 2])
        self.assertEqual(records(out), self.expected)

    def test_a_record_appears_complete_or_not_at_all(self):
        out = self.folder()
        with mock.patch.object(os, "replace", side_effect=OSError("disk")), self.assertRaises(OSError):
            part(out, "1:2")
        self.assertEqual(records(out), {})

    def test_a_record_of_another_run_is_refused(self):
        out = self.folder()
        data = json.loads(self.expected["normal_deney_0001.json"])
        data["code_sha256"]["evaluation/gate.py"] = "0" * 64
        (out / "normal_deney_0001.json").write_bytes(kapi._bytes(data))
        code, printed = part(out, "1:2")
        self.assertEqual(code, 2)
        self.assertIn("code_sha256", printed)
        code, printed = part(out, "1:2", n=4)
        self.assertEqual(code, 2)

    def test_two_processes_on_disjoint_ranges(self):
        out = self.folder()
        other = subprocess.Popen([sys.executable, "-B", str(ROOT / "araclar" / "kapi.py"), "parca", "--havuz", "normal",
                                  "--deney", "0:2", "--cikti", str(out), "--deneme", str(N)], cwd=out,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        try:
            self.assertEqual(part(out, "2:3")[0], 0)  # this process is the second one
            _, err = other.communicate(timeout=600)
        finally:
            if other.poll() is None:
                other.kill()
                other.communicate()
        self.assertEqual(other.returncode, 0, err)

        def timeless(found):
            return {name: {k: v for k, v in json.loads(data).items() if k != "seconds"} for name, data in found.items()}

        self.assertEqual(timeless(records(out)), timeless(self.expected))

    def test_birlestir_refuses_an_incomplete_set(self):
        code, printed = run("birlestir", "--cikti", self.whole, "--deneme")
        self.assertEqual(code, 2)
        self.assertIn("missing", printed)
        self.assertFalse((self.whole / "KAPI.json").exists() or (self.whole / "KAPI.md").exists())
        code, printed = run("birlestir", "--cikti", self.whole)
        self.assertEqual(code, 2)
        self.assertIn("trial", printed)

    def test_the_record_of_a_normal_pool_holds_no_other_key(self):
        for data in self.expected.values():
            made = json.loads(data)
            self.assertEqual(set(made), TOP)
            self.assertEqual(set(made["conditions"]), {"N2", "N3", "N7", "T", "N6"})
            for name, found in made["conditions"].items():
                self.assertLessEqual(set(found), OF_CONDITION, name)
                self.assertLessEqual(set(found["passes"]), DECISIONS, name)
                self.assertTrue(all(v is None or type(v) is bool for v in found["passes"].values()), name)
                self.assertLessEqual(set(found.get("zero", {})), {"G", "Delta", "C2", "C4"}, name)
                self.assertLessEqual(set(found.get("sums", {})), {"G_r", "Delta_r"}, name)
                self.assertIs(type(found.get("identity", True)), bool)
            # sums of values only where the mean must be zero, and of r
            self.assertEqual({c for c, f in made["conditions"].items() if "zero" in f}, {"N2", "N3", "N7"})
            self.assertEqual({c for c, f in made["conditions"].items() if "sums" in f}, {"T"})

    def test_a_disagreement_of_the_two_ways_stops_the_run(self):
        out = self.folder()
        with mock.patch.object(gate, "slow_agrees", lambda *args, **kwargs: False):
            self.assertEqual(part(out, "0:2")[0], 3)
        self.assertEqual(list(records(out)), ["normal_deney_0000.json"])
        self.assertIs(json.loads(records(out)["normal_deney_0000.json"])["slow_way_agrees"], False)

        def differ(*_args, **_kwargs):
            raise pair.WaysDiffer("the scores")

        with mock.patch.object(gate, "experiment", differ):
            code, printed = part(self.folder(), "0:1")
        self.assertEqual(code, 3)
        self.assertIn("the scores", printed)

    def test_the_ranges(self):
        out = self.folder()
        for pool, deney in (("normal", "0:501"), ("n1", "5:5"), ("b1", "0:2"), ("p1", "1:2")):
            with self.subTest(pool=pool, deney=deney):
                self.assertEqual(part(out, deney, pool)[0], 2)
        with self.assertRaises(SystemExit):
            part(out, "3")
        self.assertEqual(records(out), {})


class Merge(Folder):
    """Records written by hand; the number of experiments is patched to a small one."""

    def written(self, made: list) -> Path:
        out = self.folder()
        for r in made:
            (out / kapi.record_name(r["pool"], r["experiment"])).write_bytes(kapi._bytes(r))
        return out

    def merge(self, out: Path) -> tuple:
        with mock.patch.object(gate, "EXPERIMENTS", SMALL):
            return run("birlestir", "--cikti", out)

    def made(self) -> list:
        return common.passing_set(SMALL)

    def test_a_passing_set_gives_0_and_the_same_bytes_twice(self):
        out = self.written(self.made())
        code, printed = self.merge(out)
        self.assertEqual((code, printed), (0, "gate PASSED\n"))
        first = (out / "KAPI.json").read_bytes(), (out / "KAPI.md").read_bytes()
        self.assertEqual(self.merge(out)[0], 0)
        self.assertEqual(((out / "KAPI.json").read_bytes(), (out / "KAPI.md").read_bytes()), first)
        result = json.loads(first[0])
        self.assertEqual((result["passed"], result["pools"]["normal"]["eligible"], result["r_sums"]["pairs"]),
                         (True, 3000, 3000))
        text = first[1].decode("utf-8")
        self.assertIn("**KAPI GEÇTİ**", text)
        self.assertEqual(sum(row.endswith("| geçti |") for row in text.splitlines()), len(result["lines"]))  # last column
        self.assertNotIn("**kaldı**", text)

    def test_a_failing_line_gives_1(self):
        made = self.made()
        made[0]["conditions"]["T"]["identity"] = False
        out = self.written(made)
        code, printed = self.merge(out)
        self.assertEqual(code, 1)
        self.assertEqual(printed, "gate FAILED\n  T identity identity\n")
        text = (out / "KAPI.md").read_text(encoding="utf-8")
        self.assertIn("**KAPI KALDI**", text)
        self.assertEqual(text.count("**kaldı**"), 1)

    def refused(self, out: Path, word: str):
        code, printed = self.merge(out)
        self.assertEqual(code, 2, printed)
        self.assertIn(word, printed)
        self.assertFalse((out / "KAPI.json").exists())

    def test_missing_doubled_and_foreign(self):
        made = self.made()
        self.refused(self.written(made[1:]), "missing")
        out = self.written(made)
        shutil.copy(out / "n1_deney_0001.json", out / "n1_deney_0001 (1).json")
        self.refused(out, "doubled or foreign")
        self.refused(self.written(made + [common.record("n1", 2)]), "foreign experiment")
        out = self.written(made)
        (out / "notes.json").write_text("[1]", encoding="utf-8")
        self.refused(out, "not a record")
        out = self.written(made)
        (out / "n5_deney_0000.json").write_bytes(b"{")
        self.refused(out, "unreadable")
        self.refused(self.folder(), "no record")

    def test_another_code_setting_or_size(self):
        made = self.made()
        made[3] = {**made[3], "code_sha256": {**made[3]["code_sha256"], "evaluation/pair.py": "0" * 64}}
        self.refused(self.written(made), "another code_sha256")
        hashes = {"evaluation/pair.py": "0" * 64}
        self.refused(self.written([{**r, "code_sha256": hashes} for r in self.made()]), "differs from the code on disk")
        setting = {**self.made()[0]["setting"], "J": 56}
        self.refused(self.written([{**r, "setting": setting} for r in self.made()]), "another setting")
        made = [{**r, "N": 999, "eligible": 999, "seeds": [r["experiment"] * 999, r["experiment"] * 999 + 998]}
                for r in self.made()]
        self.refused(self.written(made), "N = 999")


@full_only
class AllPools(Folder):
    def test_a_trial_run_of_all_pools_through_the_driver(self):
        out = self.folder()
        small = dict.fromkeys(gate.POOLS, 1)
        for pool in gate.POOLS:
            code, printed = part(out, "0:1", pool, 2)
            self.assertEqual(code, 0, printed)
        made = {r["pool"]: r for r in (json.loads(data) for data in records(out).values())}
        self.assertEqual({pool: r["slow_way_agrees"] for pool, r in made.items()}, dict.fromkeys(gate.POOLS, True))
        self.assertEqual(set(made["p1"]["conditions"]["P1"]), {"passes"})
        self.assertEqual(set(made["n5"]["conditions"]["N5"]), {"passes", "identity", "zero"})
        for r in made.values():
            self.assertEqual(set(r), TOP)
        with mock.patch.object(gate, "EXPERIMENTS", small):
            code, printed = run("birlestir", "--cikti", out, "--deneme")
        self.assertEqual(code, 1, printed)  # two pairs allow no verdict
        self.assertIn("DENEME", (out / "KAPI.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
