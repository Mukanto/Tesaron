"""The freeze tool on a small copy of the repository: what the manifest holds, the refusals of `write`, and every kind
of difference that `verify` names."""

from __future__ import annotations

import hashlib
import json
import unittest
from unittest import mock

from study_common import call, changed, invented_gate, make_repository, on_copy, patch, temporary

import freeze
from course import gatefile, manifest

from evaluation import study

ROOT = None  # the copy of the repository


def setUpModule():
    global ROOT
    ROOT = make_repository(temporary(unittest.addModuleCleanup) / "repository")


class OnCopy(unittest.TestCase):
    def setUp(self):
        on_copy(self, ROOT)
        self.path = ROOT / manifest.NAME
        self.addCleanup(self.path.unlink, True)

    def command(self, expected: int, name: str) -> str:
        code, out, err = call(freeze.main, name)
        self.assertEqual(code, expected, out + err)
        return out + err


class Write(OnCopy):
    def test_what_the_manifest_holds(self):
        temporary_file = ROOT / "v09" / "tests" / "_tmp_left" / "file.py"
        with changed(temporary_file, b"x"):
            printed = self.command(0, "write")
        temporary_file.parent.rmdir()
        data = self.path.read_bytes()
        self.assertEqual(printed, f"{manifest.NAME} {hashlib.sha256(data).hexdigest()}\n")
        found = json.loads(data)
        self.assertEqual(sorted(found), ["core_sha256", "documents", "files", "frozen", "purpose", "versions"])
        self.assertEqual(found["versions"], {"python": "3.14.2", "numpy": "2.4.1"})
        self.assertEqual(sorted(found["documents"]), sorted(manifest.DOCUMENTS))
        self.assertEqual(sorted(found["documents"]),
                         ["prereg/PREREG_v0.9.md", "prereg/v07/WORLD_SPEC.md", "prereg/v08/ESTIMATORS.md",
                          "prereg/v09/ESTIMATORS.md", "prereg/v09/ESTIMATOR_S16F.md",
                          "prereg/v09/WORLD_SUPPLEMENT.md", "prereg/v09/evidence/GATE.json"])
        expected = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                    for folder in ("v09", "v08", "v07/worldgen", "v07/evaluation", "v07/araclar/kosu.py",
                                   "v07/araclar/kapi.py")
                    for p in ([ROOT / folder] if (ROOT / folder).is_file() else (ROOT / folder).rglob("*"))
                    if p.is_file()}
        self.assertEqual(found["files"], expected)
        self.assertEqual(found["frozen"], {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                                           for package in ("audit", "tesaron")
                                           for p in (ROOT / package).rglob("*.py")})
        lines = {**found["files"], **{f"frozen/{k}": v for k, v in found["frozen"].items()}}
        core = hashlib.sha256("\n".join(f"{k}:{lines[k]}" for k in sorted(lines)).encode()).hexdigest()
        self.assertEqual(found["core_sha256"], core)
        for word in (str(ROOT), str(ROOT.parent), "\\\\", "_tmp_"):
            self.assertNotIn(word.encode(), data)
        self.assertEqual(self.command(0, "verify"), f"verified: {manifest.NAME} core {core}\n")

    def test_write_refuses_byte_code_documents_and_earlier_code(self):
        cache = ROOT / "v07" / "evaluation" / "__pycache__" / "x.pyc"
        with changed(cache, b"x"):
            self.assertIn("byte code lies in the code folders", self.command(2, "write"))
        cache.parent.rmdir()
        for folder in ("v08", "v09", "audit"):
            with changed(ROOT / folder / "lonely.pyc", b"x"):
                self.assertIn("byte code lies", self.command(2, "write"), folder)
        for name in manifest.DOCUMENTS:
            with changed(ROOT / name, None):
                self.assertIn(f"a document is missing: {name}", self.command(2, "write"))
            with changed(ROOT / name, "a text with ⟨a place⟩\n".encode()):
                self.assertIn(f"a place to be filled: {name}", self.command(2, "write"))
        for name, shown in (("v07/worldgen/streams.py", "v07 freeze: changed: v07/worldgen/streams.py"),
                            ("v08/claims/values.py", "v08 freeze: changed: v08/claims/values.py")):
            target = ROOT / name
            with changed(target, target.read_bytes() + b"#\n"):
                self.assertIn(shown, self.command(2, "write"))
        self.assertFalse(self.path.exists())
        self.command(0, "write")
        data = self.path.read_bytes()
        self.assertIn("the manifest exists already", self.command(2, "write"))
        self.assertEqual(self.path.read_bytes(), data)

    def test_write_refuses_a_gate_that_does_not_count(self):
        for change, shown in (
                ({"passed": False}, "gate: the gate did not pass"),
                ({"passed": 1}, "gate: the gate did not pass"),
                ({"trial": True}, "gate: not the result of a gate run of 1000 pairs"),
                ({"N": 999}, "gate: not the result of a gate run of 1000 pairs"),
                ({"kind": "record"}, "gate: not the result of a gate run"),
                ({"code_sha256": {}}, "gate: the records name no code file"),
                ({"code_sha256": {"v09/no_such.py": "0" * 64}},
                 "gate: named by the gate, not listed or not there: v09/no_such.py"),
                ({"reported": {}}, "gate: the result of the gate holds no mean of Delta in N1")):
            with changed(ROOT / manifest.GATE, invented_gate(ROOT, **change)):
                self.assertIn(shown, self.command(2, "write"), str(change))
        for data, shown in ((b"no json", "not a JSON file"), (b"[]", "not a JSON object")):
            with changed(ROOT / manifest.GATE, data):
                self.assertIn(shown, self.command(2, "write"))
        self.assertFalse(self.path.exists())

    def test_write_refuses_a_file_changed_since_the_gate(self):
        for name in ("v09/locate.py", "v09/finding/values.py", "v07/evaluation/gate.py", "v07/araclar/kapi.py",
                     "audit/freeze.py", "tesaron/atoms.py"):
            target = ROOT / name
            with changed(target, target.read_bytes() + b"#\n"):
                if name.startswith("v07/evaluation"):  # also a difference from the manifest of v0.7, named first
                    self.assertIn("v07 freeze: changed", self.command(2, "write"))
                    self.assertIn(f"gate: changed since the gate: {name}", manifest.gate_differences())
                else:
                    self.assertIn(f"gate: changed since the gate: {name}", self.command(2, "write"), name)
        self.assertFalse(self.path.exists())

    def test_only_inside_the_repository(self):
        patch(self, manifest, "V09", ROOT.parent / "v09")
        for name in ("write", "verify"):
            self.assertIn("v09 does not lie inside the repository", self.command(2, name))
        patch(self, manifest, "V09", ROOT / "v09")
        patch(self, manifest.kosu.adapter, "FROZEN_REPOSITORY", str(ROOT.parent))
        self.assertIn("those of another place", self.command(2, "write"))
        self.assertFalse(self.path.exists())

    def test_verify_without_a_manifest(self):
        self.assertIn("no manifest", self.command(2, "verify"))


