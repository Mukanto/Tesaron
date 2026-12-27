"""Task test 6: what is refused. A refusal does not stop the run: nothing is written."""

from __future__ import annotations

import json
import platform
import shutil
import subprocess
import sys
import unittest
from unittest import mock

import numpy

from araclar import kosu
from evaluation import seal, study
from tests import test_ev5_common as common


class Manifests(common.Guarded):
    def refused(self, folder, manifest, salt=None, out=None) -> str:
        out = folder / "study" if out is None else out
        code, printed = common.run("hazirla", "--manifest", manifest, "--salt",
                                   common.write_salt(folder) if salt is None else salt, "--cikti", out)
        self.assertEqual(code, kosu.REFUSED, printed)
        self.assertFalse((out / kosu.PLAN).exists())
        return printed

    def test_no_manifest(self):
        folder = self.folder()
        self.assertIn("no manifest", self.refused(folder, folder / "nothing.json"))

    def test_a_wrong_manifest(self):
        files = kosu.code_hashes()
        cases = {
            "purpose": dict(purpose="TESARON-V07-OTHER"),
            "namespace": dict(namespace="gate"),
            "a changed module": dict(files={**files, "evaluation/forms.py": "0" * 64}),
            "a changed texts.json": dict(files={**files, "evaluation/texts.json": "0" * 64}),
            "a missing file": dict(files={**files, "evaluation/none.py": "0" * 64}),
            "another core": dict(core_sha256="0" * 64),
        }
        for unlisted in ("evaluation/verdict.py", "evaluation/texts.json", "second/generator.py", "araclar/kosu.py",
                         "worldgen/spec2.py"):
            cases[f"unlisted {unlisted}"] = dict(files={k: v for k, v in files.items() if k != unlisted})
        for name, over in cases.items():
            with self.subTest(case=name):
                folder = self.folder()
                manifest = common.write_manifest(folder, over.pop("files", None), **over)
                self.refused(folder, manifest)
        folder = self.folder()
        (folder / "manifest.json").write_text("not JSON", encoding="utf-8")
        self.refused(folder, folder / "manifest.json")

    def test_the_right_core_may_be_written_in_the_manifest(self):
        folder = self.folder()
        self.refused(folder, common.write_manifest(folder, core_sha256=kosu.core_hash(kosu.code_hashes())))  # no frozen
        manifest = common.write_manifest(folder, core_sha256=kosu.core_hash(kosu.code_hashes(), kosu.frozen_hashes()))
        code, printed = common.run("hazirla", "--manifest", manifest, "--salt", common.write_salt(folder), "--cikti",
                                   folder / "study")
        self.assertEqual(code, kosu.OK, printed)

    def test_a_wrong_salt(self):
        for text in ("A" * 64, "a" * 63, "a" * 65, "a" * 64 + " "):
            folder = self.folder()
            self.refused(folder, common.write_manifest(folder), salt=common.write_salt(folder, text))
        folder = self.folder()
        self.refused(folder, common.write_manifest(folder), salt=folder / "no-salt")

    def test_an_existing_folder(self):
        folder = self.folder()
        (folder / "study").mkdir()
        self.assertIn("exists", self.refused(folder, common.write_manifest(folder)))
        self.assertEqual(list((folder / "study").iterdir()), [])
        code, printed = common.run("prova", "--cikti", folder / "study")
        self.assertEqual(code, kosu.REFUSED, printed)

    def test_too_little_disk_space(self):
        folder = self.folder()
        usage = shutil.disk_usage(folder)._replace(free=kosu.MIN_FREE_BYTES - 1)
        with mock.patch.object(shutil, "disk_usage", lambda _: usage):
            self.assertIn("free", self.refused(folder, common.write_manifest(folder)))

    def test_another_python_or_numpy(self):
        folder = self.folder()
        out = common.prepared(folder)
        rehearsal = common.rehearsal_folder(folder)
        for patch in (mock.patch.object(platform, "python_version", lambda: "3.14.3"),
                      mock.patch.object(numpy, "__version__", "2.4.2")):
            with patch:
                self.assertIn("needs Python 3.14.2", self.refused(folder, common.write_manifest(folder),
                                                                  out=folder / "other"))
                for command in (("parca", "--cikti", out, "--cift", "0:1"), ("birlestir", "--cikti", out),
                                ("parca", "--cikti", rehearsal, "--cift", "0:1"),
                                ("prova", "--cikti", folder / "p")):
                    code, printed = common.run(*command)
                    self.assertEqual(code, kosu.REFUSED, printed)
                    self.assertIn("needs Python", printed)
        self.assertEqual(common.records(out), {})

    def test_a_manifest_that_changes_after_hazirla(self):
        folder = self.folder()
        out = common.prepared(folder)
        manifest = folder / "manifest.json"
        text = manifest.read_text(encoding="utf-8")
        for changed in (text + " ", text.replace(seal.PURPOSE, "x")):
            manifest.write_text(changed, encoding="utf-8")
            code, printed = common.run("parca", "--cikti", out, "--cift", "0:1")
            self.assertEqual(code, kosu.REFUSED, printed)
        manifest.unlink()
        code, printed = common.run("parca", "--cikti", out, "--cift", "0:1")
        self.assertEqual(code, kosu.REFUSED, printed)
        self.assertFalse((out / study.STOP).exists())

    def test_a_changed_plan(self):
        out = common.prepared(self.folder())
        plan = json.loads((out / kosu.PLAN).read_text(encoding="utf-8"))
        for key, value in (("seeds", plan["seeds"][::-1]), ("salt", "0" * 64), ("N", 999), ("mod", "PROVA")):
            (out / kosu.PLAN).write_bytes(study.to_bytes({**plan, key: value}))
            code, printed = common.run("parca", "--cikti", out, "--cift", "0:1")
            self.assertEqual(code, kosu.REFUSED, f"{key}: {printed}")

    def test_a_range_outside_the_schedule(self):
        out = common.prepared(self.folder())
        for deney in ("0:1001", "3:3", "1000:1001"):
            code, printed = common.run("parca", "--cikti", out, "--cift", deney)
            self.assertEqual(code, kosu.REFUSED, printed)


