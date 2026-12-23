"""PREREG_v0.6 section 9 (item 6, S4 (a), technical condition 8.4) and A58: the provenance table `audit/v06/provenance.py` and its four checks in `audit/v06/prefreeze_check.py`.
The real repository is only read (the table against the real Appendix A, the real files and the real earlier manifests); `provenance --write` is tried on fixtures only."""

from __future__ import annotations

import ast
import io
import json
import re
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from audit import freeze as base
from audit.v06 import prefreeze_check as PF
from audit.v06 import provenance as P
from tests.test_v06_prefreeze_fixture import ROOT, FixtureCase, commit_all, put, real_state, tree_state

R = P.Record
FIXTURE_TABLE = (R("A1", "reuse", "audit/newmod.py", "f"), R("A2", "frozen", "audit/old.py", "g"), R("A2", "frozen", "audit/old.py", "h"),
                 R("A2", "frozen", "audit/old.py", "K.m"), R("A4", "frozen", "tesaron/mod.py", "z"))
OUT = "prereg/v06/PROVENANCE_v0.6.json"


def frozen_module_file(module: str):
    """The repository-relative file of a frozen module (`audit.*` outside audit/v06, `tesaron.*`), or None."""
    if not (module.split(".")[0] in ("audit", "tesaron")) or module == "audit.v06" or module.startswith("audit.v06."):
        return None
    rel = module.replace(".", "/")
    for candidate in (f"{rel}.py", f"{rel}/__init__.py"):
        if (ROOT / candidate).is_file():
            return candidate
    return None


def frozen_uses_in(source: str) -> set:
    """{(file, function)} of the frozen functions that `source` uses directly: imported from a frozen module (`from X import f`), or reached as an attribute of an imported
    frozen module (`base.f`, `audit.freeze.f`), aliases resolved through the AST. Only names that are functions defined in the frozen file count; no recursion."""
    tree = ast.parse(source)
    modules, names = {}, {}  # alias text -> module; imported name -> (module, function name)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                modules[a.asname or a.name] = a.name
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for a in node.names:
                if frozen_module_file(f"{node.module}.{a.name}"):
                    modules[a.asname or a.name] = f"{node.module}.{a.name}"  # `from audit import freeze`: a module
                else:
                    names[a.asname or a.name] = (node.module, a.name)
    found = set()
    for module, name in names.values():
        found.add((frozen_module_file(module), name))
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and ast.unparse(node.value) in modules:
            found.add((frozen_module_file(modules[ast.unparse(node.value)]), node.attr))
    out = set()
    for file, name in found:
        if file and name in PF.defined_names((ROOT / file).read_text(encoding="utf-8")):
            out.add((file, name))
    return out


def direct_frozen_uses(files) -> set:
    return set().union(*(frozen_uses_in((ROOT / rel).read_text(encoding="utf-8")) for rel in files))


def frozen_records(row: str) -> set:
    return {(r.file, r.function) for r in P.TABLE if r.row_id == row and r.status == "frozen"}


class RealTableTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / "prereg" / "PREREG_v0.6.md").read_bytes().decode("utf-8")

    def test_the_table_agrees_exactly_with_the_markers_of_appendix_a(self):
        markers = PF.appendix_markers(self.text)
        self.assertEqual(len(markers), len(set(markers)), "a marker is given twice")
        self.assertEqual(set(markers), {(r.row_id, r.status) for r in P.TABLE})
        self.assertEqual(len(markers), 22)

    def test_the_markers_are_the_ones_of_the_table_rows_of_the_whole_appendix_in_any_column(self):
        start = self.text.index("## Appendix A.")
        end = self.text.index("\n## ", start + 10) if "\n## " in self.text[start + 10:] else len(self.text)
        rows = [line for line in self.text[start:end].split("\n") if re.match(r"^\| A\d+b? \|", line)]
        count = sum(len(re.findall(r"\((?:reuse|frozen)\b", line)) for line in rows)
        self.assertEqual(count, len(PF.appendix_markers(self.text)))  # a marker in another column would be missed
        self.assertEqual(sum(1 for line in rows if re.match(r"^\| A5[89] \|", line) and "(frozen" in line), 2)  # the two new markers of the row-exact rule

    def test_every_record_is_reuse_or_frozen_and_none_is_new(self):
        self.assertTrue(all(r.status in ("reuse", "frozen") for r in P.TABLE))
        self.assertEqual({r.status for r in P.TABLE}, {"reuse", "frozen"})

    def test_there_is_one_record_per_function_and_row_and_no_duplicate(self):
        keys = [(r.row_id, r.function) for r in P.TABLE]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(len(P.TABLE), 45)

    def test_a_row_that_names_several_functions_gives_one_record_each(self):
        self.assertEqual(sorted(r.function for r in P.TABLE if r.row_id == "A39"),
                         sorted(["band_outcome", "wilson_row", "undefined_as_fails_row", "flat_profile_probability", "poisson_binomial", "tail_at_least"]))
        self.assertEqual(sorted(r.function for r in P.TABLE if r.row_id == "A17"), ["claim_scores", "initial_facts"])
        self.assertEqual({(r.row_id, r.status) for r in P.TABLE if r.row_id == "A5"}, {("A5", "frozen"), ("A5", "reuse")})

    def test_the_row_exact_rule_for_a58_the_records_are_the_frozen_functions_its_tools_use_directly(self):
        used = direct_frozen_uses(("audit/v06/prefreeze_check.py", "audit/v06/provenance.py"))
        self.assertEqual(frozen_records("A58"), used)
        self.assertEqual(used, {("audit/prefreeze_check.py", "gate_file_hashes"), ("audit/v03/prefreeze_check.py", "first_difference"),
                                ("audit/freeze.py", "load_manifest"), ("audit/freeze.py", "sha256_file"), ("audit/freeze.py", "verify_manifest")})

    def test_the_row_exact_rule_for_a59_the_records_are_the_frozen_functions_its_tools_use_directly(self):
        used = direct_frozen_uses(("audit/v06/freeze.py", "audit/v06/clone_verify.py"))
        self.assertEqual(frozen_records("A59"), used)
        self.assertEqual(used, {("audit/freeze.py", n) for n in ("_expand", "core_hash", "load_manifest", "sha256_file", "verify_manifest", "write_manifest")}
                         | {("audit/prefreeze_check.py", "staged_blobs")})

    def test_the_development_counts_use_no_frozen_function_directly(self):
        self.assertEqual(direct_frozen_uses(("audit/v06/devcounts.py",)), set())

    def test_the_two_rows_have_five_and_seven_frozen_records_and_the_table_45(self):
        self.assertEqual((len(frozen_records("A58")), len(frozen_records("A59")), len(P.TABLE)), (5, 7, 45))
        self.assertEqual({r.status for r in P.TABLE if r.row_id in ("A58", "A59")}, {"frozen"})

    def test_a_frozen_function_used_but_not_recorded_is_found(self):
        source = "from audit import freeze as base\nfrom audit.prefreeze_check import gate_file_hashes\nbase.load_manifest\nbase.core_hash\n"
        used = frozen_uses_in(source)
        self.assertEqual(used, {("audit/freeze.py", "load_manifest"), ("audit/freeze.py", "core_hash"), ("audit/prefreeze_check.py", "gate_file_hashes")})
        recorded = {("audit/freeze.py", "load_manifest"), ("audit/prefreeze_check.py", "gate_file_hashes")}
        self.assertEqual(used - recorded, {("audit/freeze.py", "core_hash")})  # used, not recorded: a problem
        self.assertEqual(recorded - used, set())

    def test_a_frozen_function_recorded_but_not_used_is_found(self):
        used = frozen_uses_in("from audit import freeze as base\nbase.load_manifest\n")
        recorded = {("audit/freeze.py", "load_manifest"), ("audit/freeze.py", "sha256_file")}
        self.assertEqual(recorded - used, {("audit/freeze.py", "sha256_file")})  # recorded, not used: a problem
        self.assertEqual(used - recorded, set())

    def test_an_added_use_in_a_real_tool_would_change_its_row(self):
        text = (ROOT / "audit/v06/freeze.py").read_text(encoding="utf-8") + "\n\ndef extra():\n    return base.load_manifest, base.FORMAT, base.main\n"
        extra = frozen_uses_in(text) - direct_frozen_uses(("audit/v06/freeze.py",))
        self.assertEqual(extra, {("audit/freeze.py", "main")})  # `main` is a function of the frozen tool; the constant FORMAT is not a function
        self.assertNotEqual(frozen_records("A59") | extra, frozen_records("A59"))

    def test_the_alias_forms_are_all_resolved(self):
        for source in ("from audit import freeze as base\nbase.load_manifest", "from audit import freeze\nfreeze.load_manifest", "import audit.freeze\naudit.freeze.load_manifest",
                       "import audit.freeze as f\nf.load_manifest", "from audit.freeze import load_manifest", "from audit.freeze import load_manifest as lm\nlm"):
            self.assertEqual(frozen_uses_in(source), {("audit/freeze.py", "load_manifest")}, source)

    def test_modules_of_audit_v06_and_the_standard_library_are_not_frozen(self):
        source = "from audit.v06 import freeze as v06_freeze\nfrom audit.v06.gate import lock\nimport os\nfrom pathlib import Path\nv06_freeze.write\nlock.check_checkout\nos.path.join\n"
        self.assertEqual(frozen_uses_in(source), set())

    def test_tesaron_modules_are_frozen(self):
        self.assertEqual(frozen_uses_in("from tesaron.degrees import support_degrees_from_world"), {("tesaron/degrees.py", "support_degrees_from_world")})

    def test_a_use_in_a_nested_function_or_a_class_is_a_direct_use(self):
        source = "from audit import freeze as base\nclass C:\n    def m(self):\n        def inner():\n            return base.sha256_file\n"
        self.assertEqual(frozen_uses_in(source), {("audit/freeze.py", "sha256_file")})

    def test_every_function_is_defined_exactly_once_in_its_file_by_the_ast(self):
        for r in P.TABLE:
            names = PF.defined_names((ROOT / r.file).read_text(encoding="utf-8"))
            self.assertEqual(names.count(r.function), 1, (r, names.count(r.function)))

    def test_the_real_table_passes_the_document_and_presence_and_frozen_checks(self):
        problems = PF.check_provenance(ROOT)
        # the committed file does not exist before `provenance --write`: the one expected problem of the real repository now
        self.assertEqual([p for p in problems if "does not exist" not in p], [])

    def test_the_files_of_the_table_are_paths_that_exist_and_use_posix_separators(self):
        for r in P.TABLE:
            self.assertTrue((ROOT / r.file).is_file(), r.file)
            self.assertNotIn("\\", r.file)

    def test_the_frozen_hashes_equal_the_hashes_of_the_latest_earlier_manifest_that_lists_the_file(self):
        for r in (r for r in P.TABLE if r.status == "frozen"):
            seen = []
            for rel in P.EARLIER_MANIFESTS:
                path = ROOT / rel
                listed = {(path.parent / k).resolve().relative_to(ROOT).as_posix(): v for k, v in base.load_manifest(str(path))["files"].items()}
                if r.file in listed:
                    seen.append((rel, listed[r.file]))
            self.assertTrue(seen, r)
            self.assertEqual(seen[0][1], base.sha256_file(str(ROOT / r.file)), (r, seen[0][0]))

    def test_the_earlier_manifests_are_tried_latest_first(self):
        self.assertEqual(P.EARLIER_MANIFESTS, ("prereg/v05/FREEZE_v0.5.json", "prereg/v03/FREEZE_v0.3.json", "prereg/FREEZE_v0.2.json"))


class GenerateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = P.generate(ROOT)
        cls.doc = json.loads(cls.data)

    def test_generation_is_deterministic_and_canonical(self):
        self.assertEqual(P.generate(ROOT), self.data)
        text = self.data.decode("utf-8")
        self.assertNotIn("\r", text)
        self.assertTrue(text.endswith("}\n") and not text.endswith("\n\n"))
        self.assertEqual(text, json.dumps(self.doc, sort_keys=True, indent=2, ensure_ascii=False) + "\n")
        self.assertIn('\n  "records": [\n    {\n      "file"', text)  # two-space indent, sorted keys
        self.assertEqual(self.doc["provenance_format"], 1)

    def test_the_records_are_sorted_by_row_id_and_function_and_carry_the_fields(self):
        records = self.doc["records"]
        self.assertEqual(records, sorted(records, key=lambda r: (r["row_id"], r["function"])))
        self.assertEqual(len(records), len(P.TABLE))
        for rec in records:
            base_keys = {"row_id", "status", "file", "function", "sha256"}
            self.assertEqual(set(rec), base_keys | ({"earlier_manifest", "earlier_sha256"} if rec["status"] == "frozen" else set()), rec)
            self.assertEqual(rec["sha256"], base.sha256_file(str(ROOT / rec["file"])))
            if rec["status"] == "frozen":
                self.assertEqual(rec["earlier_sha256"], rec["sha256"])  # the frozen file is the earlier manifest's, byte for byte
                self.assertIn(rec["earlier_manifest"], P.EARLIER_MANIFESTS)

    def test_generation_reads_and_writes_nothing_else(self):
        before = real_state()
        P.generate(ROOT)
        self.assertEqual(real_state(), before)

    def test_the_hash_is_that_of_the_file_as_it_stands_and_the_input_order_does_not_matter(self):
        shuffled = tuple(reversed(P.TABLE))
        with mock.patch.object(P, "TABLE", shuffled):
            self.assertEqual(P.generate(ROOT), self.data)

    def test_the_module_holds_only_the_table_and_the_generation(self):
        tree = ast.parse((ROOT / "audit" / "v06" / "provenance.py").read_text(encoding="utf-8"))
        public = [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and not n.name.startswith("_")]
        self.assertEqual(public, ["generate"])