class Verify(OnCopy):
    def setUp(self):
        super().setUp()
        self.command(0, "write")
        self.data = self.path.read_bytes()

    def names(self, expected: str):
        found = self.command(1, "verify")
        self.assertTrue(found.startswith("differs:\n"), found)
        self.assertIn(expected, found.splitlines())

    def test_every_difference_of_the_files(self):
        for folder, key in (("v09/course/record.py", "files"), ("v09/second/generator.py", "files"),
                            ("v07/araclar/kapi.py", "files"), ("v08/studyrun/schedule.py", "files"),
                            ("audit/freeze.py", "frozen"), ("prereg/PREREG_v0.9.md", "documents"),
                            ("prereg/v09/ESTIMATOR_S16F.md", "documents"), ("prereg/v09/ESTIMATORS.md", "documents"),
                            ("prereg/v09/WORLD_SUPPLEMENT.md", "documents"),
                            ("prereg/v08/ESTIMATORS.md", "documents"), ("prereg/v07/WORLD_SPEC.md", "documents")):
            target = ROOT / folder
            with changed(target, target.read_bytes() + b"#\n"):
                self.names(f"{key}: changed: {folder}")
        for folder, key in (("v09/new.py", "files"), ("v07/worldgen/new.json", "files"), ("tesaron/new.py", "frozen")):
            with changed(ROOT / folder, b""):
                self.names(f"{key}: extra, not listed: {folder}")
        for folder, key in (("v09/find_copies.py", "files"), ("v07/evaluation/texts.json", "files"),
                            ("v08/find_copies.py", "files"), ("tesaron/enums.py", "frozen")):
            with changed(ROOT / folder, None):
                self.names(f"{key}: listed, not there: {folder}")
        with changed(ROOT / "prereg/v07/WORLD_SPEC.md", None):
            self.names("documents: missing: prereg/v07/WORLD_SPEC.md")
        self.command(0, "verify")

    def test_every_difference_from_the_earlier_manifests(self):
        for name, data, expected in (
                ("v07/worldgen/streams.py", b"#", "v07 freeze: changed: v07/worldgen/streams.py"),
                ("v07/evaluation/more.py", b"#", "v07 freeze: extra, not listed: v07/evaluation/more.py"),
                ("v07/worldgen/gates.py", None, "v07 freeze: listed, not there: v07/worldgen/gates.py"),
                ("v07/araclar/kosu.py", b"#", "v07 freeze: changed: v07/araclar/kosu.py"),
                ("v08/paths.py", b"#", "v08 freeze: changed: v08/paths.py"),
                ("v08/studyrun/schedule.py", None, "v08 freeze: listed, not there: v08/studyrun/schedule.py"),
                ("v07/araclar/kapi.py", None, "the file is not there: v07/araclar/kapi.py"),
                (manifest.V07_MANIFEST, b"no json", f"v07 freeze: cannot be read: {manifest.V07_MANIFEST}"),
                (manifest.V08_MANIFEST, b"no json", f"v08 freeze: cannot be read: {manifest.V08_MANIFEST}")):
            with changed(ROOT / name, data):
                self.names(expected)
        with changed(ROOT / "v07/araclar/kapi.py", b"# another\n"):
            found = self.command(1, "verify")  # in neither earlier manifest
        self.assertNotIn("freeze:", found)
        self.assertIn("files: changed: v07/araclar/kapi.py", found)

    def test_every_difference_of_the_gate(self):
        with changed(ROOT / manifest.GATE, invented_gate(ROOT, passed=False)):
            self.names("gate: the gate did not pass")
            self.names("documents: changed: prereg/v09/evidence/GATE.json")
        with changed(ROOT / manifest.GATE, None):
            self.names(f"gate: no result: {manifest.GATE}")
        target = ROOT / "v09" / "locate.py"
        with changed(target, target.read_bytes() + b"#\n"):
            self.names("gate: changed since the gate: v09/locate.py")

    def test_every_difference_of_the_manifest(self):
        then = json.loads(self.data)
        without = {k: v for k, v in then.items() if k != "purpose"}
        for data, expected in (
                (study.to_bytes({**then, "core_sha256": "0" * 64}), "core_sha256: differs"),
                (study.to_bytes({**then, "purpose": "another"}), "purpose: differs"),
                (study.to_bytes({**then, "versions": {"python": "3.14.2", "numpy": "2.4.0"}}),
                 "versions: changed: numpy"),
                (study.to_bytes({**then, "date": "x"}), "date: not a field of a manifest"),
                (study.to_bytes(without), "purpose: not in the manifest"),
                (b"no json", "the manifest is not a JSON object"),
                (b"[]", "the manifest is not a JSON object"),
                (json.dumps(then).encode(), "the manifest is not in its written form")):
            with changed(self.path, data):
                self.names(expected)

    def test_another_interpreter(self):
        with mock.patch.object(manifest.kosu, "versions", lambda: {"python": "3.14.3", "numpy": "2.4.1"}):
            self.names("versions: this interpreter is not the pinned one")


class GateFile(unittest.TestCase):
    def test_the_values_of_N1(self):
        def data(**n1):
            found = {"n": 7, "mean": "-1/3", "se": 0.5}
            found.update(n1)
            return study.to_bytes({"reported": {"raw_delta": {"N1": found}}})

        self.assertEqual(gatefile.n1_delta(data()), (gatefile.Fraction(-1, 3), 0.5, 7))
        for broken in (data(mean=None), data(mean=0.5), data(mean="1/0"), data(mean="x"), data(se=None), data(se=-1.0),
                       data(se=True), data(n=7.0), data(n=-1), b"{}", b"x", b"[]"):
            with self.assertRaises(gatefile.GateFileError):
                gatefile.n1_delta(broken)


if __name__ == "__main__":
    unittest.main()
