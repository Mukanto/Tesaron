"""PREREG_v0.6 section 6.3 ("The P1 scope") and Appendix A50: the gate's truth-free path. Static: nothing reachable from `h1_study.py` and `certify.py` reaches the seal, the
truth readers, the runners or the plasmode; the gate modules import nothing inside a function, use no `importlib` or `__import__` and name no module by a string, so the
static closure is the run-time one. Runtime: in a fresh Python process the gate modules are imported, a sample of every stream is generated and judged, a fixture study
is loaded the way Truth_Gate loads one, and no forbidden module is in `sys.modules` afterwards. The P1 register itself is compared in test_v06_confirm_boundary."""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import textwrap
import unittest
from pathlib import Path

from unittest import mock

from audit.v06.confirm import access as ACCESS
from audit.v06.confirm import arms as ARMS
from audit.v06.confirm import frozen_register as REG
from audit.v06.confirm.pipeline import build_world_record
from audit.v06.gate import common as G
from audit.v06.gate import dryrun as DRY
from tests.test_v06_confirm_boundary import GATE_ROOTS, import_closure, imported_modules, project_modules
from tests.test_v06_gate_common import fixture_structures
from tests.test_v06_indep_common import A1, A2, A3, A4, tiny_inputs

ROOT = Path(__file__).resolve().parent.parent
GATE_DIR = ROOT / "audit" / "v06" / "gate"
GATE_FILES = sorted(GATE_DIR.glob("*.py"))
# A50: the modules the gate's closure must not contain ("runner" read strictly: the confirmatory runner and v0.5's runner package with its submodules)
FORBIDDEN = ("audit.v06.confirm.seal", "audit.v06.sealed_labels", "audit.v06.sealed_eligibility", "audit.v06.confirm.runner", "audit.v05.runner",
             "audit.v06.plasmode")
FORBIDDEN_NAMES = {"sealed_labels", "sealed_eligibility", "seal", "runner", "plasmode", "support_degrees_from_world", "TruthAccess", "require_access", "grant", "access", "params"}
MODULE_NAME = re.compile(r"^(audit|tesaron|truth_gate|kapi)\.")  # a dotted module name; a bare tool name such as "truth_gate" is not an import
NOT_REACHED_BY_ATTEMPTS = ("audit.v06.confirm.attempts", "audit.v06.confirm.t2")  # the path that reaches audit.v05.runner: the gate takes the primitives instead


def forbidden_in(modules) -> list:
    return sorted(m for m in modules if any(m == f or m.startswith(f + ".") for f in FORBIDDEN))


class StaticClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mods = project_modules(ROOT)
        cls.closure = import_closure(cls.mods, GATE_ROOTS)

    def test_the_closure_of_the_two_roots_reaches_no_forbidden_module(self):
        self.assertEqual(forbidden_in(self.closure), [])
        self.assertEqual([m for m in self.closure if m in NOT_REACHED_BY_ATTEMPTS], [])  # the primitives, not `attempts` (which reaches audit.v05.runner via t2)
        self.assertIn("audit.v06.confirm.worldpath", self.closure)  # the one implementation of the world path

    def test_the_real_closure_of_the_two_roots_is_exactly_the_registered_gate_inventory(self):
        files = [self.mods[m].relative_to(ROOT).as_posix() for m in self.closure]
        self.assertEqual(tuple(sorted(files)), REG.GATE_CLOSURE_FILES)  # an inventory, not a threshold: any added or removed import of the gate changes it
        self.assertEqual(list(REG.GATE_CLOSURE_FILES), sorted(REG.GATE_CLOSURE_FILES))
        self.assertEqual(len(set(REG.GATE_CLOSURE_FILES)), len(REG.GATE_CLOSURE_FILES))
        self.assertEqual([f for f in REG.GATE_CLOSURE_FILES if f not in REG.CLOSURE_FILES], [])

    def test_a_new_import_of_a_confirm_module_the_validation_path_already_has_changes_the_gate_inventory(self):
        extra = "audit/v06/confirm/summary.py"
        self.assertIn(extra, REG.CLOSURE_FILES)  # in the validation path's inventory already: a check against CLOSURE_FILES alone would not notice an import of it
        self.assertNotIn(extra, REG.GATE_CLOSURE_FILES)  # but the gate does not use it
        source = Path(self.mods["audit.v06.gate.common"]).read_text(encoding="utf-8") + chr(10) + "import audit.v06.confirm.summary" + chr(10)
        widened = import_closure(self.mods, GATE_ROOTS, {"audit.v06.gate.common": source})
        files = tuple(sorted(self.mods[m].relative_to(ROOT).as_posix() for m in widened))
        self.assertIn(extra, files)
        self.assertNotEqual(files, REG.GATE_CLOSURE_FILES)

    def test_the_dry_run_command_adds_only_itself(self):
        wider = import_closure(self.mods, GATE_ROOTS + ("audit.v06.gate.dryrun",))
        self.assertEqual(sorted(wider - self.closure), ["audit.v06.gate.dryrun"])
        self.assertEqual(forbidden_in(wider), [])

    def test_the_scan_sees_a_forbidden_import_added_anywhere_in_the_chain(self):
        for forbidden in FORBIDDEN + ("audit.v06.confirm.attempts",):
            for module in ("audit.v06.gate.common", "audit.v06.confirm.pipeline", "audit.v06.confirm.values"):
                source = Path(self.mods[module]).read_text(encoding="utf-8") + f"\nimport {forbidden}\n"
                widened = import_closure(self.mods, GATE_ROOTS, {module: source})
                if forbidden == "audit.v06.confirm.attempts":
                    self.assertIn(forbidden, widened)
                else:
                    self.assertTrue(forbidden_in(widened), (forbidden, module))

    def test_the_gate_files_of_the_closure_are_exactly_the_five_registered_ones(self):
        in_closure = sorted(self.mods[m].relative_to(ROOT).as_posix() for m in self.closure if m.startswith("audit.v06.gate"))
        self.assertEqual(in_closure, ["audit/v06/gate/__init__.py", "audit/v06/gate/certify.py", "audit/v06/gate/common.py", "audit/v06/gate/h1_study.py",
                                      "audit/v06/gate/lock.py"])
        self.assertEqual([f for f in REG.CLOSURE_FILES if f.startswith("audit/v06/gate/")], in_closure)
        self.assertIn("audit/v06/confirm/worldpath.py", REG.CLOSURE_FILES)
        self.assertNotIn("audit/v06/gate/dryrun.py", REG.CLOSURE_FILES)
        everything = sorted(self.mods[m].relative_to(ROOT).as_posix() for m in self.closure)
        self.assertEqual([f for f in everything if f not in REG.CLOSURE_FILES], [])  # nothing outside the register: no new frozen file, no new `.params` access

    def test_nothing_imports_the_dry_run_and_the_lock_does_not_import_the_prefreeze_check(self):
        importers = [m for m, path in self.mods.items() if m != "audit.v06.gate.dryrun" and "audit.v06.gate.dryrun" in imported_modules(m, path, self.mods)]
        self.assertEqual(importers, [])
        lock_imports = imported_modules("audit.v06.gate.lock", GATE_DIR / "lock.py", self.mods)
        self.assertFalse([m for m in lock_imports if "prefreeze_check" in m])
        self.assertFalse((ROOT / "audit" / "v06" / "prefreeze_check.py").exists() and "audit.v06.prefreeze_check" in self.closure)  # a cycle can not arise


