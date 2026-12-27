"""`araclar/dondur.py`, the freeze tool: both commands in a temporary copy of the code and of the frozen packages, with
made-up documents, every command in a process of its own.

Broken forms of the tool are made by changing its text in the copy: the named test is run unchanged (it must pass) and
then with the change (it must FAIL by an assertion, not stop with another error)."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from araclar import kosu
from worldgen import adapter

ROOT = Path(__file__).resolve().parent.parent
FROZEN = Path(adapter.FROZEN_REPOSITORY)
TOOL = ROOT / "araclar" / "dondur.py"
PREREG, SPEC = "prereg/PREREG_v0.7.md", "prereg/v07/WORLD_SPEC.md"
MANIFEST = "prereg/v07/FREEZE_v0.7.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def written(manifest: dict) -> bytes:
    return (json.dumps(manifest, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def only_sources(folder: str, names: list) -> list:
    """What a copy of a frozen package leaves out: everything but source files and folders, and the sealed files."""
    return [n for n in names
            if n == "__pycache__" or "sealed" in n or not (n.endswith(".py") or (Path(folder) / n).is_dir())]


class Copy(unittest.TestCase):
    CHANGES = ()  # (old, new) in the text of the copied tool: set for a broken form of it

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="dondur-")
        self.addCleanup(temporary.cleanup)
        self.repository = Path(temporary.name).resolve() / "repository"
        self.code = self.repository / "v07"
        for path in (*kosu.code_files(), TOOL):
            target = self.code / path.relative_to(ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, target)
        for package in kosu.FROZEN_PACKAGES:
            shutil.copytree(FROZEN / package, self.repository / package, ignore=only_sources,
                            copy_function=shutil.copyfile)  # without the read-only mark of the repository
        self.manifest = self.repository / MANIFEST
        self.manifest.parent.mkdir(parents=True)
        (self.repository / PREREG).write_bytes(b"A made-up pre-registration.\n")
        (self.repository / SPEC).write_bytes(b"A made-up world specification.\n")
        tool = self.code / "araclar" / "dondur.py"
        text = tool.read_bytes().decode("utf-8")
        for old, new in self.CHANGES:
            if text.count(old) != 1:
                raise RuntimeError(f"the change does not fit the tool: {old}")
            text = text.replace(old, new)
        tool.write_bytes(text.encode("utf-8"))

    def tool(self, command: str, frozen=None) -> tuple:
        """(exit code, standard output, standard error); `frozen` is TESARON_FROZEN, None: not set."""
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
        env.pop("TESARON_FROZEN", None)
        if frozen is not None:
            env["TESARON_FROZEN"] = str(frozen)
        done = subprocess.run([sys.executable, "-B", str(self.code / "araclar" / "dondur.py"), command],
                              cwd=self.code, env=env, capture_output=True, text=True, encoding="utf-8", timeout=300)
        return done.returncode, done.stdout, done.stderr

    def write(self) -> dict:
        code, out, errors = self.tool("yaz")
        self.assertEqual(code, 0, out + errors)
        return json.loads(self.manifest.read_bytes())

    def differs(self) -> list:
        """The differences that `dogrula` names."""
        code, out, errors = self.tool("dogrula")
        self.assertEqual(code, 1, out + errors)
        lines = out.splitlines()
        self.assertEqual(lines[0], "differs:")
        return lines[1:]

    def refused(self, command: str, reason: str, frozen=None) -> None:
        code, out, errors = self.tool(command, frozen)
        self.assertEqual(code, 2, out + errors)
        self.assertEqual(out, "")
        self.assertIn(f"refused: {reason}", errors)


class Written(Copy):
    def test_written_then_verified(self):
        manifest = self.write()
        code_files = [p for package in ("worldgen", "evaluation", "second")
                      for p in (self.code / package).rglob("*") if p.is_file()] + [self.code / "araclar" / "kosu.py"]
        files = {p.relative_to(self.code).as_posix(): sha(p) for p in code_files}
        frozen = {p.relative_to(self.repository).as_posix(): sha(p)
                  for package in ("audit", "tesaron") for p in (self.repository / package).rglob("*.py")}
        lines = {**files, **{f"frozen/{path}": digest for path, digest in frozen.items()}}
        core = hashlib.sha256("\n".join(f"{k}:{lines[k]}" for k in sorted(lines)).encode("utf-8")).hexdigest()
        self.assertIn("evaluation/texts.json", files)
        self.assertIn("audit/v06/auc.py", frozen)
        self.assertEqual(manifest, {
            "purpose": "TESARON-V07-STUDY", "namespace": "study", "files": files, "frozen": frozen, "core_sha256": core,
            "documents": {PREREG: sha(self.repository / PREREG), SPEC: sha(self.repository / SPEC)},
            "versions": {"python": "3.14.2", "numpy": "2.4.1"}})
        data = self.manifest.read_bytes()
        self.assertEqual(data, written(manifest))
        self.assertNotIn(b"\r", data)
        self.assertNotIn(self.repository.parent.name.encode("utf-8"), data)
        for place in (None, self.repository):
            code, out, errors = self.tool("dogrula", place)
            self.assertEqual(code, 0, out + errors)
            self.assertEqual(out, f"verified: {MANIFEST} core {core}\n")
        self.assertEqual(list(self.repository.rglob("__pycache__")), [])

    def test_a_changed_code_file(self):
        self.write()
        path = self.code / "evaluation" / "texts.json"
        path.write_bytes(path.read_bytes() + b"\n")
        found = self.differs()
        self.assertIn("files: changed: evaluation/texts.json", found)
        self.assertIn("core_sha256: differs", found)

    def test_an_extra_code_file(self):
        self.write()
        (self.code / "second" / "extra.py").write_bytes(b"# not in the manifest\n")
        self.assertIn("files: extra, not listed: second/extra.py", self.differs())

    def test_a_missing_code_file(self):
        self.write()
        (self.code / "evaluation" / "texts.json").unlink()
        self.assertIn("files: listed, not there: evaluation/texts.json", self.differs())

    def test_the_frozen_files(self):
        self.write()
        changed = self.repository / "audit" / "v06" / "auc.py"
        changed.write_bytes(changed.read_bytes() + b"\n# changed\n")
        (self.repository / "audit" / "extra.py").write_bytes(b"# not in the manifest\n")
        (self.repository / "tesaron" / "smoke.py").unlink()
        found = self.differs()
        for line in ("frozen: changed: audit/v06/auc.py", "frozen: extra, not listed: audit/extra.py",
                     "frozen: listed, not there: tesaron/smoke.py", "core_sha256: differs"):
            self.assertIn(line, found)

    def test_a_changed_document(self):
        self.write()
        (self.repository / PREREG).write_bytes(b"Another pre-registration.\n")
        self.assertEqual(self.differs(), [f"documents: changed: {PREREG}"])
        (self.repository / SPEC).unlink()
        found = self.differs()
        self.assertIn(f"documents: changed: {PREREG}", found)
        self.assertIn(f"documents: listed, not there: {SPEC}", found)

    def test_a_wrong_core(self):
        manifest = self.write()
        self.manifest.write_bytes(written({**manifest, "core_sha256": "0" * 64}))
        found = self.differs()
        self.assertEqual(found[0], "core_sha256: differs")
        self.assertEqual(found[1:], ["the driver refuses the manifest: the core hash of the manifest is not that of "
                                     "its files"])

    def test_the_other_fields(self):
        manifest = self.write()
        cases = {
            "purpose: differs": {**manifest, "purpose": "another"},
            "namespace: differs": {**manifest, "namespace": "gate"},
            "versions: changed: numpy": {**manifest, "versions": {**manifest["versions"], "numpy": "2.4.2"}},
            "date: not a field of a manifest": {**manifest, "date": "today"},
            "versions: not in the manifest": {k: v for k, v in manifest.items() if k != "versions"},
        }
        for line, other in cases.items():
            with self.subTest(line=line):
                self.manifest.write_bytes(written(other))
                self.assertIn(line, self.differs())

    def test_another_form_of_the_manifest(self):
        manifest = self.write()
        self.manifest.write_bytes(json.dumps(manifest).encode("utf-8"))
        self.assertEqual(self.differs(), ["the manifest is not in its written form"])
        self.manifest.write_bytes(b"[]\n")
        self.assertEqual(self.differs(), ["the manifest is not a JSON object"])

    def test_no_manifest(self):
        self.refused("dogrula", "no manifest")


class Refusals(Copy):
    def test_an_existing_manifest_is_refused(self):
        self.manifest.write_bytes(b"made before\n")
        self.refused("yaz", "the manifest exists already")
        self.assertEqual(self.manifest.read_bytes(), b"made before\n")

    def test_angle_brackets(self):
        for name in (PREREG, SPEC):
            for mark in ("⟨", "⟩"):
                with self.subTest(document=name, mark=mark):
                    path = self.repository / name
                    before = path.read_bytes()
                    path.write_bytes(before + f"to be filled {mark}\n".encode("utf-8"))
                    self.refused("yaz", f"a document holds a place to be filled: {name}")
                    self.assertFalse(self.manifest.exists())
                    path.write_bytes(before)

    def test_a_missing_document(self):
        for name in (PREREG, SPEC):
            with self.subTest(document=name):
                path = self.repository / name
                before = path.read_bytes()
                path.unlink()
                self.refused("yaz", f"a document is missing: {name}")
                self.assertFalse(self.manifest.exists())
                path.write_bytes(before)

    def test_byte_code_in_the_code_folder(self):
        for package in ("evaluation", "araclar", "tests"):
            with self.subTest(folder=package):
                cache = self.code / package / "__pycache__"
                cache.mkdir(parents=True)
                self.refused("yaz", "byte code lies in the code folder")
                self.assertFalse(self.manifest.exists())
                cache.rmdir()

    def test_another_place_of_the_packages(self):
        self.assertNotEqual(FROZEN.resolve(), self.repository)
        for place in (FROZEN, self.repository.parent / "nowhere", ""):
            with self.subTest(place=str(place)):
                self.refused("yaz", "TESARON_FROZEN names another place", place)
                self.assertFalse(self.manifest.exists())
        self.write()
        self.refused("dogrula", "TESARON_FROZEN names another place", FROZEN)


# ------------------------------------------------------------------------------------------------ broken forms
WRITTEN, REFUSALS = "tests.test_dondur.Written.", "tests.test_dondur.Refusals."

VARIANTS = (  # (what is broken, the changes of the tool's text, the test that must catch it)
    ("changed entries of a group not compared",
     (("elif now[key][name] != then[key][name]:", "elif False:"),), WRITTEN + "test_a_changed_document"),
    ("the driver's permit not asked",
     (("_, core = kosu.permit_and_core(MANIFEST)", 'core = now["core_sha256"]'),), WRITTEN + "test_a_wrong_core"),
    ("an existing manifest overwritten",
     (("if MANIFEST.exists():", "if False:"),
      ("if not kosu.study.write_new(MANIFEST, data):", "if not MANIFEST.write_bytes(data):")),
     REFUSALS + "test_an_existing_manifest_is_refused"),
    ("angle brackets accepted", (('UNFILLED = ("⟨", "⟩")', "UNFILLED = ()"),), REFUSALS + "test_angle_brackets"),
    ("byte code accepted", (("if caches:", "if False:"),), REFUSALS + "test_byte_code_in_the_code_folder"),
    ("TESARON_FROZEN taken as it is",
     (("if not named or Path(named).resolve() != REPOSITORY:", "if False:"),
      ("if Path(kosu.adapter.FROZEN_REPOSITORY).resolve() != REPOSITORY:", "if False:")),
     REFUSALS + "test_another_place_of_the_packages"),
    ("the adapter's default instead of this repository",
     (('os.environ.setdefault("TESARON_FROZEN"', 'os.environ.get("TESARON_FROZEN"'),),
     WRITTEN + "test_written_then_verified"),
)


def run(test_id: str) -> unittest.TestResult:
    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromName(test_id).run(result)
    return result


class BrokenTool(unittest.TestCase):
    def test_every_broken_variant_is_caught_by_its_named_test(self):
        for name, changes, test_id in VARIANTS:
            with self.subTest(variant=name, test=test_id):
                clean = run(test_id)
                self.assertEqual((clean.testsRun, clean.errors, clean.failures, clean.skipped), (1, [], [], []))
                with mock.patch.object(Copy, "CHANGES", changes):
                    broken = run(test_id)
                self.assertEqual([text for _, text in broken.errors], [], "stopped with another error")
                self.assertGreaterEqual(len(broken.failures), 1, "not caught")


if __name__ == "__main__":
    unittest.main()
