"""Task test 5: the modules that learn and score neither import `truth` nor name scoring data, `truth` is imported by
`pair` alone, and the learning process does not even load it."""

from __future__ import annotations

import ast
import inspect
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

import evaluation
from evaluation import arms, learn_process, truth

PACKAGE = Path(evaluation.__file__).parent
BLIND = ("degrees.py", "forms.py", "scoring.py", "ranking.py", "arms.py", "learn_process.py")
NAMES = re.compile(r"scoring_data|ScoringData|true_atom|truth|reliabilities|audit_data|AuditData")


def imported(path: Path) -> set:
    """Every module name and imported name of a source file, as dotted strings."""
    out = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            out |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            out |= {node.module} | {f"{node.module}.{alias.name}" for alias in node.names}
    return out


class Isolation(unittest.TestCase):
    def test_the_blind_modules_name_no_scoring_data(self):
        for name in BLIND:
            path = PACKAGE / name
            with self.subTest(file=name):
                self.assertEqual(NAMES.findall(path.read_text(encoding="utf-8")), [])
                modules = imported(path)
                self.assertFalse(modules & {"evaluation.truth", "evaluation.pair", "evaluation.seal"})
                self.assertFalse([m for m in modules if re.search(r"spec1|spec2|gates|eligibility|verify", m)])
                calls = {n.func.id for n in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                         if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
                self.assertEqual(calls & {"open", "eval", "exec", "__import__"}, set())

    def test_truth_is_imported_by_pair_alone(self):
        importers = [p.name for p in sorted(PACKAGE.rglob("*.py")) if "evaluation.truth" in imported(p)]
        self.assertEqual(importers, ["pair.py"])

    def test_the_seal_is_filled_by_pair_alone(self):
        users = [p.name for p in sorted(PACKAGE.rglob("*.py"))
                 if p.name != "seal.py" and "_seal(" in p.read_text(encoding="utf-8")]
        self.assertEqual(users, ["pair.py"])

    def test_the_learning_takes_the_system_input_of_a_and_nothing_else(self):
        self.assertEqual(tuple(inspect.signature(arms.learn).parameters), ("system_input_A", "arm", "ways"))
        self.assertEqual(tuple(inspect.signature(learn_process.learn_separately).parameters),
                         ("system_input_A", "ways"))
        self.assertEqual(tuple(inspect.signature(truth.labels).parameters), ("world", "adapted", "closed"))

    def test_the_learning_process_does_not_load_them(self):
        code = "import sys, evaluation.learn_process; print(' '.join(sorted(sys.modules)))"
        done = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True,
                              cwd=PACKAGE.parent, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertEqual(done.returncode, 0, done.stderr)
        loaded = set(done.stdout.split())
        self.assertIn("evaluation.degrees", loaded)
        for name in ("evaluation.truth", "evaluation.pair", "evaluation.seal", "worldgen.spec1", "worldgen.spec2",
                     "worldgen.gates", "worldgen.eligibility", "worldgen.verify"):
            with self.subTest(module=name):
                self.assertNotIn(name, loaded)


if __name__ == "__main__":
    unittest.main()
