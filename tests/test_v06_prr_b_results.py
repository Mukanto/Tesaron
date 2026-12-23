"""Part 3c-2 B (PREREG_v0.6 section 6.1 and 9): the run's `RESULTS.json` (`confirm.results`) against the schema `OUTPUT_SCHEMA.json`.

The fixtures are REAL development worlds (draws 0 and 1 of `audit.v06.seeds.dev_seeds`, world seeds 700000 upward) through the production hooks with a
SYNTHETIC label (a bit of the hash of the claim; one attempt is made ineligible by an all-correct reader). No sealed label, no real truth, no salt and no
real run is touched; nothing here is a result of Tesaron. For speed the fixture analysis skips the independent F5 and F7 recomputations (controls, not under test),
memoizes `h3.world_h3` and `h2.e_world_values` on the identity of their inputs (the same function on the same objects) and replaces the further descriptive
analyses by the contested-atom part (the production `confirm.contested` functions), the only part RESULTS.json reads. The worlds are small samples
(n_required = 2 for outcomes 3 and 4, 3 for outcome 2), so the schema is checked with its three sample-size constants set to the fixture's (`relaxed_schema`);
everything else in the schema is the frozen one.

The shared fixtures are built once per process (`prr_fixtures()`); the other `test_v06_prr_b_*` modules import it.
"""

from __future__ import annotations

import ast
import copy
import dataclasses
import hashlib
import json
import math
import re
import unittest
from contextlib import ExitStack, contextmanager
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

from audit.v06.confirm import attempts as AT
from audit.v06.confirm import contested as CONTESTED
from audit.v06.confirm import f3_inputs as F3
from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import h1 as H1
from audit.v06.confirm import h2 as H2
from audit.v06.confirm import h3 as H3
from audit.v06.confirm import primary as P
from audit.v06.confirm import report as REPORT
from audit.v06.confirm import results as RES
from audit.v06.confirm import values as V
from audit.v06.confirm import verdict as VERDICT
from audit.v06.confirm.access import TruthAccess
from audit.v06.confirm.failure import Failure
from audit.v06.seeds import dev_seeds
from tesaron.worlds import WorldGenerationError

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "audit" / "v06" / "f3" / "OUTPUT_SCHEMA.json"
BOOTSTRAP_SEED = 4242
FLIP = True  # the synthetic label is the hash bit (False) or its negation (True); with True the fixture's mean world value exceeds 1/2 (with False it is 1 - that)
DRAWS = {0: 7, 1: 5, 2: 0, 3: 0, 4: 1}  # attempt -> development draw: 0 generation failure, 1 validity rejection, 2 ineligible, 3 and 4 eligible
CRIT_LOW, CRIT_HIGH = 0.0, 1e9  # a critical value that rejects whenever the mean exceeds 1/2, and one that never rejects


def draw_of(i: int) -> int:
    """The development draw of attempt i of the five-attempt fixtures."""
    return DRAWS[i]


class FixtureSeeds:
    """The development seeds of the draw of each attempt; the bootstrap seed is a constant of the test."""

    bootstrap = BOOTSTRAP_SEED
    records = ()  # the run manifest's seed table is empty in the tests that use these seeds

    def world(self, i):
        return dev_seeds(draw_of(i))[0]

    def encoding(self, i):
        return dev_seeds(draw_of(i))[1]

    def split(self, i):
        return dev_seeds(draw_of(i))[2]


class CopySeeds(FixtureSeeds):
    """The seeds of the full-size fixtures, whose attempts are copies of the two eligible real worlds: odd attempts copy attempt 3 (draw 0), even ones attempt 4 (draw 1)."""

    def world(self, i):
        return dev_seeds(0 if i % 2 else 1)[0]

    def encoding(self, i):
        return dev_seeds(0 if i % 2 else 1)[1]

    def split(self, i):
        return dev_seeds(0 if i % 2 else 1)[2]


class HashLabeler:
    """Synthetic labels: a deterministic bit of the hash of the claim (negated if FLIP). No world truth."""

    def claim_labels(self, claims):
        return {c: bool(hashlib.sha256(repr(c).encode("utf-8")).digest()[0] & 1) != FLIP for c in claims}


class AllCorrectLabeler:
    def claim_labels(self, claims):
        return {c: True for c in claims}


def relaxed_schema(n_required: int, max_attempts: int, crit_hex: str) -> dict:
    """The frozen schema with its three sample-size constants set to the fixture's (selection.n_required, selection.max_attempts, h1.crit); nothing else changes."""
    schema = copy.deepcopy(json.loads(SCHEMA_PATH.read_text(encoding="utf-8")))
    root = schema["definitions"]["prr_result_file"]["properties"]
    root["selection"]["properties"]["n_required"] = {"const": n_required}
    root["selection"]["properties"]["max_attempts"] = {"const": max_attempts}
    root["h1"]["oneOf"][0]["properties"]["crit"] = {"const": crit_hex}
    return schema


def schema_errors(doc: dict, schema: dict) -> list:
    from jsonschema import Draft7Validator
    from referencing import Registry

    wrapper = {"definitions": schema["definitions"], "$ref": "#/definitions/prr_result_file"}
    return sorted(f"{list(e.absolute_path)}: {e.message[:150]}" for e in Draft7Validator(wrapper, registry=Registry()).iter_errors(doc))