class GateSourceTests(unittest.TestCase):
    """The scan of the gate's own source files: no function-level import, no dynamic import, no module name as a string, none of the forbidden names."""

    @staticmethod
    def parse(path):
        return ast.parse(path.read_text(encoding="utf-8"))

    def test_the_gate_directory_holds_the_expected_modules(self):
        self.assertEqual([p.name for p in GATE_FILES], ["__init__.py", "certify.py", "common.py", "dryrun.py", "h1_study.py", "lock.py"])

    def test_no_import_inside_a_function_class_or_lambda(self):
        for path in GATE_FILES:
            tree = self.parse(path)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                    for inner in ast.walk(node):
                        self.assertNotIsInstance(inner, (ast.Import, ast.ImportFrom), f"{path.name}: an import inside {getattr(node, 'name', 'a lambda')}")

    def test_no_dynamic_import_machinery(self):
        for path in GATE_FILES:
            for node in ast.walk(self.parse(path)):
                names = {getattr(node, "id", None), getattr(node, "attr", None)}
                self.assertFalse(names & {"importlib", "__import__", "import_module", "exec", "eval"}, f"{path.name}: {names}")
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    modules = [a.name for a in node.names] + ([node.module] if isinstance(node, ast.ImportFrom) and node.module else [])
                    self.assertFalse([m for m in modules if m.split(".")[0] == "importlib"], path.name)

    def test_no_module_name_is_given_as_a_string_outside_the_dry_run(self):
        for path in GATE_FILES:
            if path.name == "dryrun.py":
                continue  # the dry run lists the forbidden module names as data for its sys.modules check; it is not in the closure
            tree = self.parse(path)
            docstrings = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
                          and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
                    self.assertIsNone(MODULE_NAME.match(node.value), f"{path.name}: the string {node.value!r} names a module")

    def test_none_of_the_forbidden_names_is_referenced(self):
        for path in GATE_FILES:
            for node in ast.walk(self.parse(path)):
                names = set()
                if isinstance(node, ast.Name):
                    names.add(node.id)
                elif isinstance(node, ast.Attribute):
                    names.add(node.attr)
                elif isinstance(node, ast.alias):
                    names.update(node.name.split("."))
                    if node.asname:
                        names.add(node.asname)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names.update(node.module.split("."))
                elif isinstance(node, (ast.FunctionDef, ast.ClassDef, ast.arg)):
                    names.add(getattr(node, "name", None) or getattr(node, "arg", None))
                self.assertFalse(names & FORBIDDEN_NAMES, f"{path.name}: {names & FORBIDDEN_NAMES}")

    def test_the_forbidden_list_of_the_dry_run_is_the_one_of_this_test(self):
        self.assertEqual(DRY.FORBIDDEN, FORBIDDEN)

    def test_the_gate_reads_no_world_truth_and_no_label_file(self):
        """Identifiers only (a docstring may say what the code does not do): none of the reader names of a label or a true reliability is used."""
        banned = {"claim_labels", "true_support", "truth_of", "support_degrees_from_world", "support_degrees", "labeler", "SealedLabels"}
        for path in GATE_FILES:
            for node in ast.walk(self.parse(path)):
                names = {getattr(node, attr) for attr in ("id", "attr", "arg", "name") if isinstance(getattr(node, attr, None), str)}
                self.assertFalse(names & banned, f"{path.name}: {names & banned}")


class AccessBoundaryTests(unittest.TestCase):
    """`confirm.access` stays in the closure (through `confirm.arms`, and it imports `confirm.chain`), but the gate never builds or requests a truth access."""

    def test_the_access_module_is_in_the_closure_but_no_gate_module_names_it(self):
        closure = import_closure(project_modules(ROOT), GATE_ROOTS)
        self.assertIn("audit.v06.confirm.access", closure)  # reached through confirm.arms: the register covers it
        self.assertIn("audit.v06.confirm.chain", closure)
        for path in GATE_FILES:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = set()
                if isinstance(node, ast.Name):
                    names.add(node.id)
                elif isinstance(node, ast.Attribute):
                    names.add(node.attr)
                elif isinstance(node, ast.alias):
                    names.update(node.name.split("."))
                elif isinstance(node, ast.ImportFrom) and node.module:
                    names.update(node.module.split("."))
                self.assertFalse(names & {"access", "grant", "require_access", "TruthAccess"}, f"{path.name}: {names}")

    def stand_ins(self):
        boom = AssertionError("a truth access was built or requested")
        return [mock.patch.object(ACCESS, "grant", side_effect=boom), mock.patch.object(ACCESS, "require_access", side_effect=boom),
                mock.patch.object(ACCESS, "TruthAccess", side_effect=boom), mock.patch.object(ARMS, "require_access", side_effect=boom),
                mock.patch.object(ARMS, "true_support_of", side_effect=boom)]

    def test_the_stand_ins_do_fire(self):
        started = [p.start() for p in self.stand_ins()]
        self.addCleanup(mock.patch.stopall)
        with self.assertRaises(AssertionError):
            ACCESS.grant(None, None)
        with self.assertRaises(AssertionError):
            ACCESS.require_access(None)
        with self.assertRaises(AssertionError):
            ACCESS.TruthAccess(None)
        with self.assertRaises(AssertionError):
            ARMS.true_support_of(None, None, ())
        self.assertEqual(len(started), 5)

    def test_building_the_structures_and_drawing_every_sample_never_calls_the_access(self):
        mocks = [p.start() for p in self.stand_ins()]
        self.addCleanup(mock.patch.stopall)
        # the truth-free pipeline with true_support None, on the hand-built world of the confirm tests: no access is built or asked for
        record = build_world_record(tiny_inputs((A1, A2, A3, A4)), 1, None)
        self.assertEqual(len(record.folds), 4)
        with self.assertRaises(G.GateStructureError):  # the tiny world has component-folds of fewer than two claims: refused, still without an access
            G.structure_of_record(0, record)
        # the gate's own sample path on fixture structures
        import numpy as np

        structures = fixture_structures()
        plus = G.plus_sample(structures, np.random.default_rng(1))
        G.minus_sample(structures, np.random.default_rng(2))
        G.null_sample(structures, np.random.default_rng(3))
        G.two_components_reversed(plus, None)
        G.one_component_reversed(plus)
        G.judge_h1(plus)
        G.outside_report(structures, 2, lambda i: np.random.default_rng(i))
        for m in mocks:
            self.assertFalse(m.called)


