"""The driver in the trial mode: resumption, refusals, the merge, the two ways and the files a gate process loads.

Records are written to a temporary folder that the test removes.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import gate_common as gc
from gate_common import LARGE_FILE, PLACE, ROOT

import run_gate  # noqa: E402

from facts import first as facts_first  # noqa: E402
from gatetest import experiments, pools  # noqa: E402

TIMES = ("seconds", "seconds_by_step")


def run(*arguments) -> int:
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        return run_gate.main([str(a) for a in arguments])


def part(out, pool, experiments_range="0:1", n=1):
    return run("part", "--pool", pool, "--experiments", experiments_range, "--out", out, "--trial", n)


def merge(out, n=1, large=LARGE_FILE):
    return run("merge", "--large", large, "--out", out, "--trial", n)


def record(path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def without_times(path) -> str:
    return json.dumps({k: v for k, v in record(path).items() if k not in TIMES}, sort_keys=True)


class Folder(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="gate_test_")
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)


class Resumption(Folder):
    def test_an_interrupted_run_gives_the_same_records(self):
        whole, broken = self.folder / "whole", self.folder / "broken"
        self.assertEqual(part(whole, "n1", "0:3"), 0)
        real = experiments.experiment

        def interrupted(pool, number, **keywords):
            if number == 1:
                raise KeyboardInterrupt
            return real(pool, number, **keywords)

        with mock.patch.object(experiments, "experiment", interrupted), self.assertRaises(KeyboardInterrupt):
            part(broken, "n1", "0:3")
        kept = (broken / "n1_deney_0000.json").read_bytes()
        self.assertEqual(len(list(broken.iterdir())), 1)
        self.assertEqual(part(broken, "n1", "0:3"), 0)
        self.assertEqual((broken / "n1_deney_0000.json").read_bytes(), kept)  # a complete record is not computed again
        names = sorted(p.name for p in whole.iterdir())
        self.assertEqual(names, sorted(p.name for p in broken.iterdir()))
        for name in names:
            self.assertEqual(without_times(whole / name), without_times(broken / name), name)

    def test_a_record_of_other_code_or_n_is_refused(self):
        self.assertEqual(part(self.folder, "normal"), 0)
        path = self.folder / "normal_deney_0000.json"
        self.assertEqual(part(self.folder, "normal", n=2), 2)
        data = record(path)
        data["code_sha256"]["run_gate.py" if "run_gate.py" in data["code_sha256"] else "v09/run_gate.py"] = "0" * 64
        path.write_text(json.dumps(data), encoding="utf-8")
        before = path.read_bytes()
        self.assertEqual(part(self.folder, "normal"), 2)
        self.assertEqual(path.read_bytes(), before)

    def test_ranges_of_a_pool(self):
        self.assertEqual(part(self.folder, "one", "0:2"), 2)
        self.assertEqual(part(self.folder, "n1", "500:501"), 2)

    def test_new_code_in_the_process_stops(self):
        real = experiments.experiment
        name = "gate_test_late_module"

        def loading(pool, number, **keywords):
            module = types.ModuleType(name)
            module.__file__ = str(ROOT / "explore" / "run.py")
            sys.modules[name] = module
            return real(pool, number, **keywords)

        self.addCleanup(sys.modules.pop, name, None)
        with mock.patch.object(experiments, "experiment", loading):
            self.assertEqual(part(self.folder, "n1"), 3)
        self.assertEqual(list(self.folder.glob("*.json")), [])

    def test_a_difference_of_the_two_ways_stops(self):
        real = experiments.observe

        def differing(*arguments, **keywords):
            found = real(*arguments, **keywords)
            if keywords["ways"] == "both":
                found.values["N1", "G"] += 1
            return found

        with mock.patch.object(experiments, "observe", differing):
            self.assertEqual(part(self.folder, "n1"), 3)
        self.assertIs(record(self.folder / "n1_deney_0000.json")["slow_way_agrees"], False)

    def test_a_failure_of_a_way_stops_without_a_value(self):
        def refused(*arguments, **keywords):
            raise ValueError("0.123456")

        with mock.patch.object(facts_first, "run", refused), contextlib.redirect_stderr(io.StringIO()) as errors:
            code = run_gate.main(["part", "--pool", "n1", "--experiments", "0:1", "--out", str(self.folder),
                                  "--trial", "1"])
        self.assertEqual(code, 3)
        self.assertNotIn("0.123456", errors.getvalue())


class Merge(Folder):
    def small(self, slow_pairs):
        """The whole set with two experiments of the large pools and one pair per experiment."""
        with mock.patch.object(pools, "SLOW_PAIRS", slow_pairs):
            self.assertEqual(part(self.folder, "n1", "0:2"), 0)
            self.assertEqual(part(self.folder, "normal", "0:2"), 0)
            self.assertEqual(part(self.folder, "one"), 0)

    def test_incomplete_and_mixed_sets(self):
        self.assertEqual(merge(self.folder), 2)  # nothing there
        self.assertEqual(part(self.folder, "n1"), 0)
        self.assertEqual(merge(self.folder), 2)
        with mock.patch.dict(pools.EXPERIMENTS, {"n1": 2, "normal": 2, "one": 1}):
            self.small(0)
            self.assertEqual(run("merge", "--large", LARGE_FILE, "--out", self.folder), 2)  # trial without --trial
            self.assertEqual(merge(self.folder, n=2), 2)
            self.assertEqual(merge(self.folder, large=self.folder / "missing.json"), 2)
            self.assertFalse((self.folder / "GATE.json").exists())
            os.replace(self.folder / "normal_deney_0001.json", self.folder / "kept")
            self.assertEqual(merge(self.folder), 2)
            (self.folder / "normal_deney_0001.json").write_bytes((self.folder / "normal_deney_0000.json").read_bytes())
            self.assertEqual(merge(self.folder), 2)
            os.replace(self.folder / "kept", self.folder / "normal_deney_0001.json")
            (self.folder / "other.json").write_text("{}", encoding="utf-8")
            self.assertEqual(merge(self.folder), 2)
            (self.folder / "other.json").unlink()
            paths = sorted(self.folder.glob("*.json"))
            for path in (paths[-1], *paths):  # one record of other code, then all of the same other code
                data = record(path)
                data["code_sha256"] = {**data["code_sha256"], "v09/locate.py": "0" * 64}
                path.write_bytes(json.dumps(data).encode())
                if path == paths[-1]:
                    self.assertEqual(merge(self.folder), 2)
            self.assertEqual(merge(self.folder), 2)
            self.assertFalse((self.folder / "GATE.json").exists())

    def test_the_whole_set(self):
        with mock.patch.dict(pools.EXPERIMENTS, {"n1": 2, "normal": 2, "one": 1}):
            self.small(0)  # without the two ways, which `TwoWays` and the slow test have: those lines fail
            self.assertEqual(merge(self.folder), 1)
        result = record(self.folder / "GATE.json")
        self.assertEqual((result["trial"], result["passed"], result["N"]), (True, False, 1))
        failed = {(x["condition"], x["kind"], x["what"]) for x in result["lines"] if not x["ok"]}
        self.assertEqual(failed, {(pool, "two_ways", "two_ways") for pool in pools.POOLS}
                         | {("T", "required", c) for c in ("C2", "C4")}
                         | {("N6", "required", c) for c in ("C2", "C4")}
                         | {("N1", "false_passes", "G"), ("N3", "false_passes", "G"), ("N7", "false_passes", "C2"),
                            ("N7", "false_passes", "C4")})
        self.assertEqual({p: of["experiments"] for p, of in result["pools"].items()},
                         {"n1": 2, "normal": 2, "one": 1})
        text = (self.folder / "GATE.md").read_text(encoding="utf-8")
        self.assertIn("# DENEME", text)
        self.assertIn("**KAPI KALDI**", text)

    @gc.slow
    def test_the_whole_set_with_every_two_way_pair(self):
        with mock.patch.dict(pools.EXPERIMENTS, {"n1": 2, "normal": 2, "one": 1}):
            self.small(pools.SLOW_PAIRS)
            self.assertEqual(merge(self.folder), 1)
        lines = record(self.folder / "GATE.json")["lines"]
        self.assertEqual([x["ok"] for x in lines if x["kind"] == "two_ways"], [True, True, True])


class TwoWays(unittest.TestCase):
    def compare(self, pool):
        pair = gc.pair_of(pool, 0)
        fast = experiments.observe(pool, pair, 0, ways="fast", direct_mean=False, place=PLACE)
        both = experiments.observe(pool, pair, 0, ways="both", direct_mean=True, place=PLACE)
        self.assertTrue(experiments.same_values(fast, both))
        both.values[next(iter(both.values))] += 1
        self.assertFalse(experiments.same_values(fast, both))

    def test_n1(self):
        self.compare("n1")

    def test_normal(self):
        self.compare("normal")

    @gc.slow
    def test_one(self):
        self.compare("one")


class Loaded(Folder):
    """The files a fresh gate process loads."""

    def command(self, *arguments):
        environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run([sys.executable, "-B", *[str(a) for a in arguments]], capture_output=True, text=True,
                              encoding="utf-8", env=environment,
                              creationflags=getattr(subprocess, "IDLE_PRIORITY_CLASS", 0))

    def test_part_and_merge_of_fresh_processes(self):
        found = self.command(ROOT / "run_gate.py", "part", "--pool", "n1", "--experiments", "0:1", "--out",
                             self.folder, "--trial", "1")
        self.assertEqual(found.returncode, 0, found.stderr)
        names = set(record(self.folder / "n1_deney_0000.json")["code_sha256"])
        self.assertLessEqual({"v09/run_gate.py", "v09/gatetest/judge.py", "v09/gatetest/report.py",
                              "v09/gatetest/examples.py", "v09/finding/values.py", "v09/facts/second.py",
                              "v07/evaluation/gate.py", "v07/araclar/kapi.py", "v08/counting/learn.py"}, names)
        self.assertFalse([n for n in names if n.startswith(("v09/explore/", "v09/choice/", "v09/tests/"))
                          or "/tests/" in n])
        self.assertEqual(names, set(record_of_names(self)))
        found = self.command(ROOT / "run_gate.py", "merge", "--large", LARGE_FILE, "--out", self.folder, "--trial", "1")
        self.assertEqual(found.returncode, 2, found.stderr)
        self.assertIn("not a complete set", found.stderr)

    def test_no_import_of_explore_or_choice(self):
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import run_gate; "
                "print(sorted(m for m in sys.modules if m.split('.')[0] in ('explore', 'choice')))")
        found = self.command("-c", code, ROOT)
        self.assertEqual(found.stdout.strip(), "[]", found.stderr)


def record_of_names(test) -> list:
    """Every code file that a fresh process has loaded after a pair of every pool and two ways of one."""
    code = (
        "import json, sys\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "import run_gate\n"
        "from gatetest import experiments, pools\n"
        "place = pools.place(True)\n"
        "for pool in pools.POOLS:\n"
        "    pair = pools.make_pair(pool, 0, **place)\n"
        "    experiments.observe(pool, pair, 0, ways='fast', direct_mean=False, place=place)\n"
        "experiments.observe('n1', pools.make_pair('n1', 0, **place), 0, ways='both', direct_mean=False, place=place)\n"
        "from gatetest import examples\n"
        "examples.weights(); examples.one_check()\n"
        "print(json.dumps(sorted(run_gate.loaded_files())))\n")
    found = test.command("-c", code, ROOT)
    test.assertEqual(found.returncode, 0, found.stderr)
    return json.loads(found.stdout)


if __name__ == "__main__":
    unittest.main()
