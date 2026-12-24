"""PREREG_v0.6 section 9 ("The development counts", S5 (a), technical condition 8.6), A58 and the implementation conditions 1.1 and C: `audit/v06/devcounts.py`.
Fixture `WorldRecord`s only (the real development world is NEVER built here): every test injects `world_record`, or patches `gate.common.world_record`, and the refusal
paths of the command run with a `world_record` that fails the test if it is called."""

from __future__ import annotations

import hashlib
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from audit.v06 import allowlist
from audit.v06 import devcounts as DC
from audit.v06.gate import common as gate_common
from audit.v06.seeds import dev_seeds
from tests.test_v06_confirm_desc_common import fixture_record
from tests.test_v06_prefreeze_fixture import ROOT, FixtureCase, build_repo, real_state, rmtree

GROUPS = ("OC", "OR", "D")


class Boom(AssertionError):
    pass


def never(i):
    raise Boom(f"the world path was reached for draw {i}")


def hand_record(i: int) -> SimpleNamespace:
    """A record of hand-written counts: draw i, fold f. Claims 5 everywhere except: draw 7 fold 2 D = 1; draw 12 fold 0 OC = 0 and fold 3 OR = 1; draw 40 fold 1 D = 0.
    D|OC pooled = i % 5 (all in fold i % 4); D|OR pooled = 1 for i >= 50, else 0 (all in fold 0)."""
    folds = []
    for f in range(4):
        claims = {"OC": 5, "OR": 5, "D": 5}
        if (i, f) == (7, 2):
            claims["D"] = 1
        if (i, f) == (12, 0):
            claims["OC"] = 0
        if (i, f) == (12, 3):
            claims["OR"] = 1
        if (i, f) == (40, 1):
            claims["D"] = 0
        contested = {"D|OC": i % 5 if f == i % 4 else 0, "D|OR": 1 if (i >= 50 and f == 0) else 0}
        folds.append(SimpleNamespace(claims=claims, contested=contested))
    return SimpleNamespace(folds=tuple(folds), inputs=None)


def hand_fold_report(fold, inputs):
    return {"n_claims": dict(fold.claims), "contested_atoms": dict(fold.contested), "n_universe": 999, "tie_histogram": {"leak": 1}}


class Recorder:
    def __init__(self, make=hand_record):
        self.calls, self.make = [], make

    def __call__(self, i):
        self.calls.append(i)
        return self.make(i)


