"""PREREG_v0.6 section 9 ("Purity" of the development counts) and the implementation conditions 1.1, 1.2 and B: the tool is truth-free in both ways, shown at the level of the
output (test_v06_devcounts_tool: the allowlist and the types), of the imports (static), of the names in its own source, and of the calls (run time: the AUC code, the
judge, `h1_test`, the values and the truth access are replaced by functions that raise, the tool runs on fixture records, and none of them is called). Fixture records only."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from audit.v06 import auc as AUC
from audit.v06 import devcounts as DC
from audit.v06.confirm import access as ACCESS
from audit.v06.confirm import arms as ARMS
from audit.v06.confirm import descriptive as DESC
from audit.v06.confirm import h1 as H1
from audit.v06.confirm import values as VALUES
from audit.v06.confirm import worldpath as WP
from audit.v06.gate import common as gate_common
from tests.test_v06_confirm_boundary import import_closure, project_modules
from tests.test_v06_confirm_desc_common import fixture_record
from tests.test_v06_gate_boundary import FORBIDDEN, forbidden_in

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "audit" / "v06" / "devcounts.py"
# the names an AUC, a judge or an access function goes by, and the modules of the seal, the runners and the plasmode
BANNED_NAMES = {"tie_aware_auc", "macro_auc", "h1_test", "judge_h1", "grant", "require_access", "TruthAccess", "TruthRefused", "SealedLabels", "claim_labels",
                "support_degrees_from_world", "component_aucs", "fold_macro", "world_value", "world_components", "pooled_auc", "auc", "values", "access", "seal",
                "sealed_labels", "sealed_eligibility", "runner", "plasmode", "params", "h1", "arms", "descriptive", "fidelity", "mirror", "verdict", "bootstrap"}
EXPECTED_IMPORTS = {"__future__", "argparse", "hashlib", "json", "os", "platform", "sys", "time", "pathlib", "numpy", "audit.v06.allowlist",
                    "audit.v06.confirm.structure", "audit.v06.gate.common", "audit.v06.groups", "audit.v06.seeds"}


class Boom(AssertionError):
    pass


def raiser(name):
    def fn(*args, **kwargs):
        raise Boom(f"{name} was called")

    return fn


class StaticSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = ast.parse(SOURCE.read_text(encoding="utf-8"))

    def test_the_direct_imports_are_exactly_the_expected_ones(self):
        found = set()
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Import):
                found.update(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom):
                assert node.level == 0
                found.add(node.module if node.module != "audit.v06" else "audit.v06")
                if node.module == "audit.v06":
                    found.update(f"audit.v06.{a.name}" for a in node.names)
                if node.module in ("audit.v06.confirm", "audit.v06.gate"):
                    found.update(f"{node.module}.{a.name}" for a in node.names)
        found.discard("audit.v06")
        found.discard("audit.v06.confirm")
        found.discard("audit.v06.gate")
        self.assertEqual(found, EXPECTED_IMPORTS)

    def test_no_name_attribute_or_import_alias_is_an_auc_judge_access_or_forbidden_module_name(self):
        used = set()
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Name):
                used.add(node.id)
            elif isinstance(node, ast.Attribute):
                used.add(node.attr)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                for a in node.names:
                    used.update(a.name.split("."))
                    if a.asname:
                        used.add(a.asname)
                if isinstance(node, ast.ImportFrom) and node.module:
                    used.update(node.module.split("."))
        self.assertEqual(sorted(used & BANNED_NAMES), [])

    def test_the_tool_takes_its_worlds_from_gate_common_world_record_and_from_nothing_else(self):
        attrs = [n for n in ast.walk(self.tree) if isinstance(n, ast.Attribute) and n.attr == "world_record"]
        self.assertEqual(len(attrs), 1)
        self.assertEqual(ast.unparse(attrs[0]), "gate_common.world_record")
        for module in ("audit.v06.confirm.worldpath", "audit.v06.outer", "audit.v06.drawing", "audit.v05.worlds", "audit.v06.confirm.pipeline",
                       "tesaron.worlds", "audit.v06.confirm.attempts"):
            self.assertNotIn(module, EXPECTED_IMPORTS)
        text = SOURCE.read_text(encoding="utf-8")
        for name in ("generate_world", "_generate", "_encode", "build_world_record", "inputs_of", "check_valid"):
            self.assertNotIn(name, text)

    def test_only_the_fold_report_of_the_structure_module_is_used_and_only_two_of_its_fields_are_read(self):
        attrs = {n.attr for n in ast.walk(self.tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "structure"}
        self.assertEqual(attrs, {"fold_report"})
        keys = {n.value for n in ast.walk(self.tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in ("n_claims", "contested_atoms", "tie_histogram",
                                                                                                                                  "n_universe", "closure_overlap", "d_by_rule")}
        self.assertEqual(keys, {"n_claims", "contested_atoms"})

    def test_the_gate_summary_reads_no_world_hash(self):
        text = SOURCE.read_text(encoding="utf-8").lower()
        self.assertNotIn("hashlib.sha256(world", text)
        self.assertEqual([n for n in ast.walk(self.tree) if isinstance(n, ast.Attribute) and "hash" in n.attr and n.attr != "sha256"], [])


class StaticClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mods = project_modules(ROOT)
        cls.closure = import_closure(cls.mods, ["audit.v06.devcounts"])

    def test_the_closure_reaches_none_of_the_seal_the_truth_readers_the_runners_or_the_plasmode(self):
        self.assertEqual(forbidden_in(self.closure), [])
        for name in ("audit.v06.confirm.seal", "audit.v06.sealed_labels", "audit.v06.sealed_eligibility", "audit.v06.confirm.runner", "audit.v05.runner",
                     "audit.v06.plasmode", "audit.v06.confirm.attempts", "audit.v06.confirm.t2", "audit.v06.confirm.run_v06", "audit.v06.gate.dryrun"):
            self.assertNotIn(name, self.closure)
        self.assertEqual([m for m in self.closure if "seal" in m.split(".")[-1] or "runner" in m or "plasmode" in m], [])

    def test_the_auc_code_is_in_the_closure_so_the_separation_is_at_the_level_of_calls(self):
        for name in ("audit.v06.auc", "audit.v06.confirm.values", "audit.v06.confirm.h1", "audit.v06.confirm.access", "audit.v06.confirm.arms", "audit.v06.gate.common"):
            self.assertIn(name, self.closure, name)

    def test_the_new_tool_is_in_no_validation_closure(self):
        from audit.v06.confirm import frozen_register as REG

        for rel in ("audit/v06/devcounts.py", "audit/v06/prefreeze_check.py", "audit/v06/freeze.py", "audit/v06/clone_verify.py", "audit/v06/provenance.py"):
            self.assertNotIn(rel, REG.CLOSURE_FILES)
            self.assertNotIn(rel, REG.GATE_CLOSURE_FILES)


class PatchTargets:
    """Every AUC, judge, value and truth-access entry point that the closure holds, in every module that binds it by name."""

    @staticmethod
    def spec():
        return [(AUC, "tie_aware_auc"), (AUC, "macro_auc"), (VALUES, "tie_aware_auc"), (VALUES, "macro_auc"), (DESC, "tie_aware_auc"),
                (VALUES, "component_aucs"), (VALUES, "fold_macro"), (VALUES, "world_value"), (VALUES, "world_components"),
                (H1, "h1_test"), (gate_common, "judge_h1"), (ACCESS, "grant"), (ACCESS, "require_access"), (ACCESS, "TruthAccess")]


class RuntimeTests(unittest.TestCase):
    def start(self):
        patchers = []
        mocks = {}
        for module, name in PatchTargets.spec():
            p = mock.patch.object(module, name, side_effect=Boom(f"{module.__name__}.{name} was called"))
            mocks[(module.__name__, name)] = p.start()
            patchers.append(p)
            self.addCleanup(p.stop)
        # the access is a class, and a binding by another name: the module-level names in the arms module too, when it has them
        for name in ("tie_aware_auc", "macro_auc"):
            if hasattr(ARMS, name):
                p = mock.patch.object(ARMS, name, side_effect=Boom(f"arms.{name}"))
                mocks[("audit.v06.confirm.arms", name)] = p.start()
                self.addCleanup(p.stop)
        return mocks

    def test_the_tool_runs_on_fixture_records_with_every_auc_judge_value_and_access_function_replaced_by_one_that_raises_and_none_is_called(self):
        mocks = self.start()
        record = fixture_record()
        calls = []
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(WP, "_generate", raiser("the world generator")):
            out = Path(folder) / "COUNTS.json"
            digest = DC.run(ROOT, out, 100, lambda i: calls.append(i) or record, log=lambda m: None)
            self.assertTrue(out.is_file())
            self.assertEqual(len(digest), 64)
        self.assertEqual(calls, list(range(100)))
        self.assertEqual({k: m.call_count for k, m in mocks.items() if m.call_count}, {})
        self.assertEqual(len(mocks), len(PatchTargets.spec()) + sum(1 for n in ("tie_aware_auc", "macro_auc") if hasattr(ARMS, n)))

    def test_collect_alone_and_the_document_never_reach_the_patched_functions(self):
        mocks = self.start()
        record = fixture_record()
        draws = DC.collect(100, lambda i: record)
        DC.document(draws, 1.0)
        self.assertEqual(sum(m.call_count for m in mocks.values()), 0)

    def test_the_patches_do_fire_when_the_patched_functions_are_called_directly(self):
        self.start()
        for module, name in PatchTargets.spec():
            with self.assertRaises(Boom, msg=f"{module.__name__}.{name}"):
                getattr(module, name)()

    def test_the_patches_do_fire_through_real_call_sites_that_have_not_been_replaced(self):
        # `values.fold_macro` is real here; it calls `macro_auc`, which is replaced: the replacement is reached through an unreplaced caller
        with mock.patch.object(VALUES, "macro_auc", side_effect=Boom("macro_auc")) as macro, mock.patch.object(VALUES, "tie_aware_auc",
                                                                                                                side_effect=Boom("tie_aware_auc")) as tie:
            with self.assertRaises(Boom):
                VALUES.fold_macro({"OC": 1, "OR": 1, "D": 1})
            with self.assertRaises(Boom):
                VALUES.component_aucs({"a": 1}, {"a": "OC"}, {"a": True})
        self.assertEqual((macro.call_count, tie.call_count), (1, 1))

    def test_the_access_is_refused_even_by_the_unpatched_module_and_the_tool_does_not_ask(self):
        with self.assertRaises(ACCESS.TruthRefused):
            ACCESS.require_access(None)  # nothing granted: the real module refuses
        text = SOURCE.read_text(encoding="utf-8")
        for word in ("require_access", "grant(", "TruthAccess", "labels", "true_support"):
            self.assertNotIn(word, text)

    def test_a_tool_that_did_call_one_would_be_caught(self):
        # the control: the same patches with a stand-in producer that calls the AUC code fail the run, so a pass above is not vacuous
        self.start()
        record = fixture_record()

        def calling(i):
            VALUES.fold_macro({"OC": 1, "OR": 1, "D": 1})
            return record

        with self.assertRaises(DC.DevCountsError) as ctx:
            DC.collect(3, calling)
        self.assertIsInstance(ctx.exception.__cause__, Boom)


RUNTIME = textwrap.dedent("""
    import json, sys, tempfile
    sys.path.insert(0, {root!r})
    sys.path.insert(0, {tests!r})
    from pathlib import Path
    from audit.v06 import devcounts as DC
    from tests.test_v06_confirm_desc_common import fixture_record
    record = fixture_record()
    with tempfile.TemporaryDirectory() as folder:
        DC.run(Path({root!r}), Path(folder) / "o.json", 100, lambda i: record, log=lambda m: None)
    print(json.dumps(sorted(sys.modules)))
""")


class FreshProcessTests(unittest.TestCase):
    def test_in_a_fresh_process_no_forbidden_module_is_loaded_and_the_run_succeeds(self):
        res = subprocess.run([sys.executable, "-B", "-c", RUNTIME.format(root=str(ROOT), tests=str(ROOT / "tests"))], capture_output=True, text=True, cwd=tempfile.gettempdir())
        self.assertEqual(res.returncode, 0, res.stderr)
        modules = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(forbidden_in(modules), [])
        self.assertEqual([m for m in modules if m in ("audit.v06.confirm.attempts", "audit.v06.confirm.t2", "audit.v06.gate.dryrun")], [])
        self.assertIn("audit.v06.devcounts", modules)
        self.assertIn("audit.v06.auc", modules)  # the AUC code is loaded (it lies in the closure) and never called

    def test_the_forbidden_list_is_the_one_of_the_gate_boundary_test(self):
        self.assertEqual(FORBIDDEN[0], "audit.v06.confirm.seal")
        self.assertEqual(len(FORBIDDEN), 6)


if __name__ == "__main__":
    unittest.main()
