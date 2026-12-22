"""Part 3c-2 B (B-K4, B-K6; PREREG_v0.6 section 6.1, Q-A1 (a), Q-A2 (a) and the correction round of section 9): `audit/v06/f3/compare.py`, the frozen comparison.

The run's document is a `RESULTS.json` built from the shared fixtures of `test_v06_prr_b_results` (real development worlds, synthetic labels); the schema passed to
`run_comparison` is the fixture's (the frozen one with its three sample-size constants set to the sample's, `relaxed_schema`), because the frozen schema fixes
N = 30. The command (`main`) uses the pinned schema file itself and full-size documents; the refusals and the incomplete paths need no document of N = 30.
The first report of the input checker is `clean` by default (`checker_doc`), so that "complete" means complete."""

import ast
import copy
import hashlib
import importlib.util
import inspect
import io
import json
import math
import os
import socket
import sys
import tempfile
import unittest
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from tests.test_v06_prr_b_results import CRITS, MANIFEST_SHA, SCHEMA_PATH, full_size_fixtures, prr_fixtures, relaxed_schema, results_doc

ROOT = Path(__file__).resolve().parents[1]
COMPARE = ROOT / "audit" / "v06" / "f3" / "compare.py"
CHECK_INPUTS = ROOT / "audit" / "v06" / "f3" / "check_inputs.py"
ALL = ["V", "B3", "B4", "B5", "B6", "B7", "C", "O2"]  # the blocks of the attempt-level fields
LOCK = ROOT / "audit" / "v06" / "f3" / "requirements.lock"
MSHA = MANIFEST_SHA  # the `inputs_manifest_sha256` of every fixture document


def load_compare():
    spec = importlib.util.spec_from_file_location("prr_compare_under_test", COMPARE)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


CMP = load_compare()


def dump(doc) -> bytes:
    return (json.dumps(doc, sort_keys=True, indent=2) + "\n").encode("utf-8")


def checks_doc(failed=(), n=4) -> dict:
    """A valid INPUT_CHECKS.json: `failed` is a list of (check, file, attempt, reason)."""
    checks = [{"check": c, "file": None, "attempt": None, "passed": True, "reason": None} for c in ("manifest", "attempt_files", "bootstrap")]
    checks += [{"check": c, "file": f, "attempt": a, "passed": False, "reason": r} for c, f, a, r in failed]
    return {"format": "tesaron-v0.6-prr-input-checks-1", "manifest_sha256": "a" * 64, "checks": checks}


def checker_doc(manifest=MSHA, bootstrap=True, field_failures=(), check_failures=(), extra_fields=()) -> dict:
    """A report in the form of `check_inputs.py`: one `fields` entry per file (BOOTSTRAP.json only if `bootstrap`), `field_failures` = [(file, problems)] with
    `passed: false`, `check_failures` = [(check, file, attempt, reason)]."""
    failing = dict(field_failures)
    names = ["MANIFEST.json", "RUN.json", "attempt_00.json", "attempt_03.json"] + (["BOOTSTRAP.json"] if bootstrap else []) + list(extra_fields)
    fields = [{"file": f, "passed": f not in failing, "problems": failing.get(f, [])} for f in names]
    fields += [{"file": f, "passed": False, "problems": p} for f, p in failing.items() if f not in names]
    checks = [{"check": c, "file": None, "attempt": None, "passed": True, "reason": None} for c in ("manifest", "attempt_files", "bootstrap")]
    checks += [{"check": c, "file": f, "attempt": a, "passed": False, "reason": r} for c, f, a, r in check_failures]
    return {"format": CMP.CHECKER_FORMAT, "manifest_sha256": manifest, "checks": checks, "fields": fields}


def at(doc, path):
    """Set/get helper: the container and key of a dotted path like 'worlds.0.M_L'."""
    parts = path.split(".")
    for p in parts[:-1]:
        doc = doc[int(p)] if isinstance(doc, list) else doc[p]
    key = parts[-1]
    return doc, (int(key) if isinstance(doc, list) else key)


def mutate(doc, path, value):
    out = copy.deepcopy(doc)
    container, key = at(out, path)
    container[key] = value
    return out


class CompareCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prr_fixtures()
        cls.schema3 = relaxed_schema(2, 64, float.hex(CRITS["o3"]))
        cls.schema2 = relaxed_schema(3, 5, float.hex(CRITS["o2"]))
        cls.run3 = results_doc("o3", True)
        cls.run2 = results_doc("o2", True)

    def report(self, run, attempts, resolution=None, checker="clean", repeat=None, schema=None):
        """`attempts`: a list of (PRR doc or bytes or None, INPUT_CHECKS doc or None); `resolution`: None (no resolution agent) or such a pair ((None, None): it gave
        nothing); `checker`, `repeat`: documents, bytes, None (not given) or "clean" (a clean first report for this schema's sample)."""
        enc = lambda x: x if (x is None or isinstance(x, bytes)) else dump(x)
        schema = schema or self.schema3
        if isinstance(checker, str):
            checker = checker_doc(bootstrap=schema is self.schema3)
        res = None if resolution is None else (enc(resolution[0]), enc(resolution[1]))
        return CMP.run_comparison(schema, enc(run), [(enc(a), enc(b)) for a, b in attempts], res, enc(checker), enc(repeat))

    def paths(self, report, **kw):
        return sorted(d["path"] for d in report["computation"]["disagreements"])

    def one(self, run, prr, schema=None, **kw):
        """One complete PRR attempt; if it disagrees, a resolution agent that gave nothing (so the disagreement is confirmed)."""
        found = CMP.compare_docs(run, prr)
        report = self.report(run, [(prr, checks_doc())], resolution=(None, None) if found else None, schema=schema, **kw)
        self.assertEqual(report["status"], "complete")
        return report


class ClassificationTests(CompareCase):
    """Cross test 3: injected disagreements per class."""

    def test_identical_documents_have_no_disagreement(self):
        report = self.one(self.run3, copy.deepcopy(self.run3))
        self.assertEqual(report["computation"]["disagreements"], [])
        self.assertEqual(report["withdrawn_blocks"], [])
        self.assertFalse(report["computation"]["verdict_withdrawn"])
        self.assertEqual(report["prr_attempt"], 0)

    def case(self, path, value, blocks, cls, run=None, schema=None):
        run = run or self.run3
        report = self.one(run, mutate(run, path, value), schema=schema)
        (d,) = report["computation"]["disagreements"]
        self.assertEqual((d["blocks"], d["class"], d["resolution"]), (blocks, cls, "confirmed"), (path, d))
        return report

    def test_an_h1_field_withdraws_the_verdict_and_the_blocks_computed_from_it(self):
        report = self.case("h1.mean", "1/3", ["V", "B4"], "H1")
        self.assertTrue(report["computation"]["verdict_withdrawn"])
        self.assertEqual(report["withdrawn_blocks"], ["B4", "V"])
        self.assertEqual(report["computation"]["first_confirmed_path"], "$.h1.mean")
        self.case("h1.t", "1.5", ["V", "B4"], "H1")
        self.case("h1.reject", False, ["V", "B5"], "H1")
        self.case("h1.degenerate", True, ["V"], "H1")
        self.case("worlds.0.M_L", "1/3", ["V", "B4", "B5", "B6", "B7"], "H1")
        self.case("worlds.0.folds.1.macro_L", "1/3", ["V", "B4", "B5", "B6", "B7"], "H1")
        self.case("worlds.0.folds.1.auc_L.OR.wins", 10 ** 6, ["V", "B3", "B4", "B5", "B6", "B7"], "H1")
        self.case("worlds.0.folds.1.s12.sources.s0.degree", "0.123456789", ["V", "B3", "B4", "B5", "B6", "B7", "C"], "H1")
        self.case("mirror.status", "FAIL", ["V", "B4"], "H1")
        self.case("selection.n_eligible", 9, ALL, "H1")
        self.case("outcome", "not_supported", ALL, "H1")
        eligible = copy.deepcopy(self.run3)
        eligible["attempts"][3]["folds"][0]["claims"][next(iter(eligible["attempts"][3]["folds"][0]["claims"]))]["correct"] ^= True
        report = self.one(self.run3, eligible)
        self.assertEqual(report["computation"]["disagreements"][0]["class"], "H1")  # a label of the universe: eligibility and everything after it

    def test_a_descriptive_field_withdraws_only_its_blocks_and_never_the_verdict(self):
        self.case("worlds.0.M_E", "1/3", ["B7"], "descriptive")
        self.case("worlds.0.components_E.OC", "1/3", ["B7"], "descriptive")
        self.case("worlds.0.folds.0.E.macro", "1/3", ["B7"], "descriptive")
        self.case("worlds.0.folds.0.E.c", "0.5", ["B7"], "descriptive")
        self.case("worlds.0.folds.0.S.permutations.3.macro", "1/3", ["B6", "B7"], "descriptive")
        self.case("worlds.0.M_S", "1/3", ["B6", "B7"], "descriptive")
        self.case("worlds.0.delta_h3.OR", "1/3", ["B6", "B7"], "descriptive")
        self.case("worlds.0.h2.macro.Het", "1/3", ["B7"], "descriptive")
        self.case("h3.summaries.OC.mean", "1/3", ["B6"], "descriptive")
        self.case("h2.summaries.macro.H2.mean", "1/3", ["B7"], "descriptive")
        self.case("components.OR.sd", "0.5", ["B3"], "descriptive")
        report = self.case("h2.intervals.H2.0", "9/1", ["B7"], "descriptive")
        self.assertFalse(report["computation"]["verdict_withdrawn"])
        self.assertEqual(report["withdrawn_blocks"], ["B7"])
        self.assertNotIn("V", report["withdrawn_blocks"])

    def test_the_bootstrap_withdraws_the_bound_and_block_5_only(self):
        for path, value in (("bootstrap.lower_bound", "1/3"), ("bootstrap.discordant", not self.run3["bootstrap"]["discordant"])):
            report = self.case(path, value, ["B5"], "descriptive")
            self.assertEqual(report["withdrawn_blocks"], ["B5"])
            self.assertFalse(report["computation"]["verdict_withdrawn"])  # the verdict stands

    def test_outcome_2_fields(self):
        report = self.case("partial.eligibility_rate", "1/3", ["O2"], "descriptive", run=self.run2, schema=self.schema2)
        self.assertFalse(report["computation"]["verdict_withdrawn"])
        self.case("partial.contested.D|OC.n_evaluable", 5, ["C"], "descriptive", run=self.run2, schema=self.schema2)
        self.case("worlds.0.contested.n_inconsistent", 99, ["C"], "descriptive", run=self.run2, schema=self.schema2)
        self.case("partial.validity_reasons.synthetic validity rejection", 7, ["O2"], "descriptive", run=self.run2, schema=self.schema2)
        self.assertIn("V", self.case("selection.n_attempts", 9, ALL, "H1", run=self.run2, schema=self.schema2)["withdrawn_blocks"])

    def test_every_property_of_the_root_is_annotated_and_the_walker_follows_refs_and_branches(self):
        root = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))["definitions"]["prr_result_file"]["properties"]
        self.assertTrue(all("x-prr-blocks" in node for node in root.values()))
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        self.assertEqual(CMP.schema_blocks(schema, ["worlds", 3, "folds", 2, "S", "matching", 0, 1]), ["B6", "B7"])  # through items, a $ref and a oneOf
        self.assertEqual(CMP.schema_blocks(schema, ["attempts", 1, "folds", 0, "claims", "POS r0(e1,e2)", "group"]), ["V", "B3", "B4", "B5", "B6", "B7", "C", "O2"])
        self.assertEqual(CMP.schema_blocks(schema, ["h1", "p"]), ["V"])  # no own annotation: the nearest annotated ancestor
        self.assertEqual(CMP.schema_blocks(schema, ["bootstrap", "unknown_field"]), ["B5"])  # an extra field takes its ancestor's blocks
        self.assertEqual(CMP.schema_blocks(schema, []), [])

    def test_a_non_h1_confirmed_disagreement_with_the_verdict_assertion(self):
        """The union of a descriptive field's blocks never contains V; a mix of the two keeps V because of the H1 field."""
        run = self.run3
        prr = mutate(mutate(run, "worlds.0.M_E", "1/3"), "h1.mean", "1/3")
        report = self.one(run, prr)
        self.assertEqual(report["computation"]["withdrawn_blocks"], ["B4", "B7", "V"])
        self.assertTrue(report["computation"]["verdict_withdrawn"])


