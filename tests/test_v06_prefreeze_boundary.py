"""PREREG_v0.6 section 9 ("P1, both ways", "The file boundary of part 3c-1", condition C): the five tools of part 3c-1.
(1) no new tool reaches a forbidden module (a test for each tool); (2) the validation closures (`CLOSURE_FILES`, `GATE_CLOSURE_FILES`) contain none of the tools and no module of the
validation path or the gate imports one; (3) the places where a tool can write are exactly the defined ones; (4) the real repository's working tree, index and untracked files
are the same before and after the tests that read it. That no existing file changed is a check of the review, made with `git status` and `git diff`, not a permanent test."""

from __future__ import annotations

import ast
import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

from audit.v06.confirm import frozen_register as REG
from tests.test_v06_confirm_boundary import GATE_ROOTS, import_closure, project_modules, validation_starts
from tests.test_v06_gate_boundary import FORBIDDEN, forbidden_in
from tests.test_v06_prefreeze_fixture import ROOT, real_state

TOOLS = {"audit.v06.prefreeze_check": "audit/v06/prefreeze_check.py", "audit.v06.freeze": "audit/v06/freeze.py", "audit.v06.clone_verify": "audit/v06/clone_verify.py",
         "audit.v06.devcounts": "audit/v06/devcounts.py", "audit.v06.provenance": "audit/v06/provenance.py"}
# the project modules each tool imports directly (an inventory: an added import changes it)
DIRECT = {
    "audit.v06.prefreeze_check": {"audit.freeze", "audit.prefreeze_check", "audit.v03.prefreeze_check", "audit.v06.freeze", "audit.v06.provenance", "audit.v06.gate.lock",
                                  "audit.v06.gate.certify", "audit.v06.devcounts"},
    "audit.v06.freeze": {"audit.freeze", "audit.prefreeze_check"},
    "audit.v06.clone_verify": {"audit.freeze", "audit.v06.freeze"},
    "audit.v06.devcounts": {"audit.v06.allowlist", "audit.v06.confirm.structure", "audit.v06.gate.common", "audit.v06.groups", "audit.v06.seeds"},
    "audit.v06.provenance": {"audit.freeze"},
}
WRITE_CALLS = {"write_text", "write_bytes", "unlink", "rmdir", "rmtree", "mkdir", "makedirs", "chmod", "rename", "replace", "remove", "touch", "copy", "copyfile", "move",
               "symlink", "write_manifest", "dump", "mkstemp"}


class ToolClosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mods = project_modules(ROOT)

    def test_each_tool_exists_and_is_a_module_of_the_project(self):
        for module, rel in TOOLS.items():
            self.assertIn(module, self.mods, module)
            self.assertEqual(self.mods[module].relative_to(ROOT).as_posix(), rel)

    def test_no_tool_reaches_a_forbidden_module(self):
        for module in TOOLS:
            closure = import_closure(self.mods, [module])
            self.assertEqual(forbidden_in(closure), [], module)
            for name in ("audit.v06.confirm.attempts", "audit.v06.confirm.t2", "audit.v06.confirm.run_v06", "audit.v06.gate.dryrun"):
                self.assertNotIn(name, closure, (module, name))

    def test_the_closure_sees_imports_inside_functions_and_the_two_roots_together_reach_nothing_forbidden(self):
        # `import_closure` walks the whole syntax tree of a module, so an import inside a function is seen: `audit.v06.devcounts` (loaded by `prefreeze_check` only when the
        # path check runs, like `audit.v06.gate.certify` for `--gate`) is in the static closure all the same. The two roots are also checked together, explicitly.
        closure = import_closure(self.mods, ["audit.v06.prefreeze_check"])
        self.assertIn("audit.v06.devcounts", closure)
        self.assertIn("audit.v06.gate.certify", closure)
        both = import_closure(self.mods, ["audit.v06.prefreeze_check", "audit.v06.devcounts"])
        self.assertEqual(forbidden_in(both), [])
        for name in ("audit.v06.confirm.attempts", "audit.v06.confirm.t2", "audit.v06.confirm.run_v06", "audit.v06.gate.dryrun"):
            self.assertNotIn(name, both)
        source = self.mods["audit.v06.prefreeze_check"].read_text(encoding="utf-8")
        added = import_closure(self.mods, ["audit.v06.prefreeze_check"], {"audit.v06.prefreeze_check": source + "\ndef late():\n    import audit.v06.plasmode\n"})
        self.assertIn("audit.v06.plasmode", forbidden_in(added))  # a forbidden import hidden inside a function would be seen

    def test_the_forbidden_list_is_the_one_of_the_gate_boundary(self):
        self.assertEqual(FORBIDDEN, ("audit.v06.confirm.seal", "audit.v06.sealed_labels", "audit.v06.sealed_eligibility", "audit.v06.confirm.runner", "audit.v05.runner",
                                     "audit.v06.plasmode"))

    def test_a_forbidden_import_added_to_a_tool_would_be_seen(self):
        for module in TOOLS:
            for forbidden in FORBIDDEN:
                if forbidden in self.mods:
                    text = self.mods[module].read_text(encoding="utf-8") + f"\nimport {forbidden}\n"
                    closure = import_closure(self.mods, [module], {module: text})
                    self.assertIn(forbidden, forbidden_in(closure), (module, forbidden))

    def test_the_direct_project_imports_of_each_tool_are_the_inventory(self):
        for module, expected in DIRECT.items():
            tree = ast.parse(self.mods[module].read_text(encoding="utf-8"))
            found = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module] + [f"{node.module}.{a.name}" for a in node.names]
                else:
                    continue
                found.update(n for n in names if n in self.mods)
            self.assertEqual(found - {"audit", "audit.v06", "audit.v06.gate", "audit.v06.confirm", "audit.v03", "audit.v05"}, expected, module)

    def test_audit_v05_runner_is_imported_by_none_of_them_not_even_as_a_string(self):
        for module in TOOLS:
            text = self.mods[module].read_text(encoding="utf-8")
            code = "\n".join(line for line in text.split("\n") if not line.lstrip().startswith("#"))
            tree = ast.parse(text)
            strings = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and not n.value.strip().startswith(("Pre-freeze", "Freeze", "The "))}
            self.assertFalse([s for s in strings if s.startswith(("audit.v05.runner", "audit.v06.confirm.seal", "audit.v06.sealed", "audit.v06.plasmode")) and len(s) < 80], module)
            self.assertEqual([n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and (n.module or "").startswith("audit.v05.runner")], [])
            self.assertTrue(code)


