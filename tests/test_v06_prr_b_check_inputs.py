"""Part 3c-2 B (B-K5): `audit/v06/f3/check_inputs.py`, the independent input checker. Every check of INSTRUCTIONS_F3 section 3.6 passes on the output of
`confirm.f3_inputs` (real development worlds, synthetic labels, see `test_v06_prr_b_results`) and fails on a targeted mutation; the allowed-and-forbidden-fields
check catches an extra or a forbidden key; the module imports the standard library only and nothing of the repository."""

import ast
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

from audit.v06.confirm import f3_inputs as F3
from tests.test_v06_prr_b_results import CRIT_LOW, full_size_fixtures, prr_fixtures

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "audit" / "v06" / "f3" / "check_inputs.py"


def load_checker():
    spec = importlib.util.spec_from_file_location("prr_check_inputs_under_test", CHECKER)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


CHK = load_checker()
DEFAULTS = {"n_required": 2, "max_attempts": 64, "replicates": 10000}  # the fixture is a sample of two worlds


def write_folder(root: Path, files: dict) -> Path:
    folder = root / "F3_INPUTS"
    folder.mkdir()
    for path, data in files.items():
        (folder / path.split("/", 1)[1]).write_bytes(data)
    return folder


def check(files: dict, **kw):
    """The checker's report on a folder holding `files` ({name: bytes}), with the fixture's constants."""
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / "F3_INPUTS"
        folder.mkdir()
        for name, data in files.items():
            (folder / name).write_bytes(data)
        return CHK.check_folder(folder, **{**DEFAULTS, **kw})


def bad(report):
    return sorted((c["check"], c["file"], c["attempt"]) for c in report["checks"] if not c["passed"])


def reload_json(files, name):
    return json.loads(files[name].decode("utf-8"))


def dump(doc) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode("utf-8")


def with_manifest(files: dict) -> dict:
    """The folder `files` with a MANIFEST.json that lists exactly the other files (so a mutation of a file is not also a manifest failure)."""
    files = {k: v for k, v in files.items() if k != "MANIFEST.json"}
    files["MANIFEST.json"] = dump({"format": "tesaron-v0.6-prr-inputs-1", "files": {n: hashlib.sha256(d).hexdigest() for n, d in sorted(files.items())}})
    return files


class CheckerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fx = prr_fixtures()
        built = F3.build_inputs(fx.res[("o3", True)], fx.seeds, CRIT_LOW, True)
        cls.files = {path.split("/", 1)[1]: data for path, data in built.items()}
        cls.valid = [k for k in range(5) if reload_json(cls.files, f"attempt_{k:02d}.json")["stage_status"] == "valid"]

    def mutate(self, name, fn, rebuild_manifest=True):
        files = dict(self.files)
        doc = copy.deepcopy(reload_json(files, name))
        fn(doc)
        files[name] = dump(doc)
        return check(with_manifest(files) if rebuild_manifest else files)

    # ---------------------------------------------------------------------------------------------------------- passing
    def test_every_check_and_the_field_check_pass_on_the_output_of_f3_inputs(self):
        report = check(self.files)
        self.assertEqual(bad(report), [])
        self.assertTrue(all(f["passed"] for f in report["fields"]), [f for f in report["fields"] if not f["passed"]])
        names = {c["check"] for c in report["checks"]}
        self.assertEqual(names, {"manifest", "attempt_files", "bootstrap", "split_permutation", "reports", "truth", "rules", "sources"})
        self.assertEqual(len([c for c in report["checks"] if c["check"] == "truth"]), len(self.valid))  # one per valid attempt
        self.assertEqual(report["manifest_sha256"], hashlib.sha256(self.files["MANIFEST.json"]).hexdigest())
        self.assertEqual(CHK.report_bytes(report), CHK.report_bytes(check(self.files)))  # deterministic

    def test_the_report_is_in_the_form_of_the_schema_checks(self):
        for c in check(self.files)["checks"]:
            self.assertEqual(sorted(c), ["attempt", "check", "file", "passed", "reason"])
            self.assertEqual(c["passed"], c["reason"] is None)
            if c["passed"]:
                self.assertIsNone(c["file"])

    # ---------------------------------------------------------------------------------------------------------- manifest
    def test_manifest_fails_on_a_changed_file_a_missing_file_and_an_unlisted_file(self):
        files = dict(self.files)
        files["RUN.json"] = files["RUN.json"] + b" "
        self.assertEqual(bad(check(files)), [("manifest", "RUN.json", None)])
        files = dict(self.files)
        del files["attempt_04.json"]
        self.assertIn(("manifest", "attempt_04.json", None), bad(check(files)))
        files = dict(self.files)
        files["EXTRA.json"] = b"{}"
        self.assertIn(("manifest", "EXTRA.json", None), bad(check(files)))
        files = dict(self.files)
        del files["MANIFEST.json"]
        self.assertIn(("manifest", "MANIFEST.json", None), bad(check(files)))

    # ---------------------------------------------------------------------------------------------------------- attempt files
    def test_attempt_files_fails_on_a_gap_a_wrong_index_and_too_many(self):
        files = dict(self.files)
        files["attempt_07.json"] = files["attempt_04.json"]
        report = check(with_manifest(files))
        self.assertEqual([b for b in bad(report) if b[0] == "attempt_files"], [("attempt_files", "attempt_NN.json", None)])
        files = dict(self.files)
        doc = reload_json(files, "attempt_03.json")
        doc["attempt"] = 9
        files["attempt_03.json"] = dump(doc)
        self.assertIn(("attempt_files", "attempt_NN.json", None), bad(check(with_manifest(files))))
        self.assertIn(("attempt_files", "attempt_NN.json", None), bad(check(self.files, max_attempts=3)))  # five files, three allowed

    # ---------------------------------------------------------------------------------------------------------- per valid attempt
    def test_split_permutation_fails_on_a_repeated_value_a_wrong_length_and_a_wrong_provenance(self):
        k = self.valid[-1]
        name = f"attempt_{k:02d}.json"
        def repeat(d): d["split_permutation"]["values"][0] = d["split_permutation"]["values"][1]
        def short(d): d["split_permutation"]["values"].pop()
        def role(d): d["split_permutation"]["provenance"]["role"] = "bootstrap"
        def index(d): d["split_permutation"]["provenance"]["attempt"] += 1
        def boolean(d): d["split_permutation"]["values"][0] = True
        for fn in (repeat, short, role, index, boolean):
            self.assertEqual(bad(self.mutate(name, fn)), [("split_permutation", name, k)], fn.__name__)

    def test_reports_fails_on_a_class_atom_an_unknown_source_and_a_repeated_row_id(self):
        k = self.valid[-1]
        name = f"attempt_{k:02d}.json"
        def cls_atom(d):
            d["reports"][0]["atom"] = next(a for a in d["vocabulary"] if a.startswith("c"))
        def source(d): d["reports"][0]["source"] = "s99"
        def rowid(d): d["reports"][1]["row_id"] = d["reports"][0]["row_id"]
        def outside(d): d["reports"][0]["atom"] = "r0(zz,zz)"
        for fn in (cls_atom, source, rowid, outside):
            self.assertEqual(bad(self.mutate(name, fn)), [("reports", name, k)], fn.__name__)

    def test_truth_fails_on_a_missing_and_an_extra_atom(self):
        k = self.valid[0]
        name = f"attempt_{k:02d}.json"
        def missing(d): d["truth"].pop(sorted(d["truth"])[0])
        def extra(d): d["truth"]["r0(zz,zz)"] = True
        for fn in (missing, extra):
            self.assertEqual(bad(self.mutate(name, fn)), [("truth", name, k)], fn.__name__)

    def test_rules_fails_when_a_head_variable_is_missing_from_the_body(self):
        k = self.valid[0]
        name = f"attempt_{k:02d}.json"
        def head(d):
            rule = d["rules"][0]
            rule["head"]["args"] = list(rule["head"]["args"]) + ["Zq"]
        self.assertEqual(bad(self.mutate(name, head)), [("rules", name, k)])

    def test_sources_fails_on_a_wrong_count_a_repeat_and_an_unsorted_list(self):
        k = self.valid[0]
        name = f"attempt_{k:02d}.json"
        def count(d): d["sources"].pop()
        def repeat(d): d["sources"][1] = d["sources"][0]
        def order(d): d["sources"].reverse()
        for fn in (count, repeat, order):
            self.assertIn(("sources", name, k), bad(self.mutate(name, fn)), fn.__name__)

    # ---------------------------------------------------------------------------------------------------------- bootstrap
    def test_bootstrap_fails_on_the_shape_a_range_and_the_provenance(self):
        def rows(d): d["rows"].pop()
        def width(d): d["rows"][0].append(0)
        def high(d): d["rows"][0][0] = 2  # n_required = 2: 0 or 1
        def negative(d): d["rows"][0][0] = -1
        def role(d): d["provenance"]["role"] = "split"
        def index(d): d["provenance"]["index"] = 1
        for fn in (rows, width, high, negative, role, index):
            self.assertIn(("bootstrap", "BOOTSTRAP.json", None), bad(self.mutate("BOOTSTRAP.json", fn)), fn.__name__)

    def test_the_protocol_constants_are_the_literals_of_section_3_6(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in self.files.items():
                (Path(tmp) / name).write_bytes(data)
            report = CHK.check_folder(tmp)  # n_required 30, 10000 replicates: the fixture's two-column array is not the protocol's
        self.assertIn(("bootstrap", "BOOTSTRAP.json", None), bad(report))
        self.assertTrue(any(f["file"] == "RUN.json" and not f["passed"] for f in report["fields"]))

    # ---------------------------------------------------------------------------------------------------------- the allowed and forbidden fields
    def test_the_field_check_catches_an_extra_and_a_forbidden_key_at_every_depth(self):
        k = self.valid[0]
        name = f"attempt_{k:02d}.json"
        def top(d): d["eligible"] = True
        def nested(d): d["reports"][0]["score"] = "0.5"
        def deep(d): d["split_permutation"]["provenance"]["extra"] = 1
        def unit(d): d["class_units"][0]["auc"] = "1/2"
        def rule(d): d["rules"][0]["body"][0]["group"] = "OC"
        for fn in (top, nested, deep, unit, rule):
            report = self.mutate(name, fn)
            entry = next(f for f in report["fields"] if f["file"] == name)
            self.assertFalse(entry["passed"], fn.__name__)
            self.assertEqual(bad(report), [], fn.__name__)  # the section 3.6 checks do not see it: only the field check does
        entry = next(f for f in self.mutate(name, top)["fields"] if f["file"] == name)
        self.assertTrue(any("forbidden" in p for p in entry["problems"]))
        entry = next(f for f in self.mutate(name, deep)["fields"] if f["file"] == name)
        self.assertTrue(any("outside the format" in p for p in entry["problems"]))

    def test_a_result_of_a_later_stage_in_any_file_is_forbidden(self):
        for name, key in (("RUN.json", "selected"), ("BOOTSTRAP.json", "lower_bound"), ("MANIFEST.json", "outcome")):
            report = self.mutate(name, lambda d, key=key: d.update({key: 1}), rebuild_manifest=(name != "MANIFEST.json"))
            self.assertFalse(next(f for f in report["fields"] if f["file"] == name)["passed"], name)

    def test_a_stage_status_other_than_the_three_is_refused(self):
        k = self.valid[0]
        name = f"attempt_{k:02d}.json"
        for status in ("eligible", "ineligible"):
            report = self.mutate(name, lambda d, s=status: d.update({"stage_status": s}))
            entry = next(f for f in report["fields"] if f["file"] == name)
            self.assertFalse(entry["passed"])
            self.assertTrue(any("stage_status" in p for p in entry["problems"]))

    def test_an_unknown_file_and_a_non_json_attempt_fail_the_field_check(self):
        files = dict(self.files)
        files["NOTES.md"] = b"x"
        report = check(with_manifest(files))
        self.assertFalse(next(f for f in report["fields"] if f["file"] == "NOTES.md")["passed"])
        files = dict(self.files)
        files["attempt_00.json"] = b"{not json"
        report = check(with_manifest(files))
        self.assertFalse(next(f for f in report["fields"] if f["file"] == "attempt_00.json")["passed"])
        self.assertIn(("attempt_files", "attempt_NN.json", None), bad(report))

    # ---------------------------------------------------------------------------------------------------------- the command
    def test_the_command_writes_the_report_and_exits_by_the_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "in"
            folder.mkdir()
            for name, data in self.files.items():
                (folder / name).write_bytes(data)
            out = Path(tmp) / "report.json"
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(CHK.main([str(folder), "--out", str(out)]), CHK.EXIT_FAILED)  # the protocol's n_required = 30 is not the fixture's 2
            first = out.read_bytes()
            self.assertEqual(json.loads(first.decode("utf-8"))["format"], CHK.CHECKER_FORMAT)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(CHK.main([str(folder), "--out", str(out)]), CHK.EXIT_USAGE)  # an existing --out is never overwritten
                self.assertEqual(out.read_bytes(), first)
                self.assertEqual(CHK.main([str(Path(tmp) / "nowhere")]), CHK.EXIT_USAGE)

    def test_the_protocol_constants_pass_on_full_size_inputs(self):
        fx = full_size_fixtures()
        for key in (("o4", True), ("o2", True)):
            built = F3.build_inputs(fx.res[key], fx.seeds, 1.6991270265334948, True)
            with tempfile.TemporaryDirectory() as tmp:
                for path, data in built.items():
                    (Path(tmp) / path.split("/", 1)[1]).write_bytes(data)
                report = CHK.check_folder(tmp)  # n_required 30, 64 attempts, 10000 replicates: the literals of section 3.6
                with contextlib.redirect_stdout(io.StringIO()):
                    code = CHK.main([tmp, "--out", str(Path(tmp).parent / f"{Path(tmp).name}_report.json")])
                Path(tmp).parent.joinpath(f"{Path(tmp).name}_report.json").unlink()
            self.assertEqual(bad(report), [], key)
            self.assertTrue(all(f["passed"] for f in report["fields"]), key)
            self.assertEqual(code, CHK.EXIT_OK)
            self.assertEqual(any(c["check"] == "bootstrap" and c["passed"] for c in report["checks"]), True)

    # ---------------------------------------------------------------------------------------------------------- independence
    def test_the_tool_imports_only_the_standard_library(self):
        tree = ast.parse(CHECKER.read_text(encoding="utf-8"))
        modules = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                self.assertEqual(node.level, 0)
                modules.add((node.module or "").split(".")[0])
        self.assertTrue(modules <= set(sys.stdlib_module_names) | {"__future__"}, modules - set(sys.stdlib_module_names))
        self.assertFalse({"audit", "tesaron", "numpy", "jsonschema"} & modules)

    def test_the_tool_takes_the_folder_and_no_result_of_the_run(self):
        import inspect

        # the only inputs of the check are the folder and the three constants of the protocol (a rehearsal on a smaller sample names its own)
        self.assertEqual(list(inspect.signature(CHK.check_folder).parameters), ["folder", "n_required", "max_attempts", "replicates"])


if __name__ == "__main__":
    unittest.main()