class ComparisonRuleTests(CompareCase):
    def test_p_tolerance_edges(self):
        agree = lambda a, b: CMP._p_agree(a, b)
        nxt = repr(math.nextafter(1e-12, 1))
        self.assertTrue(agree("0.0", "1e-12"))  # exactly the tolerance passes
        self.assertTrue(agree("1e-12", "0.0"))
        self.assertFalse(agree("0.0", nxt))  # just above fails
        self.assertTrue(agree("0.5", "0.5"))
        self.assertTrue(agree("0.5", "0.5000000000001"))
        self.assertFalse(agree("0.5", "0.500000000002"))
        self.assertTrue(agree("1e-300", "2e-300"))  # absolute, never relative: twice as large and still within 1e-12
        self.assertFalse(agree("0.5", "0.5000000000011"))
        for bad in ("nan", "NaN", "inf", "-inf", "1.5", "-0.1", "2", "1e+20", " 0.5", "0.5 ", "", None, 0.5, 1, True, "0x1p-1"):
            self.assertFalse(agree(bad, "0.5"), repr(bad))
            self.assertFalse(agree("0.5", bad), repr(bad))
            self.assertFalse(agree(bad, bad), repr(bad))  # equal strings are not enough
        self.assertTrue(agree("0.0", "0.0"))
        self.assertTrue(agree("1.0", "1.0"))
        self.assertFalse(agree("1.0", "0.9999999999"))

    def test_p_in_the_documents(self):
        run = self.run3
        p = run["h1"]["p"]
        near = repr(float(p) + 5e-13)
        far = repr(float(p) + 2e-12)
        self.assertEqual(self.one(run, mutate(run, "h1.p", near))["computation"]["disagreements"], [])
        report = self.one(run, mutate(run, "h1.p", far))
        (d,) = report["computation"]["disagreements"]
        self.assertEqual((d["path"], d["kind"], d["class"], d["blocks"]), ("$.h1.p", "p_tolerance", "H1", ["V"]))
        # every other number is exact: t differs in the last digit
        t = float(run["h1"]["t"])
        self.assertEqual(self.one(run, mutate(run, "h1.t", repr(math.nextafter(t, 10))))["computation"]["disagreements"][0]["path"], "$.h1.t")
        # a p of NaN, an infinity or outside [0, 1] is a disagreement even if both documents say the same (compared without the schema step)
        for text in ("nan", "inf", "1.5", "-0.5"):
            found = CMP.compare_docs(mutate(run, "h1.p", text), mutate(run, "h1.p", text))
            self.assertEqual([(d["tokens"], d["kind"]) for d in found], [(("h1", "p"), "p_tolerance")], text)
        self.assertEqual(CMP.compare_docs(mutate(run, "h1.p", "0.25"), mutate(run, "h1.p", "0.25")), [])

    def test_missing_extra_and_wrong_typed_fields_are_disagreements(self):
        run = self.run3
        prr = copy.deepcopy(run)
        del prr["h3"]
        prr["surprise"] = 1
        found = CMP.classify(self.schema3, CMP.compare_docs(run, prr))
        self.assertEqual({d["path"]: d["kind"] for d in found}, {"$.h3": "missing_in_prr", "$.surprise": "extra_in_prr"})
        self.assertEqual(found[0]["blocks"], ["B6"])
        # JSON types: a boolean is not an integer, an integer is not a float, a string is not a number
        for path, value in (("attempts.0.attempt", False), ("selection.n_attempts", 5.0), ("selection.n_attempts", "5"), ("selection.stop_rule_holds", 1),
                            ("selection.counts.eligible", True), ("worlds.0.attempt", 3.0), ("h1.n", None), ("h1", "x"), ("worlds", {})):
            got = CMP.compare_docs(run, mutate(run, path, value))
            self.assertEqual([d["kind"] for d in got], ["type"], (path, got))
            self.assertEqual(CMP.compare_docs(mutate(run, path, value), run)[0]["kind"], "type")
        self.assertEqual(CMP.compare_docs(run, copy.deepcopy(run)), [])
        # an integer equal to an integer, a string different from a string, a list of another length
        self.assertEqual(CMP.compare_docs(run, mutate(run, "worlds.0.M_L", "2/4"))[0]["kind"], "value")
        short = copy.deepcopy(run)
        short["selection"]["selected"].pop()
        self.assertEqual([d["kind"] for d in CMP.compare_docs(run, short)], ["length"])
        extra = copy.deepcopy(run)
        extra["selection"]["selected"].append(7)
        self.assertEqual([d["kind"] for d in CMP.compare_docs(run, extra)], ["length"])
        # a missing key inside a list element, and a different key set at depth
        deep = copy.deepcopy(run)
        del deep["worlds"][1]["folds"][2]["E"]["macro"]
        self.assertEqual([(d["path"], d["kind"]) for d in CMP.classify(self.schema3, CMP.compare_docs(run, deep))], [("$.worlds[1].folds[2].E.macro", "missing_in_prr")])
        # a document that does not validate is never compared as an agent's result (it is an incomplete agent), but the comparison step itself is schema-free
        self.assertEqual(self.report(run, [(prr, checks_doc())])["status"], "incomplete")

    def test_a_document_that_is_a_different_type_at_the_root_is_one_disagreement_per_field(self):
        report = self.report({}, [(self.run3, checks_doc())], resolution=(None, None))
        self.assertEqual(report["status"], "complete")
        self.assertFalse(report["run_results"]["valid"])
        self.assertTrue(report["computation"]["disagreements"])
        self.assertTrue(all(d["kind"] == "extra_in_prr" for d in report["computation"]["disagreements"]))


class ThreeKindsTests(CompareCase):
    def test_a_schema_invalid_prr_is_incomplete_never_a_disagreement(self):
        bad = copy.deepcopy(self.run3)
        bad["worlds"][0]["M_L"] = "1/0"  # a zero denominator  # does not validate; as a field it would also differ from the run
        report = self.report(self.run3, [(bad, checks_doc())])
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["computation"]["disagreements"], [])  # a result that could not be checked is not a result shown to be wrong
        self.assertEqual(report["withdrawn_blocks"], [])
        self.assertFalse(report["prr_attempts"][0]["prr_result"]["valid"])
        self.assertGreater(report["prr_attempts"][0]["prr_result"]["schema_errors"]["count"], 0)
        self.assertFalse(report["prr_attempts"][0]["complete"])
        self.assertIsNone(report["prr_attempt"])
        self.assertTrue(report["completeness"]["restart_permitted"])

    def test_a_missing_or_invalid_output_makes_the_agent_incomplete(self):
        cases = {"no PRR_RESULT": (None, checks_doc()), "no INPUT_CHECKS": (self.run3, None), "PRR not json": (b"{nope", checks_doc()),
                 "INPUT_CHECKS invalid": (self.run3, {"format": "tesaron-v0.6-prr-input-checks-1", "manifest_sha256": "a" * 64, "checks": []}),
                 "NaN in PRR": (b'{"format": NaN}', checks_doc()), "duplicate key": (b'{"format": "a", "format": "b"}', checks_doc())}
        for name, (prr, chk) in cases.items():
            report = self.report(self.run3, [(prr, chk)])
            complete = name in ("no INPUT_CHECKS", "INPUT_CHECKS invalid")  # INPUT_CHECKS.json never decides completeness
            self.assertEqual((report["status"], report["prr_attempt"]), ("complete", 0) if complete else ("incomplete", None), name)
            self.assertEqual(report["computation"]["disagreements"], [], name)

    def test_the_three_kinds_of_failure_are_in_separate_sections(self):
        failed = [("truth", "attempt_03.json", 3, "truth has extra atoms")]
        checker = checker_doc(check_failures=[("truth", "attempt_03.json", 3, "extra")])
        report = self.report(self.run3, [(mutate(self.run3, "worlds.0.M_E", "1/3"), checks_doc(failed))], resolution=(None, None), checker=checker)
        self.assertEqual(report["status"], "complete")
        self.assertEqual(self.paths(report), ["$.worlds[0].M_E"])  # the computation disagreement
        confirmed = report["input_failures"]["confirmed"]
        self.assertEqual([(c["check"], c["attempt"], c["role"], c["confirmed_by"]) for c in confirmed], [("truth", 3, "prr", "input_check_report")])  # the input failure
        self.assertEqual(report["input_failures"]["withdrawn_blocks"], ["B3", "B4", "B5", "B6", "B7", "C", "O2", "V"])
        self.assertEqual(report["computation"]["withdrawn_blocks"], ["B7"])
        self.assertEqual(report["completeness"]["complete"], True)
        self.assertNotIn("truth", json.dumps(report["computation"]))  # the input failure is not a field disagreement
        # an incomplete PRR with the same input failure reported: still apart
        incomplete = self.report(self.run3, [(None, None)], checker=checker)
        self.assertEqual(incomplete["status"], "incomplete")
        self.assertEqual(incomplete["computation"]["disagreements"], [])

    def test_an_input_failure_the_checker_does_not_repeat_is_unconfirmed(self):
        failed = [("reports", "attempt_02.json", 2, "an atom outside"), ("bootstrap", "BOOTSTRAP.json", None, "rows")]
        checker = checker_doc(check_failures=[("bootstrap", "BOOTSTRAP.json", None, "x")])
        report = self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc(failed))], checker=checker)
        inp = report["input_failures"]
        self.assertEqual([c["check"] for c in inp["confirmed"]], ["bootstrap"])
        self.assertEqual(inp["withdrawn_blocks"], ["B5", "B7"])  # BOOTSTRAP.json feeds blocks 5 and 7 only
        self.assertEqual([c["check"] for c in inp["unconfirmed"]], ["reports"])
        self.assertEqual(report["withdrawn_blocks"], ["B5", "B7"])
        # without a check-inputs report nothing is confirmed (and the input check was not made)
        nobody = self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc(failed))], checker=None)
        self.assertEqual((nobody["input_failures"]["confirmed"], nobody["input_failures"]["checker_report_valid"]), ([], False))