_MEMO: dict = {}


@contextmanager
def fast_analysis():
    """The speed-ups of the fixture analysis (see the module docstring); they change no value of any result that RESULTS.json reads."""
    real_world_h3, real_e = H3.world_h3, H2.e_world_values
    memo = _MEMO  # shared by all calls of this process; each entry keeps its inputs alive, so an id is never reused

    def world_h3(record, labels):
        key = ("h3", id(record), id(labels))
        if key not in memo:
            memo[key] = (record, labels, real_world_h3(record, labels))
        return memo[key][2]

    def e_world_values(record, labels):
        key = ("e", id(record), id(labels))
        if key not in memo:
            memo[key] = (record, labels, real_e(record, labels))
        return memo[key][2]

    def further(attempts_result, world_h3s, h2_worlds, world_components):
        attempts = list(attempts_result.selected_attempts)
        return SimpleNamespace(contested=CONTESTED.analyze([CONTESTED.world_proportion(
            [fr.scores["L"] for fr in a.record.folds], [fr.groups for fr in a.record.folds], a.labels) for a in attempts]))

    with ExitStack() as stack:
        stack.enter_context(mock.patch.object(H3, "world_h3", world_h3))
        stack.enter_context(mock.patch.object(H2, "e_world_values", e_world_values))
        stack.enter_context(mock.patch.object(P.FURTHER, "analyze", further))
        stack.enter_context(mock.patch.object(P.FID, "f5", lambda *a, **k: []))
        stack.enter_context(mock.patch.object(P.FID, "f7", lambda *a, **k: []))
        yield


def run_fixture_attempts(*, truth_map_claims=AT.pos_claims_of, hash_labeler=None, n_required: int = 2, max_attempts: int = 64):
    """The attempt loop on the real development worlds of `DRAWS` with the synthetic readers: attempts 0 (generation failure), 1 (validity rejection),
    2 (ineligible: every claim correct), 3 and 4 (eligible). `truth_map_claims`: the hook of the truth map (None: no map). Returns (AttemptsResult, spy)
    where `spy.log` lists ("fold labels" | "truth map", attempt) in the order the reader was asked and `spy.access` is the access that was used."""
    real = AT.Hooks()
    records: dict = {}
    spy = SimpleNamespace(log=[], calls=0)

    def generate(seed):
        if seed == dev_seeds(DRAWS[0])[0]:
            raise WorldGenerationError("planned")
        return real.generate(seed)

    def validate(world, ctx, enc):
        if world.seed == dev_seeds(DRAWS[1])[0]:
            return False, "synthetic validity rejection", 0
        return real.validate(world, ctx, enc)

    def build_record(inputs, split_seed, true_support):
        if split_seed not in records:
            records[split_seed] = real.build_record(inputs, split_seed, true_support)
        return records[split_seed]

    hooks = AT.Hooks(generate=generate, validate=validate, build_record=build_record,
                     fidelity=lambda record: [FID.FidelityResult(c, True) for c in ("F1", "F2", "F3", "F4")], truth_map_claims=truth_map_claims)
    inner = hash_labeler or HashLabeler()

    def labels(world):
        spy.calls += 1
        reader = AllCorrectLabeler() if spy.calls == 1 else inner  # the first valid world (attempt 2) is the ineligible one

        class Reader:
            def claim_labels(self, claims):
                claims = list(claims)
                spy.log.append(("claims", len(claims), spy.calls))
                return reader.claim_labels(claims)

        return Reader()

    spy.access = TruthAccess(labels=labels)
    return AT.run_attempts(FixtureSeeds(), spy.access, n_required=n_required, max_attempts=max_attempts, hooks=hooks), spy


def _analyze(ar, crit, f6_ok: bool, seed=BOOTSTRAP_SEED):
    check = (lambda *a: []) if f6_ok else (lambda *a: ["forced F6 problem"])
    with fast_analysis():
        return P.analyze(ar, seed, crit=crit, f6_check=check, f6_fixture_problems=[])


_FIXTURES: dict = {}


def prr_fixtures() -> SimpleNamespace:
    """Built once per process: `ar` (the attempts of the real development worlds, n_required = 2), `ar3` (the same attempts as an outcome-2 run: three required,
    five attempts the maximum, two eligible), and the PrimaryResults `res[(tag, f6_ok)]` for tag in "o2", "o3", "o4"."""
    if "x" in _FIXTURES:
        return _FIXTURES["x"]
    ar, spy = run_fixture_attempts()
    ar3 = dataclasses.replace(ar, n_required=3, max_attempts=5)
    res = {}
    for f6_ok in (True, False):
        base = _analyze(ar, CRIT_LOW, f6_ok)
        res[("o3", f6_ok)] = base
        high = H1.h1_test(base.world_values, crit=CRIT_HIGH)
        res[("o4", f6_ok)] = dataclasses.replace(base, outcome=VERDICT.outcome((), ar.n_eligible, ar.n_attempts, high, ar.n_required, ar.max_attempts),
                                                 h1=high, discordant=(base.lower_bound > Fraction(1, 2)) != high.reject)
        res[("o2", f6_ok)] = _analyze(ar3, CRIT_LOW, f6_ok)
    _FIXTURES["x"] = SimpleNamespace(ar=ar, ar3=ar3, res=res, seeds=FixtureSeeds(), spy=spy)
    return _FIXTURES["x"]


