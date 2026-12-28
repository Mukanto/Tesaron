"""The freeze tool on a small copy of the repository: what the manifest holds, the refusals of `write`, and every kind
of difference that `verify` names."""

from __future__ import annotations

import hashlib
import json
import unittest
from unittest import mock

from tests.study_common import call, changed, make_repository, on_copy, patch, temporary

import freeze
from studyrun import manifest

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
        temporary_file = ROOT / "v08" / "tests" / "_tmp_left" / "file.py"
        with changed(temporary_file, b"x"):
            printed = self.command(0, "write")
        temporary_file.parent.rmdir()
        data = self.path.read_bytes()
        self.assertEqual(printed, f"{manifest.NAME} {hashlib.sha256(data).hexdigest()}\n")
        found = json.loads(data)
        self.assertEqual(sorted(found), ["core_sha256", "documents", "files", "frozen", "purpose", "versions"])
        self.assertEqual(found["versions"], {"python": "3.14.2", "numpy": "2.4.1"})
        self.assertEqual(sorted(found["documents"]), sorted(manifest.DOCUMENTS))
        expected = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                    for folder in ("v08", "v07/worldgen", "v07/evaluation", "v07/second")
                    for p in (ROOT / folder).rglob("*") if p.is_file()}
        expected["v07/araclar/kosu.py"] = hashlib.sha256((ROOT / "v07/araclar/kosu.py").read_bytes()).hexdigest()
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

    def test_write_refuses(self):
        cache = ROOT / "v07" / "evaluation" / "__pycache__" / "x.pyc"
        with changed(cache, b"x"):
            self.assertIn("byte code lies in the code folders", self.command(2, "write"))
        cache.parent.rmdir()
        with changed(ROOT / "audit" / "lonely.pyc", b"x"):
            self.assertIn("byte code lies", self.command(2, "write"))
        for name in manifest.DOCUMENTS:
            with changed(ROOT / name, None):
                self.assertIn(f"a document is missing: {name}", self.command(2, "write"))
            with changed(ROOT / name, "a text with ⟨a place⟩\n".encode()):
                self.assertIn(f"a place to be filled: {name}", self.command(2, "write"))
        target = ROOT / "v07" / "worldgen" / "streams.py"
        with changed(target, target.read_bytes() + b"#\n"):
            self.assertIn("v07 freeze: changed: v07/worldgen/streams.py", self.command(2, "write"))
        self.assertFalse(self.path.exists())
        self.command(0, "write")
        data = self.path.read_bytes()
        self.assertIn("the manifest exists already", self.command(2, "write"))
        self.assertEqual(self.path.read_bytes(), data)

    def test_only_inside_the_repository(self):
        patch(self, manifest, "V08", ROOT.parent / "v08")
        for name in ("write", "verify"):
            self.assertIn("v08 does not lie inside the repository", self.command(2, name))
        patch(self, manifest, "V08", ROOT / "v08")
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
        for folder, key in (("v08/studyrun/record.py", "files"), ("v07/second/generator.py", "files"),
                            ("audit/freeze.py", "frozen"), ("prereg/PREREG_v0.8.md", "documents"),
                            ("prereg/v08/ESTIMATORS.md", "documents"), ("prereg/v07/WORLD_SPEC.md", "documents")):
            target = ROOT / folder
            with changed(target, target.read_bytes() + b"#\n"):
                self.names(f"{key}: changed: {folder}")
        for folder, key in (("v08/new.py", "files"), ("v07/worldgen/new.json", "files"), ("tesaron/new.py", "frozen")):
            with changed(ROOT / folder, b""):
                self.names(f"{key}: extra, not listed: {folder}")
        for folder, key in (("v08/find_copies.py", "files"), ("v07/evaluation/texts.json", "files"),
                            ("tesaron/enums.py", "frozen")):
            with changed(ROOT / folder, None):
                self.names(f"{key}: listed, not there: {folder}")
        with changed(ROOT / "prereg/v07/WORLD_SPEC.md", None):
            self.names("documents: missing: prereg/v07/WORLD_SPEC.md")
        self.command(0, "verify")

    def test_every_difference_of_v07_from_its_manifest(self):
        for name, data, expected in (
                ("v07/worldgen/streams.py", b"#", "v07 freeze: changed: v07/worldgen/streams.py"),
                ("v07/second/more.py", b"#", "v07 freeze: extra, not listed: v07/second/more.py"),
                ("v07/worldgen/gates.py", None, "v07 freeze: listed, not there: v07/worldgen/gates.py"),
                (manifest.V07_MANIFEST, b"no json", f"v07 freeze: cannot be read: {manifest.V07_MANIFEST}")):
            with changed(ROOT / name, data):
                self.names(expected)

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