class RolesTests(CompareCase):
    """The two roles of section 6.1 (author's question 1 (a)): the PRR attempts and the single resolution agent."""

    def first(self):
        return mutate(self.run3, "worlds.0.M_E", "1/3")  # a descriptive disagreement (B7)

    def test_case_a_a_disagreement_with_a_resolution_agent_that_gave_nothing_is_confirmed_and_a_third_agent_cannot_get_in(self):
        report = self.report(self.run3, [(self.first(), checks_doc())], resolution=(None, None))
        (d,) = report["computation"]["disagreements"]
        self.assertEqual((d["resolution"], d["resolution_agrees_with_run"]), ("confirmed", None))
        self.assertEqual((report["withdrawn_blocks"], report["status"], report["pending"]), (["B7"], "complete", []))
        self.assertEqual(report["resolution_agent"]["complete"], False)
        # a complete agent that comes after a complete PRR is refused: it cannot be relabelled as the resolution agent
        with self.assertRaises(CMP.RoleError):
            self.report(self.run3, [(self.first(), checks_doc()), (copy.deepcopy(self.run3), checks_doc())])
        with self.assertRaises(CMP.RoleError):
            self.report(self.run3, [(self.first(), checks_doc()), (copy.deepcopy(self.run3), checks_doc())], resolution=(None, None))

    def test_case_b_a_resolution_agent_that_gave_nothing_is_never_asked_for_again(self):
        report = self.report(self.run3, [(self.first(), checks_doc())], resolution=(None, None))
        self.assertNotIn("resolution_agent", report["pending"])
        self.assertEqual(report["computation"]["pending_blocks"], [])
        without_checks = self.report(self.run3, [(self.first(), checks_doc())], resolution=(copy.deepcopy(self.run3), None))  # INPUT_CHECKS missing
        self.assertTrue(without_checks["resolution_agent"]["complete"])
        self.assertEqual(without_checks["computation"]["disagreements"][0]["resolution"], "first_agent_erred")
        self.assertEqual(without_checks["pending"], [])

    def test_case_c_two_incomplete_attempts_then_a_disagreeing_one_with_a_resolution_agent(self):
        report = self.report(self.run3, [(None, None), (b"{nope", checks_doc()), (self.first(), checks_doc())], resolution=(copy.deepcopy(self.run3), checks_doc()))
        self.assertEqual((report["prr_attempt"], report["completeness"]["attempts_used"]), (2, 3))
        (d,) = report["computation"]["disagreements"]
        self.assertEqual((d["resolution"], d["resolution_agrees_with_run"]), ("first_agent_erred", True))  # three attempts and one resolution agent
        self.assertEqual((report["status"], report["withdrawn_blocks"]), ("complete", []))
        self.assertEqual([a["complete"] for a in report["prr_attempts"]], [False, False, True])
        self.assertTrue(report["resolution_agent"]["complete"])

    def test_an_attempt_listed_after_a_complete_one_is_refused_also_when_it_is_incomplete(self):
        for extra in ((None, None), (b"{nope", None), (self.run3, None)):
            with self.assertRaises(CMP.RoleError):
                self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc()), extra])
        with self.assertRaises(CMP.RoleError):
            self.report(self.run3, [(None, None)] * 4)  # more than three
        with self.assertRaises(CMP.RoleError):
            self.report(self.run3, [])  # none

    def test_a_resolution_agent_needs_a_complete_prr_with_a_disagreement(self):
        with self.assertRaises(CMP.RoleError):  # no attempt is complete
            self.report(self.run3, [(None, None)], resolution=(copy.deepcopy(self.run3), checks_doc()))
        with self.assertRaises(CMP.RoleError):
            self.report(self.run3, [(None, None)] * 3, resolution=(None, None))
        for resolution in ((None, None), (copy.deepcopy(self.run3), checks_doc())):  # the PRR agrees with the run
            with self.assertRaises(CMP.RoleError):
                self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc())], resolution=resolution)

    def test_pending_withdraws_nothing_and_lists_the_blocks_it_would_withdraw(self):
        report = self.report(self.run3, [(self.first(), checks_doc())])
        (d,) = report["computation"]["disagreements"]
        self.assertEqual((d["resolution"], d["resolution_agrees_with_run"]), ("pending", None))
        self.assertEqual((report["status"], report["pending"], report["withdrawn_blocks"]), ("pending", ["resolution_agent"], []))
        self.assertEqual((report["computation"]["pending_blocks"], report["computation"]["withdrawn_blocks"]), (["B7"], []))
        self.assertIsNone(report["resolution_agent"])
        self.assertEqual(report["n_confirmed"], 0)

    def test_an_h1_disagreement_pending_confirmed_and_erred(self):
        h1 = mutate(self.run3, "h1.mean", "1/3")
        pending = self.report(self.run3, [(h1, checks_doc())])
        self.assertEqual((pending["verdict_withdrawn"], pending["computation"]["verdict_withdrawn"]), (False, False))
        self.assertIn("V", pending["computation"]["pending_blocks"])
        self.assertEqual(pending["withdrawn_blocks"], [])
        confirmed = self.report(self.run3, [(h1, checks_doc())], resolution=(None, None))
        self.assertEqual((confirmed["verdict_withdrawn"], confirmed["withdrawn_blocks"]), (True, ["B4", "V"]))
        erred = self.report(self.run3, [(h1, checks_doc())], resolution=(copy.deepcopy(self.run3), checks_doc()))
        self.assertEqual((erred["verdict_withdrawn"], erred["withdrawn_blocks"], erred["n_confirmed"]), (False, [], 0))
        self.assertEqual(erred["computation"]["disagreements"][0]["resolution"], "first_agent_erred")  # the disagreement stays in the report
        self.assertEqual(erred["computation"]["disagreements"][0]["path"], "$.h1.mean")

    def test_restart_permitted_is_false_for_every_complete_prr_whatever_it_found(self):
        cases = [self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc())]),
                 self.report(self.run3, [(self.first(), checks_doc())]),
                 self.report(self.run3, [(self.first(), checks_doc())], resolution=(None, None)),
                 self.report(self.run3, [(self.first(), checks_doc())], resolution=(copy.deepcopy(self.run3), checks_doc())),
                 self.report(self.run3, [(mutate(self.run3, "h1.mean", "1/3"), checks_doc())], resolution=(None, None)),
                 self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc())], checker=None),
                 self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc())], checker=checker_doc(manifest="2" * 64))]
        for report in cases:
            self.assertTrue(report["completeness"]["prr_complete"])
            self.assertFalse(report["completeness"]["restart_permitted"])
        none = self.report(self.run3, [(None, None)] * 2)
        self.assertTrue(none["completeness"]["restart_permitted"])
        self.assertFalse(self.report(self.run3, [(None, None)] * 3)["completeness"]["restart_permitted"])

    def test_the_resolution_rule(self):
        run = self.run3
        first = mutate(mutate(run, "worlds.0.M_E", "1/3"), "worlds.1.M_E", "1/7")
        # the resolution agent agrees with the run on one field and with the PRR on the other
        second = mutate(run, "worlds.1.M_E", "1/7")
        report = self.report(run, [(first, checks_doc())], resolution=(second, checks_doc()))
        by_path = {d["path"]: d for d in report["computation"]["disagreements"]}
        self.assertEqual(by_path["$.worlds[0].M_E"]["resolution"], "first_agent_erred")
        self.assertEqual(by_path["$.worlds[1].M_E"]["resolution"], "confirmed")
        self.assertEqual(report["withdrawn_blocks"], ["B7"])  # only the confirmed field withdraws
        self.assertEqual(report["computation"]["first_confirmed_path"], "$.worlds[1].M_E")
        # the resolution agent agrees with neither
        neither = mutate(mutate(run, "worlds.0.M_E", "1/9"), "worlds.1.M_E", "1/11")
        report = self.report(run, [(first, checks_doc())], resolution=(neither, checks_doc()))
        self.assertEqual({d["resolution"] for d in report["computation"]["disagreements"]}, {"confirmed"})
        # the resolution agent gives no result
        report = self.report(run, [(first, checks_doc())], resolution=(None, None))
        self.assertEqual({d["resolution"] for d in report["computation"]["disagreements"]}, {"confirmed"})
        # the resolution agent agrees with the run on everything: nothing is withdrawn, the disagreements stay in the report
        report = self.report(run, [(first, checks_doc())], resolution=(copy.deepcopy(run), checks_doc()))
        self.assertEqual(len(report["computation"]["disagreements"]), 2)
        self.assertEqual((report["withdrawn_blocks"], report["computation"]["verdict_withdrawn"]), ([], False))
        # the rule lives in one function; "not given" and "gave nothing" cannot be confused
        found = CMP.classify(self.schema3, CMP.compare_docs(run, first))
        self.assertEqual([d["resolution"] for d in CMP.resolve(found, run, given=True, doc=second)], ["first_agent_erred", "confirmed"])
        self.assertEqual([d["resolution"] for d in CMP.resolve(found, run, given=True, doc=None)], ["confirmed", "confirmed"])
        self.assertEqual([d["resolution"] for d in CMP.resolve(found, run, given=False, doc=None)], ["pending", "pending"])
        self.assertEqual([d["resolution"] for d in CMP.resolve(found, run, given=False, doc=second)], ["pending", "pending"])
        self.assertEqual(list(inspect.signature(CMP.resolve).parameters), ["disagreements", "run", "given", "doc"])

    def test_a_resolution_agent_with_a_missing_field_does_not_agree(self):
        run = self.run3
        first = mutate(run, "h3.summaries.OC.mean", "1/9")
        second = copy.deepcopy(run)
        second["h3"]["summaries"]["OC"]["mean"] = None  # valid schema-wise (fractionOrNull), but not the run's value
        report = self.report(run, [(first, checks_doc())], resolution=(second, checks_doc()))
        self.assertEqual(report["computation"]["disagreements"][0]["resolution"], "confirmed")

    def test_the_report_is_deterministic(self):
        attempts = [(mutate(self.run3, "worlds.0.M_E", "1/3"), checks_doc())]
        a = CMP.report_bytes(self.report(self.run3, attempts, resolution=(copy.deepcopy(self.run3), checks_doc())))
        b = CMP.report_bytes(self.report(self.run3, attempts, resolution=(copy.deepcopy(self.run3), checks_doc())))
        self.assertEqual(a, b)
        doc = json.loads(a.decode("utf-8"))
        self.assertEqual(a, (json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"))
        self.assertEqual(list(doc), sorted(doc))
        self.assertEqual(doc["format"], "tesaron-v0.6-prr-compare-2")
        for gone in ("agents", "prr_agent", "second_agent", "second_agent_needed"):
            self.assertNotIn(gone, doc)
            self.assertNotIn(gone, doc["computation"])
        self.assertNotIn("fields_check_failures", doc["input_failures"])


class FieldCheckTests(CompareCase):
    """Question 2: the check of the allowed and the forbidden fields; the repetition by the Independent session; an input check that could not be made."""

    FAIL = [("attempt_03.json", ["$.eligible: forbidden field"])]

    def clean_prr(self):
        return [(copy.deepcopy(self.run3), checks_doc())]

    def states(self, report):
        return {f["file"]: f["state"] for f in report["input_failures"]["field_failures"]}

    def test_pending_without_a_repeat_report(self):
        report = self.report(self.run3, self.clean_prr(), checker=checker_doc(field_failures=self.FAIL))
        self.assertEqual(self.states(report), {"attempt_03.json": "pending"})
        self.assertEqual((report["status"], report["pending"], report["withdrawn_blocks"], report["verdict_withdrawn"]), ("pending", ["input_check_repeat"], [], False))
        (f,) = report["input_failures"]["field_failures"]
        self.assertEqual((f["withdrawn"], f["blocks"], f["found_in"]), (False, ALL, ["first"]))
        self.assertIn("no repeat report", f["reason"])
        self.assertEqual(report["n_confirmed"], 0)

    def test_confirmed_with_a_repeat_that_finds_it_in_the_same_file_of_the_same_inputs(self):
        report = self.report(self.run3, self.clean_prr(), checker=checker_doc(field_failures=self.FAIL), repeat=checker_doc(field_failures=[("attempt_03.json", [*self.FAIL[0][1], "$.x"])]))
        (f,) = report["input_failures"]["field_failures"]
        self.assertEqual((f["state"], f["withdrawn"], f["found_in"]), ("confirmed", True, ["first", "repeat"]))
        self.assertEqual((f["problems_first"], f["problems_repeat"]), (self.FAIL[0][1], [*self.FAIL[0][1], "$.x"]))  # the problems of both reports are kept
        self.assertEqual((f["confirmed_problems"], f["unconfirmed_problems"]), (self.FAIL[0][1], ["$.x"]))
        self.assertEqual((report["status"], report["pending"], report["verdict_withdrawn"], report["withdrawn_blocks"]), ("complete", [], True, sorted(ALL)))
        self.assertEqual(report["n_confirmed"], 1)
        boot = self.report(self.run3, self.clean_prr(), checker=checker_doc(field_failures=[("BOOTSTRAP.json", ["a"])]),
                           repeat=checker_doc(field_failures=[("BOOTSTRAP.json", ["a"])]))
        self.assertEqual((boot["withdrawn_blocks"], boot["verdict_withdrawn"]), (["B5", "B7"], False))  # BOOTSTRAP.json feeds blocks 5 and 7 only

    def test_a_failure_the_repeat_does_not_find_is_unconfirmed_and_one_only_the_repeat_finds_too(self):
        report = self.report(self.run3, self.clean_prr(), checker=checker_doc(field_failures=self.FAIL), repeat=checker_doc())
        (f,) = report["input_failures"]["field_failures"]
        self.assertEqual((f["state"], f["found_in"], f["withdrawn"]), ("unconfirmed", ["first"], False))
        self.assertEqual((report["status"], report["withdrawn_blocks"], report["n_confirmed"]), ("complete", [], 0))
        report = self.report(self.run3, self.clean_prr(), checker=checker_doc(), repeat=checker_doc(field_failures=self.FAIL))
        (f,) = report["input_failures"]["field_failures"]
        self.assertEqual((f["state"], f["found_in"], f["withdrawn"], f["problems_first"]), ("unconfirmed", ["repeat"], False, None))
        self.assertEqual((report["status"], report["withdrawn_blocks"]), ("complete", []))

    def test_the_same_file_is_not_enough_the_same_problem_in_the_same_file_is(self):
        one, two, three = "$.eligible: forbidden field", "$.pos: field outside the format", "$.neg: missing field"
        different = self.report(self.run3, self.clean_prr(), checker=checker_doc(field_failures=[("attempt_03.json", [one])]),
                                repeat=checker_doc(field_failures=[("attempt_03.json", [two])]))
        (f,) = different["input_failures"]["field_failures"]
        self.assertEqual((f["state"], f["withdrawn"], f["found_in"], f["confirmed_problems"], f["unconfirmed_problems"]), ("unconfirmed", False, ["first", "repeat"], [], sorted([one, two])))
        self.assertEqual((f["problems_first"], f["problems_repeat"]), ([one], [two]))  # both lists are kept
        self.assertEqual((different["withdrawn_blocks"], different["n_confirmed"], different["status"]), ([], 0, "complete"))
        partly = self.report(self.run3, self.clean_prr(), checker=checker_doc(field_failures=[("attempt_03.json", [one, two])]),
                             repeat=checker_doc(field_failures=[("attempt_03.json", [two, three])]))
        (f,) = partly["input_failures"]["field_failures"]
        self.assertEqual((f["state"], f["withdrawn"], f["confirmed_problems"], f["unconfirmed_problems"]), ("confirmed", True, [two], sorted([one, three])))
        self.assertEqual((partly["verdict_withdrawn"], partly["n_confirmed"]), (True, 1))
        # the same problem text in another file does not confirm
        elsewhere = self.report(self.run3, self.clean_prr(), checker=checker_doc(field_failures=[("attempt_03.json", [one])]),
                                repeat=checker_doc(field_failures=[("attempt_00.json", [one])]))
        self.assertEqual({f["file"]: f["state"] for f in elsewhere["input_failures"]["field_failures"]}, {"attempt_03.json": "unconfirmed", "attempt_00.json": "unconfirmed"})
        self.assertEqual(elsewhere["withdrawn_blocks"], [])

    def test_a_repeat_about_other_inputs_with_a_null_hash_or_invalid_is_no_repetition(self):
        first = checker_doc(field_failures=self.FAIL)
        repeats = {"other inputs": checker_doc(manifest="2" * 64, field_failures=self.FAIL), "null hash": checker_doc(manifest=None, field_failures=self.FAIL),
                   "other format": {"format": "other"}, "not json": b"{nope", "missing keys": {"format": CMP.CHECKER_FORMAT}}
        for name, repeat in repeats.items():
            report = self.report(self.run3, self.clean_prr(), checker=first, repeat=repeat)
            (f,) = report["input_failures"]["field_failures"]
            self.assertEqual((f["state"], f["withdrawn"], report["status"], report["pending"], report["withdrawn_blocks"]), ("pending", False, "pending", ["input_check_repeat"], []), name)
            self.assertTrue(f["reason"], name)
        # both reports without MANIFEST.json (null in both): not tied to the same inputs; and the input check is not on the agents' inputs
        both_null = self.report(self.run3, self.clean_prr(), checker=checker_doc(manifest=None, field_failures=self.FAIL), repeat=checker_doc(manifest=None, field_failures=self.FAIL))
        self.assertEqual(self.states(both_null), {"attempt_03.json": "pending"})
        self.assertIn("no manifest_sha256", both_null["input_failures"]["field_failures"][0]["reason"])
        self.assertEqual(both_null["status"], "incomplete")

    def test_no_report_or_an_invalid_one_is_an_input_check_that_could_not_be_made(self):
        first = mutate(self.run3, "worlds.0.M_E", "1/3")
        for name, checker in {"missing": None, "other format": {"format": "other"}, "not json": b"{nope", "no hash key": {"format": CMP.CHECKER_FORMAT, "checks": [], "fields": []}}.items():
            report = self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc())], checker=checker)
            self.assertEqual((report["status"], report["completeness"]["input_check_complete"], report["completeness"]["prr_complete"]), ("incomplete", False, True), name)
            self.assertEqual((report["input_failures"]["confirmed"], report["input_failures"]["field_failures"], report["withdrawn_blocks"]), ([], [], []), name)
            self.assertFalse(report["completeness"]["restart_permitted"], name)  # only the input check is made again, never a new PRR
            self.assertTrue(report["completeness"]["reasons"], name)
            # a confirmed disagreement keeps its withdrawal under an incomplete status
            kept = self.report(self.run3, [(first, checks_doc())], resolution=(None, None), checker=checker)
            self.assertEqual((kept["status"], kept["withdrawn_blocks"]), ("incomplete", ["B7"]), name)
        other = self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc())], checker=checker_doc(manifest="2" * 64))
        self.assertEqual((other["status"], other["completeness"]["input_check_complete"]), ("incomplete", False))

    def test_the_reason_of_an_input_check_that_could_not_be_made_names_it_and_says_nothing_about_agents(self):
        for name, checker in {"missing": None, "invalid": {"format": "other"}, "other inputs": checker_doc(manifest="2" * 64), "null hash": checker_doc(manifest=None)}.items():
            report = self.report(self.run3, self.clean_prr(), checker=checker)
            reasons = report["completeness"]["reasons"]
            self.assertEqual(len(reasons), 1, name)
            self.assertTrue(reasons[0].startswith("the input check could not be completed"), name)
            for text in (reasons[0], json.dumps(report["completeness"]), report["status"]):
                self.assertNotIn("agent", text.lower(), name)
                self.assertNotIn("failed", text.lower(), name)
        # both missing: the reasons of the two causes are listed apart
        both = self.report(self.run3, [(None, None)], checker=None)
        self.assertEqual(len(both["completeness"]["reasons"]), 2)
        self.assertTrue(both["completeness"]["reasons"][0].startswith("no PRR attempt is complete"))
        self.assertTrue(both["completeness"]["reasons"][1].startswith("the input check could not be completed"))
        prr_only = self.report(self.run3, [(None, None)])
        self.assertEqual(len(prr_only["completeness"]["reasons"]), 1)
        self.assertNotIn("input check", prr_only["completeness"]["reasons"][0])

    def test_a_confirmed_field_failure_withdraws_also_when_no_attempt_is_complete(self):
        report = self.report(self.run3, [(None, None)], checker=checker_doc(field_failures=self.FAIL), repeat=checker_doc(field_failures=self.FAIL))
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual((report["withdrawn_blocks"], report["verdict_withdrawn"], report["n_confirmed"]), (sorted(ALL), True, 1))
        self.assertEqual(self.states(report), {"attempt_03.json": "confirmed"})
        self.assertEqual(report["completeness"]["prr_complete"], False)

    def test_a_file_outside_the_format_is_a_confirmed_failure_that_withdraws_nothing(self):
        stray = [("NOTES.md", ["a file outside the format"])]
        report = self.report(self.run3, self.clean_prr(), checker=checker_doc(field_failures=stray), repeat=checker_doc(field_failures=stray))
        (f,) = report["input_failures"]["field_failures"]
        self.assertEqual((f["state"], f["blocks"], f["withdrawn"]), ("confirmed", [], True))
        self.assertEqual((report["withdrawn_blocks"], report["n_confirmed"], report["status"]), ([], 1, "complete"))

    TRUTH = [("truth", "attempt_03.json", 3, "extra atom")]

    def test_a_check_only_the_tool_reports_is_pending_without_a_valid_repeat(self):
        report = self.report(self.run3, self.clean_prr(), checker=checker_doc(check_failures=self.TRUTH))
        (t,) = report["input_failures"]["tool_only"]
        self.assertEqual((t["check"], t["file"], t["attempt"], t["reason"], t["blocks"]), ("truth", "attempt_03.json", 3, "extra atom", ALL))
        self.assertEqual((t["state"], t["withdrawn"], t["found_in"]), ("pending", False, ["first"]))
        self.assertIn("no repeat report", t["pending_reason"])
        self.assertEqual((report["status"], report["pending"], report["withdrawn_blocks"], report["input_failures"]["confirmed"], report["input_failures"]["unconfirmed"],
                          report["n_confirmed"]), ("pending", ["input_check_repeat"], [], [], [], 0))
        self.assertTrue(report["input_failures"]["field_repeat_reason"])
        # a repeat that is no repetition (other inputs, a null hash, another form) leaves it pending too
        for name, repeat in {"other inputs": checker_doc(manifest="2" * 64, check_failures=self.TRUTH), "null hash": checker_doc(manifest=None, check_failures=self.TRUTH),
                             "other format": {"format": "other"}}.items():
            other = self.report(self.run3, self.clean_prr(), checker=checker_doc(check_failures=self.TRUTH), repeat=repeat)
            self.assertEqual((other["input_failures"]["tool_only"][0]["state"], other["status"], other["withdrawn_blocks"]), ("pending", "pending", []), name)

    def test_a_check_only_the_tool_reports_is_confirmed_by_the_same_check_file_attempt_and_reason(self):
        report = self.report(self.run3, self.clean_prr(), checker=checker_doc(check_failures=self.TRUTH), repeat=checker_doc(check_failures=self.TRUTH))
        (t,) = report["input_failures"]["tool_only"]
        self.assertEqual((t["state"], t["withdrawn"], t["found_in"], t["blocks"]), ("confirmed", True, ["first", "repeat"], ALL))
        self.assertEqual((report["status"], report["pending"], report["verdict_withdrawn"], report["withdrawn_blocks"], report["n_confirmed"]),
                         ("complete", [], True, sorted(ALL), 1))
        self.assertEqual(report["input_failures"]["withdrawn_blocks"], sorted(ALL))
        # also when no attempt is complete (no agent reported anything), the status stays incomplete
        none = self.report(self.run3, [(None, None)], checker=checker_doc(check_failures=self.TRUTH), repeat=checker_doc(check_failures=self.TRUTH))
        self.assertEqual((none["status"], none["withdrawn_blocks"], none["input_failures"]["tool_only"][0]["state"]), ("incomplete", sorted(ALL), "confirmed"))
        # the agent that reported "passed" for the same check does not undo it
        passed = self.report(self.run3, self.clean_prr(), checker=checker_doc(check_failures=self.TRUTH), repeat=checker_doc(check_failures=self.TRUTH))
        self.assertEqual(passed["input_failures"]["tool_only"][0]["state"], "confirmed")

    def test_a_check_only_the_tool_reports_is_unconfirmed_if_the_repeat_does_not_find_it_or_gives_another_reason(self):
        for name, repeat in {"clean": checker_doc(), "another reason": checker_doc(check_failures=[("truth", "attempt_03.json", 3, "another reason")]),
                             "another file": checker_doc(check_failures=[("truth", "attempt_00.json", 3, "extra atom")]),
                             "another attempt": checker_doc(check_failures=[("truth", "attempt_03.json", 2, "extra atom")]),
                             "another check": checker_doc(check_failures=[("reports", "attempt_03.json", 3, "extra atom")])}.items():
            report = self.report(self.run3, self.clean_prr(), checker=checker_doc(check_failures=self.TRUTH), repeat=repeat)
            states = {(t["check"], t["file"], t["attempt"], t["reason"]): t["state"] for t in report["input_failures"]["tool_only"]}
            self.assertEqual(states[("truth", "attempt_03.json", 3, "extra atom")], "unconfirmed", name)
            self.assertTrue(all(v == "unconfirmed" for v in states.values()), name)  # what only the repeat finds is unconfirmed too
            self.assertEqual((report["status"], report["withdrawn_blocks"], report["n_confirmed"], report["pending"]), ("complete", [], 0, []), name)
        # both findings are kept
        both = self.report(self.run3, self.clean_prr(), checker=checker_doc(check_failures=self.TRUTH), repeat=checker_doc(check_failures=[("truth", "attempt_03.json", 3, "another reason")]))
        self.assertEqual(sorted((t["reason"], t["found_in"][0]) for t in both["input_failures"]["tool_only"]), [("another reason", "repeat"), ("extra atom", "first")])

    def test_a_check_an_agent_reported_as_failed_is_no_tool_only_and_needs_no_repeat(self):
        both = self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc(self.TRUTH))], checker=checker_doc(check_failures=self.TRUTH))
        self.assertEqual(both["input_failures"]["tool_only"], [])
        self.assertEqual((len(both["input_failures"]["confirmed"]), both["status"], both["pending"]), (1, "complete", []))  # section 6.1: confirmed without a repeat

    def test_agent_failures_of_both_roles_carry_their_role(self):
        failed = [("reports", "attempt_02.json", 2, "an atom outside")]
        report = self.report(self.run3, [(mutate(self.run3, "worlds.0.M_E", "1/3"), checks_doc(failed))], resolution=(copy.deepcopy(self.run3), checks_doc(failed)))
        self.assertEqual(sorted(c["role"] for c in report["input_failures"]["unconfirmed"]), ["prr", "resolution"])
        for c in report["input_failures"]["unconfirmed"]:
            self.assertNotIn("agent", c)

    def test_nothing_pending_unconfirmed_or_tool_only_is_shown_as_confirmed(self):
        checker = checker_doc(field_failures=self.FAIL, check_failures=[("truth", "attempt_03.json", 3, "x")])
        report = self.report(self.run3, [(mutate(self.run3, "worlds.0.M_E", "1/3"), checks_doc([("reports", "attempt_02.json", 2, "y")]))], checker=checker)
        self.assertEqual(report["n_confirmed"], 0)
        self.assertEqual(report["input_failures"]["confirmed"], [])
        self.assertTrue(all(not f["withdrawn"] for f in report["input_failures"]["field_failures"]))
        self.assertTrue(all(d["resolution"] == "pending" for d in report["computation"]["disagreements"]))
        self.assertEqual(report["withdrawn_blocks"], [])
        self.assertEqual(report["pending"], ["resolution_agent", "input_check_repeat"])  # in this fixed order


