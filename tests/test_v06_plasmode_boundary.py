"""The sealed boundary of the plasmode (implementation contract item 6 and PLAN section 7): who may import the label interface, who
may read the truth, an AST scan of the sealed modules (no print, logging, json, pickle or open except the single output writer;
raise statements with constant messages only), and the recursive key allowlist of the output layer. Development worlds are never
scored here: the runtime guard runs on a generated world of a seed outside the development range."""

import ast
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from audit.v06.allowlist import OutputRefused
from audit.v06.plasmode import output as OUT
from audit.v06.sealed_labels import SealedLabels
from tesaron.worlds import World
from tests.test_v06_boundary import BLOCKED, ROOT, direct_imports, import_graph, module_file

SEALED_LABELS = "audit.v06.sealed_labels"
LABEL_IMPORTERS = {"audit.v06.sealed_eligibility", "audit.v06.plasmode.pool", "audit.v06.confirm.seal"}  # the sealed runner modules
PLASMODE_DIR = ROOT / "audit" / "v06" / "plasmode"
SEALED_FILES = sorted(PLASMODE_DIR.glob("*.py")) + [ROOT / "audit" / "v06" / "sealed_labels.py"]
OUTPUT_FILE = PLASMODE_DIR / "output.py"
BANNED_IMPORTS = {"json", "pickle", "logging", "shelve", "csv", "marshal"}


def scan(source: str, filename: str = "sealed.py", allow_print_in=()) -> list:
    """Violations of the sealed-module rules in `source`: print / open / json / pickle / logging / stdout and stderr, raise statements
    whose message is not a constant string, assert messages that are not constants. `allow_print_in`: function names where
    print and sys.stderr are the module's output writer."""
    tree = ast.parse(source)
    parents = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}

    def enclosing(node):
        while node in parents:
            node = parents[node]
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                return node.name
        return None

    bad = []
    for node in ast.walk(tree):
        where = f"{filename}:{getattr(node, 'lineno', '?')}"
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            for n in names:
                if n.split(".")[0] in BANNED_IMPORTS:
                    bad.append(f"{where} imports {n}")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("print", "open", "input", "exec", "eval"):
            if not (node.func.id == "print" and enclosing(node) in allow_print_in):
                bad.append(f"{where} calls {node.func.id}")
        elif isinstance(node, ast.Attribute) and node.attr in ("stdout", "stderr", "write_text", "write_bytes", "dump", "dumps"):
            if not (node.attr in ("stdout", "stderr") and enclosing(node) in allow_print_in):
                bad.append(f"{where} uses .{node.attr}")
        elif isinstance(node, ast.Raise) and node.exc is not None:
            exc = node.exc
            if isinstance(exc, ast.Call):
                const = (not exc.keywords) and all(isinstance(a, ast.Constant) and isinstance(a.value, str) for a in exc.args)
                if not const:
                    bad.append(f"{where} raises with a message that is not a constant string")
            elif not isinstance(exc, (ast.Name, ast.Attribute)):
                bad.append(f"{where} raises an unexpected expression")
        elif isinstance(node, ast.Assert) and node.msg is not None and not isinstance(node.msg, ast.Constant):
            bad.append(f"{where} asserts with a message that is not a constant")
    return bad


