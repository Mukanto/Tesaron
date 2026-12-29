"""The records of the exploration: what goes in, the files, resume and a shared folder.

Generated pairs lie under the prefix "v09-test/". Of their values nothing is printed; the assertions are about the
structure and about which input and which reference went where.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from sharing_common import F, PREFIX, ROOT

REPOSITORY = Path(os.environ["TESARON_FROZEN"])


def snapshot() -> dict:
    """{path: (size, modification time)} of the repository's files, .git left out."""
    out = {}
    for folder, folders, files in os.walk(REPOSITORY):
        folders[:] = [f for f in folders if f != ".git"]
        for name in files:
            status = os.stat(os.path.join(folder, name))
            out[os.path.join(folder, name)] = (status.st_size, status.st_mtime_ns)
    return out


BEFORE = snapshot()

from worlds import spec3  # noqa: E402

from worldgen import adapter  # noqa: E402

from explore import records, run  # noqa: E402

PROGRESS = re.compile(r"pair \d+: (present|written \(\d+\.\d s\))")


def quiet(function, *args, **kwargs) -> list:
    """The printed lines of a call."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        function(*args, **kwargs)
    return out.getvalue().splitlines()


class OnePair(unittest.TestCase):
    """One real record, with the calls watched."""

    @classmethod
    def setUpClass(cls):
        cls.pair = spec3.generate_pair(3, namespace="diagnostic", prefix=PREFIX)
        cls.inputs, cls.evaluations, cls.generated = [], [], []
        learn, evaluate = records.learn_from_A, records.pairs.evaluate_given_many

        def generate(seed, **kwargs):
            cls.generated.append((seed, kwargs))
            return cls.pair

        def watch_learn(system_input):
            adapted, results = learn(system_input)
            cls.inputs.append((system_input, results))
            return adapted, results

        def watch_evaluate(world, vectors, **kwargs):
            cls.evaluations.append((world, vectors, kwargs))
            return evaluate(world, vectors, **kwargs)

        with mock.patch.object(records.spec3, "generate_pair", generate), \
                mock.patch.object(records, "learn_from_A", watch_learn), \
                mock.patch.object(records.pairs, "evaluate_given_many", watch_evaluate):
            cls.record = records.compute_record(3, PREFIX, records.code_hashes())

    def test_generation(self):
        self.assertEqual(self.generated, [(3, {"namespace": "diagnostic", "prefix": PREFIX})])

    def test_only_the_input_of_a_is_learned_from(self):
        self.assertEqual(len(self.inputs), 2)
        self.assertIs(self.inputs[0][0], self.pair.on.A.system_input)
        self.assertIs(self.inputs[1][0], self.pair.off.A.system_input)

    def test_each_version_has_its_world_and_its_reference(self):
        self.assertNotEqual(self.pair.reference_on, self.pair.reference_off)
        for (world, vectors, kwargs), (version, expected, reference) in zip(
                self.evaluations, (("on", self.pair.on, self.pair.reference_on),
                                   ("off", self.pair.off, self.pair.reference_off)), strict=True):
            self.assertIs(world, expected)
            self.assertEqual(kwargs, {"ways": "fast"})
            self.assertEqual(sorted(vectors), sorted(records.VECTORS))
            self.assertEqual({v.origin for name, v in vectors.items() if name != "rho"}, {"synthetic"})
            self.assertEqual(vectors["rho"].origin, "reliability")
            self.assertEqual(dict(vectors["rho"].values), {f"s{i}": value for i, value in enumerate(reference)})
            self.assertEqual({s: F(v) for s, v in self.record[version]["degrees"]["rho"].items()},
                             dict(vectors["rho"].values))

    def test_vectors_are_the_learned_degrees(self):
        for (_, results), (_, vectors, _), version in zip(self.inputs, self.evaluations, records.VERSIONS):
            for name in records.ESTIMATORS:
                learned = results[name].values if name in ("s13", "s14") else results[name].degrees
                self.assertTrue(dict(vectors[name].values) == dict(learned), f"{version} {name}")

    def test_structure(self):
        self.assertEqual((self.record["index"], self.record["seed"], self.record["namespace"],
                          self.record["prefix"]), (3, 3, "diagnostic", PREFIX))
        for name in records.VERSIONS:
            found = self.record[name]
            self.assertTrue(found["eligible"])
            self.assertEqual(sorted(found["values"]), sorted(records.VECTORS))
            self.assertEqual(sorted(found["values"]["s15"]), ["Delta", "G", "M", "delta_d", "delta_or"])
            self.assertEqual(sorted(found["steps"]), sorted(records.ESTIMATORS))
            self.assertIsNone(found["steps"]["s13"])
            self.assertEqual(sorted(found["accuracies"]), [f"s{i}" for i in range(8)])
            self.assertEqual(sorted(found["below_low"]), sorted(records.VECTORS))
            self.assertEqual(sum(found["checks"].values()) - found["checks"]["pair"], 280)
            self.assertEqual(found["checks"]["pair"], 160)
            pairs = found["pairs"]
            self.assertEqual([(p["m"], len(p["sources"])) for p in pairs], [(40, 2)] * 4)
            self.assertEqual(sum(p["active"] for p in pairs), 2)
            for p in pairs:
                self.assertEqual(p["c"] is None, not p["active"])
                self.assertEqual(sorted(p["left_out"]), ["s15", "s15c"])
                self.assertEqual(sorted(p["weight"]), ["s16", "s17"])
        active = {tuple(sorted(f"s{i}" for i in self.pair.shared.pairs[b])) for b in self.pair.habits.active}
        self.assertEqual({tuple(p["sources"]) for p in self.record["on"]["pairs"] if p["active"]}, active)
        for p in self.record["on"]["pairs"]:
            self.assertEqual(p["h"], self.agreements(self.pair.on, p["sources"]))

    def agreements(self, world, sources) -> int:
        said: dict = {}
        for r in adapter.adapt(world.A.system_input).reports:
            if r.source in sources:
                said.setdefault(r.atom, []).append(r.polarity)
        return sum(len(v) == 2 and v[0] == v[1] for v in said.values())

    def test_complete(self):
        with tempfile.TemporaryDirectory() as folder:
            path = records.record_path(Path(folder), 3)
            records.write_atomically(path, json.dumps(self.record))
            self.assertEqual(records.read_record(path, 3), self.record)
            self.assertIsNone(records.read_record(path, 4))
            records.write_atomically(path, json.dumps(self.record)[:-40])
            self.assertIsNone(records.read_record(path, 3))


class Pieces(unittest.TestCase):
    def test_low_class_memberships(self):
        memberships = {("POS", 0): 0.004, ("POS", 1): 0.999, ("POS", 2): 0.008}
        numbers = {"x": {"s0": 0.001, "s1": 0.006, "s2": 0.008, "s3": 0.5}, "y": {"s0": 0.5}}
        with mock.patch.object(records.adapter, "adapt", lambda system_input: system_input), \
                mock.patch.object(records.forms, "class_memberships", lambda adapted: memberships):
            self.assertEqual(records._below_low(SimpleNamespace(system_input=None), numbers), {"x": 2, "y": 0})

    def test_quarters_of_the_copying_probability(self):
        L = (1 << 64) - 1
        for K, quarter in ((0, 0), (L // 4, 0), (L // 4 + 1, 1), (L // 2 + 1, 2), (3 * L // 4 + 1, 3), (L, 3)):
            tally = SimpleNamespace(sources=("s0", "s1"), m=40, h=1, left_out=False, weight=None)
            results = {name: SimpleNamespace(pairs=(tally,)) for name in ("s15", "s15c", "s16", "s17")}
            pair = SimpleNamespace(shared=SimpleNamespace(pairs=((1, 0),)),
                                   habits=SimpleNamespace(active=(0,), K={0: K}, L=L))
            found, = records._source_pairs(results, pair)
            self.assertEqual((found["active"], found["quarter"]), (True, quarter), K)
            self.assertAlmostEqual(float(found["c"]), K / L, places=15)

    def test_code_hashes(self):
        names = records.code_hashes()
        for name in ("locate.py", "worlds/spec3.py", "sharing/first.py", "sharing/second.py", "explore/records.py",
                     "explore/summary.py"):
            self.assertIn(name, names)
        self.assertFalse(any(name.startswith("tests/") for name in names))

    def test_prefix_of_the_run(self):
        self.assertEqual((records.NAMESPACE, records.PREFIX, records.N), ("diagnostic", "v09-explore/", 1000))


class Folder(unittest.TestCase):
    """Resume and sharing, with the computation of a pair replaced."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.computed = []
        patcher = mock.patch.object(records, "compute_record", self.compute)
        patcher.start()
        self.addCleanup(patcher.stop)

    def compute(self, index, prefix, code):
        self.computed.append(index)
        version = {"eligible": False, "degrees": {}, "accuracies": {}, "steps": {}, "at_limit": {}, "checks": {},
                   "pairs": [], "below_low": {}}
        return {"index": index, "prefix": prefix, "code_sha256": code, "on": version, "off": version}

    def test_resume(self):
        lines = quiet(records.compute_range, self.folder, 2, 4, prefix=PREFIX)
        lines += quiet(records.compute_range, self.folder, 0, 5, prefix=PREFIX)
        self.assertEqual(self.computed, [2, 3, 0, 1, 4])
        self.assertTrue(all(PROGRESS.fullmatch(line) for line in lines))
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), [f"pair_{i:04d}.json" for i in range(5)])

    def test_incomplete_record_is_computed_again(self):
        records.record_path(self.folder, 0).write_text('{"index": 0', encoding="utf-8")
        quiet(records.compute_range, self.folder, 0, 1, prefix=PREFIX)
        self.assertEqual(self.computed, [0])
        self.assertIsNotNone(records.read_record(records.record_path(self.folder, 0), 0))

    def test_other_prefix_or_code_is_refused(self):
        quiet(records.compute_range, self.folder, 0, 1, prefix=PREFIX)
        before = records.record_path(self.folder, 0).read_bytes()
        with self.assertRaises(records.Refused):
            quiet(records.compute_range, self.folder, 0, 1, prefix="v09-test/other/")
        with mock.patch.object(records, "code_hashes", lambda: {"x": "other"}), self.assertRaises(records.Refused):
            quiet(records.compute_range, self.folder, 0, 1, prefix=PREFIX)
        self.assertEqual(records.record_path(self.folder, 0).read_bytes(), before)

    def test_command_line_range(self):
        quiet(run.main, ["compute", "--out", str(self.folder), "--pairs", "5:7", "--prefix", PREFIX])
        self.assertEqual(self.computed, [5, 6])
        for bad in ("3:3", "4:2", "-1:2"):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                run.main(["compute", "--out", str(self.folder), "--pairs", bad, "--prefix", PREFIX])


class TwoProcesses(unittest.TestCase):
    def test_share_a_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            command = [sys.executable, "-B", str(ROOT / "explore" / "run.py"), "compute", "--out", folder,
                       "--prefix", PREFIX, "--pairs"]
            environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
            running = [subprocess.Popen(command + [span], env=environment, stdout=subprocess.PIPE,
                                        stderr=subprocess.PIPE, text=True) for span in ("0:2", "1:2")]
            done = [(p.communicate(timeout=300), p.returncode) for p in running]
            self.assertEqual([code for _, code in done], [0, 0], [err for (_, err), _ in done])
            self.assertTrue(all(PROGRESS.fullmatch(line) for (out, _), _ in done for line in out.splitlines()))
            self.assertEqual(sorted(os.listdir(folder)), ["pair_0000.json", "pair_0001.json"])
            for i in range(2):
                found = records.read_record(records.record_path(Path(folder), i), i)
                self.assertEqual((found["prefix"], found["code_sha256"]), (PREFIX, records.code_hashes()))


class ZZRepository(unittest.TestCase):
    def test_nothing_written(self):
        self.assertTrue(BEFORE == snapshot(), "a file of the repository changed")


if __name__ == "__main__":
    unittest.main()