def full_size_fixtures() -> SimpleNamespace:
    """Results of FULL size (n_required = 30, at most 64 attempts, the pinned critical value), so that RESULTS.json and F3_INPUTS can be checked against the FROZEN schema
    and the protocol's constants: the attempts are copies of the two eligible real worlds (the records are shared; the attempt index differs), so the analysis
    (memoized on the records) is cheap. `res[("o4", f6_ok)]`: 30 selected worlds (no rejection: the mean is about 1/2); `res[("o2", f6_ok)]`: 29 selected worlds and 35
    generation failures, 64 attempts. Built once per process."""
    if "full" in _FIXTURES:
        return _FIXTURES["full"]
    fx = prr_fixtures()
    base = {1: fx.ar.attempts[3], 0: fx.ar.attempts[4]}
    eligible = [dataclasses.replace(base[i % 2], attempt=i) for i in range(30)]
    ar30 = AT.AttemptsResult(tuple(eligible), tuple(range(30)), (), 30, 64, (), None)
    plain = [AT.AttemptRecord(i, "generation_failed") for i in range(29, 64)]
    ar29 = AT.AttemptsResult(tuple(eligible[:29] + plain), tuple(range(29)), (), 30, 64, (), None)
    res = {}
    for f6_ok in (True, False):
        res[("o4", f6_ok)] = _analyze(ar30, None, f6_ok)
        res[("o2", f6_ok)] = _analyze(ar29, None, f6_ok)
    _FIXTURES["full"] = SimpleNamespace(res=res, seeds=CopySeeds(), ar30=ar30, ar29=ar29)
    return _FIXTURES["full"]


# --------------------------------------------------------------------------------------------------------------------- the tests
MANIFEST_SHA = "1" * 64
CRITS = {"o2": CRIT_LOW, "o3": CRIT_LOW, "o4": CRIT_HIGH}
_DOCS: dict = {}


def results_doc(tag: str, f6_ok: bool) -> dict:
    """RESULTS.json of the fixture result (built once)."""
    key = (tag, f6_ok)
    if key not in _DOCS:
        _DOCS[key] = RES.build_results(prr_fixtures().res[key], CRITS[tag], MANIFEST_SHA)
    return _DOCS[key]


def schema_for(tag: str):
    ar = prr_fixtures().ar3 if tag == "o2" else prr_fixtures().ar
    return relaxed_schema(ar.n_required, ar.max_attempts, float.hex(CRITS[tag]))


def fr(x):
    return None if x is None else Fraction(x)


def summ(d):
    from audit.v06.confirm.summary import Summary

    return Summary(d["n"], fr(d["mean"]), fr(d["variance"]), None if d["sd"] is None else float(d["sd"]), fr(d["median"]), fr(d["q1"]), fr(d["q3"]))


