"""The redaction boundary of the confirmatory runner (PREREG_v0.6 section 2, Appendix A rows A5, A7, A10, A15): the package
`audit/v06/confirm/` and `audit/v06/indep/` reach no truth, no label interface and no reliability reader directly; the world
construction is the frozen path at omega = 1.00; the per-world inputs read only the reports and the number of sources."""

import ast
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import types
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path
from unittest import mock

from audit.hashing import encoding_hash
from audit.v04.diagnosis import KIND_CLS, kind_of
from audit.v05.worlds import build_v05
from audit.v06.confirm import access as ACCESS
from audit.v06.confirm import attempts as AT
from audit.v06.confirm import frozen_register as REG
from audit.v06.confirm import primary as PRIMARY
from audit.v06.confirm import report as REPORT
from audit.v06.confirm import worldpath as WP
from audit.v06.confirm.pipeline import build_world_record
from audit.v06.drawing import encode_at
from audit.v06.estimate import learn_support
from audit.v06.outer import inputs_of
from audit.v06.seeds import dev_seeds
from audit.v06.units import class_units
from tesaron.degrees import Membership
from tesaron.encoder import Context
from tests.test_v06_boundary import BLOCKED, FORBIDDEN_NAMES, import_graph
from tests.test_v06_common import dev_worlds

ROOT = Path(__file__).resolve().parent.parent
PACKAGES = [ROOT / "audit" / "v06" / "confirm", ROOT / "audit" / "v06" / "indep"]
SEALED = ("audit.v06.sealed_labels", "audit.v06.sealed_eligibility", "audit.v06.plasmode")
SEAL = "audit.v06.confirm.seal"


def sources():
    for pkg in PACKAGES:
        for path in sorted(pkg.glob("*.py")):
            yield path, ast.parse(path.read_text(encoding="utf-8"))