class SameViolationTests(CompareCase):
    """Verification of an agent's failed check: the same violation in the same file. The agent's own file name never widens a withdrawal."""

    ATT3 = ("manifest", "attempt_03.json", None, "its SHA-256 differs from the manifest's")
    ATT4 = ("manifest", "attempt_04.json", None, "its SHA-256 differs from the manifest's")
    BOOT = ("manifest", "BOOTSTRAP.json", None, "its SHA-256 differs from the manifest's")

    def manifest(self, agent, tool, repeat=None, **kw):
        """One complete PRR that agrees with the run; `agent`, `tool`, `repeat`: the failed checks of its INPUT_CHECKS.json, of the first and of the repeat report."""
        return self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc(agent))], checker=checker_doc(check_failures=tool),
                           repeat=None if repeat is None else checker_doc(check_failures=repeat), **kw)

    def names(self, items):
        return sorted((c["file"], c.get("state")) for c in items)

    def test_a_manifest_failure_of_another_file_confirms_nothing(self):
        report = self.manifest([self.ATT3], [self.BOOT])
        inp = report["input_failures"]
        self.assertEqual((inp["confirmed"], [c["file"] for c in inp["unconfirmed"]]), ([], ["attempt_03.json"]))
        self.assertEqual(self.names(inp["tool_only"]), [("BOOTSTRAP.json", "pending")])
        self.assertEqual((report["status"], report["pending"], report["withdrawn_blocks"], report["n_confirmed"]), ("pending", ["input_check_repeat"], [], 0))
        repeated = self.manifest([self.ATT3], [self.BOOT], repeat=[self.BOOT])
        self.assertEqual(self.names(repeated["input_failures"]["tool_only"]), [("BOOTSTRAP.json", "confirmed")])
        self.assertEqual((repeated["status"], repeated["withdrawn_blocks"], repeated["verdict_withdrawn"], repeated["n_confirmed"]), ("complete", ["B5", "B7"], False, 1))
        self.assertEqual([c["file"] for c in repeated["input_failures"]["unconfirmed"]], ["attempt_03.json"])

    def test_a_manifest_failure_the_agent_did_not_report_needs_its_own_repeat(self):
        report = self.manifest([self.BOOT], [self.BOOT, self.ATT3])
        inp = report["input_failures"]
        self.assertEqual([(c["file"], c["files"], c["blocks"]) for c in inp["confirmed"]], [("BOOTSTRAP.json", ["BOOTSTRAP.json"], ["B5", "B7"])])
        self.assertEqual(self.names(inp["tool_only"]), [("attempt_03.json", "pending")])
        self.assertEqual((report["status"], report["pending"], report["withdrawn_blocks"], report["verdict_withdrawn"]), ("pending", ["input_check_repeat"], ["B5", "B7"], False))
        repeated = self.manifest([self.BOOT], [self.BOOT, self.ATT3], repeat=[self.BOOT, self.ATT3])
        self.assertEqual(self.names(repeated["input_failures"]["tool_only"]), [("attempt_03.json", "confirmed")])
        self.assertEqual((repeated["status"], repeated["withdrawn_blocks"], repeated["verdict_withdrawn"], repeated["n_confirmed"]), ("complete", sorted(ALL), True, 2))

    def not_matched(self, agent, tool, blocks):
        """One agent entry that names another file than the tool's one entry: unconfirmed, the tool's entry `tool_only`, `blocks` withdrawn only with a repeat."""
        report = self.manifest([agent], [tool])
        inp = report["input_failures"]
        self.assertEqual((inp["confirmed"], [c["file"] for c in inp["unconfirmed"]]), ([], [agent[1]]))
        self.assertEqual(self.names(inp["tool_only"]), [(tool[1], "pending")])
        self.assertEqual((report["status"], report["pending"], report["withdrawn_blocks"]), ("pending", ["input_check_repeat"], []))
        repeated = self.manifest([agent], [tool], repeat=[tool])
        self.assertEqual(self.names(repeated["input_failures"]["tool_only"]), [(tool[1], "confirmed")])
        self.assertEqual((repeated["status"], repeated["withdrawn_blocks"], repeated["verdict_withdrawn"]), ("complete", sorted(blocks), "V" in blocks))

    def test_the_file_the_agent_names_never_widens_a_withdrawal(self):
        self.not_matched(("bootstrap", "RUN.json", None, "rows"), ("bootstrap", "BOOTSTRAP.json", None, "rows"), ["B5", "B7"])

    def test_every_check_is_matched_by_the_file_too(self):
        self.not_matched(("truth", "BOOTSTRAP.json", 3, "extra atom"), ("truth", "attempt_03.json", 3, "extra atom"), ALL)
        self.not_matched(("truth", "attempt_04.json", 3, "extra atom"), ("truth", "attempt_03.json", 3, "extra atom"), ALL)

    def test_the_attempt_is_compared_and_the_reason_is_not(self):
        for agent in (("truth", "attempt_03.json", 2, "extra atom"), ("manifest", "attempt_03.json", 3, "digest")):
            tool = ("truth", "attempt_03.json", 3, "extra atom") if agent[0] == "truth" else self.ATT3
            report = self.manifest([agent], [tool])
            self.assertEqual((report["input_failures"]["confirmed"], [c["attempt"] for c in report["input_failures"]["unconfirmed"]]), ([], [agent[2]]), agent)
            self.assertEqual(self.names(report["input_failures"]["tool_only"]), [("attempt_03.json", "pending")], agent)
        report = self.manifest([("truth", "attempt_03.json", 3, "in other words")], [("truth", "attempt_03.json", 3, "extra atom")])
        (c,) = report["input_failures"]["confirmed"]
        self.assertEqual((c["reason"], c["files"], c["blocks"], report["input_failures"]["tool_only"]), ("in other words", ["attempt_NN.json"], sorted(ALL), []))

    def test_attempt_files_of_the_tool_stands_for_the_whole_set_of_attempt_files(self):
        tool = ("attempt_files", "attempt_NN.json", None, "the attempt files are not contiguous")
        for name in ("attempt_05.json", "attempt_NN.json", "F3_INPUTS/attempt_05.json"):
            report = self.manifest([("attempt_files", name, None, "a gap")], [tool])
            (c,) = report["input_failures"]["confirmed"]
            self.assertEqual((c["file"], c["files"], c["blocks"]), (name, ["attempt_NN.json"], sorted(ALL)), name)
            self.assertEqual((report["input_failures"]["tool_only"], report["status"]), ([], "complete"), name)
        self.not_matched(("attempt_files", "RUN.json", None, "a gap"), tool, ALL)

    def test_the_presence_check_confirms_only_a_bootstrap_failure_that_names_the_file(self):
        for name, confirmed in (("BOOTSTRAP.json", True), ("F3_INPUTS/BOOTSTRAP.json", True), ("RUN.json", False), (None, False)):
            report = self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc([("bootstrap", name, None, "missing")]))], checker=checker_doc(bootstrap=False))
            inp = report["input_failures"]
            self.assertEqual(([c["confirmed_by"] for c in inp["confirmed"]], [c["file"] for c in inp["unconfirmed"]]),
                             (["bootstrap_presence"], []) if confirmed else ([], [name]), name)
            self.assertEqual(report["withdrawn_blocks"], ["B5", "B7"], name)  # the presence failure itself, whatever the agent names

    def test_the_manifest_file_is_compared_by_its_base_name_exactly(self):
        other = self.manifest([self.ATT3], [self.ATT4])
        self.assertEqual((other["input_failures"]["confirmed"], [c["file"] for c in other["input_failures"]["unconfirmed"]]), ([], ["attempt_03.json"]))
        self.assertEqual(self.names(other["input_failures"]["tool_only"]), [("attempt_04.json", "pending")])
        self.assertEqual(other["withdrawn_blocks"], [])
        for path in ("F3_INPUTS/attempt_03.json", "run\\F3_INPUTS\\attempt_03.json"):
            report = self.manifest([("manifest", path, None, "digest")], [self.ATT3])
            (c,) = report["input_failures"]["confirmed"]
            self.assertEqual((c["file"], c["files"], c["blocks"]), (path, ["attempt_NN.json"], sorted(ALL)), path)
            self.assertEqual((report["input_failures"]["tool_only"], report["status"]), ([], "complete"), path)

    def test_a_manifest_failure_without_a_file_matches_nothing(self):
        report = self.manifest([("manifest", None, None, "a digest differs")], [self.ATT3, self.BOOT])
        inp = report["input_failures"]
        self.assertEqual((inp["confirmed"], [(c["check"], c["file"]) for c in inp["unconfirmed"]]), ([], [("manifest", None)]))
        self.assertEqual(self.names(inp["tool_only"]), [("BOOTSTRAP.json", "pending"), ("attempt_03.json", "pending")])
        self.assertEqual((report["status"], report["withdrawn_blocks"]), ("pending", []))

    def test_the_entries_of_the_repeat_report_are_matched_by_the_file_too(self):
        report = self.manifest([self.ATT3], [self.BOOT], repeat=[self.BOOT, self.ATT4])
        self.assertEqual(self.names(report["input_failures"]["tool_only"]), [("BOOTSTRAP.json", "confirmed"), ("attempt_04.json", "unconfirmed")])
        same = self.manifest([self.ATT3], [self.BOOT], repeat=[self.BOOT, self.ATT3])  # reported by the agent, but not in the first report
        self.assertEqual(self.names(same["input_failures"]["tool_only"]), [("BOOTSTRAP.json", "confirmed")])
        self.assertEqual(([c["file"] for c in same["input_failures"]["unconfirmed"]], same["withdrawn_blocks"]), (["attempt_03.json"], ["B5", "B7"]))

    def test_the_two_roles_report_different_manifest_files_and_each_is_confirmed_with_its_own(self):
        prr = mutate(self.run3, "worlds.0.M_E", "1/3")
        report = self.report(self.run3, [(prr, checks_doc([self.ATT3]))], resolution=(copy.deepcopy(self.run3), checks_doc([self.BOOT])),
                             checker=checker_doc(check_failures=[self.ATT3, self.BOOT]))
        inp = report["input_failures"]
        self.assertEqual([(c["role"], c["file"], c["files"], c["blocks"]) for c in inp["confirmed"]],
                         [("prr", "attempt_03.json", ["attempt_NN.json"], sorted(ALL)), ("resolution", "BOOTSTRAP.json", ["BOOTSTRAP.json"], ["B5", "B7"])])
        self.assertEqual((inp["unconfirmed"], inp["tool_only"], report["status"], report["pending"]), ([], [], "complete", []))