class SchemaTests(unittest.TestCase):
    def test_results_validate_against_the_schema_for_outcomes_2_3_and_4_with_f6_true_and_false(self):
        for tag in ("o2", "o3", "o4"):
            for f6_ok in (True, False):
                doc = results_doc(tag, f6_ok)
                self.assertEqual(schema_errors(doc, schema_for(tag)), [], (tag, f6_ok))
                self.assertEqual(doc["f6_ok"], f6_ok)
                self.assertEqual(doc["inputs_manifest_sha256"], MANIFEST_SHA)
                self.assertEqual(doc["format"], "tesaron-v0.6-prr-result-1")

    def test_the_frozen_schema_itself_is_the_one_checked(self):
        """The fixture schema differs from the frozen one in the three sample-size constants only."""
        frozen = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        relaxed = schema_for("o3")
        a, b = copy.deepcopy(frozen), copy.deepcopy(relaxed)
        for d in (a, b):
            root = d["definitions"]["prr_result_file"]["properties"]
            root["selection"]["properties"]["n_required"] = root["selection"]["properties"]["max_attempts"] = None
            root["h1"]["oneOf"][0]["properties"]["crit"] = None
        self.assertEqual(a, b)
        self.assertEqual(hashlib.sha256(SCHEMA_PATH.read_bytes()).hexdigest(), "0902a4d0892b52dafca1304fc946347a2032dc3fae7294358a73999f99a1f9fb")

    def test_the_schema_catches_a_corrupted_document(self):
        doc = copy.deepcopy(results_doc("o3", True))
        doc["h1"]["p"] = "nan"
        doc["worlds"][0]["M_L"] = "1/0"  # a zero denominator
        doc["worlds"][0]["extra"] = 1
        self.assertGreaterEqual(len(schema_errors(doc, schema_for("o3"))), 3)

    def test_the_outcome_and_the_branches_of_the_schema(self):
        fx = prr_fixtures()
        o3, o4, o2 = results_doc("o3", True), results_doc("o4", True), results_doc("o2", True)
        self.assertEqual((o3["outcome"], o4["outcome"], o2["outcome"]), ("supported", "not_supported", "not_enough_eligible_worlds"))
        for doc in (o3, o4):
            self.assertIsNone(doc["partial"])
            self.assertEqual((doc["h1"]["n"], doc["h1"]["df"]), (2, 1))
            self.assertIsNotNone(doc["bootstrap"])
            self.assertIsNotNone(doc["mirror"]["t_rev"])
            self.assertIsInstance(doc["h2"]["intervals"]["H2"], list)
            self.assertTrue(all(w["contested"] is None for w in doc["worlds"]))
        self.assertTrue(o3["h1"]["reject"])
        self.assertFalse(o4["h1"]["reject"])
        self.assertIsNone(o2["h1"])
        self.assertIsNone(o2["bootstrap"])
        self.assertIsNone(o2["mirror"]["t_rev"])
        self.assertIsNone(o2["h2"]["intervals"])
        self.assertEqual(sorted(o2["partial"]), ["contested", "eligibility_rate", "ineligible_components", "validity_reasons"])
        self.assertTrue(all(sorted(w["contested"]) == ["D|OC", "D|OR", "n_inconsistent"] for w in o2["worlds"]))
        self.assertEqual(o2["partial"]["eligibility_rate"], "2/5")
        self.assertEqual(o2["partial"]["validity_reasons"], {"synthetic validity rejection": 1})
        self.assertEqual(o2["partial"]["ineligible_components"], {"OC": 1, "OR": 1, "D": 1})
        self.assertEqual(o3["selection"], {"selected": [3, 4], "n_attempts": 5, "n_eligible": 2, "n_required": 2, "max_attempts": 64,
                                           "counts": {"generation_failed": 1, "invalid": 1, "ineligible": 1, "eligible": 2}, "stop_rule_holds": True})
        self.assertEqual(o2["selection"]["stop_rule_holds"], True)  # fewer than required eligible and the maximum (5) made
        self.assertEqual([a["status"] for a in o3["attempts"]], ["generation_failed", "invalid", "ineligible", "eligible", "eligible"])
        plain = o3["attempts"][0]
        self.assertEqual((plain["assignment"], plain["folds"], plain["failures"], plain["validity_reason"]), (None, None, None, None))
        self.assertEqual(o3["attempts"][1]["validity_reason"], "synthetic validity rejection")
        ineligible = o3["attempts"][2]
        self.assertEqual(len(ineligible["failures"]), 12)  # every reader answer was "correct": no group of any fold has a wrong claim
        self.assertEqual(ineligible["failures"][:3], [[0, "OC"], [0, "OR"], [0, "D"]])
        self.assertEqual(o3["attempts"][3]["failures"], [])
        self.assertEqual(sorted(o3["attempts"][3]["assignment"]), sorted(str(a) for a in fx.res[("o3", True)].attempts.attempts[3].record.assignment))

    def test_with_f6_false_nothing_depends_on_the_s_arm(self):
        doc = results_doc("o3", False)
        self.assertIsNone(doc["h3"])
        self.assertIsNone(doc["h2"]["mean_identity"])
        self.assertIsNotNone(doc["h2"]["intervals"]["H2"])
        self.assertIsNone(doc["h2"]["intervals"]["Het"])
        for w in doc["worlds"]:
            self.assertIsNone(w["M_S"])
            self.assertIsNone(w["components_S"])
            self.assertIsNone(w["delta_h3"])
            self.assertTrue(all(f["S"] is None for f in w["folds"]))
            self.assertTrue(all(w["h2"][lv]["H3"] is None and w["h2"][lv]["Het"] is None and w["h2"][lv]["H2"] is not None for lv in w["h2"]))
        for lv in doc["h2"]["summaries"]:
            self.assertIsNone(doc["h2"]["summaries"][lv]["H3"])
            self.assertIsNone(doc["h2"]["summaries"][lv]["Het"])
        with_s = results_doc("o3", True)
        self.assertEqual(doc["h2"]["summaries"]["macro"]["H2"], with_s["h2"]["summaries"]["macro"]["H2"])  # dH2 is the same either way

    def test_the_s_arm_of_each_fold_holds_16_permutations_and_the_identity_of_the_means(self):
        doc = results_doc("o3", True)
        for w in doc["worlds"]:
            for f in w["folds"]:
                s = f["S"]
                self.assertEqual(len(s["permutations"]), 16)
                self.assertEqual(sorted(x for pair in s["matching"] for x in pair), sorted(f["s12"]["sources"]))
                self.assertEqual(Fraction(s["total_distance"]), sum((Fraction(d) for d in s["pair_distances"]), Fraction(0)))
                self.assertEqual(Fraction(s["mean"]["macro"]), sum((Fraction(q["macro"]) for q in s["permutations"]), Fraction(0)) / 16)
            self.assertEqual(Fraction(w["delta_h3"]["macro"]), Fraction(w["M_L"]) - Fraction(w["M_S"]))
            self.assertEqual(Fraction(w["h2"]["macro"]["H2"]), Fraction(w["h2"]["macro"]["H3"]) + Fraction(w["h2"]["macro"]["Het"]))
        self.assertTrue(all(doc["h2"]["mean_identity"].values()))

    # ---------------------------------------------------------------------------------------------------------- the numbers
    def test_the_counts_are_the_pair_counts_of_the_claims_in_the_document_itself(self):
        """An independent brute-force count over the document's own claims, labels and scores (not the production loop)."""
        doc = results_doc("o3", True)
        a = doc["attempts"][3]
        w = doc["worlds"][0]
        self.assertEqual(w["attempt"], 3)
        for f, fold in enumerate(w["folds"]):
            claims = a["folds"][f]["claims"]
            for g, cell in fold["auc_L"].items():
                correct = [float(fold["scores_L"][c]) for c, v in claims.items() if v["group"] == g and v["correct"]]
                wrong = [float(fold["scores_L"][c]) for c, v in claims.items() if v["group"] == g and not v["correct"]]
                wins = sum(1 for x in correct for y in wrong if x > y)
                ties = sum(1 for x in correct for y in wrong if x == y)
                self.assertEqual((cell["n_correct"], cell["n_wrong"], cell["wins"], cell["ties"]), (len(correct), len(wrong), wins, ties), (f, g))
                self.assertEqual(Fraction(cell["auc"]), Fraction(2 * wins + ties, 2 * len(correct) * len(wrong)))
            self.assertEqual(Fraction(fold["macro_L"]), sum((Fraction(c["auc"]) for c in fold["auc_L"].values()), Fraction(0)) / 3)
            # the mirror: every reversed AUC is 1 - AUC (reversed scores 1 - s), the E arm's c is a double
            for g in ("OC", "OR", "D"):
                self.assertEqual(Fraction(fold["mirror"][g]), 1 - Fraction(fold["auc_L"][g]["auc"]))
            self.assertEqual(Fraction(fold["mirror"]["macro"]), 1 - Fraction(fold["macro_L"]))
        self.assertEqual(Fraction(w["M_L"]), sum((Fraction(f["macro_L"]) for f in w["folds"]), Fraction(0)) / 4)
        self.assertEqual(Fraction(w["mirror"]["M_rev"]), 1 - Fraction(w["M_L"]))

    def test_number_forms(self):
        self.assertEqual([RES.frac(x) for x in (Fraction(2, 4), 0, -3, Fraction(-6, 4), Fraction(0, 5))], ["1/2", "0/1", "-3/1", "-3/2", "0/1"])
        self.assertEqual([RES.dbl(x) for x in (0.1, 1.0, -0.0, 0.0, 1e-05, 0.75, np.float64(0.5))], ["0.1", "1.0", "0.0", "0.0", "1e-05", "0.75", "0.5"])
        self.assertEqual([RES.t_text(x) for x in (math.inf, -math.inf, 1.5, -0.0, 0.0, -2.25)], ["inf", "-inf", "1.5", "0.0", "0.0", "-2.25"])
        for bad in (math.nan, math.inf):
            with self.assertRaises(ValueError):
                RES.dbl(bad)
        with self.assertRaises(ValueError):
            RES.t_text(math.nan)
        with self.assertRaises(TypeError):
            RES.frac(True)
        with self.assertRaises(TypeError):
            RES.frac(0.5)
        doc = results_doc("o3", True)
        self.assertEqual(doc["h1"]["crit"], float.hex(CRIT_LOW))
        self.assertEqual(results_doc("o4", True)["h1"]["crit"], float.hex(CRIT_HIGH))
        h1 = prr_fixtures().res[("o3", True)].h1
        self.assertEqual((doc["h1"]["t"], doc["h1"]["p"]), (repr(h1.t), repr(h1.p)))
        for w in doc["worlds"]:
            for f in w["folds"]:
                for text in f["scores_L"].values():
                    self.assertEqual(repr(float(text)), text)
                self.assertEqual(repr(float(f["E"]["c"])), f["E"]["c"])
        self.assertTrue(re.fullmatch(r"-?[0-9]+/[0-9]+", doc["h1"]["mean"]))
        self.assertNotIn("e", doc["h1"]["mean"])

    def test_the_degenerate_cases_use_inf_and_inf_t_rev(self):
        res = prr_fixtures().res[("o3", True)]
        same = dataclasses.replace(res, world_values=(res.world_values[0], res.world_values[0]))  # only the statistic's inputs: not a consistent result
        with self.assertRaises(RES.PrrMismatch):
            RES.build_results(same, CRIT_LOW, MANIFEST_SHA)  # the kept values no longer give the kept world values
        self.assertEqual(RES.t_text(H1.statistic([Fraction(3, 4), Fraction(3, 4)]).t), "inf")
        self.assertEqual(RES.t_text(H1.statistic([Fraction(1, 4), Fraction(1, 4)]).t), "-inf")
        self.assertEqual(RES.t_text(H1.statistic([Fraction(1, 2), Fraction(1, 2)]).t), "0.0")

    # ---------------------------------------------------------------------------------------------------------- cross test 1
    def lines_of(self, tag, f6_ok):
        res = prr_fixtures().res[(tag, f6_ok)]
        return REPORT.lines(res.outcome, P.report_data(res), further_lines_=())

    def test_cross_test_1_the_report_and_results_json_print_the_same_numbers(self):
        for tag in ("o3", "o4"):
            for f6_ok in (True, False):
                doc, lines = results_doc(tag, f6_ok), self.lines_of(tag, f6_ok)
                text = "\n".join(lines)
                h1, boot = doc["h1"], doc["bootstrap"]
                template = REPORT.SUPPORTED_SENTENCE if doc["outcome"] == "supported" else REPORT.NOT_SUPPORTED_SENTENCE
                expected = REPORT._render(template, a=REPORT.fmt_auc(Fraction(h1["mean"])), N=h1["n"], **{"N−1": h1["df"]},
                                          t=REPORT.fmt_t(float(h1["t"]), h1["n"], h1["degenerate"]), p=REPORT.p_clause(float(h1["p"])),
                                          b=REPORT.fmt_auc(Fraction(boot["lower_bound"])))
                self.assertEqual(lines[:3], [REPORT.FIRST_LINE, "", expected], (tag, f6_ok))  # N, a, t, p display, decision, b (2026-12-23: third line)
                self.assertIn(REPORT.zero_variance_line(h1["degenerate"]), lines)
                self.assertEqual(REPORT.DISCORDANCE_TEXT in lines, boot["discordant"])
                self.assertEqual(doc["mirror"]["status"], "PASS")
                self.assertIn(REPORT.MIRROR_TEXT, lines)
                self.assertEqual(REPORT.fmt_t(float(doc["mirror"]["t_rev"])), REPORT.fmt_t(-float(h1["t"])))
                for g in ("OC", "OR", "D"):  # block 3
                    self.assertIn(f"{g}: {REPORT.fmt_summary(summ(doc['components'][g]))}", lines)
                if f6_ok:  # block 6
                    for key, name in REPORT.LEVEL_NAMES:
                        self.assertIn(f"{name}: {REPORT.fmt_summary(summ(doc['h3']['summaries'][key]))}", lines)
                else:
                    self.assertIn(REPORT.F6_WITHHELD_NOTICE, lines)
                    self.assertIsNone(doc["h3"])
                for key, name in REPORT.LEVEL_NAMES:  # block 7
                    s = doc["h2"]["summaries"][key]
                    if f6_ok:
                        for q, label in (("H2", "ΔH2"), ("H3", "ΔH3"), ("Het", "ΔHeterogeneity")):
                            self.assertIn(f"  {label}: {REPORT.fmt_summary(summ(s[q]))}", lines)
                    else:
                        self.assertIn(f"{name}: ΔH2 {REPORT.fmt_summary(summ(s['H2']))}", lines)
                iv = doc["h2"]["intervals"]
                self.assertIn(f"ΔH2 {REPORT._interval_text((Fraction(iv['H2'][0]), Fraction(iv['H2'][1])))}", lines)
                if f6_ok:
                    self.assertIn(f"ΔHeterogeneity {REPORT._interval_text((Fraction(iv['Het'][0]), Fraction(iv['Het'][1])))}", lines)
                self.assertIn(f"Number of eligible worlds: {doc['h2']['n']}.", lines)
                self.assertEqual(doc["h3"] is None, not f6_ok)
                self.assertIn(text.count("\n") >= 1, (True,))

    def test_cross_test_1_the_outcome_2_counts(self):
        for f6_ok in (True, False):
            doc, lines = results_doc("o2", f6_ok), self.lines_of("o2", f6_ok)
            sel, part = doc["selection"], doc["partial"]
            self.assertEqual(lines[:3], [REPORT.FIRST_LINE, "", REPORT._render(REPORT.NOT_ENOUGH_SENTENCE, n_e=sel["n_eligible"], M=sel["n_attempts"],
                                                                        N=sel["n_required"])])
            self.assertIn(f"Attempts: {sel['n_attempts']} of at most {sel['max_attempts']}; eligible: {sel['n_eligible']}; eligibility rate: "
                          f"{REPORT.fmt_rate(Fraction(part['eligibility_rate']))}.", lines)
            c = sel["counts"]
            self.assertIn(f"Rejection reasons: generation failures {c['generation_failed']}; validity rejections {c['invalid']}; ineligible worlds {c['ineligible']}.", lines)
            self.assertIn("Validity rejections by reason: " + ", ".join(f"{k} {v}" for k, v in sorted(part["validity_reasons"].items())) + ".", lines)
            self.assertIn("Ineligible worlds that failed in a component: " + ", ".join(f"{g} {part['ineligible_components'][g]}" for g in ("OC", "OR", "D")) + ".", lines)
            for g in ("OC", "OR", "D"):
                self.assertIn(f"{g}: {REPORT.fmt_summary(summ(doc['components'][g]))}", lines)
            self.assertIn("Mirror identity (AUCs only; no t-statistic): verified.", lines)
            self.assertEqual(doc["mirror"]["status"], "PASS")
            for t in ("D|OC", "D|OR"):  # the contested-atom diagnostic
                cell = part["contested"][t]
                self.assertIn(f"{t}: number of evaluable worlds {cell['n_evaluable']}; "
                              + ("not computable (no evaluable world)" if not cell["n_evaluable"] else REPORT.fmt_summary(summ(cell["summary"]))), lines)
                self.assertIn(f"{t}: eligible contested atom-passes per world (four folds pooled): " + ", ".join(str(w["contested"][t]["n_atoms"]) for w in doc["worlds"]), lines)
            self.assertIn("Contested atom-passes with no correct side (not eligible, left out of every denominator), per world: "
                          + ", ".join(str(w["contested"]["n_inconsistent"]) for w in doc["worlds"]), lines)
            if f6_ok:
                for key, name in REPORT.LEVEL_NAMES:
                    self.assertIn(f"{name}: {REPORT.fmt_summary(summ(doc['h3']['summaries'][key]))}", lines)

    # ---------------------------------------------------------------------------------------------------------- consistency checks
    def corrupt(self, **changes):
        res = dataclasses.replace(prr_fixtures().res[("o3", True)], **changes)
        return RES.build_results(res, CRIT_LOW, MANIFEST_SHA)

    def test_each_consistency_check_raises_on_a_corrupted_kept_value(self):
        res = prr_fixtures().res[("o3", True)]
        wv = list(res.world_values)
        with self.subTest("the kept world value"):
            with self.assertRaises(RES.PrrMismatch):
                self.corrupt(world_values=(wv[0] + Fraction(1, 1000), wv[1]))
        with self.subTest("the kept world components"):
            wc = [dict(c) for c in res.world_components]
            wc[1]["OR"] = wc[1]["OR"] + Fraction(1, 1000)
            with self.assertRaises(RES.PrrMismatch):
                self.corrupt(world_components=tuple(wc))
        with self.subTest("the kept reversed world value"):
            bad = dataclasses.replace(res.mirror, rev_values=(res.mirror.rev_values[0], res.mirror.rev_values[1] + Fraction(1, 1000)))
            with self.assertRaises(RES.PrrMismatch):
                self.corrupt(mirror=bad)
        with self.subTest("t in the kept H1 result"):
            with self.assertRaises(RES.PrrMismatch):
                self.corrupt(h1=dataclasses.replace(res.h1, t=res.h1.t + 1e-3))
        with self.subTest("the mean in the kept H1 result"):
            with self.assertRaises(RES.PrrMismatch):
                self.corrupt(h1=dataclasses.replace(res.h1, mean=res.h1.mean + Fraction(1, 1000)))
        with self.subTest("p in the kept H1 result"):
            with self.assertRaises(RES.PrrMismatch):
                self.corrupt(h1=dataclasses.replace(res.h1, p=0.5))
        with self.subTest("the critical value used"):
            with self.assertRaises(RES.PrrMismatch):
                RES.build_results(res, 1.5, MANIFEST_SHA)
        with self.subTest("the kept dH2"):
            w0 = res.h2.worlds[0]
            values = {**w0.values, "macro": {**w0.values["macro"], "H2": w0.values["macro"]["H2"] + Fraction(1, 1000)}}
            worlds = (dataclasses.replace(w0, values=values),) + tuple(res.h2.worlds[1:])
            with self.assertRaises(RES.PrrMismatch):
                self.corrupt(h2=dataclasses.replace(res.h2, worlds=worlds))
        with self.subTest("the kept H3 world"):
            h3w = res.h3.worlds[0]
            bad = dataclasses.replace(res.h3, worlds=(dataclasses.replace(h3w, m_l=h3w.m_l + Fraction(1, 1000)),) + tuple(res.h3.worlds[1:]))
            with self.assertRaises(RES.PrrMismatch):
                self.corrupt(h3=bad)
        with self.subTest("the kept S arm of a fold"):
            h3w = res.h3.worlds[0]
            fold = dataclasses.replace(h3w.folds[0], l_macro=h3w.folds[0].l_macro + Fraction(1, 1000))
            bad = dataclasses.replace(res.h3, worlds=(dataclasses.replace(h3w, folds=(fold,) + tuple(h3w.folds[1:])),) + tuple(res.h3.worlds[1:]))
            with self.assertRaises(RES.PrrMismatch):
                self.corrupt(h3=bad)

    def test_the_auc_rebuilt_from_the_counts_is_checked_against_the_production_auc(self):
        real = RES.pair_counts
        with mock.patch.object(RES, "pair_counts", lambda c, w: (lambda n_c, n_w, wins, ties: (n_c, n_w, wins + 1, ties))(*real(c, w))):
            with self.assertRaises(RES.PrrMismatch):
                RES.build_results(prr_fixtures().res[("o3", True)], CRIT_LOW, MANIFEST_SHA)

    def test_the_e_arm_and_the_kept_s12_record_are_checked(self):
        res = prr_fixtures().res[("o3", True)]
        real = H2.e_world_values
        with mock.patch.object(RES.H2, "e_world_values", lambda record, labels: (lambda m, c: (m + Fraction(1, 1000), c))(*real(record, labels))):
            with self.assertRaises(RES.PrrMismatch):
                RES.build_results(res, CRIT_LOW, MANIFEST_SHA)
        # a degree that is not float(d_s)
        attempts = list(res.attempts.attempts)
        rec = attempts[3].record
        fold0 = rec.folds[0]
        arms = dataclasses.replace(fold0.arms, supports={**fold0.arms.supports, "L": {**fold0.arms.supports["L"], "s0": 0.123456}})
        bad_rec = dataclasses.replace(rec, folds=(dataclasses.replace(fold0, arms=arms),) + tuple(rec.folds[1:]))
        attempts[3] = dataclasses.replace(attempts[3], record=bad_rec)
        broken = dataclasses.replace(res, attempts=dataclasses.replace(res.attempts, attempts=tuple(attempts)))
        with self.assertRaises(RES.PrrMismatch):
            RES.build_results(broken, CRIT_LOW, MANIFEST_SHA)

    def test_an_invalid_run_has_no_results(self):
        invalid = P.invalid_result(prr_fixtures().ar, Failure("F1", "attempt 2"))
        with self.assertRaises(ValueError):
            RES.build_results(invalid, CRIT_LOW, MANIFEST_SHA)

    def test_a_result_without_the_descriptive_analyses_is_refused(self):
        res = prr_fixtures().res[("o3", True)]
        with self.assertRaises(RES.PrrMismatch):
            RES.build_results(dataclasses.replace(res, f6=None), CRIT_LOW, MANIFEST_SHA)

    # ---------------------------------------------------------------------------------------------------------- no random state
    def test_a_repeated_call_touches_no_generator_state_and_changes_no_result(self):
        res = prr_fixtures().res[("o3", True)]
        before_attempts, before_h1 = res.attempts, res.h1
        np.random.seed(99)
        state = np.random.get_state()
        import random

        random.seed(5)
        py_state = random.getstate()
        with mock.patch.object(np.random, "Generator", side_effect=AssertionError("a generator was created")), \
                mock.patch.object(np.random, "PCG64", side_effect=AssertionError("a bit generator was created")), \
                mock.patch.object(np.random, "default_rng", side_effect=AssertionError("default_rng")), \
                mock.patch.object(np.random, "seed", side_effect=AssertionError("seed")):
            first = RES.build_results(res, CRIT_LOW, MANIFEST_SHA)
            second = RES.build_results(res, CRIT_LOW, MANIFEST_SHA)
        self.assertEqual(first, second)
        self.assertEqual(first, results_doc("o3", True))
        after = np.random.get_state()
        self.assertTrue(state[0] == after[0] and np.array_equal(state[1], after[1]) and state[2:] == after[2:])
        self.assertEqual(random.getstate(), py_state)
        self.assertIs(res.attempts, before_attempts)
        self.assertIs(res.h1, before_h1)
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(results_doc("o3", True), sort_keys=True))

    def test_results_json_holds_no_label_map_and_no_input(self):
        text = json.dumps(results_doc("o3", True))
        for word in ("truth", "split_permutation", "vocabulary", "class_units", "reports"):
            self.assertNotIn(f'"{word}"', text)

    def test_the_import_of_the_module(self):
        tree = ast.parse((ROOT / "audit" / "v06" / "confirm" / "results.py").read_text(encoding="utf-8"))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                names.add(node.module)
        self.assertFalse({"audit.v06.confirm.seal", "audit.v06.sealed_labels", "audit.v06.confirm.access", "audit.v06.confirm.runner"} & names)
        self.assertNotIn("numpy", {n for node in ast.walk(tree) if isinstance(node, ast.Import) for n in (a.name for a in node.names)})  # no random number is drawn here


