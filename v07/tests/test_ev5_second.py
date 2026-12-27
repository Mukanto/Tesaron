"""Task test 2: `second.generator` gives the bytes of `worldgen` and takes nothing from it.

Diagnostic pairs under `evaluation-part5/`; no value of a pair is computed."""

from __future__ import annotations

import ast
import hashlib
import subprocess
import sys
import unittest
from pathlib import Path

import second
from second import generator
from worldgen import gates, spec2

from evaluation import study
from tests import test_ev5_common as common

WHERE = dict(namespace="diagnostic", prefix="evaluation-part5/")


def first(pair) -> dict:
    out = {}
    for W in "AB":
        tables = spec2.tables(getattr(pair, W))
        out[W] = {name: tables[name] for name in generator.TABLES}
    return out


class SecondGenerator(unittest.TestCase):
    def check(self, mine: dict, theirs: dict, tag):
        for W in "AB":
            self.assertEqual(sorted(mine[W]), sorted(generator.TABLES))
            for name in generator.TABLES:
                self.assertTrue(mine[W][name] == theirs[W][name], f"different bytes: {tag} {W} {name}")

    def test_all_eight_tables_at_the_locked_setting(self):
        for seed in (*range(11), 2**127 + 5):
            with self.subTest(seed=seed):
                mine = generator.tables(seed, "diagnostic", "evaluation-part5/", 2, 40)
                self.check(mine, first(spec2.generate_pair(seed, 2, 40, **WHERE)), seed)

    def test_every_other_setting_of_the_grid(self):
        settings = [(g, J) for g in spec2.G_VALUES for J in spec2.J_VALUES if (g, J) != (2, 40)]
        self.assertEqual(len(settings), 8)
        for g, J in settings:
            for seed in (0, 1):
                with self.subTest(g=g, J=J, seed=seed):
                    mine = generator.tables(seed, "diagnostic", "evaluation-part5/", g, J)
                    self.check(mine, first(spec2.generate_pair(seed, g, J, **WHERE)), (g, J, seed))

    def test_the_n1_tables_of_the_rehearsal(self):
        for seed in study.pair_seeds("c" * 64, "d" * 64, 3):
            mine = generator.n1_tables(seed, "diagnostic", "evaluation-part5/", 2, 40)
            self.check(mine, first(gates.n1_pair(seed, 2, 40, **WHERE)), "n1")

    def test_the_study_compares_and_hashes(self):
        made = study._generate(12, True)
        found = study._check_tables(made, 12, True, 0)
        expected = first(gates.n1_pair(12, 2, 40, **WHERE))
        self.assertEqual(found, {W: {n: hashlib.sha256(expected[W][n]).hexdigest() for n in generator.TABLES}
                                 for W in "AB"})
        with self.assertRaises(study.StudyStop) as caught:
            study._check_tables(made, 13, True, 4)  # the tables of another seed
        self.assertEqual((caught.exception.index, caught.exception.step), (4, "tables"))

    def test_it_imports_the_standard_library_only(self):
        for path in sorted(Path(second.__file__).parent.rglob("*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    modules = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    self.assertEqual(node.level, 0, path.name)
                    modules = [node.module]
                else:
                    continue
                for module in modules:
                    self.assertIn(module.split(".")[0], sys.stdlib_module_names, f"{path.name}: {module}")

    def test_loading_it_loads_nothing_of_the_project(self):
        code = "import sys, second.generator; print(' '.join(sorted(sys.modules)))"
        done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, cwd=common.ROOT,
                              env=common.environment())
        self.assertEqual(done.returncode, 0, done.stderr)
        loaded = {name.split(".")[0] for name in done.stdout.split()}
        self.assertFalse(loaded & {"worldgen", "evaluation", "araclar", "audit", "tesaron", "numpy"})


if __name__ == "__main__":
    unittest.main()