class AgentCompletenessTests(CompareCase):
    """A complete agent is one whose PRR_RESULT.json validates; INPUT_CHECKS.json is a separate audit record."""

    BAD = {"not JSON": b"{nope", "schema-invalid": {"format": "tesaron-v0.6-prr-input-checks-1", "manifest_sha256": "a" * 64, "checks": []}}
    TRUTH = [("truth", "attempt_03.json", 3, "extra atom")]

    def first(self):
        return mutate(self.run3, "worlds.0.M_E", "1/3")

    def records(self, report):
        return report["input_failures"]["agent_check_records"]

    def pending_disagreement(self, report):
        self.assertEqual((report["status"], report["pending"], report["prr_attempt"]), ("pending", ["resolution_agent"], 0))
        c = report["completeness"]
        self.assertEqual((c["complete"], c["prr_complete"], c["input_check_complete"], c["restart_permitted"], c["reasons"]), (True, True, True, False, []))
        (d,) = report["computation"]["disagreements"]
        self.assertEqual((d["resolution"], report["computation"]["pending_blocks"], report["withdrawn_blocks"], report["n_confirmed"]), ("pending", ["B7"], [], 0))
        self.assertTrue(report["prr_attempts"][0]["complete"])

    def test_a_prr_result_without_input_checks_is_complete_and_keeps_its_disagreement(self):
        report = self.report(self.run3, [(self.first(), None)])
        self.pending_disagreement(report)
        self.assertEqual(self.records(report), {"prr": "missing", "resolution": None})
        self.assertEqual((report["prr_attempts"][0]["input_checks"]["present"], report["input_failures"]["confirmed"]), (False, []))
        self.assertFalse(report["input_failures"]["bootstrap_presence"]["reported_by_agent"])

    def test_invalid_input_checks_are_recorded_and_never_make_the_agent_incomplete(self):
        for name, checks in self.BAD.items():
            report = self.report(self.run3, [(self.first(), checks)])
            self.pending_disagreement(report)
            self.assertEqual(self.records(report), {"prr": "invalid", "resolution": None}, name)
            self.assertEqual((report["prr_attempts"][0]["input_checks"]["present"], report["prr_attempts"][0]["input_checks"]["valid"]), (True, False), name)

    def test_a_resolution_agent_without_input_checks_resolves(self):
        for doc, resolution, blocks in ((copy.deepcopy(self.run3), "first_agent_erred", []), (self.first(), "confirmed", ["B7"])):
            report = self.report(self.run3, [(self.first(), checks_doc())], resolution=(doc, None))
            self.assertEqual((report["computation"]["disagreements"][0]["resolution"], report["withdrawn_blocks"], report["status"]), (resolution, blocks, "complete"))
            self.assertTrue(report["resolution_agent"]["complete"])
            self.assertEqual(self.records(report), {"prr": "valid", "resolution": "missing"})

    def test_a_resolution_agent_with_an_invalid_result_gives_none_whatever_its_input_checks_say(self):
        for bad in (None, b"{nope", mutate(self.run3, "worlds.0.M_L", "1/0")):
            report = self.report(self.run3, [(self.first(), checks_doc())], resolution=(bad, checks_doc(self.TRUTH)), checker=checker_doc(check_failures=self.TRUTH))
            self.assertEqual((report["computation"]["disagreements"][0]["resolution"], report["withdrawn_blocks"]), ("confirmed", ["B7"]))
            self.assertFalse(report["resolution_agent"]["complete"])
            self.assertEqual(self.records(report), {"prr": "valid", "resolution": None})
            inp = report["input_failures"]  # the checks of an incomplete agent are not used
            self.assertEqual((inp["confirmed"], inp["unconfirmed"], [t["state"] for t in inp["tool_only"]]), ([], [], ["pending"]))

    def test_no_attempt_follows_a_complete_one_without_input_checks(self):
        for attempts in ([(self.first(), None), (copy.deepcopy(self.run3), checks_doc())], [(self.first(), None), (None, None)],
                         [(None, None), (self.first(), None), (copy.deepcopy(self.run3), checks_doc())]):
            with self.assertRaises(CMP.RoleError):
                self.report(self.run3, attempts)
        for earlier in (1, 2):
            report = self.report(self.run3, [(None, None)] * earlier + [(self.first(), None)])
            self.assertEqual((report["prr_attempt"], report["completeness"]["attempts_used"], report["completeness"]["restart_permitted"]), (earlier, earlier + 1, False))
        with self.assertRaises(CMP.RoleError):
            self.report(self.run3, [(None, None), (None, None), (self.first(), None), (copy.deepcopy(self.run3), checks_doc())])  # nothing opens a fourth

    def test_the_tools_findings_follow_the_tool_only_rule_without_input_checks(self):
        agrees = [(copy.deepcopy(self.run3), None)]
        report = self.report(self.run3, agrees, checker=checker_doc(check_failures=self.TRUTH))
        (t,) = report["input_failures"]["tool_only"]
        self.assertEqual((t["state"], report["status"], report["pending"], report["withdrawn_blocks"]), ("pending", "pending", ["input_check_repeat"], []))
        repeated = self.report(self.run3, agrees, checker=checker_doc(check_failures=self.TRUTH), repeat=checker_doc(check_failures=self.TRUTH))
        self.assertEqual((repeated["input_failures"]["tool_only"][0]["state"], repeated["status"], repeated["withdrawn_blocks"]), ("confirmed", "complete", sorted(ALL)))
        clean = self.report(self.run3, agrees)
        self.assertEqual((clean["status"], clean["withdrawn_blocks"], clean["n_confirmed"], clean["input_failures"]["tool_only"]), ("complete", [], 0, []))
        self.assertEqual(self.records(clean), {"prr": "missing", "resolution": None})

    def test_without_input_checks_and_without_a_tool_report_the_input_check_is_not_complete(self):
        report = self.report(self.run3, [(copy.deepcopy(self.run3), None)], checker=None)
        c = report["completeness"]
        self.assertEqual((report["status"], c["prr_complete"], c["input_check_complete"], c["restart_permitted"], len(c["reasons"])), ("incomplete", True, False, False, 1))
        self.assertTrue(c["reasons"][0].startswith("the input check could not be completed"))
        self.assertEqual(self.records(report), {"prr": "missing", "resolution": None})

    def test_no_complete_agent_has_no_record(self):
        report = self.report(self.run3, [(None, checks_doc())])
        self.assertEqual(self.records(report), {"prr": None, "resolution": None})
        self.assertNotIn("INPUT_CHECKS", report["completeness"]["reasons"][0])


