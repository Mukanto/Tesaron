"""v0.6 redaction boundary (PLAN section 7, R1-4): the development runner has no path to the AUC code, to a truth label
or to the generator's reliabilities, and its output layer refuses anything outside the allowlist.

(a) import graph of `audit.v06.dev_runner`; (b) AST scan of the v06 modules reachable from it; (c) the allowlist validator;
(d) a runtime guard on a development world: the World's truth-bearing attributes may be read only inside the frozen v0.5
world builder and validity check (`build_v05`, `check_valid_v05`) and the sealed label interface
`audit.v06.sealed_labels.SealedLabels._truth_values`, never by another v0.6 module; (e) the sealed eligibility module: the
development runner never imports it, it imports no AUC and no metric code, and it reads no truth itself (the labels come from the
label interface, which reads the truth only inside `_truth_values`). The plasmode boundary (the label interface's importers, the
AST scan of the sealed modules) is in tests/test_v06_plasmode_boundary.py.
"""

import ast
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from audit.v04.diagnosis import write_json_new
from audit.v06 import dev_runner as R
from audit.v06.dev_runner import ALLOWED_KEYS, OutputRefused, validate_output
from tesaron.worlds import World

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN_MODULES = ("audit.v06.auc", "audit.v05.runner.arms", "audit.v05.t2")
# The frozen v0.5 world builder reaches tesaron.criterion.metrics through the frozen validity rule (compute_H, which reads
# |H|; audit.v05.density does the same). No v0.6 module imports it; that is asserted below.
FROZEN_METRIC_MODULES = ("tesaron.criterion.metrics",)
FORBIDDEN_ATTRIBUTES = {"truth", "base_facts", "support", "true_atoms", "base_classes", "source_reliabilities", "outliers",
                        "overlaps"}
FORBIDDEN_NAMES = {"support_degrees_from_world"}
BLOCKED = ("truth", "true_atoms", "source_reliabilities", "base_facts", "base_classes", "outliers", "overlaps")


def module_file(name: str):
    p = ROOT.joinpath(*name.split("."))
    if (p / "__init__.py").exists():
        return p / "__init__.py"
    return p.with_suffix(".py") if p.with_suffix(".py").exists() else None


def direct_imports(name: str) -> set:
    path = module_file(name)
    tree = ast.parse(path.read_text(encoding="utf-8"))
    pkg = name if path.name == "__init__.py" else name.rsplit(".", 1)[0]
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = pkg.split(".")
                base = base[: len(base) - (node.level - 1)]
                mod = ".".join(base + ([node.module] if node.module else []))
            else:
                mod = node.module or ""
            out.add(mod)
            out.update(f"{mod}.{a.name}" for a in node.names)
    return out


def import_graph(root: str) -> dict:
    """{module: the module that first imported it} over the `audit` and `tesaron` packages, including parent packages."""
    seen: dict = {}
    stack = [(root, None)]
    while stack:
        mod, parent = stack.pop()
        if mod in seen or not mod.startswith(("audit", "tesaron")) or module_file(mod) is None:
            continue
        seen[mod] = parent
        parts = mod.split(".")
        stack += [(".".join(parts[:k]), mod) for k in range(1, len(parts))]
        stack += [(i, mod) for i in direct_imports(mod)]
    return seen