DRIVER_KEEP = textwrap.dedent("""
    import json, sys, tempfile
    sys.path.insert(0, {root!r})
    from pathlib import Path
    import audit.v06.prefreeze_check as PF
    root = Path({root!r})
    with tempfile.TemporaryDirectory() as folder:
        PF.keep_dir_problems(root, Path(folder), ["DEV_COUNTS_F4.json"])
    print(json.dumps(sorted(sys.modules)))
""")
DRIVER_PLAIN = textwrap.dedent("""
    import json, sys
    sys.path.insert(0, {root!r})
    from pathlib import Path
    import audit.v06.prefreeze_check as PF
    root = Path({root!r})
    PF.check_status(root)
    PF.check_earlier(root)
    PF.check_provenance(root)
    PF.check_reproduce(root, [])  # the classification, the sealed and void files; no rerun
    print(json.dumps(sorted(sys.modules)))
""")


class RuntimeClosureTests(unittest.TestCase):
    """The run-time half of P1 for `prefreeze_check`, in fresh processes on the real repository (read only): no forbidden module is ever loaded, and the development
    counts (with the world path they pull in) only when the keep path runs."""

    def loaded(self, driver):
        res = subprocess.run([sys.executable, "-B", "-c", driver.format(root=str(ROOT))], capture_output=True, text=True, cwd=tempfile.gettempdir())
        self.assertEqual(res.returncode, 0, res.stderr)
        return json.loads(res.stdout.strip().splitlines()[-1])

    def test_the_keep_path_loads_the_development_counts_and_no_forbidden_module(self):
        modules = self.loaded(DRIVER_KEEP)
        self.assertEqual(forbidden_in(modules), [])
        self.assertEqual([m for m in modules if m in ("audit.v06.confirm.attempts", "audit.v06.confirm.t2", "audit.v06.confirm.run_v06", "audit.v06.gate.dryrun")], [])
        self.assertIn("audit.v06.devcounts", modules)  # the check is not vacuous

    def test_a_path_without_keep_dir_loads_no_forbidden_module_and_not_the_development_counts(self):
        modules = self.loaded(DRIVER_PLAIN)
        self.assertEqual(forbidden_in(modules), [])
        for name in ("audit.v06.devcounts", "audit.v06.gate.common", "audit.v06.confirm.structure"):
            self.assertNotIn(name, modules)


class RegisterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mods = project_modules(ROOT)

    def test_the_validation_closures_contain_none_of_the_tools(self):
        for rel in TOOLS.values():
            self.assertNotIn(rel, REG.CLOSURE_FILES)
            self.assertNotIn(rel, REG.GATE_CLOSURE_FILES)

    def test_the_real_closures_computed_now_equal_the_registered_inventories(self):
        validation = import_closure(self.mods, validation_starts(self.mods))
        self.assertEqual(tuple(sorted(self.mods[m].relative_to(ROOT).as_posix() for m in validation)), REG.CLOSURE_FILES)
        gate = import_closure(self.mods, GATE_ROOTS)
        self.assertEqual(tuple(sorted(self.mods[m].relative_to(ROOT).as_posix() for m in gate)), REG.GATE_CLOSURE_FILES)
        for module in TOOLS:
            self.assertNotIn(module, validation)
            self.assertNotIn(module, gate)

    def test_no_module_of_the_validation_path_or_the_gate_imports_a_tool(self):
        for starts in (validation_starts(self.mods), GATE_ROOTS):
            closure = import_closure(self.mods, starts)
            self.assertEqual(sorted(set(closure) & set(TOOLS)), [])


