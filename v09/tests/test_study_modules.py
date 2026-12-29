"""Which modules the programs load: every name of v09 is the module of v09 (none of v07 or v08 in its place), the
driver loads nothing of the development runs or of the gate, and every file of v07 and v08 that a program or the gate
loads is listed by the manifest. Each question is asked of a new process."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import unittest

from study_common import V09

import locate

from course import manifest

PROGRAMS = """
import json, sys
import run_study, freeze, find_copies
from course import driver, record, learn_process
from evaluation import learn_process as frozen
from finding import values
from sharing import learn as sharing_learn
from facts import learn as facts_learn
"""
REPORT = """
found = {name: module.__file__ for name, module in list(sys.modules.items()) if getattr(module, "__file__", None)}
"""


def ask(code: str):
    done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, encoding="utf-8", cwd=V09,
                          env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}, timeout=300)
    if done.returncode != 0:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


def own_names() -> dict:
    """{module name: file} of everything that v09 holds, its tests left out."""
    out = {}
    for path in V09.rglob("*.py"):
        parts = path.relative_to(V09).with_suffix("").parts
        if parts[0] == "tests":
            continue
        out[".".join(parts[:-1] if parts[-1] == "__init__" else parts)] = path.resolve()
    return out


def relative(files, root) -> set:
    from pathlib import Path

    return {Path(f).resolve().relative_to(root).as_posix() for f in files if Path(f).resolve().is_relative_to(root)}


def listed() -> set:
    return set(manifest.v07_hashes()) | set(manifest.v08_hashes())


class Loaded(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.found = ask(PROGRAMS + REPORT + "found['v08_find_copies'] = find_copies.tool.__file__\n"
                        "print(json.dumps(found))")

    def test_a_module_of_v09_is_not_replaced(self):
        from pathlib import Path

        own = own_names()
        self.assertGreater(len(own), 30)
        for name, file in self.found.items():
            if name in own:
                self.assertEqual(Path(file).resolve(), own[name], name)
        for name in ("run_study", "freeze", "find_copies", "course.driver", "second.generator", "finding.tables",
                     "worlds.spec3"):
            self.assertIn(name, self.found)

    def test_the_driver_loads_nothing_of_the_development_runs_or_the_gate(self):
        heads = {name.partition(".")[0] for name in self.found}
        self.assertFalse(heads & {"explore", "choice", "gatetest", "run_gate"})

    def test_every_loaded_file_of_v07_and_v08_is_listed(self):
        loaded = relative(self.found.values(), locate.REPOSITORY.resolve())
        earlier = {name for name in loaded if name.startswith(("v07/", "v08/"))}
        self.assertIn("v08/find_copies.py", earlier)
        self.assertIn("v07/evaluation/study.py", earlier)
        self.assertEqual(earlier - listed(), set())
        own = relative(own_names().values(), locate.REPOSITORY.resolve())  # not empty where v09 lies in the repository
        self.assertEqual({name for name in loaded - own if not name.startswith(("v07/", "v08/", "audit/", "tesaron/"))},
                         set())

    def test_every_file_of_v08_that_is_listed_is_loaded(self):
        loaded = relative(self.found.values(), locate.REPOSITORY.resolve())
        self.assertEqual({f"v08/{name}" for name in manifest.V08_FILES} - loaded, set())

    def test_the_files_of_the_gate_are_listed(self):
        if not (V09 / "run_gate.py").is_file():
            self.skipTest("there is no run_gate.py beside this code")
        named = ask("import json, run_gate\nprint(json.dumps(sorted(run_gate.CODE)))")
        files = set(manifest.code_hashes()) | set(manifest.frozen_hashes())
        self.assertIn("v07/araclar/kapi.py", named)
        self.assertEqual(set(named) - files, set())


if __name__ == "__main__":
    unittest.main()