class FixtureCheckTests(FixtureCase):
    def checked(self, repo, table=FIXTURE_TABLE):
        with mock.patch.object(P, "TABLE", table):
            return PF.check_provenance(repo)

    def write(self, repo, table=FIXTURE_TABLE):
        with mock.patch.object(P, "TABLE", table):
            return PF.write_provenance(repo)

    def test_a_consistent_fixture_passes_all_four_checks_after_the_write(self):
        repo = self.repo()
        self.assertEqual([p for p in self.checked(repo) if "does not exist" not in p], [])
        self.assertTrue(any("does not exist" in p for p in self.checked(repo)))
        self.write(repo)
        self.assertEqual(self.checked(repo), [])

    def test_the_latest_earlier_manifest_is_the_one_recorded(self):
        repo = self.repo()
        self.write(repo)
        records = {r["function"]: r for r in json.loads((repo / OUT).read_text(encoding="utf-8"))["records"]}
        self.assertEqual(records["g"]["earlier_manifest"], "prereg/v05/FREEZE_v0.5.json")
        self.assertEqual(records["z"]["earlier_manifest"], "prereg/v03/FREEZE_v0.3.json")  # also in v0.2, but v0.3 is the later
        self.assertNotIn("earlier_manifest", records["f"])  # a reuse record carries no earlier hash

    def test_a_marker_without_a_record_and_a_record_without_a_marker_are_problems(self):
        repo = self.repo()
        self.write(repo)
        missing = tuple(r for r in FIXTURE_TABLE if r.row_id != "A4")
        extra = FIXTURE_TABLE + (R("A9", "reuse", "audit/newmod.py", "f"),)
        wrong_status = tuple(R("A1", "frozen", r.file, r.function) if r.row_id == "A1" else r for r in FIXTURE_TABLE)
        self.assertTrue(any("A4 (frozen) but the table has no record" in p for p in self.checked(repo, missing)))
        self.assertTrue(any("records for A9 (reuse) but Appendix A has no such marker" in p for p in self.checked(repo, extra)))
        problems = self.checked(repo, wrong_status)
        self.assertTrue(any("A1 (reuse) but the table has no record" in p for p in problems), problems)
        self.assertTrue(any("records for A1 (frozen)" in p for p in problems), problems)

    def test_a_duplicated_marker_in_the_document_and_a_duplicated_record_are_problems(self):
        repo = self.repo()
        self.write(repo)
        path = repo / "prereg/PREREG_v0.6.md"
        path.write_bytes(path.read_bytes().replace(b"`audit/newmod.py` `f` (reuse)", b"`audit/newmod.py` `f` (reuse) `g` (reuse)"))
        self.assertTrue(any("is given twice: A1 (reuse)" in p for p in self.checked(repo)))
        repo2 = self.repo()
        self.write(repo2)
        self.assertTrue(any("the table has the record twice: A1 f" in p for p in self.checked(repo2, FIXTURE_TABLE + (FIXTURE_TABLE[0],))))

    def test_a_status_other_than_reuse_or_frozen_is_a_problem(self):
        repo = self.repo()
        self.write(repo)
        table = FIXTURE_TABLE + (R("A3", "new", "audit/newmod.py", "f"),)
        self.assertTrue(any("the status 'new'" in p for p in self.checked(repo, table)))

    def test_a_function_that_is_missing_or_defined_twice_or_in_a_missing_file_is_a_problem(self):
        repo = self.repo()
        self.write(repo)
        table = FIXTURE_TABLE + (R("A1", "reuse", "audit/newmod.py", "nothing"), R("A1", "reuse", "audit/ghost.py", "f"))
        problems = self.checked(repo, table)
        self.assertTrue(any("nothing is defined 0 times in audit/newmod.py" in p for p in problems), problems)
        self.assertTrue(any("audit/ghost.py cannot be read or parsed" in p for p in problems), problems)
        put(repo, "audit/newmod.py", "def f():\n    return 1\n\n\ndef f():\n    return 2\n")
        self.assertTrue(any("f is defined 2 times in audit/newmod.py" in p for p in self.checked(repo)))

    def test_a_method_is_found_as_class_dot_method_and_a_nested_or_conditional_definition_is_not(self):
        self.assertEqual(PF.defined_names("def a():\n    def inner():\n        pass\n\n\nclass C:\n    def m(self):\n        pass\n    class D:\n        def n(self):\n            pass\n"),
                         ["a", "C.m"])
        self.assertEqual(PF.defined_names("async def b():\n    pass\n"), ["b"])
        self.assertEqual(PF.defined_names("if True:\n    def c():\n        pass\n"), [])

    def test_presence_is_found_without_importing_the_module(self):
        repo = self.repo()
        put(repo, "audit/newmod.py", "raise SystemExit('imported')\n\n\ndef f():\n    return 1\n")
        self.write(repo)  # generate only hashes; the check only parses: neither imports
        self.assertEqual(self.checked(repo), [])

    def test_a_missing_committed_file_and_a_stale_one_are_problems_and_the_write_repairs_them(self):
        repo = self.repo()
        self.assertTrue(any("does not exist" in p for p in self.checked(repo)))
        self.write(repo)
        put(repo, "audit/newmod.py", "def f():\n    return 'edited'\n")  # the file's hash changes: the committed record is stale
        self.assertTrue(any("differs from a fresh generation" in p for p in self.checked(repo)))
        self.write(repo)
        self.assertEqual(self.checked(repo), [])

    def test_a_single_changed_byte_in_the_committed_file_is_a_problem(self):
        repo = self.repo()
        self.write(repo)
        path = repo / OUT
        path.write_bytes(path.read_bytes().replace(b'"A1"', b'"A1" '))
        self.assertTrue(any("differs from a fresh generation" in p for p in self.checked(repo)))

    def test_a_frozen_file_that_differs_from_the_earlier_manifest_is_a_problem(self):
        repo = self.repo()
        put(repo, "audit/old.py", "def g():\n    return 'edited'\n\n\ndef h():\n    return 2\n\n\nclass K:\n    def m(self):\n        return 3\n")
        self.write(repo)  # the record is regenerated with the new hash, but the earlier manifest still has the old one
        problems = self.checked(repo)
        self.assertTrue(any("the frozen file audit/old.py differs from its hash in prereg/v05/FREEZE_v0.5.json" in p for p in problems), problems)
        self.assertEqual([p for p in problems if "differs from a fresh generation" in p], [])

    def test_a_frozen_file_that_no_earlier_manifest_lists_is_a_problem_and_blocks_the_generation(self):
        repo = self.repo()
        table = FIXTURE_TABLE + (R("A4", "frozen", "audit/newmod.py", "f"),)
        problems = self.checked(repo, table)
        self.assertTrue(any("no earlier manifest lists the frozen file audit/newmod.py" in p for p in problems), problems)
        with mock.patch.object(P, "TABLE", table), self.assertRaises(ValueError):
            P.generate(repo)

    def test_a_reuse_record_needs_no_earlier_manifest(self):
        repo = self.repo()
        self.write(repo)
        self.assertEqual([p for p in self.checked(repo) if "earlier" in p], [])

    def test_appendix_markers_on_hand_built_text(self):
        text = ("# t\n\n## Appendix A. x\n\n| Id | Function (status) | Test |\n|---|---|---|\n| A1 | `a` (reuse), `b` (frozen) | t |\n| A2 | `c` (new) | t |\n"
                "| A2b | `d` (frozen, by import) | t |\n| X9 | `e` (reuse) | t |\n\n### A.2\n\n| Id | Item | Code | Test |\n|---|---|---|---|\n| A3 | i | `q` (reuse) | t |\n"
                "\n| Id | Item | Function | Test |\n|---|---|---|---|\n| A4 | i | `q` (reuse;exact) | t |\n\n## 10. After\n\n| Id | Function |\n|---|---|\n| A5 | `z` (reuse) |\n")
        self.assertEqual(PF.appendix_markers(text), [("A1", "reuse"), ("A1", "frozen"), ("A2b", "frozen"), ("A4", "reuse")])
        with self.assertRaises(ValueError):
            PF.appendix_markers("# no appendix\n")

    def test_a_marker_in_another_column_or_outside_a_table_row_is_not_counted(self):
        text = "## Appendix A. x\n\n| Id | Item | Function (status) |\n|---|---|---|\n| A1 | thing (reuse) | `a` |\n\nprose (reuse) and (frozen)\n"
        self.assertEqual(PF.appendix_markers(text), [])