class ImportBoundaryTests(unittest.TestCase):
    def test_only_the_sealed_runner_modules_import_the_label_interface(self):
        importers = set()
        for path in sorted((ROOT / "audit").rglob("*.py")) + sorted((ROOT / "tesaron").rglob("*.py")):
            rel = path.relative_to(ROOT).with_suffix("")
            name = ".".join(rel.parts)
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                mods = []
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    base = node.module or ""
                    mods = [base] + [f"{base}.{a.name}" for a in node.names]
                if any(m == SEALED_LABELS or m.startswith(SEALED_LABELS + ".") for m in mods) and name != SEALED_LABELS:
                    importers.add(name)
        self.assertEqual(importers, LABEL_IMPORTERS)

    def test_the_development_runner_reaches_neither_the_label_interface_nor_a_plasmode_module(self):
        graph = import_graph("audit.v06.dev_runner")
        self.assertIn("audit.v06.dev_runner", graph)
        for m in graph:
            self.assertFalse(m == SEALED_LABELS or m.startswith("audit.v06.plasmode") or m == "audit.v06.sealed_eligibility", m)
        for path in sorted((ROOT / "audit" / "v06").glob("*.py")):
            if path.stem in ("sealed_eligibility", "sealed_labels"):
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and (node.module or "").startswith(("audit.v06.plasmode", SEALED_LABELS)):
                    self.fail(f"{path.name} imports a sealed module")

    def test_the_label_interface_imports_no_auc_metric_or_plasmode_code(self):
        graph = import_graph(SEALED_LABELS)
        self.assertEqual([m for m in graph if m.startswith("audit.v06") and m not in ("audit.v06", SEALED_LABELS)], [])

    def test_the_sealed_runner_modules_that_hold_labels_are_the_only_label_consumers_among_plasmode_modules(self):
        for path in sorted(PLASMODE_DIR.glob("*.py")):
            name = f"audit.v06.plasmode.{path.stem}"
            tree = ast.parse(path.read_text(encoding="utf-8"))
            uses = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == "SealedLabels"]
            self.assertEqual(bool(uses), name in LABEL_IMPORTERS, name)

    def test_the_plasmode_has_a_module_per_role(self):
        names = {p.stem for p in PLASMODE_DIR.glob("*.py")}
        self.assertTrue({"compiled", "mechanisms", "calibrate", "banks", "experiments", "output", "pool", "runner", "simulate",
                         "structure", "errors"} <= names)
        for name in ("compiled", "mechanisms", "calibrate", "banks", "experiments", "simulate"):
            self.assertIsNotNone(module_file(f"audit.v06.plasmode.{name}"))


class TruthReadTests(unittest.TestCase):
    def test_only_the_label_interface_reads_the_truth_attribute_and_only_in_one_method(self):
        reads = []
        for path in sorted((ROOT / "audit").rglob("*.py")):
            if "v06" not in path.parts:
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            parents = {c: n for n in ast.walk(tree) for c in ast.iter_child_nodes(n)}
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute) and node.attr in BLOCKED:
                    n, fn = node, None
                    while n in parents:
                        n = parents[n]
                        if isinstance(n, ast.FunctionDef):
                            fn = n.name
                            break
                    reads.append((path.name, node.attr, fn))
        self.assertEqual(reads, [("sealed_labels.py", "truth", "_truth_values")])


class AstScanTests(unittest.TestCase):
    def test_the_sealed_modules_pass_the_scan(self):
        self.assertGreaterEqual(len(SEALED_FILES), 12)
        for path in SEALED_FILES:
            allow = ("progress", "stop") if path == OUTPUT_FILE else ()
            self.assertEqual(scan(path.read_text(encoding="utf-8"), path.name, allow), [], path.name)

    def test_print_is_confined_to_the_output_writer(self):
        printers = []
        for path in SEALED_FILES:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
                    printers.append(path.name)
        self.assertEqual(sorted(set(printers)), ["output.py"])
        text = OUTPUT_FILE.read_text(encoding="utf-8")
        self.assertEqual(scan(text, "output.py", ()) != [], True)  # outside its two functions it would be flagged

    def test_the_scan_catches_violations(self):
        cases = {
            "print": "print(1)",
            "open": "f = open('x', 'w')",
            "json": "import json",
            "pickle": "from pickle import dumps",
            "logging": "import logging",
            "stderr": "import sys\nsys.stderr.write('x')",
            "fstring raise": "raise ValueError(f'value {x}')",
            "formatted raise": "raise ValueError('a %s' % x)",
            "variable raise": "raise ValueError(msg)",
            "keyword raise": "raise ValueError('a', x=1)",
            "assert msg": "assert ok, f'{x}'",
            "dump": "x.dumps(1)",
        }
        for label, src in cases.items():
            self.assertTrue(scan(src), label)
        for fine in ("raise ValueError('constant message')", "raise", "raise Err from None", "assert ok", "assert ok, 'const'",
                     "raise PlasmodeError('a' 'b')"):
            self.assertEqual(scan(fine), [], fine)
        self.assertEqual(scan("def progress():\n    print('x')", "m.py", ("progress",)), [])
        self.assertTrue(scan("def other():\n    print('x')", "m.py", ("progress",)))