class FileFormatTests(unittest.TestCase):
    def test_the_new_files_use_lf_line_endings(self):
        names = list(TOOLS.values()) + sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "tests").glob("test_v06_*.py")
                                              if any(k in p.name for k in ("_prefreeze_", "_freeze_", "_provenance_", "_devcounts_")))
        for rel in names:
            self.assertNotIn(b"\r", (ROOT / rel).read_bytes(), rel)


class WriteSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mods = project_modules(ROOT)

    def write_sites(self, module) -> set:
        tree = ast.parse(self.mods[module].read_text(encoding="utf-8"))
        found = set()
        for fn in (n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))):
            for node in ast.walk(fn):
                if not isinstance(node, ast.Call):
                    continue
                f = node.func
                name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
                if name == "open":
                    mode = node.args[1].value if len(node.args) > 1 and isinstance(node.args[1], ast.Constant) else next(
                        (k.value.value for k in node.keywords if k.arg == "mode" and isinstance(k.value, ast.Constant)), "r")
                    if any(c in mode for c in "wax+"):
                        found.add((fn.name, "open"))
                elif name in WRITE_CALLS:
                    found.add((fn.name, name))
        return found

    def test_the_only_places_a_tool_writes_are_the_defined_ones(self):
        # prefreeze_check: `provenance --write` (into the repository) and, with `--keep-dir`, the new evidence folder (`os.mkdir`) and its stdout and stderr files
        # (`open` with "xb"), outside the repository; devcounts: its one output outside the repository; freeze: `write_manifest` of the frozen tool, under the
        # authorization; clone_verify: nothing but the temporary clone of git, outside the repository
        expected = {"audit.v06.prefreeze_check": {("write_provenance", "open"), ("_rerun_and_keep", "mkdir"), ("run_in_fresh_interpreter", "open")}, "audit.v06.freeze": {("write", "write_manifest")}, "audit.v06.clone_verify": set(),
                    "audit.v06.devcounts": {("write_new", "open")}, "audit.v06.provenance": set()}
        for module, sites in expected.items():
            self.assertEqual(self.write_sites(module), sites, module)

    def test_the_freeze_write_is_the_only_caller_of_the_frozen_writer_and_is_gated(self):
        tree = ast.parse(self.mods["audit.v06.freeze"].read_text(encoding="utf-8"))
        write = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "write")
        first = write.body[1] if isinstance(write.body[0], ast.Expr) else write.body[0]  # after the docstring
        self.assertIsInstance(first, ast.If)
        self.assertIn("authorized_freeze", ast.unparse(first.test))
        self.assertIn("raise", ast.unparse(first))

    def test_the_provenance_write_is_reached_only_by_its_subcommand(self):
        tree = ast.parse(self.mods["audit.v06.prefreeze_check"].read_text(encoding="utf-8"))
        callers = [fn.name for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef) for n in ast.walk(fn)
                   if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "write_provenance"]
        self.assertEqual(callers, ["main"])
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        text = ast.unparse(main)
        self.assertIn("args.command == 'provenance'", text)
        self.assertIn("args.write", text)


class RealRepositoryTests(unittest.TestCase):
    def test_reading_the_real_repository_through_every_tool_leaves_it_as_it_was(self):
        from audit.v06 import clone_verify, devcounts, freeze, prefreeze_check, provenance

        before = real_state()
        freeze.manifest_files(ROOT)
        freeze.index_entries(ROOT)
        prefreeze_check.check_status(ROOT)
        prefreeze_check.check_tracked(ROOT)
        prefreeze_check.check_earlier(ROOT)
        prefreeze_check.check_provenance(ROOT)
        prefreeze_check.classification_problems(ROOT)
        provenance.generate(ROOT)
        devcounts.output_problem(ROOT, ROOT / "prereg" / "v06" / "DEV_COUNTS_F4.json")
        self.assertTrue(callable(clone_verify.verify_clone))
        self.assertEqual(real_state(), before)

    def test_a_keep_dir_inside_the_real_repository_is_refused_read_only(self):
        from audit.v06 import prefreeze_check

        before = real_state()
        problems = prefreeze_check.keep_dir_problems(ROOT, ROOT / "prereg" / "v06", ["DENSITY_STUDY_omega_r2.json"])
        self.assertEqual(len(problems), 1)
        self.assertIn("DENSITY_STUDY_omega_r2.json: the output must be outside the repository", problems[0])
        self.assertEqual(real_state(), before)


if __name__ == "__main__":
    unittest.main()