class BootstrapPresenceTests(CompareCase):
    """Question 3: the presence of BOOTSTRAP.json against the selection the PRR recomputed."""

    def boot(self, report):
        return report["input_failures"]["bootstrap_presence"]

    def test_missing_though_needed_is_a_failure_with_blocks_b5_and_b7_and_the_verdict_stands(self):
        for failed in ((), [("bootstrap", "BOOTSTRAP.json", None, "missing")]):  # whether the agent reported it or not
            report = self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc(failed))], checker=checker_doc(bootstrap=False))
            b = self.boot(report)
            self.assertEqual((b["present"], b["needed"], b["status"], b["blocks"], b["withdrawn"], b["reported_by_agent"]), (False, True, "failure", ["B5", "B7"], True, bool(failed)))
            self.assertEqual((report["withdrawn_blocks"], report["verdict_withdrawn"], report["n_confirmed"], report["status"]), (["B5", "B7"], False, 1 + bool(failed), "complete"))  # the presence failure, and the agent's check confirmed through it
            if failed:  # the agent's failed check is confirmed through the presence check, not listed as unconfirmed
                self.assertEqual([(c["check"], c["confirmed_by"]) for c in report["input_failures"]["confirmed"]], [("bootstrap", "bootstrap_presence")])
                self.assertEqual(report["input_failures"]["unconfirmed"], [])

    def test_present_though_not_needed_is_a_failure_and_agreement_in_both_directions(self):
        report = self.report(self.run2, [(copy.deepcopy(self.run2), checks_doc())], checker=checker_doc(bootstrap=True), schema=self.schema2)
        b = self.boot(report)
        self.assertEqual((b["present"], b["needed"], b["status"], b["withdrawn"], b["blocks"]), (True, False, "failure", True, ["B5", "B7"]))
        self.assertEqual(report["withdrawn_blocks"], ["B5", "B7"])
        agrees_needed = self.boot(self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc())]))
        agrees_not = self.boot(self.report(self.run2, [(copy.deepcopy(self.run2), checks_doc())], schema=self.schema2))
        self.assertEqual((agrees_needed["status"], agrees_needed["present"], agrees_needed["needed"]), ("agrees", True, True))
        self.assertEqual((agrees_not["status"], agrees_not["present"], agrees_not["needed"]), ("agrees", False, False))
        self.assertEqual((agrees_needed["withdrawn"], agrees_not["withdrawn"], agrees_needed["blocks"]), (False, False, []))

    def test_the_runs_document_is_not_used(self):
        self.assertEqual(list(inspect.signature(CMP.bootstrap_presence).parameters), ["checker", "prr_doc", "resolution_state", "resolution_doc", "blocks", "reported_by_agent"])
        changed = mutate(mutate(self.run3, "selection.selected", [0]), "selection.n_required", 30)  # only the run's selection differs from the PRR's
        a = self.boot(self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc())]))
        b = self.boot(self.report(changed, [(copy.deepcopy(self.run3), checks_doc())], resolution=(copy.deepcopy(self.run3), checks_doc())))
        for key in ("present", "needed", "status"):
            self.assertEqual(a[key], b[key], key)

    def test_pending_undetermined_and_failure_by_the_state_of_the_resolution(self):
        first = mutate(self.run3, "worlds.0.M_E", "1/3")
        missing = checker_doc(bootstrap=False)
        pending = self.report(self.run3, [(first, checks_doc())], checker=missing)
        self.assertEqual((self.boot(pending)["status"], pending["withdrawn_blocks"], pending["status"]), ("pending", [], "pending"))
        # a resolution agent whose own selection gives the other answer: undetermined, nothing withdrawn
        other = mutate(self.run3, "selection.selected", [0])
        undetermined = self.report(self.run3, [(first, checks_doc())], resolution=(other, checks_doc()), checker=missing)
        self.assertEqual((self.boot(undetermined)["status"], self.boot(undetermined)["withdrawn"]), ("undetermined", False))
        self.assertNotIn("B5", undetermined["withdrawn_blocks"])
        # a resolution agent without a result: the disagreement is confirmed and the presence failure stands
        none = self.report(self.run3, [(first, checks_doc())], resolution=(None, None), checker=missing)
        self.assertEqual((self.boot(none)["status"], none["withdrawn_blocks"]), ("failure", ["B5", "B7"]))
        # no complete PRR
        nothing = self.report(self.run3, [(None, None)])
        self.assertEqual((self.boot(nothing)["status"], self.boot(nothing)["reason"]), ("undetermined", "no complete PRR"))
        # an input check of other inputs: undetermined and incomplete
        foreign = self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc())], checker=checker_doc(manifest="2" * 64, bootstrap=False))
        self.assertEqual((self.boot(foreign)["status"], foreign["status"], foreign["withdrawn_blocks"]), ("undetermined", "incomplete", []))
        self.assertIn("other inputs", self.boot(foreign)["reason"])
        null = self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc())], checker=checker_doc(manifest=None, bootstrap=False))
        self.assertEqual((self.boot(null)["status"], null["status"]), ("undetermined", "incomplete"))
        # no valid report
        self.assertEqual(self.boot(self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc())], checker=None))["status"], "undetermined")

    def test_a_resolution_agents_hash_ties_the_report_to_the_inputs(self):
        first = mutate(self.run3, "worlds.0.M_E", "1/3")
        resolution = mutate(self.run3, "inputs_manifest_sha256", "3" * 64)
        report = self.report(self.run3, [(first, checks_doc())], resolution=(resolution, checks_doc()), checker=checker_doc(manifest="3" * 64, bootstrap=False))
        self.assertEqual(self.boot(report)["status"], "failure")  # not the PRR's hash, but a complete resolution agent's own
        self.assertEqual(report["status"], "complete")