RUNTIME = textwrap.dedent("""
    import json, sys
    sys.path.insert(0, {root!r})
    sys.dont_write_bytecode = True
    import numpy as np
    from audit.v06.gate import certify, common as G, h1_study
    from tests.test_v06_gate_common import fixture_structures, fixture_study_source
    from truth_gate import checks
    from truth_gate.sampling import stream_rng

    S = fixture_structures()
    data = {{"plus": G.plus_sample(S, np.random.default_rng(1)), "minus": G.minus_sample(S, np.random.default_rng(2)),
            "null": G.null_sample(S, np.random.default_rng(3))}}
    data["control"] = G.two_components_reversed(data["plus"], None)
    data["outside"] = G.one_component_reversed(data["plus"])
    judged = {{k: G.judge_h1(v) for k, v in data.items()}}
    report = G.outside_report(S, 3, lambda i: stream_rng(20261105, "world:plus", i))
    namespace = {{}}
    exec(compile(fixture_study_source(), "fixture_study.py", "exec"), namespace)  # a study loaded the way Truth_Gate loads one
    study = namespace["STUDY"]
    plus = checks._call(study.worlds["plus"].generate, stream_rng(20261105, "world:plus", 0))
    built = [checks.make_sample(study, sd, 0, plus).error for sd in checks.build_plan(study) if sd.name != "world:plus"]
    gate = sorted(m for m in sys.modules if m.startswith("audit.v06.gate"))
    print(json.dumps({{"judged": {{k: bool(v) for k, v in judged.items()}}, "errors": built, "gate": gate, "modules": sorted(sys.modules)}}))
""")


class RuntimeTests(unittest.TestCase):
    def test_in_a_fresh_process_no_forbidden_module_is_loaded_by_the_gate(self):
        res = subprocess.run([sys.executable, "-B", "-c", RUNTIME.format(root=str(ROOT))], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(res.returncode, 0, res.stderr)
        out = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(out["errors"], [None] * 5)  # every stream of the plan was built
        self.assertTrue(all(isinstance(v, bool) for v in out["judged"].values()))
        self.assertEqual(out["gate"], ["audit.v06.gate", "audit.v06.gate.certify", "audit.v06.gate.common", "audit.v06.gate.h1_study", "audit.v06.gate.lock"])
        self.assertEqual(forbidden_in(out["modules"]), [])
        self.assertEqual([m for m in out["modules"] if m in NOT_REACHED_BY_ATTEMPTS], [])
        self.assertIn("audit.v06.confirm.values", out["modules"])  # the judge's own dependencies are there: the check is not vacuous
        self.assertIn("audit.v06.confirm.pipeline", out["modules"])

    def test_the_runtime_modules_are_inside_the_static_closure(self):
        res = subprocess.run([sys.executable, "-B", "-c", RUNTIME.format(root=str(ROOT))], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(res.returncode, 0, res.stderr)
        loaded = {m for m in json.loads(res.stdout.strip().splitlines()[-1])["modules"] if m.startswith(("audit", "tesaron"))}
        mods = project_modules(ROOT)
        static = import_closure(mods, GATE_ROOTS)
        extra = sorted(m for m in loaded if m in mods and m not in static and not m.startswith("audit.v06.gate"))
        # the fixture helpers of the test run are the only project modules outside the closure
        self.assertEqual([m for m in extra if not m.startswith("tests")], [], extra)


if __name__ == "__main__":
    unittest.main()
