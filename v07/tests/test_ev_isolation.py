"""Isolation of part 1 of the package (task test 7): the source of its five modules imports and names nothing that holds
content labels or reliabilities, and no function of them takes them. Other modules of the package are not read here."""

from __future__ import annotations

import ast
import inspect
import re
import unittest
from pathlib import Path

import evaluation
from evaluation import degrees, forms, ranking, scoring

PART_1 = ("__init__.py", "degrees.py", "forms.py", "ranking.py", "scoring.py")
SOURCES = [Path(evaluation.__file__).with_name(name) for name in PART_1]
STANDARD = {"__future__", "bisect", "collections", "dataclasses", "fractions", "functools", "itertools", "math",
            "numpy"}
ALLOWED = {  # module: names that may be imported from it (None: any name)
    "worldgen": {"adapter", "measures", "serialize"},
    "evaluation": {"as_adapted", "check_degrees", "forms"},  # no other module of the package
    "audit.v04.diagnosis": {"KIND_CLS", "kind_of"},
    "audit.v05.estimator": {"ALPHA_E", "estimate_support"},
    "audit.v06.estimate": {"equal_c"},
    "audit.v06.groups": {"GROUPS", "assign_groups"},
    "audit.v06.scores": {"claim_scores", "initial_facts"},
    "audit.v06.units": {"relation_units"},
    "tesaron.decoder.datalog": {"instantiate", "is_variable"},
    "tesaron.degrees": {"Membership"},
    "tesaron.enums": {"Channel", "ComputationalStatus", "EpistemicStatus"},
}
FORBIDDEN = re.compile(r"scoring_data|ScoringData|true_atom|truth|reliabilit|audit_data|AuditData|flips|spec1|spec2|"
                       r"\bgates\b|eligibility|generate|sealed|calibration", re.IGNORECASE)


class Isolation(unittest.TestCase):
    def test_the_five_files_exist(self):
        self.assertEqual([p.name for p in SOURCES if p.is_file()], list(PART_1))

    def test_imports_are_on_the_list(self):
        for path in SOURCES:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    modules = [(alias.name, set()) for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    self.assertEqual(node.level, 0, path.name)
                    modules = [(node.module, {alias.name for alias in node.names})]
                else:
                    continue
                for module, names in modules:
                    with self.subTest(file=path.name, module=module):
                        if module in STANDARD:
                            continue
                        self.assertIn(module, ALLOWED)
                        if ALLOWED[module] is not None:
                            self.assertTrue(names, "a plain import of a project module")
                            self.assertEqual(names - ALLOWED[module], set())

    def test_no_forbidden_name_and_no_file_access(self):
        for path in SOURCES:
            text = path.read_text(encoding="utf-8")
            with self.subTest(file=path.name):
                self.assertEqual(FORBIDDEN.findall(text), [])
                calls = {n.func.id for n in ast.walk(ast.parse(text))
                         if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
                self.assertEqual(calls & {"open", "eval", "exec", "__import__"}, set())

    def test_parameters_of_the_public_functions(self):
        expected = {
            degrees.degrees: ("world", "arm", "method"), degrees.exact_degrees: ("world", "arm", "method"),
            forms.build: ("world",), forms.evaluate: ("forms", "degrees"),
            scoring.general: ("world", "degrees"), scoring.fast: ("world", "degrees"),
            ranking.G: ("degrees", "accuracies"), ranking.M: ("scores", "labels"),
            ranking.delta: ("forms", "labels", "degrees", "method"),
            ranking.permutation_mean: ("forms", "labels", "degrees", "method"),
        }
        for function, names in expected.items():
            self.assertEqual(tuple(inspect.signature(function).parameters), names, function.__name__)


if __name__ == "__main__":
    unittest.main()