class WriteTests(FixtureCase):
    def test_write_creates_exactly_the_one_file_with_the_generated_bytes(self):
        repo = self.repo()
        before = tree_state(repo)
        with mock.patch.object(P, "TABLE", FIXTURE_TABLE):
            target = PF.write_provenance(repo)
            expected = P.generate(repo)
        after = tree_state(repo)
        self.assertEqual(target, repo / OUT)
        self.assertEqual((repo / OUT).read_bytes(), expected)
        self.assertEqual({k for k in after if k not in before}, {OUT})
        self.assertEqual({k: v for k, v in after.items() if k in before}, before)  # nothing else changed

    def test_a_failed_generation_writes_nothing(self):
        repo = self.repo()
        before = tree_state(repo)
        table = FIXTURE_TABLE + (R("A4", "frozen", "audit/newmod.py", "f"),)
        with mock.patch.object(P, "TABLE", table), self.assertRaises(ValueError):
            PF.write_provenance(repo)
        self.assertEqual(tree_state(repo), before)

    def test_the_subcommand_writes_in_the_fixture_and_the_other_options_never_write(self):
        repo = self.repo()
        before = tree_state(repo)
        with mock.patch.object(P, "TABLE", FIXTURE_TABLE), redirect_stdout(io.StringIO()):
            self.assertEqual(PF.main(["--provenance", "--repo", str(repo)]), 1)  # the file does not exist yet: a problem, but nothing is written
            self.assertEqual(tree_state(repo), before)
            self.assertEqual(PF.main(["--repo", str(repo), "provenance", "--write"]), 0)
            self.assertEqual(PF.main(["--provenance", "--repo", str(repo)]), 0)
        self.assertTrue((repo / OUT).is_file())

    def test_the_subcommand_without_write_is_a_usage_error(self):
        repo = self.repo()
        before = tree_state(repo)
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(PF.main(["--repo", str(repo), "provenance"]), 2)
        self.assertEqual(tree_state(repo), before)

    def test_the_real_repository_is_never_written_by_the_checks(self):
        before, existed = real_state(), (ROOT / OUT).exists()  # before the certificate and with it (PREREG 8 step 8, 2026-12-23)
        with redirect_stdout(io.StringIO()):
            # without the file: a problem; with it: its bytes are the generation's; either way nothing is written
            self.assertEqual(PF.main(["--provenance"]), 0 if existed else 1)
        self.assertEqual((ROOT / OUT).exists(), existed)
        self.assertEqual(real_state(), before)

    def test_a_write_replaces_a_stale_regular_file_with_the_same_deterministic_bytes(self):
        repo = self.repo()
        put(repo, OUT, "stale\n")
        with mock.patch.object(P, "TABLE", FIXTURE_TABLE):
            PF.write_provenance(repo)
            self.assertEqual(PF.check_provenance(repo), [])

    def test_a_directory_in_place_of_the_file_is_refused(self):
        repo = self.repo()
        (repo / OUT).mkdir()
        with mock.patch.object(P, "TABLE", FIXTURE_TABLE), self.assertRaises(OSError):
            PF.write_provenance(repo)


if __name__ == "__main__":
    unittest.main()
