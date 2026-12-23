"""Part 3c-2 B (B-K5): `audit/v06/f3/check_inputs.py`, the independent input checker. Every check of INSTRUCTIONS_F3 section 3.6 passes on the output of
`confirm.f3_inputs` (real development worlds, synthetic labels, see `test_v06_prr_b_results`) and fails on a targeted mutation; the allowed-and-forbidden-fields
check catches an extra or a forbidden key; the module imports the standard library only and nothing of the repository."""

import ast
import contextlib
import copy
import hashlib
import importlib.util
import inspect
import io
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
DEFAULTS = {"n_required": 2, "max_attempts": 64, "replicates": 10000, "t_crit": float.hex(CRIT_LOW)}  # the fixture is a sample of two worlds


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

        # the only inputs of the check are the folder and the four constants of the protocol (a rehearsal on a smaller sample names its own)
        self.assertEqual(list(inspect.signature(CHK.check_folder).parameters), ["folder", "n_required", "max_attempts", "replicates", "t_crit"])


class RepairRoundTests(unittest.TestCase):
    """The repair round after K4 (PREREG section 9): an absent RUN.json, entries that are no regular files, the constants, the values at every depth, and no
    input
    that stops the tool."""

    @classmethod
    def setUpClass(cls):
        fx = prr_fixtures()
        built = F3.build_inputs(fx.res[("o3", True)], fx.seeds, CRIT_LOW, True)
        cls.files = {path.split("/", 1)[1]: data for path, data in built.items()}
        cls.valid = next(k for k in range(5) if reload_json(cls.files, f"attempt_{k:02d}.json")["stage_status"] == "valid")

    def mutate(self, name, fn):
        files = dict(self.files)
        doc = reload_json(files, name)
        fn(doc)
        files[name] = dump(doc)
        return check(with_manifest(files))

    def attempt(self, fn):
        """(the report, the failed checks, the problems of the field check) of the first valid attempt file changed by `fn`."""
        name = f"attempt_{self.valid:02d}.json"
        report = self.mutate(name, fn)
        return report, sorted(c["check"] for c in report["checks"] if not c["passed"]), next(f for f in report["fields"] if f["file"] == name)["problems"]

    def failed_fields(self, report):
        return sorted(f["file"] for f in report["fields"] if not f["passed"])

    # ---------------------------------------------------------------------------------------------------------- what is absent, what is no regular file
    def test_a_folder_and_a_manifest_without_run_json(self):
        files = {k: v for k, v in self.files.items() if k != "RUN.json"}
        report = check(with_manifest(files))
        self.assertEqual((bad(report), self.failed_fields(report)), ([("manifest", "RUN.json", None)], ["RUN.json"]))
        listed = check(files)  # RUN.json still listed: one entry of the manifest check, not two
        self.assertEqual((bad(listed), self.failed_fields(listed)), ([("manifest", "RUN.json", None)], ["RUN.json"]))

    def test_an_absent_manifest_has_a_failed_entry_in_fields(self):
        report = check({k: v for k, v in self.files.items() if k != "MANIFEST.json"})
        self.assertEqual((bad(report), self.failed_fields(report)), ([("manifest", "MANIFEST.json", None)], ["MANIFEST.json"]))
        broken = check({**self.files, "MANIFEST.json": b"{nope"})
        self.assertEqual((bad(broken), self.failed_fields(broken)), ([("manifest", "MANIFEST.json", None)], ["MANIFEST.json"]))

    def folder_with(self, tmp, files):
        folder = Path(tmp) / "F3_INPUTS"
        folder.mkdir()
        for name, data in files.items():
            (folder / name).write_bytes(data)
        return folder

    def test_a_subfolder_is_a_manifest_failure_that_names_it_and_is_not_opened(self):
        for name, fields in (("sub", []), ("RUN.json", ["RUN.json"]), ("MANIFEST.json", ["MANIFEST.json"]), ("BOOTSTRAP.json", []),
                             ("attempt_09.json", ["attempt_09.json"])):
            files = with_manifest({k: v for k, v in self.files.items() if k != name})
            files.pop(name, None)
            with tempfile.TemporaryDirectory() as tmp:
                folder = self.folder_with(tmp, files)
                (folder / name).mkdir()
                (folder / name / "inside.json").write_bytes(b"{}")
                report = CHK.check_folder(folder, **DEFAULTS)
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(CHK.main([str(folder), "--out", str(Path(tmp) / "r.json")]), CHK.EXIT_FAILED)
            self.assertEqual([b for b in bad(report) if b[0] == "manifest"], [("manifest", name, None)], name)
            self.assertIn("not a regular file", next(c for c in report["checks"] if not c["passed"])["reason"])
            self.assertEqual(self.failed_fields(report), fields, name)
            self.assertEqual(report["bootstrap_present"], name != "BOOTSTRAP.json", name)

    def test_the_report_states_whether_the_folder_holds_the_bootstrap_file(self):
        self.assertIs(check(self.files)["bootstrap_present"], True)
        without = check(with_manifest({k: v for k, v in self.files.items() if k != "BOOTSTRAP.json"}))
        self.assertIs(without["bootstrap_present"], False)
        self.assertEqual([f for f in without["fields"] if f["file"] == "BOOTSTRAP.json"], [])
        broken = check(with_manifest({**self.files, "BOOTSTRAP.json": b"{nope"}))
        self.assertIs(broken["bootstrap_present"], True)
        self.assertEqual(CHK.CHECKER_FORMAT, "tesaron-v0.6-prr-input-checker-2")

    def five_failed(self, report, name, index):
        """The five checks of the file are failed, each with the file, the attempt and a reason."""
        found = [c for c in report["checks"] if c["attempt"] == index]
        self.assertEqual(sorted(c["check"] for c in found), sorted(("split_permutation", "reports", "truth", "rules", "sources")), name)
        for c in found:
            self.assertEqual((c["passed"], c["file"], bool(c["reason"])), (False, name, True))
        self.assertEqual([f["passed"] for f in report["fields"] if f["file"] == name], [False], name)

    def test_an_attempt_file_whose_status_cannot_be_read_fails_its_five_checks(self):
        k = self.valid
        name = f"attempt_{k:02d}.json"
        cases = {"not JSON": b"{nope", "null": b"null", "not an object": b"[1]", "no status": dump({"attempt": k}),
                 "an unknown status": dump({"attempt": k, "stage_status": "vaild"}), "a status that is a list": dump({"attempt": k, "stage_status": ["valid"]}),
                 "a status that is an object": dump({"attempt": k, "stage_status": {}})}
        for what, data in cases.items():
            report = check(with_manifest({**self.files, name: data}))
            with self.subTest(what):
                self.five_failed(report, name, k)
        files = with_manifest({n: d for n, d in self.files.items() if n != name})
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.folder_with(tmp, files)
            (folder / name).mkdir()
            self.five_failed(CHK.check_folder(folder, **DEFAULTS), name, k)

    def test_a_listed_attempt_file_that_is_absent_has_a_failed_entry_and_five_failed_checks(self):
        for k, gap in ((0, True), (2, True), (4, False)):  # a generation failure too; in the middle and as the last one
            name = f"attempt_{k:02d}.json"
            report = check({n: d for n, d in self.files.items() if n != name})  # the manifest still lists it
            expected = [("manifest", name, None)] + [(c, name, k) for c in CHK.ATTEMPT_CHECKS]
            expected += [("attempt_files", "attempt_NN.json", None)] if gap else []
            self.assertEqual(bad(report), sorted(expected), name)
            self.assertEqual({c["reason"] for c in report["checks"] if c["attempt"] == k},
                             {"the status of the attempt file cannot be read: listed in the manifest but absent"}, name)
            self.assertEqual([f for f in report["fields"] if not f["passed"]], [{"file": name, "passed": False, "problems": ["the file is missing"]}])
            attempts = [f["file"] for f in report["fields"] if f["file"].startswith("attempt_")]
            self.assertEqual(attempts, [f"attempt_{j:02d}.json" for j in range(5)], name)  # one entry each, in order

    def test_only_an_attempt_file_that_the_manifest_lists_is_taken_for_absent(self):
        files = with_manifest({n: d for n, d in self.files.items() if n != "attempt_04.json"})  # neither listed nor there
        report = check(files)
        self.assertEqual((bad(report), self.failed_fields(report)), ([], []))
        manifest = reload_json(files, "MANIFEST.json")
        long = "attempt_" + "1" * 5000 + ".json"  # no file can have this name, and its index cannot be read as an integer
        manifest["files"].update({long: "0" * 64, "attempt_05.json\n": "0" * 64, "other.json": "0" * 64})
        report = check({**files, "MANIFEST.json": dump(manifest)})
        self.assertEqual(bad(report), sorted([("manifest", n, None) for n in (long, "attempt_05.json\n", "other.json")]))
        self.assertEqual(self.failed_fields(report), [])
        CHK.report_bytes(report)

    def test_a_known_status_without_data_has_no_checks(self):
        report = check(self.files)
        statuses = {k: reload_json(self.files, f"attempt_{k:02d}.json")["stage_status"] for k in range(5)}
        self.assertEqual({k for k, s in statuses.items() if s != "valid"}, {0, 1})
        self.assertEqual([c for c in report["checks"] if c["attempt"] in (0, 1)], [])

    def test_a_link_is_not_opened(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.folder_with(tmp, {k: v for k, v in self.files.items() if k != "RUN.json"})
            (Path(tmp) / "outside.json").write_bytes(self.files["RUN.json"])
            try:
                (folder / "RUN.json").symlink_to(Path(tmp) / "outside.json")
            except (OSError, NotImplementedError):
                self.skipTest("this account cannot make a link")
            report = CHK.check_folder(folder, **DEFAULTS)
        self.assertEqual(bad(report), [("manifest", "RUN.json", None)])
        self.assertEqual(self.failed_fields(report), ["RUN.json"])

    def test_only_a_regular_file_is_opened(self):
        """The same without a link: an entry that lstat does not report as a regular file is not read."""
        real = Path.lstat
        fake = lambda p: os.stat_result((stat.S_IFLNK,) + (0,) * 9) if p.name == "RUN.json" else real(p)
        opened = []
        read = Path.read_bytes
        with tempfile.TemporaryDirectory() as tmp:
            folder = self.folder_with(tmp, self.files)
            with mock.patch.object(Path, "lstat", fake), mock.patch.object(Path, "read_bytes", lambda p: opened.append(p.name) or read(p)):
                report = CHK.check_folder(folder, **DEFAULTS)
        self.assertNotIn("RUN.json", opened)
        self.assertEqual((bad(report), self.failed_fields(report)), ([("manifest", "RUN.json", None)], ["RUN.json"]))

    # ---------------------------------------------------------------------------------------------------------- the constants of RUN.json
    def test_every_constant_of_run_json_is_the_protocols(self):
        others = {"n_required": 3, "max_attempts": 63, "n_folds": 5, "alpha_e": "0.6", "bootstrap_replicates": 9999, "t_crit": "0x1.b2f9fd22b609bp+0"}
        for key, value in others.items():
            report = self.mutate("RUN.json", lambda d, k=key, v=value: d.update({k: v}))
            self.assertEqual(self.failed_fields(report), ["RUN.json"], key)
        self.assertEqual(CHK.T_CRIT, "0x1.b2f9fd22b609ap+0")
        self.assertEqual(inspect.signature(CHK.check_folder).parameters["t_crit"].default, CHK.T_CRIT)

    # ---------------------------------------------------------------------------------------------------------- the values at every depth
    def test_a_rule_id_is_a_string(self):
        for value in ({"a": 1}, ["R1"], 1, None):
            report, failed, problems = self.attempt(lambda d, v=value: d["rules"][0].update(id=v))
            self.assertEqual((failed, problems), ([], ["$.rules[0].id: not a string"]), value)

    def test_the_class_units(self):
        def twice(d): d["class_units"].append(dict(d["class_units"][0]))
        def relation(d): d["class_units"].append({**d["class_units"][0], "atom": next(a for a in d["vocabulary"] if not a.startswith("c"))})
        def outside(d): d["class_units"].append({**d["class_units"][0], "atom": "c0(zz_outside)"})
        for fn, words in ((twice, "has a unit already"), (relation, "a relation atom has no class unit")):
            _, failed, problems = self.attempt(fn)
            self.assertEqual((failed, len(problems)), ([], 1), fn.__name__)
            self.assertIn(words, problems[0])
        _, failed, problems = self.attempt(outside)  # instructions section 5.1: a unit outside the vocabulary produces no fact and is no failure
        self.assertEqual((failed, problems), ([], []))

    def test_malformed_values_are_failed_checks_with_a_reason(self):
        cases = {"a report atom that is a list": (lambda d: d["reports"][0].update(atom=["r0(a,b)"]), ["reports"]),
                 "a report source that is a list": (lambda d: d["reports"][0].update(source=["s0"]), ["reports"]),
                 "a row id that is an object": (lambda d: d["reports"][0].update(row_id={"a": 1}), ["reports"]),
                 "a list inside sources": (lambda d: d["sources"].__setitem__(0, ["s0"]), ["reports", "sources"]),
                 "numbers among the sources": (lambda d: d["sources"].__setitem__(0, 7), ["reports", "sources"]),
                 "a number as a rule argument": (lambda d: d["rules"][0]["head"].update(args=[1]), ["rules"]),
                 "a list as a rule argument": (lambda d: d["rules"][0]["body"][0].update(args=[["X"]]), ["rules"]),
                 "a head that is a list": (lambda d: d["rules"][0].update(head=["p"]), ["rules"]),
                 "a body that is a number": (lambda d: d["rules"][0].update(body=3), ["rules"])}
        for name, (fn, checks) in cases.items():
            report, failed, problems = self.attempt(fn)
            self.assertLessEqual(set(checks), set(failed), name)
            self.assertTrue(all(c["reason"] for c in report["checks"] if not c["passed"]), name)
            self.assertTrue(problems, name)

    def test_the_rows_of_the_bootstrap_file_are_lists_of_integers(self):
        report = self.mutate("BOOTSTRAP.json", lambda d: d["rows"][0].__setitem__(0, "0"))
        self.assertEqual(self.failed_fields(report), ["BOOTSTRAP.json"])

    def test_an_attempt_file_that_is_not_an_object_fails_the_attempt_files_check(self):
        report = check(with_manifest({**self.files, "attempt_00.json": b"[]"}))
        self.assertIn(("attempt_files", "attempt_NN.json", None), bad(report))

    def test_a_lone_surrogate_in_a_key_still_gives_a_report(self):
        report = self.mutate("RUN.json", lambda d: d.update({"\ud800": 1}))
        CHK.report_bytes(report).decode("utf-8")
        self.assertEqual(self.failed_fields(report), ["RUN.json"])

    # ---------------------------------------------------------------------------------------------------------- the fuzz
    def small_attempt(self) -> dict:
        """A valid attempt file of index 0 with every kind of entry of a real one, but three class atoms, three relation atoms, four reports and two rules."""
        doc = reload_json(self.files, f"attempt_{self.valid:02d}.json")
        classes = [a for a in doc["vocabulary"] if a.startswith("c")][:3]
        relations = [a for a in doc["vocabulary"] if not a.startswith("c")][:3]
        kept = classes + relations
        doc["attempt"] = doc["split_permutation"]["provenance"]["attempt"] = 0
        doc["vocabulary"], doc["truth"] = kept, {a: doc["truth"][a] for a in kept}
        doc["split_permutation"]["values"] = [2, 0, 1]
        doc["reports"] = [{**row, "atom": relations[k % 3]} for k, row in enumerate(doc["reports"][:4])]
        doc["rules"] = doc["rules"][:2]
        doc["class_units"] = [{**doc["class_units"][0], "atom": a} for a in classes]
        return doc

    def test_no_value_of_any_node_stops_the_tool(self):
        """Every node of a valid (small) attempt file, leaves and containers, replaced in turn by null, a number, a string, a list and an object; the same for
        RUN.json,
        the
        manifest and the provenance of the bootstrap file: never an exception, always a report that can be written."""
        def nodes(value, path=()):
            yield path
            items = value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ()
            for key, child in items:
                yield from nodes(child, path + (key,))

        attempt = self.small_attempt()
        boot = reload_json(self.files, "BOOTSTRAP.json")
        targets = [("attempt_00.json", attempt, list(nodes(attempt))), ("RUN.json", reload_json(self.files, "RUN.json"), None),
                   ("MANIFEST.json", reload_json(self.files, "MANIFEST.json"), None),
                   ("BOOTSTRAP.json", boot, [(), ("provenance",), ("provenance", "seed"), ("rows",), ("rows", 0), ("rows", 0, 0), ("n_rows",)])]
        done = 0
        for name, doc, paths in targets:
            with tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp) / name
                target.write_bytes(dump(doc))
                sound = CHK.check_folder(tmp, **DEFAULTS)
                if name == "attempt_00.json":
                    self.assertEqual([c["check"] for c in sound["checks"] if c["passed"]], ["attempt_files", "split_permutation", "reports", "truth", "rules",
                                                                                                "sources", "bootstrap"])
                for path in paths if paths is not None else list(nodes(doc)):
                    holder = {"root": doc}
                    keys = ("root",) + path
                    parent = holder
                    for key in keys[:-1]:
                        parent = parent[key]
                    before = parent[keys[-1]]
                    for value in (None, 7, "x", [["x"]], {"x": [1]}):
                        parent[keys[-1]] = value
                        target.write_bytes(json.dumps(holder["root"]).encode("utf-8"))
                        try:
                            CHK.report_bytes(CHK.check_folder(tmp, **DEFAULTS))
                        except Exception as exc:  # noqa: BLE001
                            self.fail(f"{name} {path} = {value!r}: {type(exc).__name__}: {exc}")
                        done += 1
                    parent[keys[-1]] = before
        self.assertGreater(done, 600)


if __name__ == "__main__":
    unittest.main()
