"""The independence boundary of `audit/v06/indep/` (PREREG_v0.6 Appendix A): a static scan of the import graph. The package imports
none of `tesaron.decoder`, `tesaron.encoder`, `tesaron.belnap` nor any production module whose result it verifies, directly or
through anything it imports; it uses only the standard library, NumPy, its own modules and, as data types, `tesaron` atoms, enums,
degrees, meaning units and worlds, and `audit/indep`."""

import ast
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEP = ROOT / "audit" / "v06" / "indep"
FORBIDDEN_PREFIXES = ("tesaron.decoder", "tesaron.encoder", "tesaron.belnap")
FORBIDDEN_MODULES = ("audit.v06.confirm", "audit.v06.scores", "audit.v06.universe", "audit.v06.groups", "audit.v06.auc",
                     "audit.v06.estimate", "audit.v06.pairs", "audit.v06.folds", "audit.v06.units", "audit.v06.ttest",
                     "audit.v05.statements", "audit.v05.estimator", "audit.v04.diagnosis")
ALLOWED_PREFIXES = ("audit.v06.indep", "audit.indep", "numpy", "tesaron.atoms", "tesaron.enums", "tesaron.degrees", "tesaron.meaning",
                    "tesaron.worlds")


def imports_of(source: str, package: str) -> set:
    """Every module name the source can import: `import x`, `from x import y` (as x and x.y), relative imports resolved."""
    out = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            out.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split(".")
                base = base[: len(base) - (node.level - 1)]
                mod = ".".join(base + ([node.module] if node.module else []))
            else:
                mod = node.module or ""
            out.add(mod)
            out.update(f"{mod}.{a.name}" for a in node.names)
    return out


def violations(modules) -> list:
    bad = []
    for m in modules:
        if m.startswith(FORBIDDEN_PREFIXES) or any(m == f or m.startswith(f + ".") for f in FORBIDDEN_MODULES):
            bad.append(m)
    return bad


def module_path(name: str):
    p = ROOT.joinpath(*name.split("."))
    if (p / "__init__.py").exists():
        return p / "__init__.py"
    return p.with_suffix(".py") if p.with_suffix(".py").exists() else None


def reachable(start: str) -> set:
    seen, stack = set(), [start]
    while stack:
        mod = stack.pop()
        if mod in seen or not mod.startswith(("audit", "tesaron")):
            continue
        path = module_path(mod)
        if path is None:
            continue
        seen.add(mod)
        parts = mod.split(".")
        stack += [".".join(parts[:k]) for k in range(1, len(parts))]
        package = mod if path.name == "__init__.py" else mod.rsplit(".", 1)[0]
        stack += list(imports_of(path.read_text(encoding="utf-8"), package))
    return seen


class ScannerTests(unittest.TestCase):
    def test_the_scanner_finds_each_kind_of_forbidden_import(self):
        samples = [
            "import tesaron.decoder.datalog",
            "from tesaron.decoder import datalog",
            "from tesaron.encoder.core import encode",
            "from tesaron import belnap",
            "from tesaron.belnap import interface_facts",
            "from audit.v06 import scores",
            "from audit.v06.confirm.h1 import h1_test",
            "import audit.v06.auc as a",
            "from audit.v05.estimator import estimate_support",
            "from audit.v04 import diagnosis",
            "from audit.v06.ttest import t_cdf",
            "from audit.v06 import estimate, pairs",
        ]
        for text in samples:
            self.assertTrue(violations(imports_of(text, "audit.v06.indep.x")), text)

    def test_a_sibling_with_a_similar_name_is_not_a_violation(self):
        for text in ("from audit.v06.indep import scores", "from audit.v06.indep.auc import auc", "import numpy as np",
                     "from audit.indep.h_closure import brute_force_closure", "from tesaron.atoms import Atom"):
            self.assertEqual(violations(imports_of(text, "audit.v06.indep.x")), [], text)

    def test_a_relative_import_is_resolved(self):
        self.assertTrue(violations(imports_of("from ..confirm import h1", "audit.v06.indep")))
        self.assertEqual(violations(imports_of("from . import auc", "audit.v06.indep")), [])


class IndepPackageTests(unittest.TestCase):
    def files(self):
        files = sorted(INDEP.glob("*.py"))
        self.assertGreaterEqual(len(files), 9)
        return files

    def test_no_direct_import_of_a_forbidden_module(self):
        for path in self.files():
            mods = imports_of(path.read_text(encoding="utf-8"), "audit.v06.indep")
            self.assertEqual(violations(mods), [], path.name)

    def test_only_allowed_imports(self):
        stdlib = set(sys.stdlib_module_names)
        for path in self.files():
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    mods = [("." * node.level) + (node.module or "")]
                else:
                    continue
                for m in mods:
                    if m.startswith("."):
                        continue  # relative imports stay inside the package
                    self.assertTrue(m.split(".")[0] in stdlib or m.startswith(ALLOWED_PREFIXES), f"{path.name}: {m}")

    def test_nothing_forbidden_is_reachable_through_the_import_graph(self):
        for path in self.files():
            name = "audit.v06.indep" + ("" if path.name == "__init__.py" else "." + path.stem)
            self.assertEqual(violations(reachable(name)), [], name)

    def test_the_h3_module_of_f6_is_scanned_and_imports_only_independent_siblings(self):
        """A45: audit.v06.indep.h3 is covered by every scan of this class and uses no production module of the H3 path."""
        self.assertIn("h3.py", [p.name for p in self.files()])
        mods = imports_of((INDEP / "h3.py").read_text(encoding="utf-8"), "audit.v06.indep")
        self.assertEqual(violations(mods), [])
        for m in mods:
            self.assertTrue(m.split(".")[0] in sys.stdlib_module_names or m.startswith("audit.v06.indep"), m)
        for production in ("audit.v06.pairs", "audit.v06.confirm", "audit.v06.scores", "audit.v06.universe", "audit.v06.groups",
                           "audit.v06.auc", "audit.v06.estimate", "audit.v06.folds", "audit.v06.units", "audit.v06.ttest",
                           "audit.v05.statements", "audit.v05.estimator", "audit.v04.diagnosis"):
            self.assertFalse(any(m == production or m.startswith(production + ".") for m in reachable("audit.v06.indep.h3")), production)

    def test_no_dynamic_import_and_no_alias_hiding(self):
        for path in self.files():
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Name):
                    self.assertNotIn(node.id, ("__import__", "importlib", "exec", "eval"), path.name)
                elif isinstance(node, ast.Attribute):
                    self.assertNotIn(node.attr, ("import_module",), path.name)

    def test_the_independent_modules_do_not_read_a_worlds_truth_or_reliabilities(self):
        blocked = {"truth", "true_atoms", "source_reliabilities", "base_facts", "base_classes", "support", "outliers", "overlaps"}
        for path in self.files():
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Attribute):
                    self.assertNotIn(node.attr, blocked, f"{path.name}:{node.lineno}")


if __name__ == "__main__":
    unittest.main()