class StaticBoundaryTests(unittest.TestCase):
    def test_the_packages_exist_and_have_modules(self):
        self.assertGreaterEqual(len(list(sources())), 20)

    def test_no_module_but_the_seal_imports_a_sealed_module_or_names_the_label_interface(self):
        for path, tree in sources():
            is_seal = path.name == "seal.py" and path.parent.name == "confirm"
            for node in ast.walk(tree):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""] + [
                        f"{node.module}.{a.name}" for a in node.names]
                    for n in names:
                        if is_seal and n.startswith("audit.v06.sealed_labels"):
                            continue
                        self.assertFalse(n.startswith(SEALED), f"{path.name}: {n}")
                if isinstance(node, ast.Name) and not is_seal:
                    self.assertNotIn(node.id, ("SealedLabels",) + tuple(FORBIDDEN_NAMES), f"{path.name}:{node.lineno}")

    def test_the_seal_is_the_only_confirmatory_caller_of_the_two_truth_readers(self):
        callers = {"SealedLabels": set(), "support_degrees_from_world": set()}
        for path in sorted((ROOT / "audit").rglob("*.py")):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Name) and node.id in callers:
                    callers[node.id].add(path.relative_to(ROOT).as_posix())
        confirmatory = lambda files: {f for f in files if "/confirm/" in f or "/indep/" in f}
        self.assertEqual(confirmatory(callers["SealedLabels"]), {"audit/v06/confirm/seal.py"})
        self.assertEqual(confirmatory(callers["support_degrees_from_world"]), {"audit/v06/confirm/seal.py"})

    def test_only_the_runner_imports_the_seal(self):
        importers = set()
        for base in ("audit", "tesaron"):
            for path in sorted((ROOT / base).rglob("*.py")):
                name = ".".join(path.relative_to(ROOT).with_suffix("").parts)
                for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                    if isinstance(node, ast.Import):
                        mods = [a.name for a in node.names]
                    elif isinstance(node, ast.ImportFrom):
                        mods = [node.module or ""] + [f"{node.module}.{a.name}" for a in node.names]
                        if node.level:  # a relative import: resolve against the package
                            pkg = name.rsplit(".", 1)[0].split(".")
                            pkg = pkg[: len(pkg) - (node.level - 1)]
                            mods = [".".join(pkg + [node.module]) if node.module else ".".join(pkg)] + [".".join(pkg + [a.name]) for a in node.names]
                    else:
                        continue
                    if any(m == SEAL or m.startswith(SEAL + ".") for m in mods):
                        importers.add(name)
        self.assertEqual(importers, {"audit.v06.confirm.runner"})

    def test_no_other_part_of_the_run_can_reach_the_seal(self):
        graph = import_graph("audit.v06.dev_runner")
        self.assertNotIn(SEAL, graph)
        for path in sorted((ROOT / "audit" / "v06" / "indep").glob("*.py")):
            name = "audit.v06.indep" + ("" if path.name == "__init__.py" else "." + path.stem)
            self.assertNotIn(SEAL, import_graph(name), name)
        for pkg in ("gate", "f3"):  # future packages: nothing in them may import the seal or the runner
            for path in sorted((ROOT / "audit" / "v06" / pkg).glob("*.py")) if (ROOT / "audit" / "v06" / pkg).is_dir() else []:
                name = f"audit.v06.{pkg}" + ("" if path.name == "__init__.py" else "." + path.stem)
                self.assertNotIn(SEAL, import_graph(name), name)
        for path in sorted((ROOT / "audit" / "v06" / "confirm").glob("*.py")):
            if path.stem in ("seal", "runner", "run_v06"):  # run_v06 imports the runner inside `test` and `reproduce` only (see the next tests)
                continue
            name = f"audit.v06.confirm.{path.stem}"
            graph = import_graph(name)
            self.assertNotIn(SEAL, graph, name)

    def test_the_command_module_imports_the_runner_only_inside_its_test_and_reproduce_paths_and_never_the_seal(self):
        tree = ast.parse((ROOT / "audit" / "v06" / "confirm" / "run_v06.py").read_text(encoding="utf-8"))

        def modules(node):
            if isinstance(node, ast.Import):
                return [a.name for a in node.names]
            return [node.module or ""] + [f"{node.module}.{a.name}" for a in node.names]

        top = [m for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom)) for m in modules(node)]
        self.assertFalse([m for m in top if "runner" in m.split(".")[-1] and "audit.v06" in m or m.startswith(SEALED) or m == SEAL], top)
        inside_fns = [(fn.name, m) for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef)
                      for node in ast.walk(fn) if isinstance(node, (ast.Import, ast.ImportFrom)) for m in modules(node)]
        self.assertEqual({f for f, m in inside_fns if m.endswith("confirm.runner")}, {"_default_runner"})
        self.assertFalse([m for _, m in inside_fns if m == SEAL or m.startswith(SEALED)])
        # the dev path: the development module and everything it imports reach neither the seal, the runner nor a sealed module
        graph = import_graph("audit.v06.confirm.dev_v06")
        self.assertNotIn(SEAL, graph)
        self.assertNotIn("audit.v06.confirm.runner", graph)
        self.assertEqual([m for m in graph if m.startswith(SEALED)], [])

    def test_the_runner_names_no_truth_reader_itself(self):
        tree = ast.parse((ROOT / "audit" / "v06" / "confirm" / "runner.py").read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                self.assertNotIn(node.id, ("SealedLabels", "support_degrees_from_world"))
            if isinstance(node, ast.Attribute):
                self.assertNotIn(node.attr, BLOCKED + ("support",))

    def test_no_module_reads_a_world_truth_or_reliability_attribute(self):
        for path, tree in sources():
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute):
                    self.assertNotIn(node.attr, BLOCKED + ("support",), f"{path.name}:{node.lineno} .{node.attr}")

    def test_the_development_runner_reaches_neither_package(self):
        graph = import_graph("audit.v06.dev_runner")
        self.assertEqual([m for m in graph if m.startswith(("audit.v06.confirm", "audit.v06.indep"))], [])

    def test_the_truth_free_pipeline_has_no_truth_argument(self):
        import inspect

        from audit.v06.confirm import pipeline

        names = set(inspect.signature(pipeline.build_world_record).parameters)
        self.assertEqual(names, {"inputs", "split_seed", "true_support", "n_folds"})
        for path, tree in sources():
            if path.name in ("pipeline.py", "arms.py"):
                for node in ast.walk(tree):
                    if isinstance(node, ast.arg):
                        self.assertFalse("label" in node.arg or "truth" in node.arg, f"{path.name}: argument {node.arg}")


def project_modules(root: Path) -> dict:
    """{dotted module name: file} of every module of `audit` and `tesaron` under `root`. Names come from the directory listing, so
    they have the case of the files on disk (a Windows path compares case-insensitively; a name here does not)."""
    mods = {}
    for base in ("audit", "tesaron"):
        for dirpath, _, filenames in os.walk(root / base):
            for filename in filenames:
                if filename.endswith(".py"):
                    parts = (Path(dirpath) / filename).relative_to(root).with_suffix("").parts
                    mods[".".join(parts[:-1] if parts[-1] == "__init__" else parts)] = Path(dirpath) / filename
    return mods


def imported_modules(name: str, path: Path, mods: dict, source: str | None = None) -> set:
    """The project modules `name` imports (absolute and relative, at any depth of the file): for `import a.b.c` the modules a,
    a.b, a.b.c; for `from m import x` the module m and, only if it is a module file or package, m.x. `from audit.twins import N8`
    names a class in a package's __init__, not a file, so it adds nothing but `audit.twins`."""
    tree = ast.parse(path.read_text(encoding="utf-8") if source is None else source)
    pkg = name.split(".") if path.name == "__init__.py" else name.split(".")[:-1]
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                parts = a.name.split(".")
                found.update(".".join(parts[: k + 1]) for k in range(len(parts)))
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = pkg[: len(pkg) - (node.level - 1)]
                module = ".".join(base + ([node.module] if node.module else []))
            else:
                module = node.module or ""
            parts = module.split(".")
            found.update(".".join(parts[: k + 1]) for k in range(len(parts)))
            found.update(f"{module}.{a.name}" for a in node.names)
    return {m for m in found if m in mods}


