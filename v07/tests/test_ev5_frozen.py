"""The frozen package is pinned (plan and manifest, files on disk, loaded modules), and the gate's process is untouched
by the driver.

A changed package is a copy in a temporary folder, named through TESARON_FROZEN to a process of its own. Such processes
work on rehearsal folders only, so that a missing refusal could compute N1 pairs and nothing else."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from araclar import kosu
from worldgen import adapter

from evaluation import study
from tests import test_ev5_common as common

FROZEN = Path(adapter.FROZEN_REPOSITORY)
# texts.json with the wording of Appendix A of the pre-registration. The gate pinned an earlier wording; it does not
# read the file.
APPROVED_TEXTS = "9b6374244eb8a17c5e6b1444170af89537c317527a70d8badc027c20e07762e7"


def outside(test: unittest.TestCase) -> Path:
    """A temporary folder outside the frozen repository. `test.folder()` lies in the code folder, and that lies in the
    repository."""
    temporary = tempfile.TemporaryDirectory(prefix="ev5-")
    test.addCleanup(temporary.cleanup)
    place = Path(temporary.name).resolve()
    test.assertFalse(place.is_relative_to(FROZEN.resolve()))
    return place

def stray(name: str, place: Path, *, package: bool = False):
    """`sys.modules` with a module of the frozen name that lies in `place`; with `package` one without `__init__.py`."""
    module = types.ModuleType(name)
    if package:
        module.__path__ = [str(place)]
    else:
        module.__file__ = str(place / "stray.py")
    return mock.patch.dict(sys.modules, {name: module})


class Pinned(common.Guarded):
    def test_every_source_file_of_both_packages_and_nothing_else(self):
        found = kosu.frozen_hashes()
        by_hand = {p.relative_to(FROZEN).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                   for package in ("audit", "tesaron") for p in (FROZEN / package).glob("**/*.py")}
        self.assertEqual(found, by_hand)
        self.assertIn("audit/v06/auc.py", found)
        self.assertIn("tesaron/degrees.py", found)

    def test_the_plans_hold_them_and_the_core_covers_them(self):
        folder = self.folder()
        for out in (common.prepared(folder), common.rehearsal_folder(folder)):
            plan = json.loads((out / kosu.PLAN).read_text(encoding="utf-8"))
            self.assertEqual(plan["frozen_sha256"], kosu.frozen_hashes())
            kosu.Run(out)
        plan = json.loads((folder / "study" / kosu.PLAN).read_text(encoding="utf-8"))
        lines = {**plan["code_sha256"], **{f"frozen/{k}": v for k, v in plan["frozen_sha256"].items()}}
        text = "\n".join(f"{k}:{lines[k]}" for k in sorted(lines))
        self.assertEqual(plan["core_sha256"], hashlib.sha256(text.encode("utf-8")).hexdigest())

    def test_a_wrong_field_frozen_is_refused(self):
        frozen = kosu.frozen_hashes()
        some = "audit/v06/auc.py"
        cases = {
            "no field": None,
            "a file less": {k: v for k, v in frozen.items() if k != some},
            "a file more": {**frozen, "audit/none.py": "0" * 64},
            "another hash": {**frozen, some: "0" * 64},
        }
        for name, over in cases.items():
            with self.subTest(case=name):
                folder = self.folder()
                code, printed = common.run("hazirla", "--manifest", common.write_manifest(folder, frozen=over),
                                           "--salt", common.write_salt(folder), "--cikti", folder / "study")
                self.assertEqual(code, kosu.REFUSED, printed)
                self.assertIn("frozen", printed)
                self.assertFalse((folder / "study").exists())

    def test_a_module_loaded_from_elsewhere_is_refused(self):
        folder = self.folder()
        out = common.write_records(common.rehearsal_folder(folder))
        elsewhere = outside(self)
        compiled = types.ModuleType("audit.compiled")  # inside the repository, but not a source file
        compiled.__file__ = str(FROZEN / "audit" / "compiled.pyc")
        for patch in (stray("audit.stray", elsewhere), stray("tesaron.stray", elsewhere, package=True),
                      mock.patch.dict(sys.modules, {"audit.compiled": compiled})):
            with patch:
                for command in (("parca", "--cikti", out, "--cift", "0:1"), ("birlestir", "--cikti", out),
                                ("prova", "--cikti", folder / "new"),
                                ("hazirla", "--manifest", common.write_manifest(folder), "--salt",
                                 common.write_salt(folder), "--cikti", folder / "study")):
                    code, printed = common.run(*command)
                    self.assertEqual(code, kosu.REFUSED, printed)
                    self.assertIn("loaded from elsewhere", printed)
        self.assertFalse((out / kosu.RESULT_JSON).exists())
        self.assertFalse((folder / "new").exists())
        self.assertFalse((folder / "study").exists())
        with stray("audit.inside", FROZEN / "audit"):
            kosu.check_loaded_modules()  # a source file of the frozen repository

    def test_a_module_elsewhere_inside_the_repository_is_refused(self):
        """The strays are entries of `sys.modules` alone: no file or folder is made."""
        for package, other in (("audit", "tesaron"), ("tesaron", "audit")):
            for name in (package, f"{package}.stray"):
                for place in (FROZEN / "v07" / package, FROZEN, FROZEN / other):
                    for folder in (False, True):
                        with self.subTest(module=name, place=str(place), folder=folder):
                            with stray(name, place, package=folder):
                                with self.assertRaisesRegex(kosu.Refused, f"loaded from elsewhere: {name}$"):
                                    kosu.check_loaded_modules()
            for place in (FROZEN / package, FROZEN / package / "below"):
                for folder in (False, True):
                    with stray(f"{package}.inside", place, package=folder):
                        kosu.check_loaded_modules()  # the package's own folder

    def test_a_module_that_appears_before_the_result_is_written(self):
        folder = self.folder()
        out = common.write_records(common.rehearsal_folder(folder))
        original = kosu.outputs
        late = outside(self) / "late.py"
        with mock.patch.dict(sys.modules):
            def outputs(plan, records):
                made = original(plan, records)
                module = types.ModuleType("audit.late")
                module.__file__ = str(late)
                sys.modules["audit.late"] = module
                return made

            with mock.patch.object(kosu, "outputs", outputs):
                code, printed = common.run("birlestir", "--cikti", out)
        self.assertEqual(code, kosu.REFUSED, printed)
        self.assertIn("audit.late", printed)
        self.assertEqual([n for n in (kosu.RESULT_JSON, kosu.REPORT, kosu.LISTING) if (out / n).exists()], [])


class AnotherPackage(common.Guarded):
    """Processes of their own with a copy of the frozen package."""

    def setUp(self):
        super().setUp()
        self.copy = outside(self) / "frozen"
        for package in kosu.FROZEN_PACKAGES:
            shutil.copytree(FROZEN / package, self.copy / package, ignore=shutil.ignore_patterns("__pycache__"),
                            copy_function=shutil.copyfile)  # without the read-only mark of the repository

    def command(self, *argv, **more) -> tuple:
        worker = common.child(*argv, **more)
        out, errors = worker.communicate(timeout=300)
        return worker.returncode, out + errors

    def test_a_changed_added_or_removed_file(self):
        out = self.copy.parent / "prova"
        made = subprocess.run(
            [sys.executable, "-B", "-c", "import sys; from pathlib import Path; from araclar import kosu; "
             "kosu._create(Path(sys.argv[1]), kosu._plan('PROVA', kosu.REHEARSAL_CORE, kosu.REHEARSAL_SALT))", str(out)],
            cwd=common.ROOT, env=common.environment(TESARON_FROZEN=str(self.copy)), capture_output=True, text=True)
        self.assertEqual(made.returncode, 0, made.stderr)
        where = dict(TESARON_FROZEN=str(self.copy))
        code, printed = self.command("parca", "--cikti", out, "--cift", "2:3", **where)
        self.assertEqual(code, kosu.OK, printed)
        changed, added = self.copy / "audit" / "v06" / "auc.py", self.copy / "tesaron" / "added.py"
        removed = self.copy / "audit" / "v06" / "ttest.py"
        for name, path, content in (("audit/v06/auc.py", changed, changed.read_bytes() + b"\n"),
                                    ("tesaron/added.py", added, b"\n"),
                                    ("audit/v06/ttest.py", removed, None)):
            with self.subTest(file=name):
                before = path.read_bytes() if path.exists() else None
                if content is None:
                    path.unlink()
                else:
                    path.write_bytes(content)
                code, printed = self.command("parca", "--cikti", out, "--cift", "3:4", **where)
                if content is None:  # the import itself may fail before the check: no record either way
                    self.assertNotEqual(code, kosu.OK, printed)
                else:
                    self.assertEqual(code, kosu.REFUSED, printed)
                    self.assertIn(f"the frozen package differs from that of the plan: {name}", printed)
                if before is None:
                    path.unlink()
                else:
                    path.write_bytes(before)
        self.assertEqual(list(common.records(out)), [study.record_name(2)])
        code, printed = self.command("parca", "--cikti", out, "--cift", "3:4")  # the frozen repository itself
        self.assertEqual(code, kosu.OK, printed)  # the same bytes as the copy had when the plan was made

    def test_a_package_found_before_the_frozen_one(self):
        out = common.rehearsal_folder(self.copy.parent)
        code, printed = self.command("parca", "--cikti", out, "--cift", "2:3", PYTHONPATH=str(self.copy))
        self.assertEqual(code, kosu.REFUSED, printed)
        self.assertIn("loaded from elsewhere", printed)
        self.assertEqual(common.records(out), {})


class TheGate(unittest.TestCase):
    def test_a_process_of_the_gate_loads_nothing_of_the_driver(self):
        code = "import sys, araclar.kapi; print(' '.join(sorted(sys.modules)))"
        done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, cwd=common.ROOT,
                              env=common.environment())
        self.assertEqual(done.returncode, 0, done.stderr)
        loaded = set(done.stdout.split())
        self.assertIn("evaluation.gate", loaded)
        for name in ("evaluation.study", "evaluation.tables", "evaluation.learn_process"):
            self.assertNotIn(name, loaded)
        self.assertEqual([name for name in loaded if name.split(".")[0] == "second"], [])

    def test_the_files_the_gate_pinned_are_unchanged(self):
        path = common.ROOT / "tests" / "kapi_sabitleri.json"  # copied from a record of the gate run
        pinned = json.loads(path.read_text(encoding="utf-8"))["code_sha256"]
        self.assertEqual(len(pinned), 27)
        pinned["evaluation/texts.json"] = APPROVED_TEXTS
        now = {name: hashlib.sha256((common.ROOT / name).read_bytes()).hexdigest() for name in pinned}
        differing = sorted(name for name in pinned if now[name] != pinned[name])
        self.assertLessEqual(set(differing), {"evaluation/study.py", "evaluation/tables.py"})


if __name__ == "__main__":
    unittest.main()