class ExitStatusTests(unittest.TestCase):
    """The command, on full-size documents with the pinned schema file, the real lock and the installed distributions."""

    NO = object()  # "no resolution agent"

    @classmethod
    def setUpClass(cls):
        from audit.v06.confirm import h1 as H1
        from audit.v06.confirm import results as RES

        fx = full_size_fixtures()
        cls.base = RES.build_results(fx.res[("o4", True)], H1.T_CRIT_29, MSHA)

    def execute(self, run_doc, attempts, resolution=NO, checker="clean", repeat=None, extra=()):
        """`attempts`: a list of (PRR doc or None, INPUT_CHECKS doc or None); `resolution`: NO or a pair (a folder is made, with the files that are not None);
        `checker`: "clean", None (no flag), a document or bytes. Returns (exit status, report dict or None, stderr, stdout)."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "RESULTS.json").write_bytes(dump(run_doc))
            args = ["--run", str(tmp / "RESULTS.json"), "--out", str(tmp / "report.json")]

            def folder(name, pair):
                (tmp / name).mkdir()
                for fname, doc in zip(("PRR_RESULT.json", "INPUT_CHECKS.json"), pair):
                    if doc is not None:
                        (tmp / name / fname).write_bytes(doc if isinstance(doc, bytes) else dump(doc))
                return ["--prr-attempt" if name.startswith("attempt") else "--resolution-agent", str(tmp / name)]

            for k, pair in enumerate(attempts):
                args += folder(f"attempt{k}", pair)
            if resolution is not self.NO:
                args += folder("resolution", resolution)
            for flag, name, doc in (("--input-check-report", "checker.json", checker_doc() if isinstance(checker, str) else checker), ("--input-check-repeat", "repeat.json", repeat)):
                if doc is not None:
                    (tmp / name).write_bytes(doc if isinstance(doc, bytes) else dump(doc))
                    args += [flag, str(tmp / name)]
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = CMP.main(args + list(extra))
            report = json.loads((tmp / "report.json").read_text(encoding="utf-8")) if (tmp / "report.json").exists() else None
            return code, report, err.getvalue(), out.getvalue()

    def copy_of(self):
        return copy.deepcopy(self.base)

    def test_exit_0_complete_and_nothing_confirmed(self):
        code, report, _, out = self.execute(self.base, [(self.copy_of(), checks_doc())])
        self.assertEqual((code, report["status"], report["withdrawn_blocks"], report["run_results"]["valid"]), (CMP.EXIT_OK, "complete", [], True))
        self.assertTrue(report["prr_attempts"][0]["prr_result"]["valid"] and report["prr_attempts"][0]["input_checks"]["valid"])
        self.assertIn("status complete", out)
        # a resolution agent that agrees with the run: the first agent erred, exit 0, the disagreement is still in the report
        first = mutate(self.base, "worlds.0.M_E", "1/3")
        code, report, _, _ = self.execute(self.base, [(first, checks_doc())], resolution=(self.copy_of(), checks_doc()))
        self.assertEqual((code, report["withdrawn_blocks"]), (CMP.EXIT_OK, []))
        self.assertEqual(report["computation"]["disagreements"][0]["resolution"], "first_agent_erred")

    def test_exit_1_a_confirmed_disagreement_or_a_confirmed_input_failure(self):
        first = mutate(self.base, "worlds.0.M_E", "1/3")
        code, report, _, _ = self.execute(self.base, [(first, checks_doc())], resolution=(None, None))  # an existing, empty resolution folder
        self.assertEqual((code, report["withdrawn_blocks"], report["verdict_withdrawn"]), (CMP.EXIT_WITHDRAWN, ["B7"], False))
        h1 = mutate(self.base, "h1.t_squared", "5/7")
        code, report, _, _ = self.execute(self.base, [(h1, checks_doc())], resolution=(None, None))
        self.assertEqual((code, report["verdict_withdrawn"], report["computation"]["first_confirmed_path"]), (CMP.EXIT_WITHDRAWN, True, "$.h1.t_squared"))
        fail = [("attempt_03.json", ["$.eligible: forbidden field"])]
        code, report, _, _ = self.execute(self.base, [(self.copy_of(), checks_doc())], checker=checker_doc(field_failures=fail), repeat=checker_doc(field_failures=fail))
        self.assertEqual((code, report["verdict_withdrawn"]), (CMP.EXIT_WITHDRAWN, True))
        stray = [("NOTES.md", ["outside"])]
        code, report, _, _ = self.execute(self.base, [(self.copy_of(), checks_doc())], checker=checker_doc(field_failures=stray), repeat=checker_doc(field_failures=stray))
        self.assertEqual((code, report["withdrawn_blocks"]), (CMP.EXIT_WITHDRAWN, []))  # confirmed, with an empty map entry
        code, report, _, _ = self.execute(self.base, [(self.copy_of(), checks_doc())], checker=checker_doc(bootstrap=False))
        self.assertEqual((code, report["withdrawn_blocks"]), (CMP.EXIT_WITHDRAWN, ["B5", "B7"]))  # the presence check

    def test_a_prr_result_without_input_checks_is_complete_through_the_command(self):
        first = mutate(self.base, "worlds.0.M_E", "1/3")
        for checks, record in ((None, "missing"), (b"{nope", "invalid")):
            code, report, _, _ = self.execute(self.base, [(first, checks)])
            self.assertEqual((code, report["status"], report["pending"], report["completeness"]["restart_permitted"]), (CMP.EXIT_PENDING, "pending", ["resolution_agent"], False))
            self.assertEqual(report["input_failures"]["agent_check_records"], {"prr": record, "resolution": None})
        code, report, _, _ = self.execute(self.base, [(self.copy_of(), None)])  # a clean tool report and no failure at all
        self.assertEqual((code, report["withdrawn_blocks"], report["n_confirmed"]), (CMP.EXIT_OK, [], 0))
        code, report, _, _ = self.execute(self.base, [(self.copy_of(), None)], checker=None)
        self.assertEqual((code, report["status"], report["completeness"]["restart_permitted"]), (CMP.EXIT_INCOMPLETE, "incomplete", False))

    def test_a_resolution_agent_without_input_checks_through_the_command(self):
        first = mutate(self.base, "worlds.0.M_E", "1/3")
        for doc, code_wanted, blocks in ((self.copy_of(), CMP.EXIT_OK, []), (first, CMP.EXIT_WITHDRAWN, ["B7"])):
            code, report, _, _ = self.execute(self.base, [(first, checks_doc())], resolution=(doc, None))
            self.assertEqual((code, report["withdrawn_blocks"], report["input_failures"]["agent_check_records"]["resolution"]), (code_wanted, blocks, "missing"))

    def test_an_attempt_after_a_complete_one_without_input_checks_is_refused_by_the_command(self):
        first = mutate(self.base, "worlds.0.M_E", "1/3")
        code, report, err, _ = self.execute(self.base, [(None, None), (first, None), (self.copy_of(), checks_doc())])
        self.assertEqual((code, report), (CMP.EXIT_REFUSED, None))
        self.assertIn("refused", err)
        code, report, _, _ = self.execute(self.base, [(None, None), (None, None), (first, None), (self.copy_of(), checks_doc())])  # a fourth
        self.assertEqual((code, report), (CMP.EXIT_USAGE, None))

    def test_exit_2_usage(self):
        self.assertEqual(self.execute(self.base, [])[0], CMP.EXIT_USAGE)  # no attempt
        self.assertEqual(self.execute(self.base, [(None, None)] * 4)[0], CMP.EXIT_USAGE)
        code, report, err, _ = self.execute(self.base, [(self.copy_of(), checks_doc())], resolution=(None, None), extra=["--resolution-agent", "x"])
        self.assertEqual((code, report), (CMP.EXIT_USAGE, None))  # a second --resolution-agent is an error, not a silent overwrite
        self.assertEqual(self.execute(self.base, [(self.copy_of(), checks_doc())], extra=["--input-check-repeat", "x"], checker=None)[0], CMP.EXIT_USAGE)
        self.assertEqual(self.execute(self.base, [(self.copy_of(), checks_doc())], extra=["--prr-attempt", "does-not-exist"])[0], CMP.EXIT_USAGE)

    def test_exit_3_refused_by_the_roles(self):
        first = mutate(self.base, "worlds.0.M_E", "1/3")
        code, report, err, _ = self.execute(self.base, [(first, checks_doc()), (self.copy_of(), checks_doc())])  # case A: a third agent cannot get in
        self.assertEqual((code, report), (CMP.EXIT_REFUSED, None))
        self.assertIn("refused", err)
        code, report, _, _ = self.execute(self.base, [(None, None)], resolution=(self.copy_of(), checks_doc()))
        self.assertEqual((code, report), (CMP.EXIT_REFUSED, None))
        code, report, _, _ = self.execute(self.base, [(self.copy_of(), checks_doc())], resolution=(None, None))  # no disagreement
        self.assertEqual((code, report), (CMP.EXIT_REFUSED, None))

    def test_exit_4_incomplete(self):
        code, report, _, _ = self.execute(self.base, [(mutate(self.base, "h1.p", "nan"), checks_doc())])
        self.assertEqual((code, report["status"], report["computation"]["disagreements"]), (CMP.EXIT_INCOMPLETE, "incomplete", []))
        code, report, _, _ = self.execute(self.base, [(self.copy_of(), checks_doc())], checker=None)  # no input check was made
        self.assertEqual((code, report["status"], report["input_failures"]["confirmed"]), (CMP.EXIT_INCOMPLETE, "incomplete", []))
        fail = [("attempt_03.json", ["$.eligible"])]
        code, report, _, _ = self.execute(self.base, [(None, None)], checker=checker_doc(field_failures=fail), repeat=checker_doc(field_failures=fail))
        self.assertEqual((code, report["verdict_withdrawn"]), (CMP.EXIT_INCOMPLETE, True))  # a confirmed field failure withdraws; the exit status stays 4
        code, report, _, _ = self.execute(self.base, [(mutate(self.base, "h1.p", "nan"), checks_doc()), (self.copy_of(), checks_doc())])  # the restart that completes
        self.assertEqual((code, report["prr_attempt"], report["resolution_agent"]), (CMP.EXIT_OK, 1, None))

    def test_exit_5_pending(self):
        first = mutate(self.base, "worlds.0.M_E", "1/3")
        code, report, _, out = self.execute(self.base, [(first, checks_doc())])
        self.assertEqual((code, report["status"], report["pending"], report["withdrawn_blocks"], report["computation"]["pending_blocks"]),
                         (CMP.EXIT_PENDING, "pending", ["resolution_agent"], [], ["B7"]))
        self.assertIn("status pending", out)
        fail = [("attempt_03.json", ["$.eligible"])]
        code, report, _, _ = self.execute(self.base, [(self.copy_of(), checks_doc())], checker=checker_doc(field_failures=fail))
        self.assertEqual((code, report["pending"], report["withdrawn_blocks"]), (CMP.EXIT_PENDING, ["input_check_repeat"], []))
        # the same files with an empty resolution folder: confirmed (exit 1)
        self.assertEqual(self.execute(self.base, [(first, checks_doc())], resolution=(None, None))[0], CMP.EXIT_WITHDRAWN)
        # a repeat that finds nothing: unconfirmed, nothing withdrawn, exit 0
        self.assertEqual(self.execute(self.base, [(self.copy_of(), checks_doc())], checker=checker_doc(field_failures=fail), repeat=checker_doc())[0], CMP.EXIT_OK)

    def test_a_tool_only_check_has_the_exit_status_of_the_repeat_and_no_line_of_its_own(self):
        truth = [("truth", "attempt_03.json", 3, "x")]
        code, report, _, out = self.execute(self.base, [(self.copy_of(), checks_doc())], checker=checker_doc(check_failures=truth))
        self.assertEqual((code, report["pending"]), (CMP.EXIT_PENDING, ["input_check_repeat"]))
        code, report, _, out = self.execute(self.base, [(self.copy_of(), checks_doc())], checker=checker_doc(check_failures=truth), repeat=checker_doc(check_failures=truth))
        self.assertEqual((code, report["verdict_withdrawn"]), (CMP.EXIT_WITHDRAWN, True))
        self.assertNotIn("only by the tool", out)
        code, report, _, out = self.execute(self.base, [(self.copy_of(), checks_doc())], checker=checker_doc(check_failures=truth), repeat=checker_doc())
        self.assertEqual(code, CMP.EXIT_OK)
        self.assertEqual(len(out.strip().splitlines()), 2)  # the path and the status line

    def test_no_text_describes_an_input_check_that_could_not_be_made_as_agents_that_failed(self):
        code, report, err, out = self.execute(self.base, [(self.copy_of(), checks_doc())], checker=None)
        self.assertEqual(code, CMP.EXIT_INCOMPLETE)
        self.assertNotIn("agent", (out + err).lower())
        self.assertNotIn("agents that failed", json.dumps(report))

    def test_the_report_of_a_rerun_is_the_same_file(self):
        attempts = [(mutate(self.base, "worlds.0.M_E", "1/3"), checks_doc())]
        a, b = self.execute(self.base, attempts)[1], self.execute(self.base, attempts)[1]
        self.assertEqual(CMP.report_bytes(a), CMP.report_bytes(b))

    def test_the_usage_checks_of_the_folders_and_the_reports(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            run = tmp / "RESULTS.json"
            run.write_bytes(b"{}")
            for name in ("a", "b"):
                (tmp / name).mkdir()
            rep = tmp / "r.json"
            rep.write_bytes(b"{}")

            def code(*args):
                with redirect_stderr(io.StringIO()):
                    return CMP.main(["--run", str(run), "--out", str(tmp / "out.json"), *map(str, args)])

            a, b = tmp / "a", tmp / "b"
            self.assertEqual(code("--prr-attempt", a, "--prr-attempt", a), CMP.EXIT_USAGE)  # twice as an attempt
            self.assertEqual(code("--prr-attempt", a, "--resolution-agent", a), CMP.EXIT_USAGE)  # in two roles
            self.assertEqual(code("--prr-attempt", a, "--resolution-agent", tmp / "b" / ".." / "a"), CMP.EXIT_USAGE)  # a differently written path to the same folder
            self.assertEqual(code("--prr-attempt", a, "--prr-attempt", str(a).upper() if os.name == "nt" else str(a) + os.sep), CMP.EXIT_USAGE)
            self.assertEqual(code("--prr-attempt", a, "--resolution-agent", tmp / "missing"), CMP.EXIT_USAGE)  # a mistyped folder is not an agent that gave nothing
            self.assertEqual(code("--prr-attempt", a, "--input-check-report", rep, "--input-check-repeat", rep), CMP.EXIT_USAGE)  # the same report twice
            self.assertEqual(code("--prr-attempt", a, "--input-check-repeat", rep), CMP.EXIT_USAGE)  # a repeat without a first report
            (tmp / "out.json").write_bytes(b"x")
            self.assertEqual(code("--prr-attempt", a), CMP.EXIT_USAGE)  # an existing --out
            self.assertEqual((tmp / "out.json").read_bytes(), b"x")

    def test_a_file_that_exists_but_cannot_be_read_is_a_refusal_not_an_agent_without_a_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "RESULTS.json").write_bytes(dump(self.base))
            (tmp / "a").mkdir()
            (tmp / "a" / "PRR_RESULT.json").mkdir()  # a directory where a file should be: exists, cannot be read
            with redirect_stderr(io.StringIO()) as err, redirect_stdout(io.StringIO()):
                code = CMP.main(["--run", str(tmp / "RESULTS.json"), "--prr-attempt", str(tmp / "a"), "--out", str(tmp / "out.json")])
            self.assertEqual(code, CMP.EXIT_REFUSED)
            self.assertFalse((tmp / "out.json").exists())
            self.assertIn("cannot be read", err.getvalue())

    def test_a_second_resolution_agent_and_the_removed_agent_option_are_usage_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for name in ("a", "r1", "r2"):
                (tmp / name).mkdir()
            (tmp / "RESULTS.json").write_bytes(b"{}")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(CMP.main(["--run", str(tmp / "RESULTS.json"), "--prr-attempt", str(tmp / "a"), "--resolution-agent", str(tmp / "r1"),
                                           "--resolution-agent", str(tmp / "r2"), "--out", str(tmp / "o.json")]), CMP.EXIT_USAGE)
                self.assertEqual(CMP.main(["--run", str(tmp / "RESULTS.json"), "--agent", str(tmp / "a"), "--out", str(tmp / "o.json")]), CMP.EXIT_USAGE)  # no alias
            self.assertFalse((tmp / "o.json").exists())

    def test_the_documented_texts(self):
        for text in ("0 complete, no confirmed disagreement and no confirmed input failure", "1 complete, with a confirmed disagreement or a confirmed input failure", "2 usage",
                     "3 refused", "4 incomplete; 5 pending", "--prr-attempt", "--resolution-agent", "--input-check-repeat", "pending_blocks", "tool_only", "bootstrap_presence"):
            self.assertIn(text, CMP.__doc__)
        self.assertEqual((CMP.EXIT_OK, CMP.EXIT_WITHDRAWN, CMP.EXIT_USAGE, CMP.EXIT_REFUSED, CMP.EXIT_INCOMPLETE, CMP.EXIT_PENDING), (0, 1, 2, 3, 4, 5))
        for gone in ("the author decides", "the next complete agent", "which the author may revise", "--agent DIR"):
            self.assertNotIn(gone, CMP.__doc__)


def real_check_inputs():
    spec = importlib.util.spec_from_file_location("prr_check_inputs_in_compare_test", CHECK_INPUTS)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class RealToolTests(CompareCase):
    """End to end with REAL `check_inputs.py` reports on a small folder built by `confirm.f3_inputs` from the shared fixtures."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from audit.v06.confirm import f3_inputs as F3

        cls.chk = real_check_inputs()
        fx = prr_fixtures()
        built = F3.build_inputs(fx.res[("o3", True)], fx.seeds, CRITS["o3"], True)
        cls.files = {path.split("/", 1)[1]: data for path, data in built.items()}

    def folder_report(self, files):
        """The real tool's report on a folder holding `files` with a MANIFEST.json rebuilt to list them (so that a changed file is not also a manifest failure)."""
        files = {k: v for k, v in files.items() if k != "MANIFEST.json"}
        files["MANIFEST.json"] = dump({"format": "tesaron-v0.6-prr-inputs-1", "files": {n: hashlib.sha256(d).hexdigest() for n, d in sorted(files.items())}})
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in files.items():
                (Path(tmp) / name).write_bytes(data)
            return self.chk.check_folder(tmp, n_required=2, max_attempts=64, replicates=10000)

    def docs(self, report):
        """The run's and the PRR's documents with the inputs' real manifest hash."""
        run = mutate(self.run3, "inputs_manifest_sha256", report["manifest_sha256"])
        return run, copy.deepcopy(run)

    def test_a_forbidden_field_in_one_attempt_file_found_by_two_real_reports_is_confirmed(self):
        files = dict(self.files)
        doc = json.loads(files["attempt_03.json"].decode("utf-8"))
        doc["eligible"] = True
        files["attempt_03.json"] = dump(doc)
        first, repeat = self.folder_report(files), self.folder_report(files)
        self.assertEqual(first, repeat)  # the same rule, the same inputs
        self.assertFalse(next(f for f in first["fields"] if f["file"] == "attempt_03.json")["passed"])
        run, prr = self.docs(first)
        report = self.report(run, [(prr, checks_doc())], checker=first, repeat=repeat)
        self.assertEqual({f["file"]: f["state"] for f in report["input_failures"]["field_failures"]}, {"attempt_03.json": "confirmed"})
        self.assertEqual((report["status"], report["verdict_withdrawn"], report["withdrawn_blocks"]), ("complete", True, sorted(ALL)))
        self.assertEqual(self.boot(report)["status"], "agrees")  # BOOTSTRAP.json is in the folder and two worlds are selected
        # the first report alone: pending
        alone = self.report(run, [(prr, checks_doc())], checker=first)
        self.assertEqual((alone["status"], alone["pending"], alone["withdrawn_blocks"]), ("pending", ["input_check_repeat"], []))
        # a clean folder: no failure at all
        clean = self.folder_report(self.files)
        run, prr = self.docs(clean)
        self.assertEqual(self.report(run, [(prr, checks_doc())], checker=clean, repeat=clean)["status"], "complete")

    def boot(self, report):
        return report["input_failures"]["bootstrap_presence"]

    def test_the_fields_entry_is_a_faithful_presence_signal_also_when_the_file_is_not_json(self):
        entries = lambda r: [f for f in r["fields"] if f["file"] == "BOOTSTRAP.json"]
        with_file = self.folder_report(self.files)
        self.assertEqual(len(entries(with_file)), 1)
        self.assertTrue(entries(with_file)[0]["passed"])
        without = {k: v for k, v in self.files.items() if k != "BOOTSTRAP.json"}
        self.assertEqual(entries(self.folder_report(without)), [])
        not_json = dict(self.files, **{"BOOTSTRAP.json": b"{not json"})
        broken = self.folder_report(not_json)
        self.assertEqual(len(entries(broken)), 1)
        self.assertFalse(entries(broken)[0]["passed"])
        # through the comparison: absent though needed is a failure; a broken file is present (its form is a field failure, not an absent file)
        report_without = self.folder_report(without)
        run, prr = self.docs(report_without)
        absent = self.report(run, [(prr, checks_doc())], checker=report_without)
        self.assertEqual((self.boot(absent)["status"], absent["withdrawn_blocks"]), ("failure", ["B5", "B7"]))
        run, prr = self.docs(broken)
        present = self.report(run, [(prr, checks_doc())], checker=broken)
        self.assertEqual((self.boot(present)["present"], self.boot(present)["status"]), (True, "agrees"))


