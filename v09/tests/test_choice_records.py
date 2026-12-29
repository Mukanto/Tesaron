"""The records of the selection run: what goes in, that the seven estimators come out as `explore` computes them, the
files, resume and a shared folder.

Generated pairs lie under the prefix "v09-test/". Of their values nothing is printed; the assertions are about equality,
structure and which input and which reference went where.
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
from pathlib import Path
from unittest import mock

from sharing_common import F, PREFIX, ROOT

from test_explore_records import quiet, snapshot

BEFORE = snapshot()

from worlds import spec3  # noqa: E402

from worldgen import adapter, serialize as ser  # noqa: E402

from explore import records as explored  # noqa: E402

from facts import learn as facts_learn  # noqa: E402

from choice import records, run  # noqa: E402

PROGRESS = re.compile(r"pair \d+: (present|written \(\d+\.\d s\))")
NEW = ("s14rf", "s14f", "s16f")


class OnePair(unittest.TestCase):
    """One real record, with the calls watched, and the record of the exploration of the same pair."""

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
            cls.inputs.append((system_input, adapted, results))
            return adapted, results

        def watch_evaluate(world, vectors, **kwargs):
            cls.evaluations.append((world, vectors, kwargs))
            return evaluate(world, vectors, **kwargs)

        with mock.patch.object(records.spec3, "generate_pair", generate):
            with mock.patch.object(records, "learn_from_A", watch_learn), \
                    mock.patch.object(records.pairs, "evaluate_given_many", watch_evaluate):
                cls.record = records.compute_record(3, PREFIX, records.code_hashes())
            cls.explored = explored.compute_record(3, PREFIX, explored.code_hashes())

    def test_generation(self):
        self.assertEqual(self.generated[0], (3, {"namespace": "diagnostic", "prefix": PREFIX}))

    def test_the_seven_estimators_and_rho_are_those_of_the_exploration(self):
        for name in records.VERSIONS:
            new, old = self.record[name], self.explored[name]
            for key in ("eligible", "accuracies", "checks"):
                self.assertTrue(new[key] == old[key], f"{name} {key}")
            for key in ("degrees", "steps", "at_limit", "values", "below_low"):
                for vector, value in old[key].items():
                    self.assertTrue(new[key][vector] == value, f"{name} {key} {vector}")
            without = [{**p, "weight": {k: v for k, v in p["weight"].items() if k != "s16f"}} for p in new["pairs"]]
            self.assertTrue(without == old["pairs"], f"{name} pairs")

    def test_only_the_input_of_a_is_learned_from(self):
        self.assertEqual(len(self.inputs), 2)
        self.assertIs(self.inputs[0][0], self.pair.on.A.system_input)
        self.assertIs(self.inputs[1][0], self.pair.off.A.system_input)

    def test_the_new_vectors(self):
        for (_, adapted, results), (world, vectors, kwargs), version, reference in zip(
                self.inputs, self.evaluations, records.VERSIONS, (self.pair.reference_on, self.pair.reference_off),
                strict=True):
            found = self.record[version]
            self.assertEqual(kwargs, {"ways": "fast"})
            self.assertEqual(sorted(vectors), sorted(records.VECTORS))
            self.assertEqual({v.origin for n, v in vectors.items() if n not in ("own", "rho")}, {"synthetic"})
            self.assertEqual((vectors["own"].origin, vectors["rho"].origin), ("reliability", "reliability"))
            own = {f"s{i}": value for i, value in enumerate(self.pair.reference_off)}
            self.assertEqual(dict(vectors["own"].values), own)
            self.assertEqual({s: F(v) for s, v in found["degrees"]["own"].items()}, own)
            self.assertEqual(dict(vectors["rho"].values), {f"s{i}": value for i, value in enumerate(reference)})
            for name in NEW:
                self.assertTrue(dict(vectors[name].values) == dict(results[name].degrees), f"{version} {name}")
                again = facts_learn.learn(adapted, name, "first")
                self.assertTrue(dict(again.degrees) == dict(results[name].degrees), f"{version} {name}")

    def test_structure(self):
        self.assertEqual((self.record["index"], self.record["seed"], self.record["namespace"],
                          self.record["prefix"]), (3, 3, "diagnostic", PREFIX))
        for name in records.VERSIONS:
            found = self.record[name]
            self.assertTrue(found["eligible"])
            for key in ("degrees", "values", "below_low"):
                self.assertEqual(sorted(found[key]), sorted(records.VECTORS), key)
            self.assertEqual(sorted(found["values"]["own"]), ["Delta", "G", "M", "delta_d", "delta_or"])
            for key in ("steps", "at_limit"):
                self.assertEqual(sorted(found[key]), sorted((*records.ESTIMATORS, "own")), key)
                self.assertIsNone(found[key]["own"])
                self.assertIsNotNone(found[key]["s16f"])
            for p in found["pairs"]:
                self.assertEqual(sorted(p["weight"]), ["s16", "s16f", "s17"])
                self.assertEqual(p["weight"]["s16f"] is None, p["h"] == 0)

    def test_the_weights_of_s16f_are_those_of_the_learner(self):
        for (_, _, results), version in zip(self.inputs, records.VERSIONS):
            expected = {p.sources: p.weight for p in results["s16f"].pairs}
            for p in self.record[version]["pairs"]:
                weight = expected[tuple(p["sources"])]
                self.assertTrue(p["weight"]["s16f"] == (None if weight is None else str(weight)))

    def test_the_facts(self):
        for (_, adapted, results), world, version in zip(self.inputs, (self.pair.on, self.pair.off), records.VERSIONS):
            found = self.record[version]["facts"]
            self.assertEqual([f["checks"] for f in found], [14] * 8)
            self.assertTrue([(f["entity"], float(f["pi"])) for f in found]
                            == [(f.entity, f.pi) for f in results["s16f"].facts], f"{version}: entity and pi")
            true = set(world.A.scoring_data.true_atoms)
            admitted = {atom.args[0]: int(atom.pred[1:]) for atom, unit in adapted.class_units.items()
                        if unit.mu_pos.value >= 0.7}
            names = {ser.entity_str(x): x for x in range(20)}
            expected = [ser.AtomId(ser.CLASS, admitted[f["entity"]], (names[f["entity"]],)) not in true for f in found]
            self.assertTrue([f["wrong"] for f in found] == expected, f"{version}: wrong in the truth of A")

    def test_complete(self):
        with tempfile.TemporaryDirectory() as folder:
            path = records.record_path(Path(folder), 3)
            records.write_atomically(path, json.dumps(self.record))
            self.assertTrue(records.read_record(path, 3) == self.record)
            self.assertIsNone(records.read_record(path, 4))
            records.write_atomically(path, json.dumps(self.record)[:-40])
            self.assertIsNone(records.read_record(path, 3))
            without = {**self.record, "off": {k: v for k, v in self.record["off"].items() if k != "facts"}}
            records.write_atomically(path, json.dumps(without))
            self.assertIsNone(records.read_record(path, 3))


class Pieces(unittest.TestCase):
    def test_code_hashes(self):
        names = records.code_hashes()
        for name in ("locate.py", "worlds/spec3.py", "sharing/first.py", "explore/records.py", "facts/first.py",
                     "facts/second.py", "facts/learn.py", "facts/common.py", "choice/records.py",
                     "choice/summary.py", "choice/run.py"):
            self.assertIn(name, names)
        self.assertFalse(any(name.startswith("tests/") for name in names))
        self.assertTrue(set(explored.code_hashes()) < set(names))

    def test_prefix_and_vectors_of_the_run(self):
        self.assertEqual((records.NAMESPACE, records.PREFIX, records.N), ("diagnostic", "v09-select/", 1000))
        self.assertEqual(records.ESTIMATORS, ("s13", "s14", "s14r", "s15", "s15c", "s16", "s17", *NEW))
        self.assertEqual(records.VECTORS, (*records.ESTIMATORS, "own", "rho"))
        seen = []
        with mock.patch.object(records, "compute_range", lambda *args, **kwargs: seen.append(kwargs)):
            quiet(run.main, ["compute", "--out", "unused", "--pairs", "0:1"])
        self.assertEqual(seen, [{"prefix": "v09-select/"}])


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
                   "pairs": [], "facts": [], "below_low": {}}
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
            command = [sys.executable, "-B", str(ROOT / "choice" / "run.py"), "compute", "--out", folder,
                       "--prefix", PREFIX, "--pairs", "0:1"]
            environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
            running = [subprocess.Popen(command, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                        text=True) for _ in range(2)]
            done = [(p.communicate(timeout=300), p.returncode) for p in running]
            self.assertEqual([code for _, code in done], [0, 0], [err for (_, err), _ in done])
            self.assertTrue(all(PROGRESS.fullmatch(line) for (out, _), _ in done for line in out.splitlines()))
            self.assertEqual(os.listdir(folder), ["pair_0000.json"])
            found = records.read_record(records.record_path(Path(folder), 0), 0)
            self.assertEqual((found["prefix"], found["code_sha256"]), (PREFIX, records.code_hashes()))


class ZZRepository(unittest.TestCase):
    def test_nothing_written(self):
        self.assertTrue(BEFORE == snapshot(), "a file of the repository changed")


if __name__ == "__main__":
    unittest.main()