class FullSizeTests(unittest.TestCase):
    """RESULTS.json of FULL size against the FROZEN schema (n_required = 30, at most 64 attempts, the pinned critical value): the attempts are copies of the two real
    eligible worlds (`full_size_fixtures`)."""

    @classmethod
    def setUpClass(cls):
        cls.fx = full_size_fixtures()
        cls.frozen = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        cls.docs = {key: RES.build_results(res, H1.T_CRIT_29, MANIFEST_SHA) for key, res in cls.fx.res.items()}

    def test_the_frozen_schema_validates_every_full_size_document(self):
        for key, doc in self.docs.items():
            self.assertEqual(schema_errors(doc, self.frozen), [], key)

    def test_the_full_size_selection_and_blocks(self):
        for f6_ok in (True, False):
            o4, o2 = self.docs[("o4", f6_ok)], self.docs[("o2", f6_ok)]
            self.assertIn(o4["outcome"], ("supported", "not_supported"))
            self.assertEqual((o4["h1"]["n"], o4["h1"]["df"], o4["h1"]["crit"]), (30, 29, "0x1.b2f9fd22b609ap+0"))
            self.assertEqual((len(o4["worlds"]), o4["selection"]["n_eligible"], o4["selection"]["stop_rule_holds"], len(o4["attempts"])), (30, 30, True, 30))
            self.assertEqual(o4["selection"]["selected"], list(range(30)))
            self.assertEqual(len(o4["bootstrap"]["lower_bound"]) > 0, True)
            self.assertEqual((o2["outcome"], len(o2["worlds"]), len(o2["attempts"]), o2["selection"]["stop_rule_holds"]), ("not_enough_eligible_worlds", 29, 64, True))
            self.assertEqual(o2["partial"]["eligibility_rate"], "29/64")
            self.assertIsNone(o2["h1"])
            self.assertEqual(o4["h3"] is None, not f6_ok)

    def test_a_29th_world_without_the_64th_attempt_is_not_a_stop(self):
        short = dataclasses.replace(self.fx.ar29, attempts=self.fx.ar29.attempts[:60])
        self.assertFalse(RES._stop_rule_holds(short.attempts, 30, 64))  # fewer than required and fewer than the maximum made
        self.assertTrue(RES._stop_rule_holds(self.fx.ar29.attempts, 30, 64))
        self.assertTrue(RES._stop_rule_holds(self.fx.ar30.attempts, 30, 64))
        self.assertFalse(RES._stop_rule_holds(self.fx.ar30.attempts + (AT.AttemptRecord(30, "generation_failed"),), 30, 64))  # attempts after the 30th eligible world

    def test_the_bootstrap_array_has_shape_10000_by_30(self):
        res = self.fx.res[("o4", True)]
        self.assertEqual(res.bootstrap_index.shape, (10000, 30))
        self.assertIsNone(self.fx.res[("o2", True)].bootstrap_index)


class TestHelperModule:  # keeps unittest discovery from treating the helpers as an empty test module
    pass