class RuntimeGuardTests(unittest.TestCase):
    """On a generated world of a seed outside the development range: the truth is read only inside the label interface."""

    @staticmethod
    def guard(record):
        orig = World.__getattribute__

        def guarded(obj, name):
            if name in BLOCKED:
                f, ok = None, False
                import sys

                f = sys._getframe(1)
                while f is not None:
                    path = f.f_code.co_filename.replace("\\", "/")
                    if ((f.f_code.co_name in ("build_v05", "check_valid_v05") and path.endswith("audit/v05/worlds.py"))
                            or (f.f_code.co_name == "_truth_values" and path.endswith("audit/v06/sealed_labels.py"))):
                        ok = True
                        break
                    f = f.f_back
                if not ok:
                    raise AssertionError(f"truth-bearing attribute {name!r} read outside the label interface")
                record.append(f.f_code.co_name)
            return orig(obj, name)

        return mock.patch.object(World, "__getattribute__", guarded)

    def test_the_struct_builder_and_the_draws_read_the_truth_only_through_the_label_interface(self):
        from audit.v05.worlds import build_v05, check_valid_v05
        from audit.v06.drawing import encode_at
        from audit.v06.outer import inputs_of
        from audit.v06.plasmode.errors import WorldIneligible
        from audit.v06.plasmode.simulate import CAL_BASE, Params, simulate_draws
        from audit.v06.plasmode.structure import build_world_struct

        record = []
        with self.guard(record):
            struct = None
            for k in range(30):
                seed = 910000 + k  # outside the development range 700000..749999
                world, ctx, _ = build_v05(seed, seed + 1, 4)
                ctx_w, enc_w = encode_at(world, ctx, 1.0)
                if not check_valid_v05(world, ctx_w, enc_w)[0]:
                    continue
                try:
                    struct = build_world_struct(0, inputs_of(world, ctx_w, enc_w), SealedLabels(world), seed + 2)
                except WorldIneligible:
                    continue
                break
            self.assertIsNotNone(struct, "no valid eligible generated world among 30 seeds")
            out = simulate_draws(struct, Params(0.5, 0.8, 0.0), CAL_BASE, 0, range(2), True, True, 5)  # guard on: exact equality
            self.assertEqual(out.shape, (2, 2))
        self.assertIn("_truth_values", record)  # the labels were read, and only there
        self.assertTrue(set(record) <= {"build_v05", "check_valid_v05", "_truth_values"})

    def test_the_guard_blocks_a_direct_read(self):
        from audit.v05.worlds import build_v05

        with self.guard([]):
            world, _, _ = build_v05(910000, 910001, 4)
            with self.assertRaises(AssertionError):
                world.truth


