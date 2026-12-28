"""`paths.py` in a temporary folder tree: the environment variable, the parent folder, neither."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

V08 = Path(__file__).resolve().parent.parent
SHOW = "import os, sys, paths\nprint(paths.REPOSITORY)\nprint(os.environ['TESARON_FROZEN'])\nprint(sys.path[-1])\n" \
       "print(sys.dont_write_bytecode)"


class Paths(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="_tmp_", dir=V08)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()

    def tree(self, name: str, markers=("v07", "audit", "tesaron")) -> Path:
        """A folder with `markers` and a `v08\\` that holds paths.py."""
        root = self.folder / name
        for part in (*markers, "v08"):
            (root / part).mkdir(parents=True)
        shutil.copyfile(V08 / "paths.py", root / "v08" / "paths.py")
        return root

    def run_in(self, root: Path, named: Path | None) -> subprocess.CompletedProcess:
        environment = {k: v for k, v in os.environ.items() if k.upper() != "TESARON_FROZEN"}
        if named is not None:
            environment["TESARON_FROZEN"] = str(named)
        return subprocess.run([sys.executable, "-B", "-c", SHOW], cwd=root / "v08", env=environment,
                              capture_output=True, text=True, timeout=60)

    def found(self, result: subprocess.CompletedProcess, root: Path):
        self.assertEqual(result.returncode, 0, result.stderr)
        repository, variable, last, no_byte_code = result.stdout.splitlines()
        self.assertEqual(Path(repository).resolve(), root)
        self.assertEqual(Path(variable).resolve(), root)
        self.assertEqual(Path(last).resolve(), root / "v07")
        self.assertEqual(no_byte_code, "True")

    def refused(self, result: subprocess.CompletedProcess):
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("RepositoryNotFound", result.stderr)

    def test_the_parent_folder(self):
        root = self.tree("repository")
        self.found(self.run_in(root, None), root)

    def test_the_variable_comes_first(self):
        named, other = self.tree("named"), self.tree("other")
        self.found(self.run_in(other, named), named)

    def test_neither(self):
        self.refused(self.run_in(self.tree("elsewhere", markers=()), None))
        self.refused(self.run_in(self.tree("partial", markers=("v07", "audit")), None))

    def test_a_wrong_variable_is_not_passed_over(self):
        self.refused(self.run_in(self.tree("repository"), self.folder / "nothing"))