def import_closure(mods: dict, starts, sources: dict | None = None) -> set:
    """The static import closure (module names) of `starts`, parent packages included. `sources`: {module: text} overrides."""
    sources = sources or {}
    seen, todo = set(), list(starts)
    while todo:
        m = todo.pop()
        if m in seen:
            continue
        seen.add(m)
        parts = m.split(".")
        todo.extend(".".join(parts[:k]) for k in range(1, len(parts)) if ".".join(parts[:k]) in mods)
        todo.extend(imported_modules(m, mods[m], mods, sources.get(m)))
    return seen


GATE_ROOTS = ("audit.v06.gate.h1_study", "audit.v06.gate.certify")  # part 3b: the gate enters the validation path through its two roots (PREREG 6.3, question 4)


def validation_starts(mods: dict) -> list:
    return sorted(m for m in mods if m.startswith(("audit.v06.confirm", "audit.v06.indep")) or m in GATE_ROOTS)


def qualnames_of(tree) -> dict:
    """{id(node): the qualname of the function or class that encloses it}."""
    result = {}

    def visit(node, stack):
        for child in ast.iter_child_nodes(node):
            inner = stack + [child.name] if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else stack
            result[id(child)] = ".".join(inner) or "<module>"
            visit(child, inner)

    visit(tree, [])
    return result