class ImportBoundaryTests(unittest.TestCase):
    def test_a_no_path_to_the_auc_code(self):
        graph = import_graph("audit.v06.dev_runner")
        self.assertIn("audit.v06.dev_runner", graph)
        self.assertIn("audit.v06.structural", graph)
        self.assertIn("audit.v06.density", graph)
        for bad in FORBIDDEN_MODULES:
            self.assertFalse([m for m in graph if m == bad or m.startswith(bad + ".")], bad)
        metric = [m for m in graph if "metric" in m and m not in FROZEN_METRIC_MODULES]
        self.assertEqual(metric, [])
        for m in graph:  # the one frozen metric module is reached only through frozen code, never from audit.v06
            if m.startswith("audit.v06"):
                self.assertFalse([i for i in direct_imports(m) if "metric" in i or "auc" in i.split(".")[-1]], m)

    def test_auc_is_imported_by_no_development_module(self):
        for path in sorted((ROOT / "audit" / "v06").glob("*.py")):
            if path.stem == "auc":
                continue
            self.assertFalse([i for i in direct_imports(f"audit.v06.{path.stem}") if i.startswith("audit.v06.auc")],
                             path.name)

    def test_b_no_truth_or_reliability_access_in_the_v06_modules(self):
        graph = import_graph("audit.v06.dev_runner")
        modules = sorted(m for m in graph if m.startswith("audit.v06"))
        self.assertGreaterEqual(len(modules), 10)
        for m in modules:
            tree = ast.parse(module_file(m).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute):
                    self.assertNotIn(node.attr, FORBIDDEN_ATTRIBUTES, f"{m}:{node.lineno} .{node.attr}")
                    self.assertNotIn(node.attr, FORBIDDEN_NAMES, f"{m}:{node.lineno}")
                elif isinstance(node, ast.Name):
                    self.assertNotIn(node.id, FORBIDDEN_NAMES, f"{m}:{node.lineno}")
                elif isinstance(node, (ast.Import, ast.ImportFrom)):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split(".")[-1], FORBIDDEN_NAMES, f"{m}:{node.lineno}")

    def test_b_no_v06_module_but_the_sealed_one_reads_truth_or_reliabilities(self):
        for path in sorted((ROOT / "audit" / "v06").rglob("*.py")):
            if path.stem == "sealed_labels":  # the one module that reads the truth, inside `_truth_values` (tested below)
                continue
            if path.name == "seal.py" and path.parent.name == "confirm":  # the confirmatory truth module (PREREG section 8.10, U3)
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute):
                    self.assertNotIn(node.attr, FORBIDDEN_ATTRIBUTES, f"{path.name}:{node.lineno} .{node.attr}")
                elif isinstance(node, ast.Name):
                    self.assertNotIn(node.id, FORBIDDEN_NAMES, f"{path.name}:{node.lineno}")

    def test_e_the_label_interface_reads_truth_only_inside_truth_values_and_the_sealed_module_not_at_all(self):
        tree = ast.parse((ROOT / "audit" / "v06" / "sealed_eligibility.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                self.assertNotIn(node.attr, FORBIDDEN_ATTRIBUTES, f"sealed_eligibility.py:{node.lineno} .{node.attr}")
            elif isinstance(node, ast.Name):
                self.assertNotIn(node.id, FORBIDDEN_NAMES)
        path = ROOT / "audit" / "v06" / "sealed_labels.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        parents = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                parents[child] = node

        def enclosing(node):
            while node in parents:
                node = parents[node]
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    return node.name
            return None

        truth_reads = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRIBUTES:
                self.assertEqual(node.attr, "truth", f"sealed_labels.py:{node.lineno} .{node.attr}")
                truth_reads.append(enclosing(node))
            elif isinstance(node, ast.Name):
                self.assertNotIn(node.id, FORBIDDEN_NAMES)
        self.assertEqual(truth_reads, ["_truth_values"])

    def test_e_import_boundaries_of_the_sealed_module(self):
        sealed = "audit.v06.sealed_eligibility"
        self.assertNotIn(sealed, import_graph("audit.v06.dev_runner"))
        for path in sorted((ROOT / "audit" / "v06").glob("*.py")):
            if path.stem != "sealed_eligibility":
                self.assertFalse([i for i in direct_imports(f"audit.v06.{path.stem}") if i.startswith(sealed)], path.name)
        graph = import_graph(sealed)
        self.assertIn(sealed, graph)
        for bad in FORBIDDEN_MODULES:
            self.assertFalse([m for m in graph if m == bad or m.startswith(bad + ".")], bad)
        self.assertEqual([m for m in graph if "metric" in m and m not in FROZEN_METRIC_MODULES], [])
        self.assertFalse([i for i in direct_imports(sealed) if "metric" in i or "auc" in i.split(".")[-1]])

    def test_b_the_scan_would_catch_a_violation(self):
        tree = ast.parse("x = world.truth(a)\ny = ctx.support\nz = support_degrees_from_world(w)")
        attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        self.assertTrue(attrs & FORBIDDEN_ATTRIBUTES == {"truth", "support"})
        self.assertTrue(names & FORBIDDEN_NAMES)


class AllowlistTests(unittest.TestCase):
    def test_c_unknown_key_is_refused(self):
        with self.assertRaises(OutputRefused):
            validate_output({"study": "structural", "per_claim_scores": 1})
        with self.assertRaises(OutputRefused):
            validate_output({"world": {"d_s": {"n": 1}}})

    def test_c_nested_lists_of_claims_atoms_and_row_ids_are_refused(self):
        with self.assertRaises(OutputRefused):
            validate_output({"world": {"OC": [["POS", "c0(e00)"], ["NEG", "r1(e00,e01)"]]}})
        with self.assertRaises(OutputRefused):
            validate_output({"world": {"OC": ["c0(e00)"]}})
        with self.assertRaises(OutputRefused):
            validate_output({"world": {"OC": ["r0001", "r0002"]}})
        with self.assertRaises(OutputRefused):
            validate_output({"world": {"OC": {"c0(e00)": 1}}})  # an atom as a key
        with self.assertRaises(OutputRefused):
            validate_output({"world": {"OC": "c0(e00)"}})  # an atom as a string value
        with self.assertRaises(OutputRefused):
            validate_output({"world": {"OC": "r0001"}})
        with self.assertRaises(OutputRefused):
            validate_output({"world": {"OC": "s3"}})
        with self.assertRaises(OutputRefused):
            validate_output({"world": {"OC": object()}})

    def test_c_allowed_documents_pass(self):
        validate_output({"study": "density", "grid": [0.56, 0.6], "per_omega": {"0.56": {"median_C_A": 2.5, "meets": False}},
                         "chosen_omega": "NO omega IN GRID", "world_m": 4,
                         "rejected": {"generator_failed": 0, "n_rejected_draws": 2,
                                      "by_omega": {"0.56": {"pcm_unusable": 1, "h_too_small": 1}, "1.00": {}}},
                         "aggregate": {"pass": {"tie_histogram": {"D": {"1": 3, "12": 1}}}},
                         "world": {"r4_retention": None}})

    def test_every_key_of_the_allowlist_is_a_plain_string(self):
        self.assertTrue(all(isinstance(k, str) and k for k in ALLOWED_KEYS))
        for banned in ("truth", "auc", "score", "claims", "atoms", "row_ids", "d_s", "support", "m", "per_m", "chosen_m"):
            self.assertNotIn(banned, ALLOWED_KEYS)


class RuntimeGuardTests(unittest.TestCase):
    """(d) Truth-bearing attributes of the World are readable only from the frozen builder and validity check."""

    def guard(self, record, who=None):
        orig = World.__getattribute__
        who = [] if who is None else who

        def guarded(obj, name):
            if name in BLOCKED:
                f, ok = sys._getframe(1), False
                while f is not None:
                    path = f.f_code.co_filename.replace("\\", "/")
                    if ((f.f_code.co_name in ("build_v05", "check_valid_v05") and path.endswith("audit/v05/worlds.py"))
                            or (f.f_code.co_name == "_truth_values" and path.endswith("audit/v06/sealed_labels.py"))):
                        who.append(f.f_code.co_name)
                        ok = True
                        break
                    f = f.f_back
                if not ok:
                    raise AssertionError(f"truth-bearing attribute {name!r} of the World read outside the frozen builder")
                record.append(name)
            return orig(obj, name)

        return mock.patch.object(World, "__getattribute__", guarded)

    def test_the_guard_itself_blocks_direct_reads(self):
        from audit.v05.worlds import build_v05

        record = []
        with self.guard(record):
            world, _, _ = build_v05(700000, 710000, 4)
            with self.assertRaises(AssertionError):
                world.truth
            self.assertTrue(world.report_rows)
        self.assertIn("source_reliabilities", record)

    def test_d_dev_studies_never_reach_the_label_interface_and_the_sealed_run_does(self):
        from audit.v06 import sealed_eligibility as S

        silent = lambda msg: None  # noqa: E731
        who_dev, who_sealed = [], []
        with self.guard([], who_dev):
            R.run_folds_study(1, silent, quick=True)
            R.run_diagnosis_study(1, silent, quick=True)
        self.assertNotIn("_truth_values", who_dev)
        with self.guard([], who_sealed):
            doc = S.run_sealed(1, silent, quick=True)
        S.validate_output(doc)  # the allowlist is all that is checked; no eligibility number is read
        self.assertIn("_truth_values", who_sealed)

    def test_d_structural_and_density_run_with_the_guard_on(self):
        record = []
        silent = lambda msg: None  # noqa: E731
        with self.guard(record):
            doc_s = R.run_structural_study(1, 0.56, silent, quick=True)
            doc_d = R.run_density_study(1, silent, quick=True)
            doc_g = R.run_diagnosis_study(1, silent, quick=True)
        self.assertTrue(record, "the frozen validity check should have read the truth (|H|), and only it")
        for doc in (doc_s, doc_d, doc_g):
            validate_output(doc)
        with tempfile.TemporaryDirectory() as tmp:
            for name, doc in (("s.json", doc_s), ("d.json", doc_d), ("g.json", doc_g)):
                write_json_new(Path(tmp) / name, doc)
                loaded = json.loads((Path(tmp) / name).read_text(encoding="utf-8"))
                validate_output(loaded)
        self.assertEqual(doc_s["n_valid"], 1)
        self.assertEqual(doc_d["grid_computed"], [0.56, 0.60])
        self.assertEqual((doc_s["omega"], doc_s["world_m"]), (0.56, 4))


class CliTests(unittest.TestCase):
    def test_density_quick_writes_a_valid_file_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "d.json"
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(R.main(["density", "--quick", "--out", str(out)]), 0)
                self.assertEqual(R.main(["density", "--quick", "--out", str(out)]), 2)
            doc = json.loads(out.read_text(encoding="utf-8"))
            validate_output(doc)
            self.assertEqual(doc["study"], "density")
            self.assertEqual(doc["n_valid"], 2)
            self.assertIn("refusing", err.getvalue())

    def test_diagnose_quick_writes_a_valid_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "g.json"
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(R.main(["diagnose", "--quick", "--out", str(out)]), 0)
            doc = json.loads(out.read_text(encoding="utf-8"))
            validate_output(doc)
            self.assertEqual((doc["study"], doc["n_valid"], doc["grid"]), ("diagnosis", 2, [0.56, 1.0]))

    def test_folds_quick_writes_a_valid_file_and_is_refused_under_prereg(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "f.json"
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(R.main(["folds", "--quick", "--out", str(out)]), 0)
                refused = R.ROOT / "prereg" / "v06_folds_quick_refused_test.json"
                self.assertEqual(R.main(["folds", "--quick", "--out", str(refused)]), 2)
            self.assertFalse(refused.exists())
            doc = json.loads(out.read_text(encoding="utf-8"))
            validate_output(doc)
            self.assertEqual((doc["study"], doc["n_valid"], doc["grid_F"]), ("folds", 2, [2, 3]))
            self.assertEqual(sorted(doc["per_F"]), ["2", "3"])

    def test_structural_quick_writes_a_valid_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "s.json"
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(R.main(["structural", "--quick", "--omega", "0.56", "--out", str(out)]), 0)
            doc = json.loads(out.read_text(encoding="utf-8"))
            validate_output(doc)
            self.assertEqual((doc["study"], doc["omega"], doc["n_valid"]), ("structural", 0.56, 2))

    def test_quick_output_is_refused_under_prereg_and_run(self):
        for folder in ("prereg", "run"):
            out = R.ROOT / folder / "v06_quick_refused_test.json"
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(R.main(["density", "--quick", "--out", str(out)]), 2)
                self.assertEqual(R.main(["structural", "--quick", "--omega", "0.56", "--out", str(out)]), 2)
                self.assertEqual(R.main(["diagnose", "--quick", "--out", str(out)]), 2)
            self.assertFalse(out.exists())
            self.assertIn("prereg/ or run/", err.getvalue())

    def test_omega_must_be_a_grid_value_and_there_is_no_m_option(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "s.json"
            with contextlib.redirect_stderr(io.StringIO()):
                for argv in (["structural", "--omega", "0.55", "--out", str(out)],
                             ["structural", "--m", "4", "--omega", "0.56", "--out", str(out)],
                             ["structural", "--out", str(out)]):
                    with self.assertRaises(SystemExit):
                        R.main(argv)
            self.assertFalse(out.exists())
        self.assertEqual(R._omega("0.6"), 0.60)
        self.assertEqual(R._omega("1"), 1.0)

    def test_console_output_is_progress_on_stderr_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "d.json"
            so, se = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(so), contextlib.redirect_stderr(se):
                R.main(["density", "--quick", "--out", str(out)])
            self.assertEqual(so.getvalue(), "")
            self.assertIn("valid worlds done", se.getvalue())


if __name__ == "__main__":
    unittest.main()