class OutputLayerTests(unittest.TestCase):
    GOOD = {"study": "sealed_plasmode", "quick": False, "sealed": True, "grid_N": [30, 35],
            "flags": {"J": {"h3": {"target_reached": True, "calibration_valid": True, "calibration_precise": True,
                                   "verified": None}}},
            "N": {"N_H1": {"N": 120, "status": "ok"}, "N0": {"N": None, "status": "above_300"}},
            "curves": {"H": {"R1": {"successes": [1, 2], "n": [2000, 2000], "p_hat": [0.1, 0.2], "lcb": [0.0, 0.1]}}},
            "monotone_within_mc": {"H": {"R1": True}}, "timing": {"build": 1.0}, "sizes": {"n_perm": 100}}

    def test_the_allowed_shape_passes(self):
        OUT.validate_output(self.GOOD)

    def test_the_hidden_quantities_have_no_key(self):
        for key in ("kappa", "lambda_T", "lambda", "pi", "u", "A", "auc", "macro_auc", "delta_ref", "delta_H3", "history",
                    "calibration_history", "calibration_bank_size", "final_bank_size", "params", "means", "d_ref", "bank",
                    "typicality", "blame", "scores", "claims", "atoms", "n_correct", "per_world"):
            self.assertNotIn(key, OUT.ALLOWED_KEYS, key)
            with self.assertRaises(OutputRefused, msg=key):
                OUT.validate_output({"flags": {key: 0.5}})
        for key in OUT.ALLOWED_KEYS - {"auc_s_prime_valid", "k0_label"}:  # the open boolean about the AUC range; the fixed K0 label
            self.assertFalse(any(w in key.lower() for w in ("kappa", "lambda", "auc", "history", "score", "claim", "atom", "label")), key)

    def test_the_allowlist_is_recursive_and_lists_hold_numbers_only(self):
        with self.assertRaises(OutputRefused):
            OUT.validate_output({"curves": {"H": {"R1": {"successes": [1], "kappa": 0.1}}}})
        with self.assertRaises(OutputRefused):
            OUT.validate_output({"curves": {"H": {"R1": {"successes": [1, "c0(e01)"]}}}})
        with self.assertRaises(OutputRefused):
            OUT.validate_output({"curves": {"H": [{"lcb": 1}]}})  # a list of dicts
        with self.assertRaises(OutputRefused):
            OUT.validate_output({"status": "r0001"})
        with self.assertRaises(OutputRefused):
            OUT.validate_output({"status": object()})

    def test_the_writer_validates_first_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "p.json"
            with self.assertRaises(OutputRefused):
                OUT.write_output(out, {"kappa": 0.3})
            self.assertFalse(out.exists())
            OUT.write_output(out, self.GOOD)
            self.assertTrue(out.exists())
            self.assertNotIn(b"\r", out.read_bytes())
            with self.assertRaises(FileExistsError):
                OUT.write_output(out, self.GOOD)

    def test_progress_takes_integers_and_known_labels_only(self):
        import contextlib
        import io

        buf = io.StringIO()
        with contextlib.redirect_stderr(buf):
            OUT.progress("worlds built", 3, 100)
            OUT.progress("calibration evaluations", 7, 0)
        self.assertEqual(buf.getvalue(), "worlds built: 3 of 100\ncalibration evaluations: 7\n")
        for args in (("worlds built", 1.5, 3), ("worlds built", True, 3), ("worlds built", "x", 3)):
            with self.assertRaises(TypeError):
                OUT.progress(*args)
        with self.assertRaises(ValueError):
            OUT.progress("kappa = 0.3", 1, 2)
        with self.assertRaises(ValueError):
            OUT.stop("anything else")


class PairsBoundaryTests(unittest.TestCase):
    """`audit.v06.pairs` and `audit.v06.pairstudy` serve the development runner and the plasmode: label-free and AUC-free."""

    MODULES = ("audit.v06.pairs", "audit.v06.pairstudy")

    def test_neither_module_reaches_truth_auc_labels_or_the_plasmode(self):
        for name in self.MODULES:
            graph = import_graph(name)
            self.assertIn(name, graph)
            for m in graph:
                self.assertFalse(m.startswith("audit.v06.plasmode") or m in (SEALED_LABELS, "audit.v06.auc",
                                                                             "audit.v06.sealed_eligibility", "audit.v06.ttest"), (name, m))
                self.assertFalse(m == "audit.v05.t2" or m.startswith("audit.v05.runner.arms"), (name, m))
            for imp in direct_imports(name):
                self.assertFalse("auc" in imp.split(".")[-1] or "metric" in imp, (name, imp))

    def test_the_development_runner_uses_them_and_still_reaches_no_sealed_module(self):
        graph = import_graph("audit.v06.dev_runner")
        for name in self.MODULES:
            self.assertIn(name, graph)
        for m in graph:
            self.assertFalse(m.startswith("audit.v06.plasmode") or m in (SEALED_LABELS, "audit.v06.sealed_eligibility", "audit.v06.auc"), m)

    def test_no_truth_or_reliability_attribute_is_read_in_them(self):
        for name in self.MODULES:
            tree = ast.parse(module_file(name).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute):
                    self.assertNotIn(node.attr, BLOCKED + ("support",), f"{name}:{node.lineno} .{node.attr}")
                self.assertFalse(isinstance(node, ast.Name) and node.id in ("truth", "SealedLabels", "tie_aware_auc", "macro_auc"))

    def test_the_plasmode_may_import_the_pairing(self):
        tree = ast.parse((PLASMODE_DIR / "structure.py").read_text(encoding="utf-8"))
        mods = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertIn("audit.v06.pairs", mods)


if __name__ == "__main__":
    unittest.main()
