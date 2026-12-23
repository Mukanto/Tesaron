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
import random
import re
import socket
import sys
import tempfile
import unittest
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from fractions import Fraction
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


def sha_of(data) -> str:
    return hashlib.sha256(data or b"").hexdigest()


ATTEMPT_CHECKS = ("split_permutation", "reports", "truth", "rules", "sources")
COVERED = range(30)  # the attempts that the hand-made records cover: those of the fixtures (0 to 4) and of the full-size documents (0 to 29)


def check_list(failed=()) -> list:
    """A complete list of checks: one passed entry per (check, attempt) pair, and for a pair of `failed` [(check, file, attempt, reason)] its failed entries
    instead."""
    bad = {(c, a) for c, _, a, _ in failed}
    pairs = [(c, None) for c in ("manifest", "attempt_files", "bootstrap")] + [(c, a) for a in COVERED for c in ATTEMPT_CHECKS]
    checks = [{"check": c, "file": None, "attempt": a, "passed": True, "reason": None} for c, a in pairs if (c, a) not in bad]
    return checks + [{"check": c, "file": f, "attempt": a, "passed": False, "reason": r} for c, f, a, r in failed]


def checks_doc(failed=(), manifest=MANIFEST_SHA) -> dict:
    """A valid and complete INPUT_CHECKS.json about the fixtures' inputs: `failed` is a list of (check, file, attempt, reason)."""
    return {"format": "tesaron-v0.6-prr-input-checks-1", "manifest_sha256": manifest, "checks": check_list(failed)}


