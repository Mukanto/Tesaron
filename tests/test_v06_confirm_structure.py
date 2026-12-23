"""A39b (PREREG_v0.6 section 3.3, "Structural reports (truth-free)"): the structural report of a world, counts only. By hand on the
fixture world (four identical folds: OC 4, OR 8, D 8 claims each), the allowlist on a real development world's record (no label), and the
after-run aggregates on hand-built label counts."""

import copy
import inspect
import unittest
from fractions import Fraction
from types import SimpleNamespace

from audit.v06 import allowlist
from audit.v06.confirm import h3 as H3
from audit.v06.confirm import structure as ST
from tests.test_v06_confirm_desc_common import fixture_labels, fixture_record
from tests.test_v06_indep_common import real_record

F = Fraction


class FixtureWorldTests(unittest.TestCase):
    def setUp(self):
        self.record = fixture_record()
        self.report = ST.world_report(self.record, H3.world_h3(self.record, fixture_labels()).folds)

    def test_the_fold_counts_by_hand(self):
        f = self.report["folds"]["0"]
        self.assertEqual(len(self.report["folds"]), 4)
        self.assertEqual((f["n_universe"], f["n_claims"]), (20, {"OC": 4, "OR": 8, "D": 8}))
        # the class claims score 0.9 whatever the sources do: source-independent; every relation claim depends on its source
        self.assertEqual(f["n_source_independent"], {"OC": 4, "OR": 0, "D": 0})
        self.assertEqual((f["d_by_rule"], f["d_by_polarity"]), ({"Rd": 8}, {"POS": 8}))  # the eight D claims come from the rule Rd
        # tie groups of L's scores: OC all 0.9 (one group of 4); OR and D: four claims at 0.9 and four at 0.3 (two groups of 4)
        self.assertEqual(f["tie_histogram"], {"OC": {"4": 1}, "OR": {"4": 2}, "D": {"4": 2}})
        self.assertEqual(f["r4_instances"], 0)
        self.assertEqual(f["reports_per_source"], {"min": 1, "median": 1, "max": 1})
        self.assertEqual(f["n_reports"], 8)
        # no training report: the S-12 closure holds the four class facts only
        self.assertEqual(f["closure_overlap"], {"OC": 4, "OR": 0, "D": 0})
        self.assertEqual(f["wall_excluded"]["OC"], {"class_atoms": 4, "relation_atoms": 0})
        self.assertEqual(f["wall_remaining"], {"OC": 0, "OR": 8, "D": 8})
        self.assertEqual(f["contested_atoms"], {"D|OC": 0, "D|OR": 0})
        self.assertEqual(f["pair_distances"], [0.0, 0.0, 0.0, 0.0])  # the constant key: every distance is 0
        self.assertEqual(f["gap_to_second"], 0.0)

    def test_the_world_counts_by_hand(self):
        w = self.report["world"]
        self.assertEqual(w["n_reports"], 0)  # the world's own D_derive list of the fixture record is empty
        self.assertEqual(w["r4_full"], 0)
        self.assertEqual(w["claims_scored_in"], {"4": 20})  # the four identical folds: every claim is scored in all four passes
        # six fold pairs, identical folds: intersection = union = the component's size in every pair
        self.assertEqual(w["jaccard"], {"OC": {"intersection": 24, "union": 24}, "OR": {"intersection": 48, "union": 48},
                                        "D": {"intersection": 48, "union": 48}})
        self.assertEqual(w["atom_report_overlap"], 8)  # the eight reported atoms occur in the four (identical) evaluation folds

    def test_counts_only_no_claim_atom_source_or_label_is_in_the_report(self):
        def walk(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    yield k
                    yield from walk(v)
            elif isinstance(x, (list, tuple)):
                for v in x:
                    yield from walk(v)
            else:
                yield x

        leaves = list(walk(self.report))
        self.assertFalse([x for x in leaves if isinstance(x, str) and any(ch in x for ch in "()")])  # no atom like r0(e0, e1)
        self.assertEqual(list(inspect.signature(ST.world_report).parameters), ["record", "fold_h3s"])  # no label, no truth function

    def test_without_the_h3_results_no_pairing_counts_are_given(self):
        report = ST.world_report(self.record)
        self.assertNotIn("pair_distances", report["folds"]["0"])

    def test_the_aggregate_pools_min_median_max_over_the_world_folds(self):
        agg = ST.aggregate([self.report, self.report])
        self.assertEqual(agg["n_universe"], {"min": 20, "median": 20, "max": 20})
        self.assertEqual(agg["n_claims"]["OR"], {"min": 8, "median": 8, "max": 8})
        self.assertEqual(ST.aggregate([]), {})

    def test_a_rule_or_a_polarity_that_does_not_occur_in_a_fold_counts_as_0_there(self):
        other = copy.deepcopy(self.report)
        for fold in other["folds"].values():
            fold["d_by_rule"], fold["d_by_polarity"] = {"Re": 8}, {"NEG": 8}
        agg = ST.aggregate([self.report, other])
        half = {"min": 0, "median": 4, "max": 8}  # by hand: four world-folds with 8, four with 0
        self.assertEqual(agg["d_by_rule"], {"Rd": half, "Re": half})
        self.assertEqual(agg["d_by_polarity"], {"NEG": half, "POS": half})


class AllowlistTests(unittest.TestCase):
    def test_a_real_world_report_passes_the_recursive_allowlist(self):
        _, record = real_record()
        report = ST.world_report(record)
        allowlist.validate(report, ST.ALLOWED_KEYS)  # raises OutputRefused on any key, string or list outside the allowlist

    def test_the_allowlist_refuses_what_it_should(self):
        with self.assertRaises(allowlist.OutputRefused):
            allowlist.validate({"world": {"r0(e0, e1)": 3}}, ST.ALLOWED_KEYS)  # an atom as a key
        with self.assertRaises(allowlist.OutputRefused):
            allowlist.validate({"world": {"n_reports": "s3"}}, ST.ALLOWED_KEYS)  # a source name as a value
        with self.assertRaises(allowlist.OutputRefused):
            allowlist.validate({"world": {"scores": 1}}, ST.ALLOWED_KEYS)  # a key outside the allowlist


class AfterRunTests(unittest.TestCase):
    def test_correct_and_wrong_counts_per_component_in_aggregate(self):
        cells = [{(0, "OC"): (2, 3), (1, "OC"): (4, 4), (0, "OR"): (5, 6), (0, "D"): (7, 8)},
                 {(0, "OC"): (6, 1), (0, "OR"): (9, 9), (0, "D"): (1, 2)}]
        out = ST.correct_wrong_summary(cells)
        self.assertEqual(out["OC"]["correct"], {"min": 2, "median": 4, "max": 6})  # values 2, 4, 6
        self.assertEqual(out["OC"]["wrong"], {"min": 1, "median": 3, "max": 4})  # values 3, 4, 1
        self.assertEqual(out["OR"]["correct"], {"min": 5, "median": 7.0, "max": 9})
        self.assertEqual(out["D"]["wrong"], {"min": 2, "median": 5.0, "max": 8})

    def test_selection_effects_acceptance_and_the_properties_of_accepted_and_rejected_worlds(self):
        record = fixture_record()
        attempts = [SimpleNamespace(status="generation_failed", record=None), SimpleNamespace(status="invalid", record=None),
                    SimpleNamespace(status="eligible", record=record), SimpleNamespace(status="ineligible", record=record),
                    SimpleNamespace(status="eligible", record=record)]
        out = ST.selection_effects(attempts)
        self.assertEqual(out["acceptance"], {"n_attempts": 5, "n_valid": 3, "n_eligible": 2})
        self.assertEqual(out["accepted"]["n"], 2)
        self.assertEqual(out["rejected"]["n"], 1)
        self.assertEqual(out["accepted"]["n_universe"], {"min": 20, "median": 20, "max": 20})
        self.assertEqual(out["rejected"]["n_claims"]["OC"], {"min": 4, "median": 4, "max": 4})
        self.assertEqual(ST.selection_effects([])["accepted"], {"n": 0})


if __name__ == "__main__":
    unittest.main()