class CollectTests(unittest.TestCase):
    def collect(self, make=hand_record, n=100):
        rec = Recorder(make)
        with mock.patch.object(DC.structure, "fold_report", hand_fold_report):
            return DC.collect(n, rec), rec

    def test_all_100_draws_are_produced_each_with_exactly_its_index_once_in_order(self):
        draws, rec = self.collect()
        self.assertEqual(rec.calls, list(range(100)))
        self.assertEqual(len(draws), 100)

    def test_the_seed_triple_of_every_draw_is_recorded(self):
        draws, _ = self.collect()
        for i, d in enumerate(draws):
            self.assertEqual(d["seeds"], dev_seeds(i))
        self.assertEqual(draws[5]["seeds"], (700005, 710005, 720005))

    def test_only_the_counts_are_taken_from_the_fold_report(self):
        draws, _ = self.collect()
        self.assertEqual(set(draws[0]), {"seeds", "folds"})
        for fold in draws[0]["folds"]:
            self.assertEqual(set(fold), {"claims", "contested"})
            self.assertEqual(set(fold["claims"]), set(GROUPS))
            self.assertEqual(set(fold["contested"]), {"D|OC", "D|OR"})

    def test_the_default_producer_is_the_gate_common_world_record_and_nothing_else(self):
        rec = Recorder()
        with mock.patch.object(gate_common, "world_record", rec), mock.patch.object(DC.structure, "fold_report", hand_fold_report):
            DC.collect(4)
        self.assertEqual(rec.calls, [0, 1, 2, 3])
        self.assertIs(DC.gate_common, gate_common)

    def test_the_real_fold_report_is_called_once_per_fold_with_the_record_inputs(self):
        record = fixture_record()
        seen = []
        real = DC.structure.fold_report

        def spy(fold, inputs):
            seen.append((fold, inputs))
            return real(fold, inputs)

        with mock.patch.object(DC.structure, "fold_report", spy):
            DC.collect(3, lambda i: record)
        self.assertEqual(len(seen), 12)
        self.assertTrue(all(inputs is record.inputs for _, inputs in seen))
        self.assertEqual([f for f, _ in seen[:4]], list(record.folds))

    def test_a_draw_that_cannot_be_produced_stops_the_tool_with_an_error_never_a_smaller_sample(self):
        rec = Recorder(lambda i: never(i) if i == 37 else hand_record(i))
        with mock.patch.object(DC.structure, "fold_report", hand_fold_report), self.assertRaises(DC.DevCountsError) as ctx:
            DC.collect(100, rec)
        self.assertIn("draw 37", str(ctx.exception))
        self.assertEqual(rec.calls, list(range(38)))  # no draw after the failure, no replacement draw

    def test_the_generation_and_validity_errors_of_the_gate_path_are_errors_too(self):
        for exc in (gate_common.GateStructureError("not valid"), ValueError("scope")):
            rec = Recorder(lambda i, exc=exc: (_ for _ in ()).throw(exc) if i == 0 else hand_record(i))
            with mock.patch.object(DC.structure, "fold_report", hand_fold_report), self.assertRaises(DC.DevCountsError):
                DC.collect(100, rec)

    def test_a_record_without_four_folds_is_an_error(self):
        rec = Recorder(lambda i: SimpleNamespace(folds=hand_record(i).folds[:3], inputs=None))
        with mock.patch.object(DC.structure, "fold_report", hand_fold_report), self.assertRaises(DC.DevCountsError):
            DC.collect(3, rec)

    def test_a_count_that_is_not_a_plain_integer_is_an_error(self):
        for bad in (True, 1.0, "1", None):
            def report(fold, inputs, bad=bad):
                out = hand_fold_report(fold, inputs)
                out["n_claims"]["OC"] = bad
                return out

            with mock.patch.object(DC.structure, "fold_report", report), self.assertRaises(DC.DevCountsError, msg=repr(bad)):
                DC.collect(1, Recorder())
        for bad in (True, 2.5):
            def report(fold, inputs, bad=bad):
                out = hand_fold_report(fold, inputs)
                out["contested_atoms"]["D|OR"] = bad
                return out

            with mock.patch.object(DC.structure, "fold_report", report), self.assertRaises(DC.DevCountsError):
                DC.collect(1, Recorder())


class SummaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.object(DC.structure, "fold_report", hand_fold_report):
            cls.draws = DC.collect(100, Recorder())
        cls.derived = DC.summarize(cls.draws)

    def test_the_contested_atoms_are_pooled_over_the_four_folds_per_draw(self):
        pooled = self.derived["pooled"]
        self.assertEqual([p["D|OC"] for p in pooled], [i % 5 for i in range(100)])
        self.assertEqual([p["D|OR"] for p in pooled], [1 if i >= 50 else 0 for i in range(100)])

    def test_min_median_max_and_draws_with_none_per_type_by_hand(self):
        # D|OC: twenty draws of each value 0..4: the two middle values (49th and 50th, counted from 0) are 2 and 2
        self.assertEqual(self.derived["summary"]["D|OC"], {"min": 0, "median_twice": 4, "max": 4, "draws_with_none": 20})
        # D|OR: fifty zeros and fifty ones: the two middle values are 0 and 1, the median is one half, shown doubled
        self.assertEqual(self.derived["summary"]["D|OR"], {"min": 0, "median_twice": 1, "max": 1, "draws_with_none": 50})

    def test_the_gate_summary_counts_claims_of_every_component_fold_of_draws_0_to_29_only(self):
        gate = self.derived["gate"]
        expected = [5] * 30
        expected[7], expected[12] = 1, 0
        self.assertEqual(gate["per_draw_min_claims"], expected)
        self.assertEqual(gate["overall_min_claims"], 0)
        self.assertEqual(gate["component_folds_below_two"], 3)  # draw 7 D, draw 12 OC and OR; draw 40 lies outside draws 0 to 29
        self.assertEqual(gate["all_at_least_two"], 0)
        self.assertEqual(gate["draws_checked"], 30)

    def test_a_gate_with_every_component_fold_at_least_two_says_so(self):
        with mock.patch.object(DC.structure, "fold_report", hand_fold_report):
            draws = DC.collect(100, Recorder(lambda i: SimpleNamespace(folds=tuple(SimpleNamespace(claims={"OC": 2, "OR": 3, "D": 9}, contested={"D|OC": 0, "D|OR": 0})
                                                                                for _ in range(4)), inputs=None)))
        gate = DC.summarize(draws)["gate"]
        self.assertEqual((gate["overall_min_claims"], gate["component_folds_below_two"], gate["all_at_least_two"]), (2, 0, 1))
        self.assertEqual(DC.summarize(draws)["summary"]["D|OC"], {"min": 0, "median_twice": 0, "max": 0, "draws_with_none": 100})

    def test_exactly_two_is_enough_and_exactly_one_is_not(self):
        def make(claims):
            return lambda i: SimpleNamespace(folds=tuple(SimpleNamespace(claims=claims, contested={"D|OC": 0, "D|OR": 0}) for _ in range(4)), inputs=None)

        for claims, below in (({"OC": 2, "OR": 2, "D": 2}, 0), ({"OC": 1, "OR": 2, "D": 2}, 4 * 30)):
            with mock.patch.object(DC.structure, "fold_report", hand_fold_report):
                gate = DC.summarize(DC.collect(30, Recorder(make(claims))))["gate"]
            self.assertEqual(gate["component_folds_below_two"], below)

    def test_the_gate_needs_the_first_30_draws(self):
        with self.assertRaises(ValueError):
            DC.summarize(self.draws[:29])
        self.assertEqual(DC.summarize(self.draws[:30])["gate"]["draws_checked"], 30)

    def test_an_odd_number_of_draws_has_the_middle_value_as_its_doubled_median(self):
        draws = self.draws[:31]
        values = sorted(sum(f["contested"]["D|OC"] for f in d["folds"]) for d in draws)
        self.assertEqual(DC.summarize(draws)["summary"]["D|OC"]["median_twice"], 2 * values[15])

    def test_the_document_has_the_shape_the_prereg_describes(self):
        doc = DC.document(self.draws, 12.5, python="3.14.2", numpy="2.4.1")
        self.assertEqual(set(doc), {"n_draws", "omega_percent", "python", "numpy", "runtime_seconds", "draws", "summary", "gate"})
        self.assertEqual((doc["n_draws"], doc["omega_percent"], doc["python"], doc["numpy"], doc["runtime_seconds"]), (100, 100, "3.14.2", "2.4.1", 12.5))
        self.assertEqual(sorted(doc["draws"], key=int), [str(i) for i in range(100)])
        d7 = doc["draws"]["7"]
        self.assertEqual(set(d7), {"seeds", "folds", "pooled_contested"})
        self.assertEqual(d7["seeds"], list(dev_seeds(7)))
        self.assertEqual(sorted(d7["folds"]), ["0", "1", "2", "3"])
        self.assertEqual(d7["folds"]["2"]["claims"], {"OC": 5, "OR": 5, "D": 1})
        self.assertEqual(d7["pooled_contested"], {"D|OC": 2, "D|OR": 0})
        self.assertEqual(doc["summary"], {"contested": self.derived["summary"]})
        self.assertEqual(doc["gate"], self.derived["gate"])

    def test_versions_default_to_the_running_ones(self):
        import platform

        import numpy as np

        doc = DC.document(self.draws, 1.0)
        self.assertEqual((doc["python"], doc["numpy"]), (platform.python_version(), np.__version__))


class AllowlistTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.object(DC.structure, "fold_report", hand_fold_report):
            cls.good = DC.document(DC.collect(100, Recorder()), 3.5, python="3.14.2", numpy="2.4.1")

    def fresh(self):
        return json.loads(json.dumps(self.good))

    def test_the_document_passes_and_has_only_allowlisted_keys(self):
        DC.validate(self.good)
        keys = set()

        def walk(node):
            if isinstance(node, dict):
                for k, v in node.items():
                    keys.add(k)
                    walk(v)

        walk(self.good)
        self.assertTrue(all(k in DC.ALLOWED_KEYS or k.isdigit() for k in keys), sorted(k for k in keys if k not in DC.ALLOWED_KEYS and not k.isdigit()))

    def test_an_auc_a_label_a_claim_an_atom_a_row_or_a_source_key_is_refused(self):
        for key in ("auc", "macro_auc", "label", "correct", "accuracy", "claim_id", "atom", "row", "source", "claims_list", "world_hash", "AUC"):
            doc = self.fresh()
            doc["draws"]["3"]["folds"]["1"][key] = 1
            with self.assertRaises(allowlist.OutputRefused, msg=key):
                DC.validate(doc)
            doc = self.fresh()
            doc[key] = 1
            with self.assertRaises(allowlist.OutputRefused, msg=key):
                DC.validate(doc)

    def test_a_value_of_the_wrong_type_is_refused_even_under_an_allowed_key(self):
        cases = [(("draws", "0", "folds", "0", "claims", "OC"), 1.0), (("draws", "0", "folds", "0", "claims", "OC"), True), (("draws", "0", "folds", "0", "claims", "D"), "3"),
                 (("draws", "0", "folds", "0", "claims", "D"), None), (("gate", "all_at_least_two"), True), (("n_draws",), 100.0), (("omega_percent",), "100"),
                 (("summary", "contested", "D|OC", "max"), 2.0), (("runtime_seconds",), 3), (("runtime_seconds",), True), (("python",), 3), (("numpy",), None),
                 (("draws", "0", "seeds"), [700000, 710000.0, 720000]), (("draws", "0", "seeds"), [700000, True, 720000]),
                 (("gate", "per_draw_min_claims"), [5] * 29 + [5.0])]
        for path, value in cases:
            doc = self.fresh()
            node = doc
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = value
            with self.assertRaises((DC.DevCountsError, allowlist.OutputRefused), msg=(path, value)):
                DC.validate(doc)

    def test_a_string_that_looks_like_an_identity_is_refused_in_the_version_fields(self):
        for bad in ("c0123", "claim(x)", "x" * 200):
            doc = self.fresh()
            doc["python"] = bad
            with self.assertRaises(allowlist.OutputRefused, msg=bad):
                DC.validate(doc)

    def test_a_list_of_dicts_or_of_strings_is_refused(self):
        doc = self.fresh()
        doc["draws"]["0"]["seeds"] = [{"a": 1}]
        with self.assertRaises(allowlist.OutputRefused):
            DC.validate(doc)
        doc = self.fresh()
        doc["gate"]["per_draw_min_claims"] = ["5"]
        with self.assertRaises(allowlist.OutputRefused):
            DC.validate(doc)

    def test_type_problems_names_the_path_of_each_wrong_value(self):
        doc = self.fresh()
        doc["gate"]["overall_min_claims"] = 1.5
        self.assertEqual(DC.type_problems(doc), ["not a plain integer: /gate/overall_min_claims"])

    def test_the_output_has_no_truth_field_by_name_and_only_integers_and_the_allowed_scalars(self):
        text = DC.canonical_bytes(self.good).decode("ascii")
        for word in ("auc", "label", "correct", "accuracy", "atom", "source", "world_hash"):
            self.assertNotIn(word, text.lower().replace("claims", ""))
        self.assertEqual(self.good["python"], "3.14.2")


class CanonicalTests(unittest.TestCase):
    def test_canonical_json_is_sorted_lf_two_space_indented_with_a_closing_newline(self):
        data = DC.canonical_bytes({"b": [1, 2], "a": {"d": 1, "c": 2}, "runtime_seconds": 1.5})
        self.assertEqual(data, b'{\n  "a": {\n    "c": 2,\n    "d": 1\n  },\n  "b": [\n    1,\n    2\n  ],\n  "runtime_seconds": 1.5\n}\n')
        self.assertNotIn(b"\r", data)


