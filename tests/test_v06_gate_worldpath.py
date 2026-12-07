"""PREREG_v0.6 section 6.3, "One implementation of the world path" (author, 2026-12-07, option 2(a)): `audit/v06/confirm/worldpath.py` holds the only implementation of
`_generate`, `_encode` and `EncodingScopeError`; `attempts.py` re-exports the same objects under the old names; the gate takes them from `worldpath`. Identity, not equal
results: the tests compare objects with `is`, scan the source for a second definition and check the module's import closure. No real world is generated here."""

from __future__ import annotations

import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from audit.v06.confirm import attempts as AT
from audit.v06.confirm import worldpath as WP
from audit.v06.drawing import WORLD_M
from audit.v06.gate import common as G
from tests.test_v06_confirm_boundary import import_closure, imported_modules, project_modules

ROOT = Path(__file__).resolve().parent.parent
SCANNED = sorted((ROOT / "audit" / "v06" / "confirm").glob("*.py")) + sorted((ROOT / "audit" / "v06" / "gate").glob("*.py"))
FORBIDDEN = ("audit.v06.confirm.seal", "audit.v06.sealed_labels", "audit.v06.sealed_eligibility", "audit.v06.confirm.runner", "audit.v05.runner",
             "audit.v06.plasmode")


class IdentityTests(unittest.TestCase):
    def test_attempts_re_exports_the_canonical_objects_under_the_old_names(self):
        self.assertIs(AT._generate, WP._generate)
        self.assertIs(AT._encode, WP._encode)
        self.assertIs(AT.EncodingScopeError, WP.EncodingScopeError)
        self.assertIn("EncodingScopeError", AT.__all__)  # the old interface keeps the name

    def test_the_default_hooks_point_at_the_same_objects(self):
        fields = AT.Hooks.__dataclass_fields__
        self.assertIs(fields["generate"].default, WP._generate)
        self.assertIs(fields["encode"].default, WP._encode)
        for hooks in (AT.Hooks(), AT.production_hooks()):
            self.assertIs(hooks.generate, WP._generate)
            self.assertIs(hooks.encode, WP._encode)

    def test_the_gate_uses_the_same_module_and_defines_nothing_of_its_own(self):
        self.assertIs(G.WP, WP)
        for name in ("EncodingScopeError", "_generate", "_encode", "generate_world", "encode_world"):
            self.assertFalse(hasattr(G, name), name)  # no copy, no alias, no wrapper in the gate
        for module in ("audit.v06.gate.certify", "audit.v06.gate.h1_study", "audit.v06.gate.lock", "audit.v06.gate.dryrun"):
            imported = __import__(module, fromlist=["x"])
            for name in ("EncodingScopeError", "_generate", "_encode"):
                self.assertFalse(hasattr(imported, name), (module, name))

    def test_the_scope_error_the_gate_can_meet_is_the_canonical_class(self):
        self.assertIs(G.WP.EncodingScopeError, AT.EncodingScopeError)
        self.assertTrue(issubclass(WP.EncodingScopeError, RuntimeError))


class SourceScanTests(unittest.TestCase):
    def definitions(self, kind, name):
        found = []
        for path in SCANNED:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, kind) and node.name == name:
                    found.append(path.name)
        return found

    def test_the_scope_error_class_has_one_definition_in_confirm_and_gate(self):
        self.assertEqual(self.definitions(ast.ClassDef, "EncodingScopeError"), ["worldpath.py"])

    def test_generate_and_encode_have_one_def_each_in_worldpath_only(self):
        self.assertEqual(self.definitions(ast.FunctionDef, "_generate"), ["worldpath.py"])
        self.assertEqual(self.definitions(ast.FunctionDef, "_encode"), ["worldpath.py"])

    def test_no_other_module_assigns_the_names_either(self):
        for path in SCANNED:
            if path.name == "worldpath.py":
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Assign):
                    targets = {t.id for t in node.targets if isinstance(t, ast.Name)}
                    self.assertFalse(targets & {"_generate", "_encode", "EncodingScopeError"}, f"{path.name}: {targets}")

    def test_attempts_imports_the_three_names_from_worldpath_and_nothing_else_of_the_world_path(self):
        tree = ast.parse((ROOT / "audit" / "v06" / "confirm" / "attempts.py").read_text(encoding="utf-8"))
        imports = [n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module == "audit.v06.confirm.worldpath"]
        self.assertEqual(len(imports), 1)
        self.assertEqual(sorted(a.name for a in imports[0].names), ["EncodingScopeError", "_encode", "_generate"])
        text = (ROOT / "audit" / "v06" / "confirm" / "attempts.py").read_text(encoding="utf-8")
        for token in ("generate_world_v05", "encode_at", "Context.from_world"):
            self.assertNotIn(token, text.split('"""', 2)[2], token)  # only the module docstring may name them


class DependencyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mods = project_modules(ROOT)
        cls.closure = import_closure(cls.mods, ["audit.v06.confirm.worldpath"])

    def test_worldpath_reaches_neither_attempts_nor_a_gate_module_nor_a_forbidden_module(self):
        self.assertNotIn("audit.v06.confirm.attempts", self.closure)
        self.assertEqual([m for m in self.closure if m.startswith("audit.v06.gate")], [])
        self.assertEqual([m for m in self.closure if any(m == f or m.startswith(f + ".") for f in FORBIDDEN)], [])
        self.assertEqual([m for m in self.closure if m.startswith("audit.v06.confirm.") and m != "audit.v06.confirm.worldpath"], [])  # not even a confirm module

    def test_worldpath_imports_exactly_the_canonical_functions(self):
        direct = imported_modules("audit.v06.confirm.worldpath", ROOT / "audit" / "v06" / "confirm" / "worldpath.py", self.mods)
        self.assertEqual(sorted(m for m in direct if m.count(".") >= 2), ["audit.v05.worlds", "audit.v06.drawing"])
        self.assertIn("tesaron.encoder", direct)

    def test_attempts_depends_on_worldpath_and_not_the_reverse(self):
        self.assertIn("audit.v06.confirm.worldpath", imported_modules("audit.v06.confirm.attempts", ROOT / "audit" / "v06" / "confirm" / "attempts.py", self.mods))
        self.assertNotIn("audit.v06.confirm.attempts", self.closure)

    def test_worldpath_names_no_label_reliability_or_sealed_reader(self):
        text = (ROOT / "audit" / "v06" / "confirm" / "worldpath.py").read_text(encoding="utf-8")
        for token in ("claim_labels", "true_support", "reliab", "sealed", "support_degrees", ".params"):
            self.assertNotIn(token, text.split('"""', 2)[2], token)


class BehaviourTests(unittest.TestCase):
    """What the moved functions do, on stand-ins for the canonical functions (no world is generated)."""

    def test_generate_calls_the_canonical_function_with_m_4(self):
        self.assertEqual(WORLD_M, 4)
        with mock.patch.object(WP, "generate_world_v05", return_value="a world") as gen:
            self.assertEqual(WP._generate(700005), "a world")
        gen.assert_called_once_with(700005, 4)

    def test_generate_lets_the_generation_error_through(self):
        class Boom(Exception):
            pass

        with mock.patch.object(WP, "generate_world_v05", side_effect=Boom):
            with self.assertRaises(Boom):
                WP._generate(1)

    def encode_with(self, ratio=1.0, fraction=1.0, validate=()):
        ctx = SimpleNamespace(sampling_ratio=ratio, derive_fraction=fraction)
        enc = SimpleNamespace(validate_ids=validate)
        with mock.patch.object(WP.Context, "from_world", return_value="ctx0") as from_world, mock.patch.object(WP, "encode_at", return_value=(ctx, enc)) as at:
            result = WP._encode("a world", 710003)
        return result, from_world, at, ctx, enc

    def test_encode_uses_context_from_world_then_encode_at_one_and_returns_the_pair(self):
        (ctx_w, enc_w), from_world, at, ctx, enc = self.encode_with()
        from_world.assert_called_once_with("a world", 710003)
        at.assert_called_once_with("a world", "ctx0", 1.0)
        self.assertIs(ctx_w, ctx)
        self.assertIs(enc_w, enc)

    def test_a_scope_other_than_omega_one_is_the_scope_error(self):
        for kwargs in ({"fraction": 0.72}, {"ratio": 0.9}, {"validate": (3,)}, {"fraction": 1.0000001}):
            with self.assertRaises(WP.EncodingScopeError, msg=kwargs):
                self.encode_with(**kwargs)


if __name__ == "__main__":
    unittest.main()