class ChangedCode(common.Guarded):
    """A copy of the code in a folder of its own, changed after `hazirla`. The copy's generator of study pairs is made to
    fail, so that a missing refusal could not generate one."""

    def setUp(self):
        super().setUp()
        self.copy = self.folder() / "code"
        for name in kosu.CODE_PACKAGES:
            shutil.copytree(common.ROOT / name, self.copy / name, ignore=shutil.ignore_patterns("__pycache__"))
        (self.copy / "araclar").mkdir()
        shutil.copy(common.ROOT / "araclar" / "kosu.py", self.copy / "araclar")
        with open(self.copy / "worldgen" / "spec2.py", "ab") as handle:
            handle.write(b"\ndef GenerateNormalPairV2(*_):\n    raise AssertionError('no study world in a test')\n")

    def command(self, *argv) -> tuple:
        worker = common.child(*argv, root=self.copy)
        out, errors = worker.communicate(timeout=120)
        return worker.returncode, out + errors

    def test_a_changed_module_or_texts_file(self):
        files = {p.relative_to(self.copy).as_posix(): kosu._sha256(p)
                 for p in self.copy.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
        folder = self.copy.parent
        out = folder / "study"
        code, printed = self.command("hazirla", "--manifest", common.write_manifest(folder, files), "--salt",
                                     common.write_salt(folder), "--cikti", out)
        self.assertEqual(code, kosu.OK, printed)
        for changed in ("evaluation/texts.json", "evaluation/verdict.py", "second/generator.py", "araclar/kosu.py"):
            with self.subTest(file=changed):
                path = self.copy / changed
                before = path.read_bytes()
                path.write_bytes(before + b"\n")
                for command in (("parca", "--cikti", out, "--cift", "0:1"), ("birlestir", "--cikti", out)):
                    code, printed = self.command(*command)
                    self.assertEqual(code, kosu.REFUSED, printed)
                    self.assertIn(f"the code differs from that of the plan: {changed}", printed)
                path.write_bytes(before)
        self.assertEqual(common.records(out), {})


class Sets(common.Guarded):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        with mock.patch.object(study, "clock", lambda: 0.0):
            cls.whole = common.write_records(common.rehearsal_folder(cls.base, "whole"))

    def merged(self, change) -> tuple:
        out = self.folder() / "set"
        shutil.copytree(self.whole, out)
        change(out / study.RECORDS)
        code, printed = common.run("birlestir", "--cikti", out)
        self.assertFalse((out / kosu.RESULT_JSON).exists())
        self.assertFalse((out / kosu.REPORT).exists())
        return code, printed, out

    def test_999_records(self):
        code, printed, out = self.merged(lambda folder: (folder / study.record_name(999)).unlink())
        self.assertEqual((code, printed), (kosu.REFUSED, "refused: 1 pair records are missing, the first is 999\n"))
        self.assertFalse((out / study.STOP).exists())

    def test_1001_records(self):
        def one_more(folder):
            data = json.loads((folder / study.record_name(0)).read_text(encoding="utf-8"))
            (folder / study.record_name(1000)).write_bytes(study.to_bytes({**data, "index": 1000}))

        code, printed, out = self.merged(one_more)
        self.assertEqual(code, kosu.REFUSED, printed)
        self.assertFalse((out / study.STOP).exists())

    def test_a_record_of_another_run(self):
        def changed(key, value):
            def change(folder):
                path = folder / study.record_name(3)
                data = json.loads(path.read_text(encoding="utf-8"))
                path.write_bytes(study.to_bytes({**data, key: value}))

            return change

        for key, value in (("kosu", "0" * 64), ("code_sha256", "0" * 64), ("mod", "study"), ("seed", "12"),
                           ("index", 4)):  # index 4 with the seed of pair 3: not the seed of pair 4
            with self.subTest(key=key):
                code, printed, out = self.merged(changed(key, value))
                self.assertEqual(code, kosu.REFUSED, printed)
                self.assertFalse((out / study.STOP).exists())

    def test_an_unreadable_record(self):
        code, printed, out = self.merged(lambda folder: (folder / study.record_name(3)).write_bytes(b"{"))
        self.assertEqual(code, kosu.REFUSED, printed)
        self.assertFalse((out / study.STOP).exists())

    def test_a_worker_refuses_a_record_of_another_run(self):
        out = self.folder() / "set"
        shutil.copytree(self.whole, out)
        path = out / study.RECORDS / study.record_name(3)
        data = path.read_bytes().replace(b'"mod": "PROVA"', b'"mod": "other"')
        path.write_bytes(data)
        code, printed = common.run("parca", "--cikti", out, "--cift", "3:4")
        self.assertEqual(code, kosu.REFUSED, printed)
        self.assertEqual(path.read_bytes(), data)

    def test_yinele_needs_a_result_and_a_new_place(self):
        out = self.folder() / "set"
        shutil.copytree(self.whole, out)
        code, printed = common.run("yinele", "--cikti", out, "--yeni", out.parent / "new")
        self.assertEqual(code, kosu.REFUSED, printed)
        code, printed = common.run("birlestir", "--cikti", out)
        self.assertEqual(code, kosu.OK, printed)
        other = out.parent / "other"
        other.mkdir()
        for new in (out, out / "inside", other):
            code, printed = common.run("yinele", "--cikti", out, "--yeni", new)
            self.assertEqual(code, kosu.REFUSED, printed)


if __name__ == "__main__":
    unittest.main()