def params_nodes(rel: str, source: str) -> list:
    """[(rel, qualname, unparsed `.params` node, field read from it or None, line)] for every Attribute node named params."""
    tree = ast.parse(source)
    names = qualnames_of(tree)
    parent = {id(c): n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and n.attr == "params":
            up = parent.get(id(n))
            field = up.attr if isinstance(up, ast.Attribute) and up.value is n else None
            out.append((rel, names[id(n)], ast.unparse(n), field, n.lineno))
    return out


def params_multiset(sources: dict) -> Counter:
    return Counter(key[:4] for rel, text in sources.items() for key in params_nodes(rel, text))


def register_params_multiset() -> Counter:
    return Counter((e.path, e.qualname, e.expression, field) for e in REG.PARAMS_ACCESSES for field in e.accessed)


def support_references(rel: str, source: str) -> list:
    """[(rel, qualname, kind, line)] of every import, use or definition of `support_degrees_from_world`."""
    tree = ast.parse(source)
    names = qualnames_of(tree)
    out = []
    for n in ast.walk(tree):
        if isinstance(n, ast.alias) and n.name == "support_degrees_from_world":
            out.append((rel, names.get(id(n), "<module>"), "import", getattr(n, "lineno", 0)))
        elif (isinstance(n, ast.Name) and n.id == "support_degrees_from_world") or (
                isinstance(n, ast.Attribute) and n.attr == "support_degrees_from_world"):
            out.append((rel, names[id(n)], "use", n.lineno))
        elif isinstance(n, ast.FunctionDef) and n.name == "support_degrees_from_world":
            out.append((rel, "support_degrees_from_world", "definition", n.lineno))
    return out


def support_multiset(sources: dict) -> Counter:
    return Counter(key[:3] for rel, text in sources.items() for key in support_references(rel, text))


def register_support_multiset() -> Counter:
    return Counter((r.path, r.qualname, r.kind) for r in REG.SUPPORT_REFERENCES)


def manifest_hashes() -> dict:
    """{absolute path: pinned SHA-256} of FREEZE_v0.5.json (its keys are relative to prereg/v05)."""
    files = json.loads((ROOT / REG.FREEZE_MANIFEST).read_text(encoding="utf-8"))["files"]
    return {os.path.normpath(ROOT / "prereg" / "v05" / key): value for key, value in files.items()}


def sha256_of(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def closure_sources(mods: dict, names) -> dict:
    return {mods[m].relative_to(ROOT).as_posix(): mods[m].read_text(encoding="utf-8") for m in sorted(names)}


class ClosureTests(unittest.TestCase):
    """The frozen-dependency exception register (author decision on P1, option (b)). The validation path is the static import
    closure of audit/v06/confirm and audit/v06/indep; inside it the `.params` accesses and the `support_degrees_from_world`
    references are exactly the ones of `audit.v06.confirm.frozen_register`. The plasmode is outside the validation path: its
    `FrozenParams.params` are its own calibration objects, not a world's, and the validation path may not import it.

    The tests are a review gate: a later phase that changes the closure or the accesses updates the register deliberately."""

    @classmethod
    def setUpClass(cls):
        cls.mods = project_modules(ROOT)
        cls.closure = import_closure(cls.mods, validation_starts(cls.mods))
        cls.files = sorted(cls.mods[m].relative_to(ROOT).as_posix() for m in cls.closure)

    # --- the closure computation itself, on a synthetic tree
    def test_the_closure_on_a_synthetic_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tree = {
                "audit/__init__.py": "", "tesaron/__init__.py": "",
                "audit/start.py": "import tesaron.a.b\nfrom audit.twins import N8\nfrom . import sibling\nfrom .rel import deep\n",
                "audit/sibling.py": "", "audit/rel.py": "", "audit/deep.py": "",
                "audit/twins/__init__.py": "class N8: pass\n", "audit/twins/other.py": "",
                "tesaron/a/__init__.py": "", "tesaron/a/b.py": "def f():\n    from tesaron import late\n",
                "tesaron/late.py": "", "tesaron/unused.py": "", "audit/Thing.py": "",
                "audit/wrongcase.py": "from audit import thing\n",
            }
            for rel, text in tree.items():
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text(text, encoding="utf-8", newline="")
            mods = project_modules(root)
            got = import_closure(mods, ["audit.start"])
            self.assertEqual(got, {"audit", "tesaron", "audit.start", "audit.twins", "audit.sibling", "audit.rel", "tesaron.a",
                                   "tesaron.a.b", "tesaron.late"})  # N8 is a class; audit.twins.other and audit.deep are not imported
            self.assertNotIn("audit.twins.N8", got)
            self.assertNotIn("audit.Thing", import_closure(mods, ["audit.wrongcase"]))  # `thing` is not the module `Thing`
            self.assertIn("audit.Thing", mods)
            # a source override adds an import and a removal drops a module
            self.assertIn("tesaron.unused", import_closure(mods, ["audit.start"], {"audit.start": "import tesaron.unused\n"}))
            self.assertNotIn("tesaron.late", import_closure(mods, ["audit.start"], {"tesaron.a.b": "x = 1\n"}))

    # --- a. the closure equals the recorded inventory
    def test_the_closure_is_exactly_the_recorded_inventory(self):
        self.assertEqual(self.files, list(REG.CLOSURE_FILES))
        self.assertEqual(list(REG.CLOSURE_FILES), sorted(REG.CLOSURE_FILES))
        self.assertEqual(len(REG.CLOSURE_FILES), 156)  # 126 of the first inventory + the register + 4 of phase 2a + 12 of phase 2b + 5 of phase 3a + 5 of the gate + worldpath.py (3b) + results.py and f3_inputs.py (3c-2 B)
        outside = [f for f in self.files if not f.startswith("audit/v06/")]
        self.assertEqual(len(outside), 85)  # 81 + the four frozen v0.5 files reached by confirm/t2.py

    def test_a_new_or_a_removed_module_fails_the_inventory_comparison(self):
        self.assertNotIn("audit.v06.dev_runner", self.closure)
        added = import_closure(self.mods, validation_starts(self.mods),
                               {"audit.v06.confirm.summary": ast_source("audit.v06.confirm.summary", self.mods) + "\nimport audit.v06.dev_runner\n"})
        self.assertIn("audit.v06.dev_runner", added)
        self.assertNotEqual(sorted(self.mods[m].relative_to(ROOT).as_posix() for m in added), list(REG.CLOSURE_FILES))
        # without the runner and the seal (the seal is imported by the runner only) modules drop out of the closure
        removed = import_closure(self.mods, [m for m in validation_starts(self.mods)
                                             if m not in ("audit.v06.confirm.seal", "audit.v06.confirm.runner", "audit.v06.confirm.run_v06")])
        self.assertLess(len(removed), len(self.closure))
        self.assertNotEqual(sorted(self.mods[m].relative_to(ROOT).as_posix() for m in removed), list(REG.CLOSURE_FILES))

    # --- b. the `.params` accesses
    def test_every_params_access_of_the_closure_is_in_the_register_and_nothing_else(self):
        found = params_multiset(closure_sources(self.mods, self.closure))
        self.assertEqual(found, register_params_multiset())
        self.assertEqual(sum(found.values()), sum(e.node_count for e in REG.PARAMS_ACCESSES))

    def test_the_register_entries_are_consistent(self):
        self.assertEqual(set(REG.CATEGORIES), {"structural", "encoder-context", "legacy-evaluator"})
        for e in REG.PARAMS_ACCESSES:
            self.assertIn(e.category, REG.CATEGORIES)
            self.assertEqual(len(e.accessed), e.node_count, e.path)
            self.assertEqual(len(e.lines), e.node_count, e.path)
            self.assertIn(e.path, self.files)
        self.assertEqual([e.path for e in REG.PARAMS_ACCESSES if e.permitted], ["audit/v06/outer.py"])
        self.assertEqual(sorted({(e.category, e.path) for e in REG.PARAMS_ACCESSES}), sorted([
            ("structural", "audit/checks.py"), ("structural", "audit/fidelity.py"), ("structural", "audit/run_v02.py"),
            ("structural", "tesaron/worlds/generator.py"), ("structural", "audit/v06/outer.py"),
            ("encoder-context", "tesaron/encoder/context.py"),
            ("legacy-evaluator", "audit/v03/per_world.py"), ("legacy-evaluator", "audit/v03/run_v03.py")]))

    def test_the_lines_of_the_pinned_files_are_the_registered_ones(self):
        sources = closure_sources(self.mods, self.closure)
        for e in REG.PARAMS_ACCESSES:
            if e.sha256 is not None:
                lines = sorted(h[4] for h in params_nodes(e.path, sources[e.path]) if (h[1], h[2]) == (e.qualname, e.expression))
                self.assertEqual(lines, sorted(e.lines), e.path)
        for r in REG.SUPPORT_REFERENCES:
            if r.sha256 is not None:
                lines = [h[3] for h in support_references(r.path, sources[r.path]) if h[1:3] == (r.qualname, r.kind)]
                self.assertEqual(lines, [r.line], r.path)

    def test_an_added_or_a_removed_params_access_fails_even_inside_a_frozen_file(self):
        sources = closure_sources(self.mods, self.closure)
        self.assertEqual(params_multiset(sources), register_params_multiset())
        for path in ("audit/checks.py", "tesaron/encoder/context.py", "audit/v06/outer.py", "audit/v06/confirm/summary.py"):
            added = {**sources, path: sources[path] + "\n\ndef _extra(world):\n    return world.params.q_true\n"}
            self.assertNotEqual(params_multiset(added), register_params_multiset(), path)
        removed = {**sources, "audit/checks.py": sources["audit/checks.py"].replace("world.params.n_classes", "3")}
        self.assertNotEqual(params_multiset(removed), register_params_multiset())
        other_field = {**sources, "audit/checks.py": sources["audit/checks.py"].replace("world.params.n_classes", "world.params.q_true")}
        self.assertNotEqual(params_multiset(other_field), register_params_multiset())
        moved = {**sources, "audit/v06/outer.py": sources["audit/v06/outer.py"].replace("def inputs_of", "def inputs_of2")}
        self.assertNotEqual(params_multiset(moved), register_params_multiset())  # the qualname is part of the key
        alias = {**sources, "audit/v06/confirm/summary.py": sources["audit/v06/confirm/summary.py"] + "\np = world.params\n"}
        self.assertNotEqual(params_multiset(alias), register_params_multiset())

    # --- c. support_degrees_from_world
    def test_every_reference_to_support_degrees_from_world_is_in_the_register(self):
        sources = closure_sources(self.mods, self.closure)
        self.assertEqual(support_multiset(sources), register_support_multiset())
        self.assertEqual({r.path for r in REG.SUPPORT_REFERENCES},
                         {"audit/v06/confirm/seal.py", "tesaron/degrees.py", "tesaron/encoder/context.py"})
        for key in ("audit/v06/confirm/seal.py", "tesaron/encoder/context.py"):
            added = {**sources, key: sources[key] + "\n\ndef _extra(w):\n    return support_degrees_from_world(w)\n"}
            self.assertNotEqual(support_multiset(added), register_support_multiset(), key)
        other = {**sources, "audit/v06/confirm/summary.py": sources["audit/v06/confirm/summary.py"]
                 + "\nfrom tesaron.degrees import support_degrees_from_world\n"}
        self.assertNotEqual(support_multiset(other), register_support_multiset())
        dotted = {**sources, "audit/v06/confirm/summary.py": sources["audit/v06/confirm/summary.py"]
                  + "\nimport tesaron.degrees as D\n\ndef _g(w):\n    return D.support_degrees_from_world(w)\n"}
        self.assertNotEqual(support_multiset(dotted), register_support_multiset())

    def test_a_category_of_none_occurs_exactly_for_the_sealed_reader_and_the_definition(self):
        none_refs = sorted((r.path, r.kind) for r in REG.SUPPORT_REFERENCES if r.category is None)
        self.assertEqual(none_refs, [("audit/v06/confirm/seal.py", "import"), ("audit/v06/confirm/seal.py", "use"),
                                     ("tesaron/degrees.py", "definition")])
        for r in REG.SUPPORT_REFERENCES:
            if r.category is not None:
                self.assertEqual((r.category, r.path), ("encoder-context", "tesaron/encoder/context.py"))
        self.assertTrue(all(e.category in REG.CATEGORIES for e in REG.PARAMS_ACCESSES))  # a params access never has None
        self.assertIn("None", REG.__doc__)

    # --- d. the pinned hashes
    def test_every_registered_frozen_file_has_its_pinned_hash_and_the_manifest_agrees(self):
        pinned = manifest_hashes()
        registered = {e.path: e.sha256 for e in REG.PARAMS_ACCESSES} | {r.path: r.sha256 for r in REG.SUPPORT_REFERENCES}
        for path, expected in registered.items():
            if expected is None:
                self.assertTrue(path.startswith("audit/v06/"), path)  # only v0.6 files are unpinned
                continue
            data = (ROOT / path).read_bytes()
            self.assertEqual(sha256_of(data), expected, path)
            self.assertEqual(pinned[os.path.normpath(ROOT / path)], expected, path)
        for e in (*REG.PARAMS_ACCESSES, *REG.SUPPORT_REFERENCES):
            self.assertEqual(e.sha256 is None, e.path in ("audit/v06/outer.py", "audit/v06/confirm/seal.py"), e.path)

    def test_every_file_of_the_closure_outside_audit_v06_is_pinned_and_unchanged(self):
        pinned = manifest_hashes()
        for rel in self.files:
            if rel.startswith("audit/v06/"):
                continue
            self.assertEqual(sha256_of((ROOT / rel).read_bytes()), pinned[os.path.normpath(ROOT / rel)], rel)

    def test_a_changed_byte_fails_the_hash_comparison(self):
        e = REG.PARAMS_ACCESSES[0]
        data = (ROOT / e.path).read_bytes()
        self.assertEqual(sha256_of(data), e.sha256)
        self.assertNotEqual(sha256_of(data + b" "), e.sha256)
        self.assertNotEqual(sha256_of(bytes([data[0] ^ 1]) + data[1:]), e.sha256)
        with tempfile.TemporaryDirectory() as tmp:  # a copy of the file with one byte changed
            copy = Path(tmp) / "copy.py"
            copy.write_bytes(data.replace(b"world.params", b"world.paramz", 1))
            self.assertNotEqual(sha256_of(copy.read_bytes()), e.sha256)

    # --- e. the plasmode is outside the validation path
    def test_no_plasmode_module_is_in_the_closure(self):
        self.assertEqual([m for m in self.closure if m.startswith("audit.v06.plasmode")], [])
        with_import = import_closure(self.mods, validation_starts(self.mods),
                                     {"audit.v06.confirm.summary": ast_source("audit.v06.confirm.summary", self.mods)
                                      + "\nimport audit.v06.plasmode.banks\n"})
        self.assertTrue([m for m in with_import if m.startswith("audit.v06.plasmode")])  # the scan would see such an import

    def test_a_fresh_interpreter_that_imports_the_runner_and_the_indep_modules_loads_no_plasmode_module(self):
        indep = sorted(m for m in self.mods if m.startswith("audit.v06.indep"))
        code = ("import importlib, sys\n"
                "import audit.v06.confirm.runner\n"
                f"for m in {indep!r}:\n    importlib.import_module(m)\n"
                "print(sorted(m for m in sys.modules if m.startswith('audit.v06.plasmode')))\n"
                "print(sorted(m for m in sys.modules if m.startswith('audit.v06.confirm.seal')))\n")
        res = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.split("\n")[0], "[]")

    def test_the_legacy_evaluator_functions_exist_and_are_named_by_the_register(self):
        from audit.v03 import per_world, run_v03

        self.assertEqual(REG.LEGACY_CALL_BANNED, (("audit.v03.per_world", "evaluate_world_v03"), ("audit.v03.run_v03", "blind_input")))
        self.assertTrue(callable(per_world.evaluate_world_v03) and callable(run_v03.blind_input))


def ast_source(name: str, mods: dict) -> str:
    return mods[name].read_text(encoding="utf-8")


class BoundaryListTests(unittest.TestCase):
    def test_the_development_boundary_list_is_exactly_the_one_of_the_prereg(self):
        from tests.test_v06_boundary import FORBIDDEN_ATTRIBUTES, FORBIDDEN_NAMES

        self.assertEqual(set(FORBIDDEN_ATTRIBUTES), {"truth", "base_facts", "support", "true_atoms", "base_classes",
                                                     "source_reliabilities", "outliers", "overlaps"})
        self.assertEqual(set(FORBIDDEN_NAMES), {"support_degrees_from_world"})


def claim_flip(m):
    """A different Membership for one support degree (never the same value)."""
    return Membership(0.25 if m.value == 0.5 else 1.0 - m.value)


def unit_key(u):
    return (u.atom, u.mu_pos.value, u.mu_neg.value, u.provenance, u.status)


class SupportInvarianceTests(unittest.TestCase):
    """The author's test: the v0.6 path takes only the class units of the shared encoding. Changing every support degree of the
    context before the encoding changes the shared encoding's relation units and nothing the path uses. (No label, no AUC.)"""

    @classmethod
    def setUpClass(cls):
        i, world, _, _, _ = dev_worlds(1, 1.0)[0]
        cls.world, cls.enc_seed, cls.split_seed = world, 710000 + i, 720000 + i
        cls.ctx = Context.from_world(world, cls.enc_seed)
        cls.ctx2 = replace(cls.ctx, support={s: claim_flip(m) for s, m in cls.ctx.support.items()})
        cls.c1, cls.e1 = encode_at(world, cls.ctx, 1.0)  # exactly as confirm/attempts.py does
        cls.c2, cls.e2 = encode_at(world, cls.ctx2, 1.0)

    def test_the_perturbation_takes_effect_on_the_relation_units_only(self):
        self.assertTrue(all(self.ctx.support[s].value != self.ctx2.support[s].value for s in self.ctx.support))
        rel = lambda enc: {a: unit_key(u) for a, u in enc.units.items() if kind_of(a) != KIND_CLS}
        cls_ = lambda enc: {a: unit_key(u) for a, u in enc.units.items() if kind_of(a) == KIND_CLS}
        self.assertTrue(rel(self.e1))
        self.assertNotEqual(rel(self.e1), rel(self.e2))  # the perturbation took effect
        self.assertEqual(set(rel(self.e1)), set(rel(self.e2)))
        self.assertTrue(cls_(self.e1))
        self.assertEqual(cls_(self.e1), cls_(self.e2))  # the class units are identical
        self.assertEqual(list(class_units(self.e1)), list(class_units(self.e2)))

    def test_the_inputs_the_estimates_and_the_scores_of_every_arm_are_identical(self):
        in1, in2 = inputs_of(self.world, self.c1, self.e1), inputs_of(self.world, self.c2, self.e2)
        self.assertEqual(in1, in2)
        self.assertEqual(in1.reports, in2.reports)
        self.assertEqual({a: unit_key(u) for a, u in in1.class_units.items()}, {a: unit_key(u) for a, u in in2.class_units.items()})
        true_support = {s: 0.8 for s in in1.sources}  # the same arm supports on both sides
        r1 = build_world_record(in1, self.split_seed, true_support)
        r2 = build_world_record(in2, self.split_seed, true_support)
        for f1, f2 in zip(r1.folds, r2.folds):
            # the S-12 estimates (learn_support), recomputed independently of the record
            for train in (f1.train_reports, f1.eval_reports):
                self.assertEqual(learn_support(train, in1.class_units, in1.rules, in1.vocab, in1.sources),
                                 learn_support(train, in2.class_units, in2.rules, in2.vocab, in2.sources))
            self.assertEqual(f1.arms, f2.arms)
            self.assertEqual(set(f1.scores), {"L", "E", "IN", "TRUE"})
            for arm in f1.scores:
                self.assertEqual(f1.scores[arm], f2.scores[arm], arm)
            self.assertEqual((f1.universe, f1.groups), (f2.universe, f2.groups))
        self.assertEqual(r1, r2)


class SyntheticLabeler:
    """Synthetic labels: a deterministic bit of the hash of the claim. No world truth."""

    def claim_labels(self, claims):
        return {c: bool(hashlib.sha256(repr(c).encode("utf-8")).digest()[0] & 1) for c in claims}


class SyntheticSeeds:
    """Development seeds for the worlds; the perm seeder of T-2-S from a seed table of a test salt (the production hooks need it)."""

    def seeder(self):
        from audit.v06.confirm.seeds import SeedTable

        return SeedTable.from_salt("0123456789abcdef" * 4, "fedcba9876543210" * 4).seeder()

    def world(self, i):
        return dev_seeds(i)[0]

    def encoding(self, i):
        return dev_seeds(i)[1]

    def split(self, i):
        return dev_seeds(i)[2]


class CallMonitor:
    """Counts the calls of given code objects with `sys.monitoring` (local PY_START events on those code objects only), so a call
    through a name bound by `from m import f` is seen as well as one through the module attribute."""

    def __init__(self, codes):
        self.codes, self.hits = list(codes), []
        self.tool = sys.monitoring.PROFILER_ID

    def __enter__(self):
        sys.monitoring.use_tool_id(self.tool, "v06-legacy-monitor")
        sys.monitoring.register_callback(self.tool, sys.monitoring.events.PY_START, lambda code, offset: self.hits.append(code.co_qualname))
        for code in self.codes:
            sys.monitoring.set_local_events(self.tool, code, sys.monitoring.events.PY_START)
        return self

    def __exit__(self, *exc):
        for code in self.codes:
            sys.monitoring.set_local_events(self.tool, code, 0)
        sys.monitoring.register_callback(self.tool, sys.monitoring.events.PY_START, None)
        sys.monitoring.free_tool_id(self.tool)
        return False


class LegacyEvaluatorTests(unittest.TestCase):
    """The author's test: the v0.3 evaluator code that sits in the import closure is never called in a v0.6 run."""

    def banned_codes(self):
        from audit.v03 import per_world, run_v03

        return [per_world.evaluate_world_v03.__code__, run_v03.blind_input.__code__]

    def test_the_monitor_sees_a_call_made_through_a_from_imported_name_and_a_patch_does_not(self):
        stub = types.ModuleType("_v06_legacy_stub")
        exec("def legacy():\n    return 7\n", stub.__dict__)
        sys.modules[stub.__name__] = stub
        try:
            namespace: dict = {}
            exec("from _v06_legacy_stub import legacy as imported_name", namespace)
            spy = mock.Mock(return_value=7)
            with CallMonitor([stub.legacy.__code__]) as mon, mock.patch.object(stub, "legacy", spy):
                self.assertEqual(namespace["imported_name"](), 7)  # the name bound at import time: the patch is bypassed
            self.assertEqual(mon.hits, ["legacy"])
            self.assertEqual(spy.call_count, 0)  # patching the module attribute would have missed this call
            with CallMonitor([stub.legacy.__code__]) as mon:
                stub.legacy()
            self.assertEqual(mon.hits, ["legacy"])
        finally:
            del sys.modules[stub.__name__]

    def test_the_monitor_watches_the_two_real_code_objects(self):
        from audit.v03 import per_world, run_v03

        with CallMonitor(self.banned_codes()) as mon:
            for fn in (per_world.evaluate_world_v03, run_v03.blind_input):
                with self.assertRaises(Exception):
                    fn(*([None] * fn.__code__.co_argcount))  # fails inside the body; the start of the call is what is monitored
        self.assertEqual(sorted(mon.hits), ["blind_input", "evaluate_world_v03"])

    def test_a_synthetic_v06_run_end_to_end_never_calls_them(self):
        access = ACCESS.TruthAccess(labels=lambda world: SyntheticLabeler())
        with CallMonitor(self.banned_codes()) as mon:
            result = AT.run_attempts(SyntheticSeeds(), access, n_required=2, max_attempts=6)
            analysis = PRIMARY.analyze(result, 1, crit=2.0)  # df = 1 here: an explicit critical value
            lines = REPORT.lines(analysis.outcome, PRIMARY.report_data(analysis), (), (), ())
        self.assertGreaterEqual(result.n_eligible, 1)
        self.assertEqual(analysis.invalid, ())
        self.assertTrue(lines)
        self.assertEqual(mon.hits, [])


class WorldPathTests(unittest.TestCase):
    def test_the_encoding_at_omega_one_equals_the_development_path_for_a_development_seed(self):
        i, world, ctx_dev, enc_dev, _ = dev_worlds(1, 1.0)[0]
        ws, es = 700000 + i, 710000 + i
        mine_world = AT._generate(ws)
        ctx, enc = AT._encode(mine_world, es)
        self.assertEqual(encoding_hash(enc), encoding_hash(enc_dev))
        self.assertEqual((ctx.sampling_ratio, ctx.derive_fraction), (1.0, 1.0))
        self.assertEqual(tuple(enc.validate_ids), ())
        self.assertEqual(enc.derive_ids, enc.selected_ids)
        self.assertEqual(mine_world.params.q_true, world.params.q_true)
        self.assertEqual(mine_world.params.q_true, 0.1875 * 4)  # S-13 at m = 4: q_true 0.75
        self.assertAlmostEqual(mine_world.params.q_false, 0.03)

    def test_a_scope_other_than_omega_one_is_refused(self):
        from dataclasses import replace
        from unittest import mock

        _, world, ctx, enc, _ = dev_worlds(1, 0.72)[0]
        with mock.patch.object(WP, "encode_at", return_value=(ctx, enc)):  # the one implementation of the world path lives in worldpath.py (attempts re-exports it)
            with self.assertRaises(AT.EncodingScopeError):
                AT._encode(world, 710000)
        self.assertEqual(replace(ctx).derive_fraction, 0.72)


class InputGuardTests(unittest.TestCase):
    def test_the_per_world_inputs_read_only_the_reports_the_vocabulary_and_the_number_of_sources(self):
        _, world, ctx, enc, _ = dev_worlds(1, 1.0)[0]

        class Spy:
            def __init__(self, inner):
                object.__setattr__(self, "_inner", inner)
                object.__setattr__(self, "seen", [])

            def __getattr__(self, name):
                self.seen.append(name)
                return getattr(self._inner, name)

        spy = Spy(world)
        inputs = inputs_of(spy, ctx, enc)
        self.assertEqual(set(spy.seen), {"report_rows", "params", "vocabulary"})
        self.assertEqual(len(inputs.sources), 8)
        for blocked in BLOCKED + ("source_reliabilities",):
            self.assertNotIn(blocked, spy.seen)


if __name__ == "__main__":
    unittest.main()