def checker_doc(manifest=MSHA, bootstrap=True, field_failures=(), check_failures=(), extra_fields=()) -> dict:
    """A complete report in the form of `check_inputs.py`: one `fields` entry per file (BOOTSTRAP.json only if `bootstrap`), `field_failures` = [(file,
    problems)]
    with `passed: false`, `check_failures` = [(check, file, attempt, reason)]."""
    failing = dict(field_failures)
    names = ["MANIFEST.json", "RUN.json"] + [f"attempt_{a:02d}.json" for a in COVERED] + (["BOOTSTRAP.json"] if bootstrap else []) + list(extra_fields)
    fields = [{"file": f, "passed": f not in failing, "problems": failing.get(f, [])} for f in names]
    fields += [{"file": f, "passed": False, "problems": p} for f, p in failing.items() if f not in names]
    return {"format": CMP.CHECKER_FORMAT, "manifest_sha256": manifest, "bootstrap_present": bootstrap, "checks": check_list(check_failures), "fields": fields}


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
        data = enc(run)
        return CMP.run_comparison(schema, data, [(enc(a), enc(b)) for a, b in attempts], res, enc(checker), enc(repeat), run_sha256=sha_of(data))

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
        report = self.case("h1.mean", "1/3", ["V", "B4", "B5"], "H1")
        self.assertTrue(report["computation"]["verdict_withdrawn"])
        self.assertEqual(report["withdrawn_blocks"], ["B4", "B5", "V"])
        self.assertEqual(report["computation"]["first_confirmed_paths"], {"V": "$.h1.mean", "B4": "$.h1.mean", "B5": "$.h1.mean"})
        self.case("h1.t", "1.5", ["V", "B4"], "H1")
        self.case("h1.reject", False, ["V", "B5"], "H1")
        self.case("h1.degenerate", True, ["V", "B4", "B5"], "H1")
        self.case("worlds.0.M_L", "1/3", ["V", "B4", "B5", "B6", "B7"], "H1")
        self.case("worlds.0.folds.1.macro_L", "1/3", ["V", "B4", "B5", "B6", "B7"], "H1")
        self.case("worlds.0.folds.1.auc_L.OR.wins", 10 ** 6, ["V", "B3", "B4", "B5", "B6", "B7"], "H1")
        self.case("worlds.0.folds.1.s12.sources.s0.degree", "0.123456789", ["V", "B3", "B4", "B5", "B6", "B7", "C"], "H1")
        self.case("mirror.status", "FAIL", ["V", "B4"], "H1")
        self.case("selection.n_eligible", 9, ALL, "H1")
        self.case("outcome", "not_supported", ["V"], "H1")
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
        of = lambda tokens: CMP.schema_blocks(schema, tokens, "supported")
        self.assertEqual(of(["worlds", 3, "folds", 2, "S", "matching", 0, 1]), ["B6", "B7"])  # through items, a $ref and a oneOf
        self.assertEqual(of(["attempts", 1, "folds", 0, "claims", "POS r0(e1,e2)", "group"]), ["V", "B3", "B4", "B5", "B6", "B7", "C", "O2"])
        self.assertEqual(of(["h1", "variance"]), ["V", "B4", "B5"])  # no own annotation: the nearest annotated ancestor
        self.assertEqual(of(["bootstrap", "unknown_field"]), ["B5"])  # an extra field takes its ancestor's blocks
        self.assertEqual(of([]), [])
        for function, parameter in ((CMP.schema_blocks, "outcome"), (CMP.classify, "outcome")):
            self.assertIs(inspect.signature(function).parameters[parameter].default, inspect.Parameter.empty)  # required, no default

    def test_a_non_h1_confirmed_disagreement_with_the_verdict_assertion(self):
        """The union of a descriptive field's blocks never contains V; a mix of the two keeps V because of the H1 field."""
        run = self.run3
        prr = mutate(mutate(run, "worlds.0.M_E", "1/3"), "h1.mean", "1/3")
        report = self.one(run, prr)
        self.assertEqual(report["computation"]["withdrawn_blocks"], ["B4", "B5", "B7", "V"])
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
        found = CMP.classify(self.schema3, CMP.compare_docs(run, prr), run["outcome"])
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
        self.assertEqual([(d["path"], d["kind"]) for d in CMP.classify(self.schema3, CMP.compare_docs(run, deep), run["outcome"])],
                         [("$.worlds[1].folds[2].E.macro", "missing_in_prr")])
        # a document that does not validate is never compared as an agent's result (it is an incomplete agent), but the comparison step itself is schema-free
        self.assertEqual(self.report(run, [(prr, checks_doc())])["status"], "incomplete")

    def test_a_run_file_that_is_a_different_type_at_the_root_is_refused(self):
        with self.assertRaises(CMP.RunRefused):
            self.report({}, [(self.run3, checks_doc())], resolution=(None, None))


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
        self.assertEqual((confirmed["verdict_withdrawn"], confirmed["withdrawn_blocks"]), (True, ["B4", "B5", "V"]))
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
        self.assertEqual(report["computation"]["first_confirmed_paths"], {"B7": "$.worlds[1].M_E"})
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
        found = CMP.classify(self.schema3, CMP.compare_docs(run, first), run["outcome"])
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
        self.assertEqual(a, (json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=True, allow_nan=False) + "\n").encode("ascii"))
        self.assertEqual(list(doc), sorted(doc))
        self.assertEqual(doc["format"], "tesaron-v0.6-prr-compare-4")
        for gone in ("agents", "prr_agent", "second_agent", "second_agent_needed", "first_confirmed_path"):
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
        self.assertEqual(self.states(both_null), {})  # a first report that does not count gives no failure
        self.assertIn("no manifest_sha256", both_null["checker_reports"]["first"]["reason"])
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
        changed = mutate(self.run3, "selection.selected", [0])  # only the run's selection differs from the PRR's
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

    def test_only_the_runs_hash_ties_a_report_to_the_inputs(self):
        first = mutate(self.run3, "worlds.0.M_E", "1/3")
        resolution = mutate(self.run3, "inputs_manifest_sha256", "3" * 64)
        report = self.report(self.run3, [(first, checks_doc())], resolution=(resolution, checks_doc()), checker=checker_doc(manifest="3" * 64, bootstrap=False))
        self.assertEqual(self.boot(report)["status"], "undetermined")  # the resolution agent's own hash does not make the report count
        self.assertEqual((report["status"], report["withdrawn_blocks"]), ("incomplete", []))
        # the report of the run's inputs, a PRR about other inputs: the resolution agent ties the report to the run's inputs
        prr = mutate(first, "inputs_manifest_sha256", "3" * 64)
        tied = self.report(self.run3, [(prr, checks_doc(manifest="3" * 64))], resolution=(copy.deepcopy(self.run3), checks_doc()),
                checker=checker_doc(bootstrap=False))
        self.assertEqual((self.boot(tied)["status"], tied["status"]), ("failure", "complete"))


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
            data = run_doc if isinstance(run_doc, bytes) else dump(run_doc)
            (tmp / "RESULTS.json").write_bytes(data)
            args = ["--run", str(tmp / "RESULTS.json"), "--run-sha256", sha_of(data), "--out", str(tmp / "report.json")]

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
        self.assertEqual((code, report["verdict_withdrawn"], report["computation"]["first_confirmed_paths"]["V"]), (CMP.EXIT_WITHDRAWN, True, "$.h1.t_squared"))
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

    def test_exit_3_a_run_file_that_is_not_the_runs_result(self):
        other = mutate(self.base, "worlds.0.M_E", "1/3")
        cases = {"another hash": (self.base, ["--run-sha256", "0" * 64]), "the agent's own result": (other, ["--run-sha256", sha_of(dump(self.base))]),
                 "an empty list": ([], []), "not JSON": (b"{nope", []), "a schema error": (mutate(self.base, "h1.p", "nan"), []),
                 "a form error": (mutate(self.base, "h1.p", "0.500"), []), "no file": (self.base, ["--run", "does-not-exist.json"])}
        for name, (run, extra) in cases.items():
            code, report, err, out = self.execute(run, [(self.copy_of(), checks_doc())], extra=extra)
            self.assertEqual((code, report, out, len(err.strip().splitlines())), (CMP.EXIT_REFUSED, None, "", 1), name)
            self.assertIn("refused", err, name)

    def test_exit_2_a_malformed_or_missing_run_hash(self):
        for bad in ("0" * 63, "0" * 65, "A" * 64, "g" * 64, "0" * 64 + "\n", ""):
            code, report, err, _ = self.execute(self.base, [(self.copy_of(), checks_doc())], extra=["--run-sha256", bad])
            self.assertEqual((code, report), (CMP.EXIT_USAGE, None), repr(bad))
            self.assertIn("--run-sha256", err)
        with tempfile.TemporaryDirectory() as tmp:
            with redirect_stderr(io.StringIO()):
                self.assertEqual(CMP.main(["--run", "x", "--prr-attempt", tmp, "--out", str(Path(tmp) / "o.json")]), CMP.EXIT_USAGE)

    def test_the_report_records_the_lock_and_the_run_hashes(self):
        report = self.execute(self.base, [(self.copy_of(), checks_doc())])[1]
        self.assertEqual(report["lock_sha256"], hashlib.sha256(LOCK.read_bytes()).hexdigest())
        self.assertEqual(report["run_results"]["expected_sha256"], sha_of(dump(self.base)))

    def test_exit_5_an_objection_and_a_contradiction(self):
        erred = mutate(self.base, "worlds.0.M_E", "1/3")
        code, report, _, _ = self.execute(self.base, [(erred, checks_doc())], resolution=(mutate(self.base, "h1.mean", "1/3"), checks_doc()))
        self.assertEqual((code, report["pending"], report["withdrawn_blocks"]), (CMP.EXIT_PENDING, ["objection"], []))
        contradiction = mutate(self.base, "selection.stop_rule_holds", False)
        code, report, _, _ = self.execute(contradiction, [(contradiction, checks_doc())])
        self.assertEqual((code, report["pending"], report["withdrawn_blocks"]), (CMP.EXIT_PENDING, ["run_consistency"], []))

    def test_a_character_that_utf_8_cannot_carry_still_gives_a_report(self):
        for text in ("\ud800", "d\u00fcnya"):
            prr = mutate(self.base, "worlds.0.folds.0.s12.implicated", [text])
            code, report, _, _ = self.execute(self.base, [(prr, checks_doc())])
            self.assertEqual((code, report["status"]), (CMP.EXIT_PENDING, "pending"), ascii(text))
            self.assertIn(text, [d["prr"] for d in report["computation"]["disagreements"]], ascii(text))
            self.assertTrue(CMP.report_bytes(report).isascii())

    def test_no_empty_report_remains_if_the_bytes_cannot_be_made(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "RESULTS.json").write_bytes(dump(self.base))
            (tmp / "a").mkdir()
            out = tmp / "out.json"
            with mock.patch.object(CMP, "report_bytes", side_effect=ValueError("boom")), self.assertRaises(ValueError):
                CMP.main(["--run", str(tmp / "RESULTS.json"), "--run-sha256", sha_of(dump(self.base)), "--prr-attempt", str(tmp / "a"), "--out", str(out)])
            self.assertFalse(out.exists())

    def test_a_printed_line_does_not_fail_on_a_character_the_console_cannot_show(self):
        def narrow():
            return io.TextIOWrapper(io.BytesIO(), encoding="ascii", errors="strict")

        def text(stream):
            stream.flush()
            return stream.buffer.getvalue().decode("ascii")

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp) / "d\u00fcnya"
            tmp.mkdir()
            (tmp / "RESULTS.json").write_bytes(dump(self.base))
            (tmp / "a").mkdir()
            head = ["--run", str(tmp / "RESULTS.json"), "--run-sha256", sha_of(dump(self.base)), "--prr-attempt"]
            out, err = narrow(), narrow()
            with redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(CMP.main([*head, str(tmp / "a"), "--out", str(tmp / "out.json")]), CMP.EXIT_INCOMPLETE)  # the status lines
                self.assertEqual(CMP.main([*head, str(tmp / "no\u00fc"), "--out", str(tmp / "o.json")]), CMP.EXIT_USAGE)  # a refusal that names a path
            self.assertIn("d\\xfcnya", text(out))
            self.assertIn("no\\xfc", text(err))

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
                    return CMP.main(["--run", str(run), "--run-sha256", sha_of(b"{}"), "--out", str(tmp / "out.json"), *map(str, args)])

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
                code = CMP.main(["--run", str(tmp / "RESULTS.json"), "--run-sha256", sha_of(dump(self.base)), "--prr-attempt", str(tmp / "a"),
                                 "--out", str(tmp / "out.json")])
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
                head = ["--run", str(tmp / "RESULTS.json"), "--run-sha256", sha_of(b"{}")]
                self.assertEqual(CMP.main([*head, "--prr-attempt", str(tmp / "a"), "--resolution-agent", str(tmp / "r1"),
                                           "--resolution-agent", str(tmp / "r2"), "--out", str(tmp / "o.json")]), CMP.EXIT_USAGE)
                self.assertEqual(CMP.main([*head, "--agent", str(tmp / "a"), "--out", str(tmp / "o.json")]), CMP.EXIT_USAGE)  # no alias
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
            return self.chk.check_folder(tmp, n_required=2, max_attempts=64, replicates=10000, t_crit=float.hex(CRITS["o3"]))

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

    def test_an_attempt_file_that_cannot_be_read_is_derived_from_a_report_that_counts(self):
        for name, data in (("not JSON", b"{nope"), ("not an object", b"[]"), ("an unknown status", dump({"attempt": 3, "stage_status": "vaild"}))):
            found = self.folder_report(dict(self.files, **{"attempt_03.json": data}))
            run, prr = self.docs(found)
            report = self.report(run, [(prr, checks_doc(manifest=found["manifest_sha256"]))], checker=found, repeat=found)
            self.assertEqual((report["checker_reports"]["first"]["counts"], report["status"], report["verdict_withdrawn"]), (True, "complete", True), name)
            self.assertEqual(sorted(t["check"] for t in report["input_failures"]["tool_only"] if t["state"] == "confirmed" and t["file"] == "attempt_03.json"),
                             sorted(ATTEMPT_CHECKS), name)

    def boot(self, report):
        return report["input_failures"]["bootstrap_presence"]

    def test_a_listed_attempt_file_that_is_absent_gives_a_report_that_counts_and_two_confirm_the_failure(self):
        for k, others in ((2, [("attempt_files", "attempt_NN.json")]), (4, [])):  # one in the middle (a gap), the last one (no gap)
            name = f"attempt_{k:02d}.json"
            with tempfile.TemporaryDirectory() as tmp:
                for file, data in self.files.items():  # the manifest of `build_inputs` lists every file
                    if file != name:
                        (Path(tmp) / file).write_bytes(data)
                found = self.chk.check_folder(tmp, n_required=2, max_attempts=64, replicates=10000, t_crit=float.hex(CRITS["o3"]))
            run, prr = self.docs(found)
            self.assertIn(run["attempts"][k]["status"], ("eligible", "ineligible"))
            report = self.report(run, [(prr, checks_doc(manifest=found["manifest_sha256"]))], checker=found, repeat=found)
            self.assertEqual((report["checker_reports"]["first"]["counts"], report["checker_reports"]["repeat"]["counts"], report["status"]),
                             (True, True, "complete"), name)
            confirmed = sorted((t["check"], t["file"]) for t in report["input_failures"]["tool_only"] if t["state"] == "confirmed")
            self.assertEqual(confirmed, sorted([("manifest", name), *others, *((check, name) for check in ATTEMPT_CHECKS)]), name)
            self.assertEqual({f["file"]: f["state"] for f in report["input_failures"]["field_failures"]}, {name: "confirmed"})
            self.assertEqual((report["verdict_withdrawn"], report["withdrawn_blocks"]), (True, sorted(ALL)))
            alone = self.report(run, [(prr, checks_doc(manifest=found["manifest_sha256"]))], checker=found)
            self.assertEqual((alone["checker_reports"]["first"]["counts"], alone["status"], alone["withdrawn_blocks"]), (True, "pending", []), name)

    def test_the_fields_entry_is_a_faithful_presence_signal_also_when_the_file_is_not_json(self):
        entries = lambda r: [f for f in r["fields"] if f["file"] == "BOOTSTRAP.json"]
        with_file = self.folder_report(self.files)
        self.assertEqual(len(entries(with_file)), 1)
        self.assertTrue(entries(with_file)[0]["passed"])
        without = {k: v for k, v in self.files.items() if k != "BOOTSTRAP.json"}
        self.assertEqual(entries(self.folder_report(without)), [])
        self.assertEqual((with_file["bootstrap_present"], self.folder_report(without)["bootstrap_present"]), (True, False))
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
    def test_run_results_are_validated_and_an_invalid_file_is_refused(self):
        bad_run = copy.deepcopy(self.run3)
        bad_run["worlds"][0]["M_L"] = "1/0"
        with self.assertRaises(CMP.RunRefused):
            self.report(bad_run, [(copy.deepcopy(self.run3), checks_doc())], resolution=(None, None))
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
            head = ["--run", str(tmp / "RESULTS.json"), "--run-sha256", "0" * 64]
            with redirect_stderr(io.StringIO()) as err:
                code = CMP.main([*head, "--prr-attempt", str(agent), "--lock", str(lock), "--out", str(tmp / "out.json")])
            self.assertEqual(code, CMP.EXIT_REFUSED)
            self.assertIn("attrs", err.getvalue())
            self.assertFalse((tmp / "out.json").exists())  # nothing was compared
            schema = tmp / "schema.json"
            schema.write_bytes(SCHEMA_PATH.read_bytes().replace(b"Tesaron", b"Tesaroo", 1))
            with redirect_stderr(io.StringIO()):
                code = CMP.main([*head, "--prr-attempt", str(agent), "--schema", str(schema), "--out", str(tmp / "out.json")])
            self.assertEqual(code, CMP.EXIT_REFUSED)
            self.assertFalse((tmp / "out.json").exists())

    def test_the_command_with_incomplete_agents_is_deterministic_and_exits_4(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            from audit.v06.confirm import h1 as H1
            from audit.v06.confirm import results as RES

            run = tmp / "RESULTS.json"
            run.write_bytes(dump(RES.build_results(full_size_fixtures().res[("o4", True)], H1.T_CRIT_29, MSHA)))  # the run's file must be a result document
            head = ["--run", str(run), "--run-sha256", sha_of(run.read_bytes())]
            agent = tmp / "agent"
            agent.mkdir()
            (agent / "PRR_RESULT.json").write_bytes(b'{"format": "x"}')
            outs = []
            for k in range(2):
                out = tmp / f"out{k}.json"
                with redirect_stdout(io.StringIO()):
                    code = CMP.main([*head, "--prr-attempt", str(agent), "--out", str(out)])
                self.assertEqual(code, CMP.EXIT_INCOMPLETE)
                outs.append(out.read_bytes())
            self.assertEqual(outs[0], outs[1])
            report = json.loads(outs[0].decode("utf-8"))
            self.assertEqual((report["status"], report["schema_sha256"]), ("incomplete", CMP.SCHEMA_SHA256))
            with redirect_stderr(io.StringIO()):
                self.assertEqual(CMP.main([*head, "--prr-attempt", str(agent), "--out", str(tmp / "out0.json")]), CMP.EXIT_USAGE)  # never overwritten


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


class RunFileTests(CompareCase):
    """The repair round: the run's file is the one the run manifest names and a valid result document, or there is no comparison."""

    def bad_files(self):
        """{name: (the run's bytes, the given SHA-256 or None for the bytes' own, a word of the reason)}."""
        other = dump(mutate(self.run3, "worlds.0.M_E", "1/3"))
        return {"missing": (None, "0" * 64, "missing"), "another hash": (dump(self.run3), "0" * 64, "SHA-256"),
                "the agent's own result with the run's hash": (other, sha_of(dump(self.run3)), "SHA-256"), "an empty list": (b"[]", None, "does not validate"),
                "not JSON": (b"{nope", None, "not JSON"), "a schema error": (dump(mutate(self.run3, "worlds.0.M_L", "1/0")), None, "does not validate"),
                "a form error": (dump(mutate(self.run3, "worlds.0.M_L", "2/4")), None, "does not validate")}

    def test_every_other_run_file_is_refused_and_no_report_is_made(self):
        for name, (data, sha, word) in self.bad_files().items():
            with self.assertRaises(CMP.RunRefused, msg=name) as caught:
                CMP.run_comparison(self.schema3, data, [(dump(self.run3), dump(checks_doc()))], run_sha256=sha or sha_of(data))
            self.assertIn(word, str(caught.exception), name)
        self.assertTrue(issubclass(CMP.RunRefused, ValueError))
        with self.assertRaises(TypeError):  # the hash is a required keyword
            CMP.run_comparison(self.schema3, dump(self.run3), [(None, None)])

    def test_the_report_names_the_expected_hash_and_the_lock_hash(self):
        data = dump(self.run3)
        report = CMP.run_comparison(self.schema3, data, [(data, None)], run_sha256=sha_of(data), lock_sha256="5" * 64)
        self.assertEqual((report["run_results"]["expected_sha256"], report["run_results"]["sha256"], report["lock_sha256"]),
                (sha_of(data), sha_of(data), "5" * 64))


class FormTests(CompareCase):
    """The repair round: an agent's value in another form than the fixed one does not validate; it is never a disagreement."""

    BAD = (("worlds.0.M_L", "2/4"), ("worlds.0.M_L", "0/5"), ("h1.mean", "1/2\n"), ("h1.variance", "3/6"), ("h1.p", "0.500"), ("h1.p", "1.0000000000000001"),
           ("h1.p", "1e-9999"), ("h1.t", "1.50"), ("worlds.0.folds.0.E.c", "0.50"), ("components.OR.sd", "0.50"), ("bootstrap.lower_bound", "2/6"),
           ("h2.intervals.H2.0", "4/8"), ("worlds.1.folds.2.S.matching", None), ("selection.n_attempts", 5.0), ("worlds.0.attempt", 3.0),
           ("worlds.0.folds.1.auc_L.OC.wins", 30.0), ("h1.df", 1.0))

    def test_an_error_of_form_makes_the_agent_incomplete_and_the_run_refused(self):
        for path, value in self.BAD:
            if value is None:
                continue
            bad = mutate(self.run3, path, value)
            report = self.report(self.run3, [(bad, checks_doc())])
            record = report["prr_attempts"][0]["prr_result"]
            self.assertEqual((report["status"], report["prr_attempt"], report["computation"]["disagreements"], record["valid"]),
                    ("incomplete", None, [], False), (path, value))
            self.assertTrue(record["schema_errors"]["count"] >= 1, path)
            for error in record["schema_errors"]["errors"]:
                self.assertEqual(sorted(error), ["message", "path"])
            with self.assertRaises(CMP.RunRefused, msg=path):
                self.report(bad, [(self.run3, checks_doc())])

    def test_the_path_of_a_form_error(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        bad = mutate(self.run3, "worlds.0.folds.1.macro_L", "2/4")
        self.assertEqual([e["path"] for e in CMP.form_errors(schema, "prr_result_file", bad)], ["$.worlds[0].folds[1].macro_L"])
        deep = mutate(self.run3, "attempts.3.folds.0.fold", 0.0)
        self.assertEqual([e["path"] for e in CMP.form_errors(schema, "prr_result_file", deep)], ["$.attempts[3].folds[0].fold"])
        self.assertEqual(CMP.form_errors(schema, "prr_result_file", self.run3), [])

    def test_every_fixture_document_is_free_of_form_errors(self):
        for doc in (self.run2, self.run3, results_doc("o3", False), results_doc("o4", True), results_doc("o2", False)):
            self.assertEqual(CMP.form_errors(self.schema3, "prr_result_file", doc), [])

    def test_p_outside_0_to_1_and_an_infinite_t_are_no_errors_of_form(self):
        for path, value in (("h1.p", "1.5"), ("h1.t", "inf"), ("h1.t", "-inf"), ("mirror.t_rev", "inf")):
            report = self.report(self.run3, [(mutate(self.run3, path, value), checks_doc())])
            self.assertTrue(report["prr_attempts"][0]["complete"], (path, value))
            self.assertEqual(self.paths(report), ["$." + path], (path, value))

    def test_a_reason_or_a_name_that_looks_like_a_number_is_allowed(self):
        for text in ("2/4", "1.50", "0.500"):
            doc = mutate(self.run3, "attempts.1.validity_reason", text)
            report = self.report(doc, [(doc, checks_doc())])
            self.assertEqual((report["status"], report["computation"]["disagreements"], report["prr_attempts"][0]["prr_result"]["valid"]),
                    ("complete", [], True), text)
        outcome2 = copy.deepcopy(self.run2)
        outcome2["partial"]["validity_reasons"] = {"2/4": 1}
        outcome2["attempts"][1]["validity_reason"] = "2/4"
        self.assertTrue(self.report(outcome2, [(outcome2, checks_doc())], schema=self.schema2)["prr_attempts"][0]["complete"])

    def test_the_forms_are_those_of_a_result_document_only(self):
        checks = checks_doc()
        checks["checks"][3]["attempt"] = float(checks["checks"][3]["attempt"])
        self.assertTrue(CMP.validate_document(self.schema3, "input_checks_file", checks)["valid"])


class OutcomeBlockTests(CompareCase):
    """The repair round: the blocks follow the computational dependency; in outcome 2 the second list of a node is used."""

    H1_LISTS = {"n": ["V", "B4", "B5"], "df": ["V"], "mean": ["V", "B4", "B5"], "variance": ["V", "B4", "B5"], "degenerate": ["V", "B4", "B5"],
                "t_squared": ["V", "B4", "B5"], "t": ["V", "B4"], "p": ["V"], "crit": ["V", "B5"], "reject": ["V", "B5"]}

    def test_each_field_of_h1(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        self.assertEqual({k: CMP.schema_blocks(schema, ["h1", k], "supported") for k in self.H1_LISTS}, self.H1_LISTS)
        h1 = self.run3["h1"]
        changes = {"n": 3, "df": 2, "mean": "1/3", "variance": "1/97", "degenerate": True, "t_squared": "1/97", "t": "1.5", "p": "0.25", "reject": False}
        for key, value in changes.items():
            self.assertNotEqual(h1[key], value, key)
            report = self.one(self.run3, mutate(self.run3, f"h1.{key}", value))
            self.assertEqual(report["withdrawn_blocks"], sorted(self.H1_LISTS[key]), key)
            self.assertEqual(sorted(report["computation"]["first_confirmed_paths"]), sorted(self.H1_LISTS[key]), key)

    def test_the_outcome_feeds_the_verdict_only(self):
        report = self.one(self.run3, mutate(self.run3, "outcome", "not_supported"))
        self.assertEqual((report["withdrawn_blocks"], report["computation"]["first_confirmed_paths"]), (["V"], {"V": "$.outcome"}))
        both = self.one(self.run3, mutate(mutate(self.run3, "outcome", "not_supported"), "h1.reject", False))
        self.assertEqual((both["withdrawn_blocks"], both["computation"]["first_confirmed_paths"]), (["B5", "V"], {"V": "$.outcome", "B5": "$.h1.reject"}))

    def test_in_outcome_2_a_field_after_the_selection_withdraws_neither_the_sentence_nor_the_counts(self):
        world = self.run2["worlds"][0]
        claim = next(iter(world["folds"][0]["scores_L"]))
        source = next(iter(world["folds"][0]["s12"]["sources"]))
        cases = [("worlds.0.M_L", "1/3", ["B4", "B6", "B7"]), ("worlds.0.folds.0.macro_L", "1/3", ["B4", "B6", "B7"]),
                 ("worlds.0.folds.0.auc_L.OC.wins", 10 ** 6, ["B3", "B4", "B6", "B7"]), ("worlds.0.mirror.M_rev", "1/3", ["B4"]),
                 ("worlds.0.folds.0.mirror.macro", "1/3", ["B4"]), ("mirror.status", "FAIL", ["B4"]),
                 (f"worlds.0.folds.0.s12.sources.{source}.n_s", 10 ** 6, ["B3", "B4", "B6", "B7", "C"])]
        for path, value, blocks in cases:
            report = self.one(self.run2, mutate(self.run2, path, value), schema=self.schema2)
            (d,) = report["computation"]["disagreements"]
            self.assertEqual((d["blocks"], d["class"], report["verdict_withdrawn"], report["withdrawn_blocks"]), (blocks, "descriptive", False, sorted(blocks)),
                    path)
        score = mutate(world["folds"][0], f"scores_L", {**world["folds"][0]["scores_L"], claim: "0.125"})
        prr = copy.deepcopy(self.run2)
        prr["worlds"][0]["folds"][0] = score
        report = self.one(self.run2, prr, schema=self.schema2)
        self.assertEqual(report["withdrawn_blocks"], ["B3", "B4", "B6", "B7", "C"])
        for path, value in (("selection.n_attempts", 9), ("selection.selected.0", 0), ("attempts.3.failures", [[0, "OC"]]),
                ("attempts.1.validity_reason", "another")):
            report = self.one(self.run2, mutate(self.run2, path, value), schema=self.schema2)
            self.assertEqual((report["verdict_withdrawn"], report["withdrawn_blocks"]), (True, sorted(ALL)), path)
        # outside outcome 2 the same score is an H1 field
        self.assertTrue(self.one(self.run3, mutate(self.run3, "worlds.0.M_L", "1/3"))["verdict_withdrawn"])

    def test_the_fold_number_of_a_world_in_outcome_2_withdraws_no_verdict_and_no_count(self):
        report = self.one(self.run2, mutate(self.run2, "worlds.0.folds.1.fold", 3), schema=self.schema2)
        (d,) = report["computation"]["disagreements"]
        self.assertEqual((d["blocks"], d["class"]), (["B3", "B4", "B6", "B7", "C"], "descriptive"))
        (d,) = self.one(self.run3, mutate(self.run3, "worlds.0.folds.1.fold", 3))["computation"]["disagreements"]
        self.assertEqual((d["blocks"], d["class"]), (["V", "B3", "B4", "B5", "B6", "B7", "C"], "H1"))

    def test_the_first_confirmed_path_of_a_block_follows_the_order_of_the_text(self):
        schema = self.schema3
        item = lambda tokens, blocks: {"tokens": tokens, "path": CMP._path_text(tokens), "blocks": blocks, "class": "H1" if "V" in blocks else "descriptive"}
        items = [item(("h1", "mean"), ["V", "B4", "B5"]), item(("worlds", 10, "M_L"), ["V", "B4"]), item(("worlds", 2, "M_L"), ["V", "B4"]),
                 item(("attempts", 0, "status"), ["B3"]), item(("worlds", 0, "M_E"), ["B7"]), item(("worlds", 1, "M_L"), ["V", "B7"]),
                 item(("h1", "variance"), ["B6"]), item(("h1", "degenerate"), ["B6"])]
        self.assertEqual(CMP.first_confirmed_paths(schema, items),
                         {"V": "$.worlds[1].M_L", "B4": "$.worlds[2].M_L", "B5": "$.h1.mean", "B7": "$.worlds[1].M_L", "B3": "$.attempts[0].status",
                          "B6": "$.h1.degenerate"})
        self.assertEqual(CMP.first_confirmed_paths(schema, []), {})


class ObjectionTests(CompareCase):
    """The repair round (3 (a)): where the resolution agent differs from the run and the PRR does not, the path is listed; nothing is withdrawn for it."""

    def both(self, prr, resolution, run=None, schema=None):
        return self.report(run or self.run3, [(prr, checks_doc())], resolution=(resolution, checks_doc()), schema=schema)

    def erred(self):
        return mutate(self.run3, "worlds.0.M_E", "1/3")

    def test_the_resolution_agent_differs_where_the_first_agent_agrees_with_the_run(self):
        for path, value, blocks, cls in (("h1.mean", "1/3", ["V", "B4", "B5"], "H1"), ("worlds.1.M_L", "1/3", ["V", "B4", "B5", "B6", "B7"], "H1"),
                                         ("worlds.0.M_S", "1/3", ["B6", "B7"], "descriptive")):  # the last one is a sibling of the PRR's path
            resolution = mutate(self.run3, path, value)
            report = self.both(self.erred(), resolution)
            (d,) = report["computation"]["disagreements"]
            self.assertEqual(d["resolution"], "first_agent_erred")
            (o,) = report["computation"]["objections"]
            run_value = self.run3
            for token in path.split("."):
                run_value = run_value[int(token) if token.isdigit() else token]
            self.assertEqual((o["blocks"], o["class"], o["kind"], o["run"], o["prr"], o["resolution_agent"]),
                    (blocks, cls, "value", run_value, run_value, value), path)
            self.assertEqual(report["computation"]["objection_blocks"], sorted(blocks), path)
            self.assertEqual((report["status"], report["pending"], report["withdrawn_blocks"], report["n_confirmed"]), ("pending", ["objection"], [], 0), path)

    def test_no_objection_if_the_resolution_agent_agrees_or_is_not_complete(self):
        for resolution in ((copy.deepcopy(self.run3), checks_doc()), (None, None), (mutate(self.run3, "h1.mean", None), None)):
            report = self.report(self.run3, [(self.erred(), checks_doc())], resolution=resolution)
            self.assertEqual((report["computation"]["objections"], report["computation"]["objection_blocks"]), ([], []))
            self.assertNotIn("objection", report["pending"])
        alone = self.report(self.run3, [(self.erred(), checks_doc())])
        self.assertEqual(alone["computation"]["objections"], [])

    def test_only_a_confirmed_disagreement_at_the_same_path_is_no_objection(self):
        shorter = copy.deepcopy(self.run3)
        shorter["selection"]["selected"].pop()  # a disagreement at $.selection.selected
        element = mutate(self.run3, "selection.selected.0", 0)  # a disagreement at $.selection.selected[0]
        for prr, resolution in ((element, mutate(self.run3, "selection.selected.0", 1)), (shorter, shorter), (element, element)):
            self.assertEqual(self.both(prr, resolution)["computation"]["objections"], [], CMP.compare_docs(self.run3, prr))
        # a path below the PRR's disagreement: the resolution agent has the run's length, what it has inside is another question
        report = self.both(shorter, element)
        self.assertEqual([(o["path"], o["kind"], o["run"], o["prr"], o["resolution_agent"]) for o in report["computation"]["objections"]],
                         [("$.selection.selected[0]", "value", self.run3["selection"]["selected"][0], self.run3["selection"]["selected"][0], 0)])
        self.assertEqual((report["computation"]["disagreements"][0]["resolution"], report["pending"]), ("first_agent_erred", ["objection"]))
        # a path above the PRR's disagreement: the resolution compared one element only, the length is another question
        report = self.both(element, shorter)
        self.assertEqual([(o["path"], o["kind"], o["run"], o["prr"], o["resolution_agent"]) for o in report["computation"]["objections"]],
                         [("$.selection.selected", "length", 2, 2, 1)])
        self.assertEqual((report["computation"]["disagreements"][0]["resolution"], report["pending"]), ("first_agent_erred", ["objection"]))

    def test_a_confirmed_disagreement_and_an_objection_together(self):
        report = self.both(self.erred(), mutate(self.erred(), "h1.mean", "1/3"))
        self.assertEqual((report["computation"]["disagreements"][0]["resolution"], report["computation"]["withdrawn_blocks"]), ("confirmed", ["B7"]))
        self.assertEqual([o["path"] for o in report["computation"]["objections"]], ["$.h1.mean"])
        self.assertEqual((report["status"], report["pending"], report["withdrawn_blocks"], report["verdict_withdrawn"]),
                ("pending", ["objection"], ["B7"], False))

    def test_a_field_that_only_one_side_has_and_the_tolerance_of_p(self):
        resolution = copy.deepcopy(self.run2)
        resolution["partial"]["validity_reasons"]["another reason"] = 1
        report = self.both(mutate(self.run2, "worlds.0.M_E", "1/3"), resolution, run=self.run2, schema=self.schema2)
        (o,) = report["computation"]["objections"]
        self.assertEqual((o["kind"], o["run"], o["prr"], o["resolution_agent"], o["blocks"]), ("extra_in_resolution_agent", None, None, 1, ["O2"]))
        near = mutate(self.run3, "h1.p", repr(float(self.run3["h1"]["p"]) + 5e-13))
        self.assertEqual(self.both(self.erred(), near)["computation"]["objections"], [])

    def test_the_command_exits_5_with_an_objection(self):
        self.assertEqual(CMP.EXIT_PENDING, 5)
        report = self.both(self.erred(), mutate(self.run3, "h1.mean", "1/3"))
        self.assertEqual(report["status"], "pending")


class ReportCountTests(CompareCase):
    """The repair round: a report that is not about the run's inputs, or not complete, is no evidence."""

    FAIL = [("attempt_03.json", ["$.eligible: forbidden field"])]
    TRUTH = [("truth", "attempt_03.json", 3, "extra atom")]

    def clean(self):
        return [(copy.deepcopy(self.run3), checks_doc())]

    def failing(self, **kw):
        return checker_doc(field_failures=self.FAIL, check_failures=self.TRUTH, **kw)

    def nothing_from(self, report):
        inp = report["input_failures"]
        self.assertEqual((inp["field_failures"], inp["tool_only"], inp["confirmed"], report["withdrawn_blocks"], report["n_confirmed"]), ([], [], [], [], 0))
        self.assertEqual((report["status"], report["completeness"]["input_check_complete"], report["completeness"]["complete"]), ("incomplete", False, False))
        self.assertEqual(inp["bootstrap_presence"]["status"], "undetermined")
        self.assertEqual(report["checker_reports"]["first"]["counts"], False)
        first = report["checker_reports"]["first"]
        self.assertTrue(first["reason"])
        # a report of the form names its own reason there too; one that is not of the form is "no valid report"
        self.assertIn(first["reason"] if first["valid"] else "no valid check-inputs report", report["completeness"]["reasons"][0])

    def test_a_report_about_other_inputs_with_a_failure_in_it_withdraws_nothing(self):
        report = self.report(self.run3, self.clean(), checker=self.failing(manifest="2" * 64), repeat=self.failing(manifest="2" * 64))
        self.nothing_from(report)
        self.assertIn("other inputs", report["checker_reports"]["first"]["reason"])
        null = self.report(self.run3, self.clean(), checker=self.failing(manifest=None), repeat=self.failing(manifest=None))
        self.nothing_from(null)
        agent = self.report(self.run3, [(copy.deepcopy(self.run3), checks_doc(self.TRUTH))], checker=self.failing(manifest="2" * 64))
        self.nothing_from(agent)
        self.assertEqual([c["check"] for c in agent["input_failures"]["unconfirmed"]], ["truth"])

    def broken(self):
        """{name: a change that makes a complete report incomplete}."""
        def drop_field(name):
            return lambda d: d["fields"].remove(next(e for e in d["fields"] if e["file"] == name))

        def drop_check(check, attempt):
            return lambda d: d.update(checks=[c for c in d["checks"] if (c["check"], c["attempt"]) != (check, attempt)])

        def again(check, attempt, **changes):
            return lambda d: d["checks"].append({**next(c for c in d["checks"] if (c["check"], c["attempt"]) == (check, attempt)), **changes})

        return {"empty": lambda d: d.update(checks=[], fields=[]), "no MANIFEST.json entry": drop_field("MANIFEST.json"),
                "no RUN.json entry": drop_field("RUN.json"),
                "one attempt missing in fields": drop_field("attempt_04.json"), "the file of a generation failure missing": drop_field("attempt_00.json"),
                "one attempt missing in checks": lambda d: d.update(checks=[c for c in d["checks"] if c["attempt"] != 2]),
                "one check missing": drop_check("rules", 3), "no bootstrap check": drop_check("bootstrap", None),
                        "no manifest check": drop_check("manifest", None),
                "a passed check listed twice": again("truth", 4), "a passed global check listed twice": again("attempt_files", None),
                "passed and failed for one pair": again("sources", 3, passed=False, reason="x", file="attempt_03.json"),
                "a fields entry listed twice": lambda d: d["fields"].append(dict(d["fields"][1])),
                "bootstrap_present without an entry": lambda d: d["fields"].remove(next(e for e in d["fields"] if e["file"] == "BOOTSTRAP.json")),
                "an entry without bootstrap_present": lambda d: d.update(bootstrap_present=False),
                "two entries for BOOTSTRAP.json": lambda d: d["fields"].append(dict(next(e for e in d["fields"] if e["file"] == "BOOTSTRAP.json")))}

    def test_an_incomplete_report_does_not_count_as_the_first_or_as_the_repeat(self):
        for name, change in self.broken().items():
            first = self.failing()
            change(first)
            report = self.report(self.run3, self.clean(), checker=first, repeat=self.failing())
            self.nothing_from(report)
            self.assertIn("not complete", report["checker_reports"]["first"]["reason"], name)
            repeat = self.failing()
            change(repeat)
            report = self.report(self.run3, self.clean(), checker=self.failing(), repeat=repeat)
            self.assertEqual([f["state"] for f in report["input_failures"]["field_failures"]], ["pending"], name)
            self.assertEqual([t["state"] for t in report["input_failures"]["tool_only"]], ["pending"], name)
            self.assertEqual((report["status"], report["withdrawn_blocks"], report["checker_reports"]["repeat"]["counts"]), ("pending", [], False), name)
            self.assertIn("does not count", report["input_failures"]["field_repeat_reason"], name)

    def test_a_report_without_a_boolean_bootstrap_present_is_not_of_the_form(self):
        for name, value in (("missing", None), ("a number", 1), ("a string", "true"), ("null", [None])):
            first = self.failing()
            if value is None:
                del first["bootstrap_present"]
            else:
                first["bootstrap_present"] = value[0] if name == "null" else value
            report = self.report(self.run3, self.clean(), checker=first, repeat=self.failing())
            self.nothing_from(report)
            self.assertEqual((report["input_failures"]["checker_report_valid"], report["checker_reports"]["first"]["valid"]), (False, False), name)
        old = self.failing()
        old["format"] = "tesaron-v0.6-prr-input-checker-1"
        self.nothing_from(self.report(self.run3, self.clean(), checker=old))
        self.assertEqual(CMP.CHECKER_FORMAT, "tesaron-v0.6-prr-input-checker-2")

    def test_the_presence_is_what_the_report_states(self):
        stated = {**checker_doc(bootstrap=True), "bootstrap_present": False}
        out = CMP.bootstrap_presence(stated, self.run3, "no_disagreement", None, ["B5", "B7"])
        self.assertEqual((out["present"], out["needed"], out["status"]), (False, True, "failure"))

    def test_what_may_follow_and_what_is_not_required(self):
        report = checker_doc(extra_fields=["NOTES.md"])
        report["checks"] = [c for c in report["checks"] if c["attempt"] not in (0, 1)]  # a generation failure and a validity rejection have no five checks
        report["checks"] += [{"check": "manifest", "file": f, "attempt": None, "passed": False, "reason": "r"} for f in ("a", "b")]
        report["checks"] = [c for c in report["checks"] if not (c["check"] == "manifest" and c["passed"])]  # a failed pair may be listed per file
        result = self.report(self.run3, self.clean(), checker=report)
        self.assertEqual((result["checker_reports"]["first"]["counts"], result["completeness"]["input_check_complete"]), (True, True))
        self.assertEqual(len(result["input_failures"]["tool_only"]), 2)

    def test_a_report_is_judged_by_the_runs_attempts_also_with_no_complete_prr_or_one_about_other_inputs(self):
        empty = {"format": CMP.CHECKER_FORMAT, "manifest_sha256": MSHA, "bootstrap_present": False, "checks": [], "fields": []}
        lacking = checker_doc()
        lacking["checks"] = [c for c in lacking["checks"] if (c["check"], c["attempt"]) != ("rules", 4)]
        other = mutate(self.run3, "inputs_manifest_sha256", "3" * 64)
        for attempts in ([(None, None)], [(other, checks_doc(manifest="3" * 64))]):
            for bad in (empty, lacking):
                report = self.report(self.run3, attempts, checker=bad)
                self.assertEqual((report["checker_reports"]["first"]["counts"], report["completeness"]["input_check_complete"]), (False, False))
                self.assertIn("not complete", report["checker_reports"]["first"]["reason"])
            sound = self.report(self.run3, attempts, checker=checker_doc())
            self.assertEqual((sound["checker_reports"]["first"]["counts"], sound["completeness"]["input_check_complete"]), (True, True))
        self.assertEqual((sound["input_failures"]["bootstrap_presence"]["status"], sound["input_failures"]["agent_check_records"]["prr"]),
                ("undetermined", "foreign"))

    def agent_cases(self):
        incomplete = checks_doc(self.TRUTH)
        incomplete["checks"] = [c for c in incomplete["checks"] if (c["check"], c["attempt"]) != ("rules", 4)]
        twice = checks_doc(self.TRUTH)
        twice["checks"].append(dict(next(c for c in twice["checks"] if (c["check"], c["attempt"]) == ("rules", 4))))
        return {"foreign": [checks_doc(self.TRUTH, manifest="2" * 64)], "incomplete": [incomplete, twice]}

    def test_an_agents_record_that_is_foreign_or_incomplete_is_not_read(self):
        for word, records in self.agent_cases().items():
            for record in records:
                report = self.report(self.run3, [(copy.deepcopy(self.run3), record)], checker=checker_doc(check_failures=self.TRUTH))
                inp = report["input_failures"]
                self.assertEqual(inp["agent_check_records"], {"prr": word, "resolution": None})
                self.assertEqual((inp["confirmed"], inp["unconfirmed"], [t["state"] for t in inp["tool_only"]]), ([], [], ["pending"]), word)
                self.assertEqual((report["prr_attempts"][0]["complete"], report["status"], report["withdrawn_blocks"]), (True, "pending", []), word)
                second = self.report(self.run3, [(mutate(self.run3, "worlds.0.M_E", "1/3"), checks_doc())], resolution=(copy.deepcopy(self.run3), record))
                self.assertEqual(second["input_failures"]["agent_check_records"], {"prr": "valid", "resolution": word})
                self.assertEqual((second["input_failures"]["unconfirmed"], second["computation"]["disagreements"][0]["resolution"]), ([], "first_agent_erred"))

    def test_a_record_is_about_the_agents_result_and_about_the_runs_file(self):
        """Foreign unless its hash is both: that of the agent's own result and that of the run's file."""
        other = "3" * 64
        moved = mutate(self.run3, "inputs_manifest_sha256", other)
        for name, prr, record_hash, word in (("the agent's own, not the run's", moved, other, "foreign"),
                ("the run's, not the agent's", moved, MSHA, "foreign"),
                                             ("both", self.run3, MSHA, "valid"), ("neither", self.run3, other, "foreign")):
            record = checks_doc(self.TRUTH, manifest=record_hash)
            report = self.report(self.run3, [(prr, record)])
            self.assertEqual(report["input_failures"]["agent_check_records"]["prr"], word, name)
            self.assertEqual([c["check"] for c in report["input_failures"]["unconfirmed"]], ["truth"] if word == "valid" else [], name)
            second = self.report(self.run3, [(mutate(self.run3, "worlds.0.M_E", "1/3"), checks_doc())], resolution=(prr, record))
            self.assertEqual(second["input_failures"]["agent_check_records"]["resolution"], word, name)

    def test_a_foreign_bootstrap_finding_is_not_reported_by_the_agent(self):
        record = checks_doc([("bootstrap", "BOOTSTRAP.json", None, "rows")], manifest="2" * 64)
        report = self.report(self.run3, [(copy.deepcopy(self.run3), record)])
        self.assertFalse(report["input_failures"]["bootstrap_presence"]["reported_by_agent"])


class NoUsableArrayTests(CompareCase):
    """A full sample in which both agents write null for the bootstrap and the intervals, with the file absent from the checked folder: exactly B5 and B7."""

    def test_exactly_blocks_5_and_7_are_withdrawn(self):
        null = mutate(mutate(self.run3, "bootstrap", None), "h2.intervals", None)
        failed = checks_doc([("bootstrap", "BOOTSTRAP.json", None, "absent")])
        report = self.report(self.run3, [(null, failed)], resolution=(copy.deepcopy(null), failed), checker=checker_doc(bootstrap=False))
        self.assertTrue(report["prr_attempts"][0]["complete"] and report["resolution_agent"]["complete"])
        self.assertEqual((self.paths(report), report["computation"]["withdrawn_blocks"]), (["$.bootstrap", "$.h2.intervals"], ["B5", "B7"]))
        self.assertEqual((report["input_failures"]["bootstrap_presence"]["status"], report["input_failures"]["withdrawn_blocks"]), ("failure", ["B5", "B7"]))
        self.assertEqual((report["status"], report["pending"], report["withdrawn_blocks"], report["verdict_withdrawn"]), ("complete", [], ["B5", "B7"], False))


class ContradictionTests(CompareCase):
    """The repair round: identities that the run's file must satisfy, broken in the run's file and in the agent's alike (so that nothing disagrees)."""

    def broken(self):
        """[(the names that fail, [(path, value)])]."""
        return [(["attempt_numbers"], [("selection.n_attempts", 6)]),
                (["selected_numbers"], [("selection.n_eligible", 1)]),
                (["status_counts"], [("selection.counts.invalid", 2)]),
                (["stop_rule_holds"], [("selection.stop_rule_holds", False)]),
                (["outcome"], [("outcome", "not_supported")]),
                (["h1_n"], [("h1.n", 3), ("h1.df", 2)]),
                (["h1_df"], [("h1.df", 5)]),
                (["h1_mean"], [("h1.mean", "1/3")]),
                (["h1_degenerate"], [("h1.degenerate", True), ("h1.t_squared", None)]),
                (["h1_degenerate"], [("h1.variance", "0/1")]),
                (["h1_t_squared"], [("h1.t_squared", None)]),
                (["mirror_status"], [("mirror.status", "FAIL")]),
                (["mirror_status"], [("mirror.status", "NOT_EVALUABLE")]),
                (["bootstrap_and_intervals"], [("bootstrap", None)]),
                (["bootstrap_and_intervals"], [("h2.intervals", None)]),
                (["discordance"], [("bootstrap.discordant", not self.run3["bootstrap"]["discordant"])]),
                (["mean_identity"], [("h2.mean_identity.OC", False)])]

    def test_each_identity(self):
        seen = set()
        for names, changes in self.broken():
            doc = self.run3
            for path, value in changes:
                doc = mutate(doc, path, value)
            report = self.report(doc, [(doc, checks_doc())])
            found = report["run_consistency"]
            self.assertEqual([f["name"] for f in found["failed"]], names, changes)
            self.assertTrue(all(sorted(f) == ["detail", "name"] and f["detail"] for f in found["failed"]), changes)
            self.assertEqual((found["checked"], report["computation"]["disagreements"]), (list(CMP.CONSISTENCY_CHECKS), []), changes)
            self.assertEqual((report["status"], report["pending"], report["withdrawn_blocks"], report["n_confirmed"]), ("pending", ["run_consistency"], [], 0),
                    changes)
            seen |= set(names)
        self.assertEqual(seen, set(CMP.CONSISTENCY_CHECKS))  # every identity of the list has a case

    def test_the_outcome_with_fewer_worlds(self):
        outcome2 = mutate(self.run2, "selection.n_required", 2)  # two are selected, two required: the outcome may not be "not enough"
        self.assertEqual([f["name"] for f in CMP.run_consistency(outcome2)["failed"]], ["outcome", "bootstrap_and_intervals"])
        mirror = mutate(self.run2, "mirror.status", "NOT_EVALUABLE")
        self.assertEqual([f["name"] for f in CMP.run_consistency(mirror)["failed"]], ["mirror_status"])

    def test_no_selected_world_and_the_exactness_of_the_mean(self):
        empty = copy.deepcopy(self.run2)
        empty.update(worlds=[], mirror={"status": "NOT_EVALUABLE", "t_rev": None})
        empty["selection"].update(selected=[], n_eligible=0)
        self.assertEqual(CMP.run_consistency(empty)["failed"], [])
        near = self.run3["h1"]["mean"].split("/")
        off = f"{int(near[0]) * 10 ** 30 + 1}/{int(near[1]) * 10 ** 30}"  # the same double, another fraction
        self.assertEqual([f["name"] for f in CMP.run_consistency(mutate(self.run3, "h1.mean", off))["failed"]], ["h1_mean"])

    def test_no_fixture_document_contradicts_itself(self):
        for tag in ("o2", "o3", "o4"):
            for f6_ok in (True, False):
                self.assertEqual(CMP.run_consistency(results_doc(tag, f6_ok))["failed"], [], (tag, f6_ok))

    def test_it_is_listed_last_and_it_never_withdraws(self):
        doc = mutate(self.run3, "selection.stop_rule_holds", False)
        report = self.report(doc, [(mutate(doc, "worlds.0.M_E", "1/3"), checks_doc())])
        self.assertEqual((report["pending"], report["withdrawn_blocks"]), (["resolution_agent", "run_consistency"], []))


class ShownValueTests(CompareCase):
    def test_a_value_is_cut_only_above_2000_characters(self):
        self.assertEqual(CMP._short("x" * 2000), "x" * 2000)
        cut = CMP._short("x" * 2001)
        self.assertTrue(cut.startswith("x" * 2000) and cut.endswith("...") and "2001" in cut)
        self.assertEqual(CMP._short(["a"] * 3), ["a"] * 3)
        big = CMP._short({"k": "y" * 3000})
        self.assertTrue(big.startswith('{"k":"yyy') and big.endswith("...") and "3008" in big)
        self.assertEqual((CMP._short(None), CMP._short(7), CMP._short(True)), (None, 7, True))

    def test_in_the_report(self):
        long, longer = "r" * 500, "s" * 2500
        report = self.one(self.run3, mutate(self.run3, "attempts.1.validity_reason", long))
        self.assertEqual(report["computation"]["disagreements"][0]["prr"], long)
        report = self.one(self.run3, mutate(self.run3, "attempts.1.validity_reason", longer))
        self.assertTrue(report["computation"]["disagreements"][0]["prr"].endswith("..."))


class RealReportTests(unittest.TestCase):
    """The real tool on full-size inputs of the protocol: its report counts, and what it finds for a folder without RUN.json withdraws every block."""

    @classmethod
    def setUpClass(cls):
        from audit.v06.confirm import f3_inputs as F3
        from audit.v06.confirm import h1 as H1
        from audit.v06.confirm import results as RES

        fx = full_size_fixtures()
        cls.chk = real_check_inputs()
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        cls.cases = {}
        for key in (("o4", True), ("o2", True)):
            built = F3.build_inputs(fx.res[key], fx.seeds, H1.T_CRIT_29, True)
            files = {path.split("/", 1)[1]: data for path, data in built.items()}
            cls.cases[key] = (files, RES.build_results(fx.res[key], H1.T_CRIT_29, hashlib.sha256(files["MANIFEST.json"]).hexdigest()))

    def checked(self, files):
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in files.items():
                (Path(tmp) / name).write_bytes(data)
            return dump(self.chk.check_folder(tmp))

    def test_the_report_of_a_sound_folder_counts_for_outcomes_2_and_4(self):
        for key, (files, run) in self.cases.items():
            data = dump(run)
            report = CMP.run_comparison(self.schema, data, [(data, None)], checker_bytes=self.checked(files), run_sha256=sha_of(data))
            self.assertEqual((report["status"], report["checker_reports"]["first"]["counts"], report["withdrawn_blocks"], report["run_consistency"]["failed"]),
                             ("complete", True, [], []), key)

    def test_a_folder_without_run_json(self):
        files, run = self.cases[("o4", True)]
        files = {k: v for k, v in files.items() if k not in ("RUN.json", "MANIFEST.json")}
        files["MANIFEST.json"] = dump({"format": "tesaron-v0.6-prr-inputs-1", "files": {n: hashlib.sha256(d).hexdigest() for n, d in sorted(files.items())}})
        run = mutate(run, "inputs_manifest_sha256", hashlib.sha256(files["MANIFEST.json"]).hexdigest())
        data, found = dump(run), self.checked(files)
        report = CMP.run_comparison(self.schema, data, [(data, None)], checker_bytes=found, repeat_bytes=found, run_sha256=sha_of(data))
        self.assertEqual((report["checker_reports"]["first"]["counts"], report["status"], report["verdict_withdrawn"]), (True, "complete", True))
        self.assertEqual([(t["check"], t["file"], t["state"]) for t in report["input_failures"]["tool_only"]], [("manifest", "RUN.json", "confirmed")])
        self.assertEqual({f["file"]: f["state"] for f in report["input_failures"]["field_failures"]}, {"RUN.json": "confirmed"})


class RespectTests(CompareCase):
    """The last repairs: each disagreement is judged in its own respect only, and every other difference of the resolution agent is an objection."""

    def both(self, prr, resolution, run=None, schema=None):
        return self.report(run or self.run3, [(prr, checks_doc())], resolution=(resolution, checks_doc()), schema=schema)

    def shorter(self):
        """The run with one world less: a list of another length."""
        out = copy.deepcopy(self.run3)
        out["worlds"].pop()
        return out

    def outcome(self, report):
        c = report["computation"]
        return ([(d["path"], d["resolution"]) for d in c["disagreements"]], [(o["path"], o["kind"]) for o in c["objections"]], report["withdrawn_blocks"])

    def test_a_list_of_another_length_is_judged_by_its_length_alone(self):
        for path, value in (("worlds.0.M_E", "1/3"), ("worlds.0.M_L", "1/3")):  # a descriptive value, an H1 value
            report = self.both(self.shorter(), mutate(self.run3, path, value))
            shown = "$." + path.replace(".0.", "[0].")
            self.assertEqual(self.outcome(report), ([("$.worlds", "first_agent_erred")], [(shown, "value")], []), path)
            self.assertEqual((report["status"], report["pending"], report["verdict_withdrawn"], report["n_confirmed"]),
                             ("pending", ["objection"], False, 0), path)
        # the second agent wrong in the length too: confirmed
        longer = copy.deepcopy(self.run3)
        longer["worlds"].append(copy.deepcopy(longer["worlds"][0]))
        for resolution in (self.shorter(), longer):
            report = self.both(self.shorter(), mutate(resolution, "worlds.0.M_E", "1/3"))
            (d,) = report["computation"]["disagreements"]
            self.assertEqual((d["path"], d["resolution"], report["verdict_withdrawn"], report["withdrawn_blocks"]),
                             ("$.worlds", "confirmed", True, sorted(ALL)))
            self.assertEqual([o["path"] for o in report["computation"]["objections"]], ["$.worlds[0].M_E"])

    def test_another_type_is_judged_by_the_type_and_the_inside_of_an_object_is_an_objection(self):
        prr = mutate(self.run3, "bootstrap", None)
        inside = mutate(self.run3, "bootstrap.lower_bound", "1/97")
        report = self.both(prr, inside)
        self.assertEqual(self.outcome(report), ([("$.bootstrap", "first_agent_erred")], [("$.bootstrap.lower_bound", "value")], []))
        (o,) = report["computation"]["objections"]
        self.assertEqual((o["prr"], o["run"], o["resolution_agent"]), (None, self.run3["bootstrap"]["lower_bound"], "1/97"))  # the PRR has nothing there
        self.assertEqual(self.outcome(self.both(prr, prr))[0], [("$.bootstrap", "confirmed")])
        # a list where the run has an object (no valid result has this form: on the function level)
        run = self.run3
        first, second = mutate(run, "h3.summaries", []), mutate(run, "h3.summaries.OC.mean", "1/9")
        resolved = CMP.resolve(CMP.classify(self.schema3, CMP.compare_docs(run, first), run["outcome"]), run, given=True, doc=second)
        self.assertEqual([(d["kind"], d["resolution"]) for d in resolved], [("type", "first_agent_erred")])
        (o,) = CMP.find_objections(self.schema3, run, first, second, resolved, run["outcome"])
        self.assertEqual((o["path"], o["prr"], o["resolution_agent"]), ("$.h3.summaries.OC.mean", None, "1/9"))
        # the run has a list and the PRR none: a second agent with a list of another length agrees on the type, and its length is an objection at the same path
        first, second = mutate(run, "worlds", None), self.shorter()
        resolved = CMP.resolve(CMP.classify(self.schema3, CMP.compare_docs(run, first), run["outcome"]), run, given=True, doc=second)
        self.assertEqual([(d["path"], d["resolution"]) for d in resolved], [("$.worlds", "first_agent_erred")])
        self.assertEqual([(o["path"], o["kind"], o["prr"]) for o in CMP.find_objections(self.schema3, run, first, second, resolved, run["outcome"])],
                         [("$.worlds", "length", None)])
        # a list of another length where the PRR has no list: the PRR's length is null
        first, second = mutate(run, "worlds", None), self.shorter()
        found = CMP.classify(self.schema3, CMP.compare_docs(run, mutate(run, "worlds.0.M_E", "1/3")), run["outcome"])
        resolved = CMP.resolve(found, run, given=True, doc=second)
        (o,) = [o for o in CMP.find_objections(self.schema3, run, first, second, resolved, run["outcome"]) if o["path"] == "$.worlds"]
        self.assertEqual((o["kind"], o["run"], o["prr"], o["resolution_agent"]), ("length", 2, None, 1))
        for nothing in ("x" * 2, {"a": 1, "b": 2}):  # a string or an object has no list length either
            found = CMP.find_objections(self.schema3, run, mutate(run, "worlds", nothing), second, resolved, run["outcome"])
            self.assertEqual([o["prr"] for o in found if o["path"] == "$.worlds"], [None])

    def test_another_type_of_a_single_value_needs_the_runs_value_too(self):
        prr = mutate(self.run3, "worlds.0.M_E", None)
        for resolution, word in ((self.run3, "first_agent_erred"), (mutate(self.run3, "worlds.0.M_E", "1/97"), "confirmed"), (prr, "confirmed")):
            (d,) = self.both(prr, resolution)["computation"]["disagreements"]
            self.assertEqual((d["kind"], d["resolution"]), ("type", word), resolution["worlds"][0]["M_E"])
        # h1.p keeps its tolerance, whatever the kind of the disagreement
        p = float(self.run3["h1"]["p"])
        for first in (mutate(self.run3, "h1.p", None), mutate(self.run3, "h1.p", repr(p + 2e-12))):
            found = CMP.classify(self.schema3, CMP.compare_docs(self.run3, first), self.run3["outcome"])
            for value, word in ((repr(p + 5e-13), "first_agent_erred"), (repr(p + 2e-12), "confirmed")):
                (d,) = CMP.resolve(found, self.run3, given=True, doc=mutate(self.run3, "h1.p", value))
                self.assertEqual(d["resolution"], word, value)

    def test_a_missing_field_is_judged_by_its_presence_and_a_single_value(self):
        claims = self.run3["attempts"][3]["folds"][0]["claims"]
        claim = sorted(claims)[0]
        where = f'$.attempts[3].folds[0].claims["{claim}"]'
        prr = copy.deepcopy(self.run3)
        del prr["attempts"][3]["folds"][0]["claims"][claim]  # the run's value is an object
        changed = copy.deepcopy(self.run3)
        changed["attempts"][3]["folds"][0]["claims"][claim]["correct"] = not claims[claim]["correct"]
        self.assertEqual(self.outcome(self.both(prr, self.run3)), ([(where, "first_agent_erred")], [], []))
        self.assertEqual(self.outcome(self.both(prr, changed)), ([(where, "first_agent_erred")], [(where + ".correct", "value")], []))
        self.assertEqual(self.outcome(self.both(prr, prr))[0], [(where, "confirmed")])
        null = copy.deepcopy(self.run3)
        null["attempts"][3]["folds"][0]["claims"][claim] = None  # not the run's JSON type: on the function level
        found = CMP.classify(self.schema3, CMP.compare_docs(self.run3, prr), self.run3["outcome"])
        self.assertEqual([d["resolution"] for d in CMP.resolve(found, self.run3, given=True, doc=null)], ["confirmed"])
        # a single value: the type and the value too
        scores = self.run3["worlds"][0]["folds"][0]["scores_L"]
        claim = sorted(scores)[0]
        prr = copy.deepcopy(self.run3)
        del prr["worlds"][0]["folds"][0]["scores_L"][claim]
        other = copy.deepcopy(self.run3)
        other["worlds"][0]["folds"][0]["scores_L"][claim] = "0.0625"
        for resolution, word in ((self.run3, "first_agent_erred"), (other, "confirmed"), (prr, "confirmed")):
            (d,) = self.both(prr, resolution)["computation"]["disagreements"]
            self.assertEqual((d["kind"], d["resolution"]), ("missing_in_prr", word))

    def test_a_field_that_only_the_prr_or_only_the_second_agent_has(self):
        more = copy.deepcopy(self.run2)
        more["partial"]["validity_reasons"]["another reason"] = 1
        where = '$.partial.validity_reasons["another reason"]'
        report = self.both(more, self.run2, run=self.run2, schema=self.schema2)
        self.assertEqual(self.outcome(report), ([(where, "first_agent_erred")], [], []))
        report = self.both(more, more, run=self.run2, schema=self.schema2)
        self.assertEqual(self.outcome(report), ([(where, "confirmed")], [], ["O2"]))
        report = self.both(mutate(self.run2, "worlds.0.M_E", "1/3"), more, run=self.run2, schema=self.schema2)
        self.assertEqual(self.outcome(report)[1:], ([(where, "extra_in_resolution_agent")], []))

    def test_a_list_is_not_read_by_position_through_a_string(self):
        run = self.run3
        first = mutate(run, "selection.selected.0", 97)
        second = mutate(run, "selection.selected", "3456789")  # a string has positions too, but no list is there
        found = CMP.classify(self.schema3, CMP.compare_docs(run, first), run["outcome"])
        second["selection"]["selected"] = [str(run["selection"]["selected"][0])]
        self.assertEqual([d["resolution"] for d in CMP.resolve(found, run, given=True, doc=second)], ["confirmed"])
        text = mutate(run, "attempts.3.validity_reason", None)
        text["attempts"] = "abcdefgh"
        self.assertIs(CMP._get(text, ("attempts", 0)), CMP._MISSING)
        self.assertIs(CMP._get(run, ("attempts", 99)), CMP._MISSING)
        self.assertIs(CMP._get(run, ("attempts", "0")), CMP._MISSING)

    def test_the_command_withdraws_nothing_for_a_wrong_length_beside_an_unrelated_error(self):
        from audit.v06.confirm import h1 as H1
        from audit.v06.confirm import results as RES

        base = RES.build_results(full_size_fixtures().res[("o4", True)], H1.T_CRIT_29, MSHA)
        shorter = copy.deepcopy(base)
        shorter["worlds"].pop()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for folder, doc in (("a", shorter), ("r", mutate(base, "worlds.0.M_E", "1/3"))):
                (tmp / folder).mkdir()
                (tmp / folder / "PRR_RESULT.json").write_bytes(dump(doc))
                (tmp / folder / "INPUT_CHECKS.json").write_bytes(dump(checks_doc()))
            (tmp / "RESULTS.json").write_bytes(dump(base))
            (tmp / "checker.json").write_bytes(dump(checker_doc()))
            args = ["--run", str(tmp / "RESULTS.json"), "--run-sha256", sha_of(dump(base)), "--prr-attempt", str(tmp / "a"), "--resolution-agent",
                    str(tmp / "r"), "--input-check-report", str(tmp / "checker.json"), "--out", str(tmp / "o.json")]
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                code = CMP.main(args)
            report = json.loads((tmp / "o.json").read_text(encoding="utf-8"))
        self.assertEqual((code, report["status"], report["withdrawn_blocks"], report["verdict_withdrawn"]), (CMP.EXIT_PENDING, "pending", [], False))
        self.assertEqual([o["path"] for o in report["computation"]["objections"]], ["$.worlds[0].M_E"])


class RunsAttemptsTests(CompareCase):
    """The last repairs: the completeness of a report is measured by the attempts of the run's file, never by an agent's list."""

    def sound(self, leave_out=()):
        """A complete report for the run's attempts in the form of the real tool: `fields` for its five attempt files, the five checks for the valid ones."""
        keep = [a["attempt"] for a in self.run3["attempts"] if a["attempt"] not in leave_out]
        report = checker_doc()
        report["fields"] = [e for e in report["fields"] if not e["file"].startswith("attempt_") or int(e["file"][8:10]) in keep]
        valid = [a["attempt"] for a in self.run3["attempts"] if a["status"] in ("eligible", "ineligible") and a["attempt"] in keep]
        report["checks"] = [c for c in report["checks"] if c["attempt"] is None or c["attempt"] in valid]
        return report

    def lacking(self):
        """A PRR whose list of attempts lacks the last one."""
        out = copy.deepcopy(self.run3)
        out["attempts"].pop()
        return out

    def extra(self):
        out = copy.deepcopy(self.run3)
        out["attempts"].append({**copy.deepcopy(out["attempts"][-1]), "attempt": 5})
        return out

    def test_an_error_in_the_prrs_list_of_attempts_does_not_touch_the_measure(self):
        for prr in (self.lacking(), self.extra()):
            report = self.report(self.run3, [(prr, checks_doc())], resolution=(copy.deepcopy(self.run3), checks_doc()), checker=self.sound())
            self.assertEqual((report["checker_reports"]["first"]["counts"], report["status"], report["withdrawn_blocks"]), (True, "complete", []))
            (d,) = report["computation"]["disagreements"]
            self.assertEqual((d["path"], d["resolution"]), ("$.attempts", "first_agent_erred"))
        # a report that lacks an attempt of the run does not count, although it holds all that the PRR lists
        report = self.report(self.run3, [(self.lacking(), checks_doc())], checker=self.sound(leave_out=(4,)), repeat=self.sound())
        self.assertEqual((report["checker_reports"]["first"]["counts"], report["checker_reports"]["repeat"]["counts"], report["status"]),
                         (False, True, "incomplete"))
        report = self.report(self.run3, [(self.lacking(), checks_doc())], checker=self.sound(), repeat=self.sound(leave_out=(4,)))
        self.assertEqual((report["checker_reports"]["repeat"]["counts"], report["checker_reports"]["first"]["counts"]), (False, True))

    def test_an_agents_record_is_measured_by_the_runs_attempts(self):
        record = checks_doc()
        record["checks"] = [c for c in record["checks"] if c["attempt"] != 4]  # complete for the agent's own list, not for the run's
        report = self.report(self.run3, [(self.lacking(), record)])
        self.assertEqual(report["input_failures"]["agent_check_records"]["prr"], "incomplete")
        second = self.report(self.run3, [(mutate(self.run3, "worlds.0.M_E", "1/3"), checks_doc())], resolution=(self.lacking(), record))
        self.assertEqual(second["input_failures"]["agent_check_records"]["resolution"], "incomplete")
        record = checks_doc()
        record["checks"] = [c for c in record["checks"] if c["attempt"] is None or c["attempt"] < 5]  # not for attempt 5, that only the agent lists
        report = self.report(self.run3, [(self.extra(), record)])
        self.assertEqual(report["input_failures"]["agent_check_records"]["prr"], "valid")


class SecondAgentFormTests(CompareCase):
    """The last repairs: an error of form of the resolution agent is put right and noted; its document then counts."""

    #  path, the run's value, the same value in another form, another value in another form, that other value put right
    CASES = (("worlds.0.M_E", "1/2", "2/4", "2/6", "1/3"),
             ("worlds.0.folds.0.E.c", "0.5", "0.500", "0.700", "0.7"),
             ("worlds.0.folds.0.auc_L.OC.wins", 30, 30.0, 31.0, 31))

    def run_with(self, path, value):
        return mutate(self.run3, path, value)

    def both(self, run, prr, resolution):
        report = self.report(run, [(prr, checks_doc())], resolution=(resolution, checks_doc()))
        return report, report["resolution_agent"]["prr_result"]

    def shown(self, path):
        return "$." + path.replace(".0.folds.0.", "[0].folds[0].").replace("worlds.0.", "worlds[0].")

    def test_each_form_alone_and_with_a_right_and_a_wrong_value(self):
        for path, value, right, wrong, written in self.CASES:
            run = self.run_with(path, value)
            elsewhere = mutate(run, "worlds.1.M_E", "1/7")  # the PRR errs in another field
            here = mutate(run, path, written)  # the PRR errs in this field
            # alone, the right value in another form at a field that nobody disputes
            resolution = mutate(run, path, right)
            report, record = self.both(run, elsewhere, resolution)
            self.assertEqual((record["valid"], record["sha256"], report["resolution_agent"]["complete"]), (True, sha_of(dump(resolution)), True), path)
            self.assertEqual(record["forms_put_right"], [{"path": self.shown(path), "given": right, "written": value}], path)
            self.assertEqual(type(record["forms_put_right"][0]["written"]), type(value))
            self.assertEqual((record["forms_put_right_count"], record["schema_errors"]["count"]), (1, 0))
            self.assertEqual((report["computation"]["disagreements"][0]["resolution"], report["computation"]["objections"], report["status"]),
                             ("first_agent_erred", [], "complete"), path)
            # the right value at the disputed field
            report, record = self.both(run, here, resolution)
            self.assertEqual((report["computation"]["disagreements"][0]["resolution"], report["withdrawn_blocks"], record["forms_put_right_count"]),
                             ("first_agent_erred", [], 1), path)
            # a wrong value at the disputed field
            report, record = self.both(run, here, mutate(run, path, wrong))
            (d,) = report["computation"]["disagreements"]
            self.assertEqual((d["resolution"], record["valid"], record["forms_put_right"][0]["written"], report["computation"]["objections"]),
                             ("confirmed", True, written, []), path)
            # a wrong value elsewhere: an objection, with the value as written
            report, record = self.both(run, elsewhere, mutate(run, path, wrong))
            self.assertEqual([(o["path"], o["resolution_agent"]) for o in report["computation"]["objections"]], [(self.shown(path), written)], path)
            self.assertEqual((report["computation"]["disagreements"][0]["resolution"], report["withdrawn_blocks"]), ("first_agent_erred", []), path)

    def test_every_error_of_form_is_put_right(self):
        erred = mutate(self.run3, "worlds.1.M_E", "1/7")
        for path, value in FormTests.BAD:  # ("worlds.0.M_L", "0/5") among them, which the schema refuses as it is given
            if value is None:
                continue
            report, record = self.both(self.run3, erred, mutate(self.run3, path, value))
            self.assertEqual((record["valid"], record["forms_put_right_count"], report["computation"]["disagreements"][0]["resolution"]),
                             (True, 1, "first_agent_erred"), (path, value))
        report, record = self.both(self.run3, erred, mutate(self.run3, "h1.mean", "1/2\n"))
        self.assertEqual(record["forms_put_right"][0]["written"], "1/2")

    def test_a_right_number_that_the_schema_refuses_in_its_form_is_put_right(self):
        cases = (("worlds.0.M_E", "fraction", "0/1", "0/5"), ("worlds.0.M_E", "fraction", "0/1", "0"), ("worlds.0.M_E", "fraction", "0/1", "-0/3"),
                 ("worlds.0.M_E", "fraction", "3/1", "3"), ("worlds.0.M_E", "fraction", "1/2", "0.5"), ("h1.variance", "fraction", "0/1", "0/5"),
                 ("worlds.0.folds.0.E.c", "double", "0.0", "0"), ("worlds.0.folds.0.E.c", "double", "1.0", "1"))
        for path, kind, value, given in cases:
            run = mutate(self.run3, path, value)
            resolution = mutate(run, path, given)
            self.assertTrue(CMP._schema_errors(self.schema3, "prr_result_file", resolution), (path, given))  # the schema refuses it as it is
            report, record = self.both(run, mutate(run, "worlds.1.M_E", "1/7"), resolution)  # the first agent is wrong elsewhere
            self.assertEqual((record["valid"], record["forms_put_right"][0]["given"], record["forms_put_right"][0]["written"]), (True, given, value), (path, given))
            self.assertEqual((record["forms_put_right_count"], record["sha256"]), (1, sha_of(dump(resolution))), (path, given))
            self.assertEqual((report["computation"]["disagreements"][0]["resolution"], report["computation"]["objections"], report["withdrawn_blocks"]),
                             ("first_agent_erred", [], []), (path, given))
        # the first agent wrong in h1.variance, the second right there and with a right zero in another form: nothing is withdrawn
        run = mutate(self.run3, "worlds.0.M_E", "0/1")
        report, record = self.both(run, mutate(run, "h1.variance", "1/97"), mutate(run, "worlds.0.M_E", "0/5"))
        self.assertEqual((record["valid"], report["computation"]["disagreements"][0]["resolution"], report["withdrawn_blocks"], report["verdict_withdrawn"]),
                         (True, "first_agent_erred", [], False))
        # a zero in another form at the disputed field itself
        report, record = self.both(run, mutate(run, "worlds.0.M_E", "1/7"), mutate(run, "worlds.0.M_E", "0"))
        self.assertEqual((report["computation"]["disagreements"][0]["resolution"], report["withdrawn_blocks"]), ("first_agent_erred", []))
        # another number is another value, never made equal to the run's
        run = mutate(self.run3, "worlds.0.M_E", "1/3")
        report, record = self.both(run, mutate(run, "worlds.0.M_E", "1/7"), mutate(run, "worlds.0.M_E", "0.333"))
        (d,) = report["computation"]["disagreements"]
        self.assertEqual((record["valid"], record["forms_put_right"][0]["written"], d["resolution"]), (True, "333/1000", "confirmed"))

    def test_no_document_stops_the_step(self):
        """Whatever the resolution agent's file holds, a report is made; none of these gives a result."""
        erred = mutate(self.run3, "worlds.1.M_E", "1/7")
        deep = lambda bottom, n=4000: "[" * n + bottom + "]" * n
        objects = lambda bottom, n=4000: '{"a":' * n + bottom + "}" * n
        whole = dump(self.run3).decode("utf-8")
        inside = lambda old, new: whole.replace(old, new, 1)
        texts = ["[1.0, 2]", '"0/5"', "30.0", "1e400", "null", "true", "{}", "[]", '{"attempts": {"a": "0/5", "b": 1.0}}', '{"h1": "0/5", "worlds": "3"}',
                 '{"h1": ["0"], "selection": 3.0, "worlds": {"0": {"M_E": "0"}}}', '{"unknown": {"0/5": "0/5"}, "worlds": [null, 1.0, "x", [1.0]]}',
                 deep(""), deep("1.0"), objects("1.0"), deep("", 100000), deep('{"worlds": "0"}', 900),
                 inside('"attempts": [', '"attempts": "x", "old": ['), inside('"format"', f'"extra": {deep("1.0")}, "format"'),
                 inside('"format"', f'"extra": {objects("2.0")}, "format"'), inside('"worlds": [', f'"worlds": {deep("1.0")}, "old": [')]
        erred_checks = dump(checks_doc())
        run = dump(self.run3)
        for k, text in enumerate(texts):
            report = CMP.run_comparison(self.schema3, run, [(dump(erred), erred_checks)], (text.encode("utf-8"), None), dump(checker_doc()),
                                        run_sha256=sha_of(run))
            record = report["resolution_agent"]["prr_result"]
            self.assertEqual((record["valid"], "forms_put_right" in record, report["computation"]["disagreements"][0]["resolution"]), (False, False, "confirmed"),
                             (k, text[:80]))
            CMP.report_bytes(report)

    def test_a_document_that_the_schema_refuses_is_not_put_right(self):
        erred = mutate(self.run3, "worlds.1.M_E", "1/7")
        both = mutate(self.run3, "worlds.0.M_E", "2/4")  # a form that can be put right, beside an error that cannot
        both["extra"] = 1
        lacking = mutate(self.run3, "worlds.0.M_E", "2/4")
        del lacking["h1"]["n"]
        zero = mutate(self.run3, "worlds.0.M_E", "0/5")
        zero["extra"] = 1
        for resolution in (both, mutate(both, "extra", 2.0), lacking, zero,
                           mutate(self.run3, "worlds.0.M_E", 0.5), mutate(self.run3, "worlds.0.M_E", 1.0),  # a JSON number where a string is declared
                           mutate(self.run3, "worlds.0.M_E", "x"), mutate(self.run3, "worlds.0.M_E", "1/0"),  # no number
                           mutate(self.run3, "h1.p", "nan"), mutate(self.run3, "h1.variance", "-1/2"),  # a number the schema does not allow there
                           mutate(self.run3, "h1.t", "-0.00"),  # its repr is "-0.0", which the schema refuses
                           mutate(self.run3, "worlds.0.M_E", "2" * 5000 + "/4"),  # more digits than an integer may be read from
                           mutate(self.run3, "worlds.0.M_E", "1e999999999"), mutate(self.run3, "worlds.0.M_E", "1e-5000"),
                           mutate(self.run3, "selection.n_attempts", 5.5), mutate(self.run3, "selection.n_attempts", 1e300),
                           mutate(self.run3, "selection.n_attempts", "5")):  # a string where a count is declared
            report, record = self.both(self.run3, erred, resolution)
            self.assertEqual((report["resolution_agent"]["complete"], record["valid"], "forms_put_right" in record), (False, False, False))
            self.assertEqual((report["computation"]["disagreements"][0]["resolution"], report["computation"]["objections"]), ("confirmed", []))

    def test_a_number_is_never_changed(self):
        self.assertEqual([CMP._fraction_written(x) for x in ("2/4", "-6/4", "4/2", "0/1\n", "x", "1/0")], ["1/2", "-3/2", "2/1", "0/1", None, None])
        self.assertEqual([CMP._double_written(x) for x in ("0.500", "1.50e+1", "x")], ["0.5", "15.0", None])
        self.assertEqual([CMP._fraction_written(x) for x in ("0/5", "0", "3", "0.5", "25e-2", "1e999999999", "1e-10001")],
                         ["0/1", "0/1", "3/1", "1/2", "1/4", None, None])
        for value, written in ((30.0, 30), (-0.0, 0), (30.5, None), (2.0**53, None), (1e300, None)):
            faults = CMP._form_faults(self.schema3, "prr_result_file", mutate(self.run3, "selection.n_attempts", value))
            self.assertEqual([w for _, _, w in faults], [written], value)

    def test_the_first_agent_and_the_run_are_never_put_right(self):
        bad = mutate(self.run3, "worlds.0.M_E", "2/4")
        report = self.report(self.run3, [(bad, checks_doc())])
        record = report["prr_attempts"][0]["prr_result"]
        self.assertEqual((report["status"], record["valid"], "forms_put_right" in record), ("incomplete", False, False))
        second = self.report(self.run3, [(bad, checks_doc()), (mutate(self.run3, "worlds.1.M_E", "1/7"), checks_doc())])
        self.assertEqual((second["prr_attempt"], second["prr_attempts"][1]["prr_result"]["valid"]), (1, True))
        with self.assertRaises(CMP.RunRefused):
            self.report(bad, [(self.run3, checks_doc())])

    def test_the_list_is_capped_and_the_count_is_full(self):
        resolution = copy.deepcopy(self.run3)
        count = 0
        for world in resolution["worlds"]:
            for fold in world["folds"]:
                for claim, score in fold["scores_L"].items():
                    if "e" not in score:
                        fold["scores_L"][claim] = score + "0"
                        count += 1
        self.assertGreater(count, CMP.MAX_ERRORS)
        report, record = self.both(self.run3, mutate(self.run3, "worlds.1.M_E", "1/7"), resolution)
        self.assertEqual((len(record["forms_put_right"]), record["forms_put_right_count"], record["valid"]), (CMP.MAX_ERRORS, count, True))
        paths = [e["path"] for e in record["forms_put_right"]]
        self.assertEqual(paths, sorted(paths))
        self.assertEqual(report["computation"]["objections"], [])


class ExactToleranceTests(CompareCase):
    def test_the_tolerance_is_the_exact_number(self):
        self.assertEqual(CMP.P_TOLERANCE, Fraction(1, 10**12))
        a, b = "1.0000000000000002e-12", "1.9e-28"  # their difference is below 10^-12 and above the double 1e-12
        self.assertGreater(Fraction(float(a)) - Fraction(float(b)), Fraction(1e-12))
        self.assertTrue(CMP._p_agree(a, b))
        self.assertEqual(CMP.compare_docs(mutate(self.run3, "h1.p", a), mutate(self.run3, "h1.p", b)), [])
        self.assertFalse(CMP._p_agree(a, "0.0"))


_ABSENT = object()


def own_differences(run, other, path=()):
    """The test's own walk: every path at which `other` differs from `run`."""
    if type(run) is not type(other):
        return [path]
    if isinstance(run, dict):
        out = []
        for key in sorted(set(run) | set(other)):
            out += own_differences(run[key], other[key], path + (key,)) if key in run and key in other else [path + (key,)]
        return out
    if isinstance(run, list):
        out = [path] if len(run) != len(other) else []
        for k, (x, y) in enumerate(zip(run, other)):
            out += own_differences(x, y, path + (k,))
        return out
    if path == ("h1", "p"):
        try:
            x, y = float(run), float(other)
        except ValueError:
            return [path]
        agree = 0 <= x <= 1 and 0 <= y <= 1 and abs(Fraction(x) - Fraction(y)) <= Fraction(1, 10**12)
        return [] if agree else [path]
    return [] if run == other else [path]


def own_get(doc, path):
    for token in path:
        if isinstance(token, int) and isinstance(doc, list) and token < len(doc):
            doc = doc[token]
        elif isinstance(token, str) and isinstance(doc, dict) and token in doc:
            doc = doc[token]
        else:
            return _ABSENT
    return doc


def own_text(path):
    out = "$"
    for token in path:
        if isinstance(token, int):
            out += f"[{token}]"
        else:
            out += f".{token}" if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", token) else f"[{json.dumps(token, ensure_ascii=False)}]"
    return out


def pick(doc, rng, path=()):
    """A node of `doc` at or below `path` (which must exist); shallow nodes are the likelier ones."""
    node = own_get(doc, path)
    while isinstance(node, (dict, list)) and node:
        if path and rng.random() < 0.25:
            break
        key = rng.choice(sorted(node)) if isinstance(node, dict) else rng.randrange(len(node))
        path, node = path + (key,), node[key]
    return path


def damaged(doc, path, rng):
    """(a copy of `doc` with one damage at the node `path`, the damage): another value, another type, null, a list element dropped or added, a key dropped or
    added. Only the containers on the way are copied."""
    node = own_get(doc, path)
    kinds = ["type", "null"] if path else []
    if isinstance(node, dict):
        kinds += ["add_key"] + (["drop_key"] * 2 if node else [])
    elif isinstance(node, list):
        kinds += ["add_element"] + (["drop_element"] * 2 if node else [])
    else:
        kinds += ["value"] * 4
    kind = rng.choice(kinds)
    if kind == "drop_key":
        gone = rng.choice(sorted(node))
        new = {k: v for k, v in node.items() if k != gone}
    elif kind == "add_key":
        new = {**node, rng.choice(("zz", "a key")): rng.choice((1, "1/3", None, {}))}
    elif kind == "drop_element":
        k = rng.randrange(len(node))
        new = node[:k] + node[k + 1:]
    elif kind == "add_element":
        new = node + [node[rng.randrange(len(node))] if node else 7]
    elif kind == "null":
        new = None
    elif kind == "type":
        choices = [7, "x", True, [], {}, [1, 2], {"a": 1}]
        new = rng.choice([c for c in choices if type(c) is not type(node)])
    elif isinstance(node, bool):
        new = not node
    elif isinstance(node, int):
        new = node + rng.choice((1, 2))
    elif path == ("h1", "p") and isinstance(node, str):
        try:
            new = rng.choice((repr(float(node) + 5e-13), repr(float(node) + 2e-12), "0.5"))
        except ValueError:
            new = "0.5"
    elif isinstance(node, str):
        new = rng.choice(("1/3", "0.25", node + "1"))
    else:
        new = "1/3"
    return put(doc, path, new), (path, new)


def put(doc, path, new):
    if not path:
        return new
    out = dict(doc) if isinstance(doc, dict) else list(doc)
    out[path[0]] = put(doc[path[0]], path[1:], new)
    return out


def cut_down(value, name=None):
    """A valid result with fewer claims, sources, atoms, folds and permutations (the structure stays; the schema's minima do not): small enough for many
    random pairs."""
    if isinstance(value, dict):
        keys = sorted(value)[:2] if name in ("assignment", "claims", "scores_L", "sources") else list(value)
        return {key: cut_down(value[key], key) for key in keys}
    if isinstance(value, list):
        return [cut_down(child) for child in (value if name == "attempts" else value[:2])]
    return value


class RandomPairTests(CompareCase):
    """The last repairs: random pairs of damaged results of both agents, on the function level (a damaged document need not validate). Whatever the two agents
    have, (a) every difference between the run and the second agent is in the report, as a confirmed disagreement at that path or as an objection, and (b) a
    disagreement is confirmed only where the second agent itself differs from the run or gives no value."""

    PAIRS, FULL_PAIRS = 1500, 20  # on the cut-down results, and on the results as they are
    SEED = 20261222

    def pair(self, run, rng):
        first, done = run, []
        for _ in range(rng.randint(1, 3)):
            first, damage = damaged(first, pick(first, rng), rng)
            done.append(damage)
        second = run
        for _ in range(rng.randint(1, 3)):
            path, new = rng.choice(done)
            chance = rng.random()
            if chance < 0.2 and path and own_get(second, path[:-1]) is not _ABSENT and own_get(second, path) is not _ABSENT:
                second = put(second, path, new)  # the same damage
                continue
            if chance < 0.65:  # near a damage of the first agent: at, above or below it
                near = path[:rng.randint(max(len(path) - 2, 0), len(path))]
                while own_get(second, near) is _ABSENT:
                    near = near[:-1]
                path = pick(second, rng, near) if rng.random() < 0.5 else near
            else:
                path = pick(second, rng)
            second, _ = damaged(second, path, rng)
        return first, second

    def test_every_difference_is_reported_and_no_block_is_withdrawn_without_one(self):
        rng = random.Random(self.SEED)
        full = [(self.run2, self.schema2), (results_doc("o4", True), self.schema3), (self.run3, self.schema3), (results_doc("o2", False), self.schema2)]
        self.assertEqual({r["outcome"] == "not_enough_eligible_worlds" for r, _ in full}, {True, False})
        small = [(cut_down(run), schema) for run, schema in full]
        seen = dict.fromkeys(("pairs", "confirmed", "erred", "objection", "where_the_prr_differs", "below_an_erred_one", "prr_has_nothing"), 0)
        while seen["pairs"] < self.PAIRS + self.FULL_PAIRS:
            runs = small if seen["pairs"] < self.PAIRS else full
            run, schema = runs[seen["pairs"] % len(runs)]
            first, second = self.pair(run, rng)
            found = CMP.compare_docs(run, first)
            if not found:
                continue  # no resolution agent is started
            seen["pairs"] += 1
            resolved = CMP.resolve(CMP.classify(schema, found, run["outcome"]), run, given=True, doc=second)
            objections = CMP.find_objections(schema, run, first, second, resolved, run["outcome"])
            theirs = own_differences(run, second)
            confirmed = {tuple(d["tokens"]) for d in resolved if d["resolution"] == "confirmed"}
            # (a), and no objection where there is no difference or beside a confirmed disagreement of the same path
            self.assertEqual(sorted(o["path"] for o in objections), sorted(own_text(p) for p in theirs if p not in confirmed), (first, second))
            # (b): at the path of a confirmed disagreement the second agent differs, or the run has a value there and it has none
            for path in confirmed:
                lacks = own_get(second, path) is _ABSENT and own_get(run, path) is not _ABSENT
                self.assertTrue(path in theirs or lacks, (path, first, second))
            erred = [tuple(d["tokens"]) for d in resolved if d["resolution"] == "first_agent_erred"]
            prr_paths = set(own_differences(run, first))
            seen["confirmed"] += len(confirmed)
            seen["erred"] += len(erred)
            seen["objection"] += len(objections)
            seen["where_the_prr_differs"] += sum(1 for p in theirs if p not in confirmed and p in prr_paths)
            seen["below_an_erred_one"] += sum(1 for p in theirs if any(len(p) > len(t) and p[:len(t)] == t for t in erred))
            seen["prr_has_nothing"] += sum(1 for p in theirs if p not in confirmed and own_get(first, p) is _ABSENT)
        for name, count in seen.items():  # the pairs reach every case; the fifth is rare (a list of another length where the PRR has no list)
            self.assertGreater(count, 0 if name == "where_the_prr_differs" else 100, (name, seen))


if __name__ == "__main__":
    unittest.main()