class ValidationTests(CompareCase):
    def test_run_results_are_validated_and_the_comparison_still_runs(self):
        bad_run = copy.deepcopy(self.run3)
        bad_run["worlds"][0]["M_L"] = "1/0"
        report = self.report(bad_run, [(copy.deepcopy(self.run3), checks_doc())], resolution=(None, None))
        self.assertFalse(report["run_results"]["valid"])
        self.assertGreater(report["run_results"]["schema_errors"]["count"], 0)
        self.assertEqual(self.paths(report), ["$.worlds[0].M_L"])  # a violation on the run's side shows up as a field disagreement
        self.assertEqual(report["computation"]["disagreements"][0]["class"], "H1")
        self.assertTrue(self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc())])["run_results"]["valid"])

    def test_no_network_a_remote_ref_fails_without_fetching(self):
        schema = {"definitions": {"x": {"$ref": "http://127.0.0.1:9/never.json"}, "y": {"type": "object"}}}
        with mock.patch.object(urllib.request, "urlopen", side_effect=AssertionError("fetched")), \
                mock.patch.object(socket, "create_connection", side_effect=AssertionError("connected")), \
                mock.patch.object(socket.socket, "connect", side_effect=AssertionError("connected")):
            result = CMP.validate_document(schema, "x", {})
            self.assertFalse(result["valid"])
            self.assertEqual(result["errors"][0]["path"], "$")
            self.assertTrue(CMP.validate_document(schema, "y", {})["valid"])
            self.assertFalse(CMP.validate_document(schema, "y", [])["valid"])

    def test_validation_and_comparison_are_separate_steps(self):
        # compare_docs knows nothing of the schema: two documents that are both schema-invalid still compare field by field
        self.assertEqual([d["tokens"] for d in CMP.compare_docs({"a": 1, "b": [1, 2]}, {"a": 2, "b": [1, 2, 3]})], [("a",), ("b",)])
        self.assertEqual(CMP.compare_docs({"a": [1]}, {"a": [1]}), [])

    def test_the_schema_errors_of_an_output_are_capped_and_sorted(self):
        report = self.report(self.run3, [(b'{"format": 1}', checks_doc())])
        errors = report["prr_attempts"][0]["prr_result"]["schema_errors"]
        self.assertTrue(errors["count"] >= 1 and len(errors["errors"]) <= CMP.MAX_ERRORS)


class EnvironmentTests(unittest.TestCase):
    def good_lock(self):
        return LOCK.read_text(encoding="utf-8")

    def test_the_lock_names_the_five_distributions_with_hashes(self):
        lock = CMP.parse_lock(self.good_lock())
        self.assertEqual(sorted(lock), sorted(CMP.LOCKED))
        self.assertEqual({k: v[0] for k, v in lock.items()}, {"jsonschema": "4.26.0", "attrs": "25.4.0", "jsonschema-specifications": "2025.9.1",
                                                              "referencing": "0.37.0", "rpds-py": "0.30.0"})
        self.assertTrue(all(len(h) == 1 for _, h in lock.values()))

    def test_the_installed_distributions_and_the_schema_pass_the_start(self):
        self.assertEqual(CMP.check_environment(self.good_lock(), SCHEMA_PATH.read_bytes()), [])
        self.assertEqual(hashlib.sha256(SCHEMA_PATH.read_bytes()).hexdigest(), CMP.SCHEMA_SHA256)

    def test_a_locked_version_that_differs_from_the_installed_one_is_refused(self):
        wrong = self.good_lock().replace("jsonschema==4.26.0", "jsonschema==4.25.0")
        problems = CMP.check_environment(wrong, SCHEMA_PATH.read_bytes())
        self.assertTrue(any("jsonschema: installed 4.26.0, locked 4.25.0" in p for p in problems), problems)
        problems = CMP.check_environment(self.good_lock().replace("referencing==0.37.0", "referencing==0.36.9"), SCHEMA_PATH.read_bytes())
        self.assertTrue(problems)

    def test_a_malformed_or_incomplete_lock_is_refused(self):
        self.assertTrue(CMP.check_environment("jsonschema==4.26.0\n", SCHEMA_PATH.read_bytes()))  # no hash
        lines = [l for l in self.good_lock().splitlines() if not l.startswith("attrs")]
        self.assertTrue(CMP.check_environment("\n".join(lines), SCHEMA_PATH.read_bytes()))  # one distribution missing
        self.assertTrue(CMP.check_environment(self.good_lock() + "typing-extensions==4.15.0 --hash=sha256:" + "0" * 64 + "\n", SCHEMA_PATH.read_bytes()))
        self.assertTrue(CMP.check_environment(self.good_lock() + "jsonschema==4.26.0 --hash=sha256:" + "0" * 64 + "\n", SCHEMA_PATH.read_bytes()))  # a repeat

    def test_the_schema_hash_pin(self):
        problems = CMP.check_environment(self.good_lock(), SCHEMA_PATH.read_bytes() + b" ")
        self.assertEqual(len(problems), 1)
        self.assertIn("pinned", problems[0])

    def test_an_installed_file_that_differs_from_its_record_is_refused(self):
        real = __import__("importlib.metadata", fromlist=["distribution"]).distribution

        class Fake:
            def __init__(self, dist):
                self._d = dist
                self.version = dist.version

            def read_text(self, name):
                return self._d.read_text(name)

            def locate_file(self, path):
                return self._d.locate_file(path)

        class Tampered(Fake):
            def read_text(self, name):
                text = super().read_text(name)
                if name != "RECORD":
                    return text
                first = next(l for l in text.splitlines() if ",sha256=" in l and l.endswith(tuple("0123456789")))
                path, spec, size = first.rsplit(",", 2)
                return text.replace(first, f"{path},sha256={'A' * 43},{size}")

        problems = CMP.check_environment(self.good_lock(), SCHEMA_PATH.read_bytes(), lambda n: Tampered(real(n)) if n == "attrs" else Fake(real(n)))
        self.assertTrue(any(p.startswith("attrs: installed file") and "RECORD" in p for p in problems), problems)
        self.assertEqual(CMP.check_environment(self.good_lock(), SCHEMA_PATH.read_bytes(), lambda n: Fake(real(n))), [])

        def missing(name):
            raise __import__("importlib.metadata", fromlist=["PackageNotFoundError"]).PackageNotFoundError(name)

        self.assertTrue(any("not installed" in p for p in CMP.check_environment(self.good_lock(), SCHEMA_PATH.read_bytes(), missing)))

    def test_the_command_refuses_before_reading_anything(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            lock = tmp / "bad.lock"
            lock.write_text(self.good_lock().replace("attrs==25.4.0", "attrs==25.3.0"), encoding="utf-8")
            agent = tmp / "agent"
            agent.mkdir()
            with redirect_stderr(io.StringIO()) as err:
                code = CMP.main(["--run", str(tmp / "RESULTS.json"), "--prr-attempt", str(agent), "--lock", str(lock), "--out", str(tmp / "out.json")])
            self.assertEqual(code, CMP.EXIT_REFUSED)
            self.assertIn("attrs", err.getvalue())
            self.assertFalse((tmp / "out.json").exists())  # nothing was compared
            schema = tmp / "schema.json"
            schema.write_bytes(SCHEMA_PATH.read_bytes().replace(b"Tesaron", b"Tesaroo", 1))
            with redirect_stderr(io.StringIO()):
                code = CMP.main(["--run", str(tmp / "RESULTS.json"), "--prr-attempt", str(agent), "--schema", str(schema), "--out", str(tmp / "out.json")])
            self.assertEqual(code, CMP.EXIT_REFUSED)
            self.assertFalse((tmp / "out.json").exists())

    def test_the_command_with_incomplete_agents_is_deterministic_and_exits_4(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            run = tmp / "RESULTS.json"
            run.write_bytes(b'{"format": "x"}')
            agent = tmp / "agent"
            agent.mkdir()
            (agent / "PRR_RESULT.json").write_bytes(b'{"format": "x"}')
            outs = []
            for k in range(2):
                out = tmp / f"out{k}.json"
                with redirect_stdout(io.StringIO()):
                    code = CMP.main(["--run", str(run), "--prr-attempt", str(agent), "--out", str(out)])
                self.assertEqual(code, CMP.EXIT_INCOMPLETE)
                outs.append(out.read_bytes())
            self.assertEqual(outs[0], outs[1])
            report = json.loads(outs[0].decode("utf-8"))
            self.assertEqual((report["status"], report["schema_sha256"]), ("incomplete", CMP.SCHEMA_SHA256))
            with redirect_stderr(io.StringIO()):
                self.assertEqual(CMP.main(["--run", str(run), "--prr-attempt", str(agent), "--out", str(tmp / "out0.json")]), CMP.EXIT_USAGE)  # never overwritten


class ImportBoundaryTests(unittest.TestCase):
    def test_compare_imports_the_standard_library_and_the_locked_validator_only(self):
        tree = ast.parse(COMPARE.read_text(encoding="utf-8"))
        modules = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                self.assertEqual(node.level, 0)
                modules.add((node.module or "").split(".")[0])
        allowed = set(sys.stdlib_module_names) | {"__future__", "jsonschema", "referencing"}
        self.assertTrue(modules <= allowed, modules - allowed)
        self.assertFalse({"audit", "tesaron", "numpy"} & modules)
        self.assertTrue({"jsonschema", "referencing"} <= modules)

    def test_the_validator_is_imported_only_after_the_start_checks(self):
        source = COMPARE.read_text(encoding="utf-8")
        head = source.split("def validate_document")[0]
        self.assertNotIn("\nimport jsonschema", head)
        self.assertNotIn("\nfrom jsonschema", head)


if __name__ == "__main__":
    unittest.main()