class OutputPathTests(FixtureCase):
    def setUp(self):
        super().setUp()
        self.repo_root = self.repo()
        self.out_dir = self.tmp / "outside"
        self.out_dir.mkdir()

    def problem(self, path, repo=None):
        return DC.output_problem(repo or self.repo_root, path)

    def test_a_new_file_in_an_existing_folder_outside_the_repository_is_accepted(self):
        self.assertIsNone(self.problem(self.out_dir / "COUNTS.json"))

    def test_none_and_bad_names_are_refused(self):
        self.assertIn("--out is required", self.problem(None))
        for name in ("", ".", ".."):
            self.assertIn("not a file name", self.problem(os.path.join(str(self.out_dir), name) if name else str(self.out_dir) + os.sep))
        self.assertIn("not a file name", self.problem(str(self.out_dir) + "/"))

    def test_a_missing_parent_is_refused(self):
        self.assertIn("cannot be checked", self.problem(self.out_dir / "nope" / "x.json"))

    def test_an_existing_target_is_refused_never_overwritten(self):
        target = self.out_dir / "COUNTS.json"
        target.write_text("old", encoding="utf-8")
        self.assertIn("exists already", self.problem(target))
        with self.assertRaises(OSError):
            DC.write_new(self.repo_root, target, b"new")
        self.assertEqual(target.read_text(encoding="utf-8"), "old")

    def test_the_repository_root_and_every_folder_below_it_are_refused(self):
        for folder in (self.repo_root, self.repo_root / "prereg", self.repo_root / "prereg" / "v06", self.repo_root / "audit" / "v06"):
            self.assertIn("outside the repository", self.problem(folder / "DEV_COUNTS_F4.json"), folder)

    def test_the_canonical_record_itself_is_refused_in_the_fixture_and_in_the_real_repository(self):
        def state(path):  # "absent", or the SHA-256 of the bytes
            return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "absent"

        record = ROOT / "prereg" / "v06" / "DEV_COUNTS_F4.json"
        record_before = state(record)
        self.assertIn("outside the repository", self.problem(self.repo_root / "prereg" / "v06" / "DEV_COUNTS_F4.json"))
        before = real_state()
        self.assertIn("outside", DC.output_problem(ROOT, ROOT / "prereg" / "v06" / "DEV_COUNTS_F4.json"))
        self.assertIn("outside", DC.output_problem(DC.REPO, ROOT / "prereg" / "v06" / "NEW.json"))
        # The limit of this check (the author, 2026-12-21): it proves that the call made no lasting change to the file (no creation, no deletion, no change of content). On its own it
        # does not prove that the file was never rewritten with the same bytes.
        self.assertEqual(state(record), record_before)
        self.assertEqual(real_state(), before)

    def test_a_path_that_climbs_back_into_the_repository_is_refused(self):
        self.assertIn("outside the repository", self.problem(self.repo_root / "tests" / ".." / "x.json"))
        climbing = self.out_dir / ".." / "fx1" / "tests" / "x.json"
        self.assertIn("outside the repository", self.problem(climbing))

    def test_a_junction_or_link_into_the_repository_is_refused(self):
        link = self.out_dir / "jn"
        if os.name == "nt":
            res = subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(self.repo_root / "prereg" / "v06")], capture_output=True, text=True)
            made = res.returncode == 0
        else:
            made = False
        if not made:
            try:
                os.symlink(self.repo_root / "prereg" / "v06", link, target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("neither a junction nor a symbolic link can be made here")
        try:
            self.assertIn("outside the repository", self.problem(link / "NEW_OUT.json"))
            with self.assertRaises(OSError):
                DC.write_new(self.repo_root, link / "NEW_OUT.json", b"x")
            self.assertFalse((self.repo_root / "prereg" / "v06" / "NEW_OUT.json").exists())
        finally:
            (os.unlink if os.path.islink(link) else os.rmdir)(link)  # a symbolic link is unlinked, a junction is removed as a directory

    def test_the_comparison_is_by_samefile_not_by_text(self):
        seen = []
        real = os.path.samefile

        def spy(a, b):
            seen.append((str(a), str(b)))
            return real(a, b)

        with mock.patch.object(DC.os.path, "samefile", spy):
            self.assertIsNone(self.problem(self.out_dir / "COUNTS.json"))
        self.assertTrue(seen)
        self.assertTrue(all(b == str(self.repo_root) for _, b in seen))

    def test_write_new_writes_one_file_and_returns_its_hash(self):
        target = self.out_dir / "COUNTS.json"
        before = {p.name for p in self.out_dir.iterdir()}
        digest = DC.write_new(self.repo_root, target, b"abc\n")
        self.assertEqual(digest, hashlib.sha256(b"abc\n").hexdigest())
        self.assertEqual(target.read_bytes(), b"abc\n")
        self.assertEqual({p.name for p in self.out_dir.iterdir()} - before, {"COUNTS.json"})


class RunTests(FixtureCase):
    def setUp(self):
        super().setUp()
        self.out = self.tmp / "COUNTS.json"
        self.repo_root = self.repo()

    def run_hand(self, out=None):
        with mock.patch.object(DC.structure, "fold_report", hand_fold_report):
            return DC.run(self.repo_root, out or self.out, 100, Recorder(), log=lambda m: None)

    def test_the_run_writes_the_canonical_document_and_returns_the_hash_of_the_file(self):
        digest = self.run_hand()
        data = self.out.read_bytes()
        self.assertEqual(digest, hashlib.sha256(data).hexdigest())
        doc = json.loads(data)
        DC.validate(doc)
        self.assertEqual(data, DC.canonical_bytes(doc))
        self.assertEqual(sorted(doc["draws"], key=int), [str(i) for i in range(100)])
        self.assertIsInstance(doc["runtime_seconds"], float)

    def test_it_writes_nothing_else_and_does_not_touch_the_repository(self):
        before = {p.name for p in self.tmp.iterdir()}
        files = {str(p): p.stat().st_mtime_ns for p in self.repo_root.rglob("*") if p.is_file() and ".git" not in p.parts}
        self.run_hand()
        self.assertEqual({p.name for p in self.tmp.iterdir()} - before, {"COUNTS.json"})
        self.assertEqual({str(p): p.stat().st_mtime_ns for p in self.repo_root.rglob("*") if p.is_file() and ".git" not in p.parts}, files)

    def test_a_refused_output_is_refused_before_anything_is_computed(self):
        rec = Recorder()
        with self.assertRaises(OSError):
            DC.run(self.repo_root, self.repo_root / "prereg" / "v06" / "DEV_COUNTS_F4.json", 100, rec, log=lambda m: None)
        self.assertEqual(rec.calls, [])
        self.out.write_text("old", encoding="utf-8")
        with self.assertRaises(OSError):
            DC.run(self.repo_root, self.out, 100, rec, log=lambda m: None)
        self.assertEqual(rec.calls, [])

    def test_a_failing_draw_leaves_no_output_file(self):
        rec = Recorder(lambda i: never(i) if i == 60 else hand_record(i))
        with mock.patch.object(DC.structure, "fold_report", hand_fold_report), self.assertRaises(DC.DevCountsError):
            DC.run(self.repo_root, self.out, 100, rec, log=lambda m: None)
        self.assertFalse(self.out.exists())

    def test_fewer_than_30_draws_cannot_make_the_document(self):
        with mock.patch.object(DC.structure, "fold_report", hand_fold_report), self.assertRaises(ValueError):
            DC.run(self.repo_root, self.out, 29, Recorder(), log=lambda m: None)
        self.assertFalse(self.out.exists())

    def test_the_fixture_record_gives_integer_counts_through_the_real_fold_report(self):
        record = fixture_record()
        digest = DC.run(self.repo_root, self.out, 100, lambda i: record, log=lambda m: None)
        doc = json.loads(self.out.read_bytes())
        self.assertEqual(doc["draws"]["99"]["folds"]["0"]["claims"], {"OC": 4, "OR": 8, "D": 8})
        self.assertEqual(doc["gate"], {"all_at_least_two": 1, "component_folds_below_two": 0, "draws_checked": 30, "overall_min_claims": 4,
                                       "per_draw_min_claims": [4] * 30})
        self.assertEqual(digest, hashlib.sha256(self.out.read_bytes()).hexdigest())


class CommandTests(FixtureCase):
    def run_main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = DC.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_only_n_100_is_accepted_and_nothing_is_computed_otherwise(self):
        for n in ("0", "30", "99", "101", "-1"):
            with mock.patch.object(gate_common, "world_record", never):
                code, _, err = self.run_main(["--n", n, "--out", str(self.tmp / "x.json")])
            self.assertEqual(code, 2, n)
            self.assertIn("only --n 100", err)
        self.assertFalse((self.tmp / "x.json").exists())

    def test_both_arguments_are_required(self):
        for argv in ([], ["--n", "100"], ["--out", "x.json"]):
            with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
                DC.main(argv)

    def test_an_output_inside_the_repository_is_refused_with_exit_2_before_any_world(self):
        def state(path):  # "absent", or the SHA-256 of the bytes
            return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else "absent"

        for rel in ("prereg/v06/DEV_COUNTS_F4.json", "audit/v06/DEV_COUNTS_F4.json", "x.json"):
            before = state(ROOT / rel)
            with mock.patch.object(gate_common, "world_record", never):
                code, _, err = self.run_main(["--n", "100", "--out", str(ROOT / rel)])
            self.assertEqual(code, 2, rel)
            self.assertIn("outside the repository", err)
            # The limit of this check (the author, 2026-12-21): it proves that the tool made no lasting change to the file (no creation, no deletion, no change of content). On its own
            # it does not prove that the file was never rewritten with the same bytes.
            self.assertEqual(state(ROOT / rel), before, rel)

    def test_an_existing_output_is_refused_with_exit_2(self):
        target = self.tmp / "exists.json"
        target.write_text("old", encoding="utf-8")
        with mock.patch.object(gate_common, "world_record", never):
            self.assertEqual(self.run_main(["--n", "100", "--out", str(target)])[0], 2)
        self.assertEqual(target.read_text(encoding="utf-8"), "old")

    def test_a_missing_output_folder_is_exit_2(self):
        with mock.patch.object(gate_common, "world_record", never):
            self.assertEqual(self.run_main(["--n", "100", "--out", str(self.tmp / "no" / "x.json")])[0], 2)

    def test_a_failing_draw_is_exit_1_with_no_file(self):
        target = self.tmp / "out.json"
        with mock.patch.object(gate_common, "world_record", never):
            code, _, err = self.run_main(["--n", "100", "--out", str(target)])
        self.assertEqual(code, 1)
        self.assertIn("draw 0", err)
        self.assertFalse(target.exists())

    def test_a_good_run_exit_0_prints_the_path_and_the_hash_of_the_file(self):
        target = self.tmp / "out.json"
        rec = Recorder()
        with mock.patch.object(gate_common, "world_record", rec), mock.patch.object(DC.structure, "fold_report", hand_fold_report):
            code, out, _ = self.run_main(["--n", "100", "--out", str(target)])
        self.assertEqual(code, 0)
        self.assertEqual(rec.calls, list(range(100)))
        self.assertIn(f"wrote {target}", out)
        self.assertIn(f"sha256 {hashlib.sha256(target.read_bytes()).hexdigest()}", out)
        self.assertEqual(len([p for p in self.tmp.iterdir() if p.name == "out.json"]), 1)

    def test_the_real_repository_is_not_changed_by_any_of_these(self):
        before = real_state()
        with mock.patch.object(gate_common, "world_record", never):
            self.run_main(["--n", "100", "--out", str(ROOT / "prereg" / "v06" / "DEV_COUNTS_F4.json")])
        self.assertEqual(real_state(), before)


if __name__ == "__main__":
    unittest.main()
