"""The structural support audit of the matched within-pair H3 (`audit.v06.pairstudy`, dev_runner `pairs`): the aggregation on hand-made
records (constant and undefined categories, no division by a zero spread), the audit on development worlds (label-free: counts,
ratios and distances only), the allowlisted output and the quick-mode refusal."""

import contextlib
import io
import json
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

from audit.v04.diagnosis import StudyCheckError
from audit.v06 import dev_runner as R
from audit.v06 import pairstudy as PS
from audit.v06.dev_runner import OutputRefused, validate_output
from audit.v06.pairs import pair_sources
from tests.test_v06_common import dev_worlds


def record(M, n, r_oc, k_or, k_d):
    pairing = pair_sources(M, n, r_oc, k_or, k_d)
    return {"M": M, "n": n, "k": {"OC": r_oc, "OR": k_or, "D": k_d, "OC_score_sensitivity": [0] * 8}, "matching": pairing.matching,
            "distances": list(pairing.distances), "total": pairing.total, "gap": pairing.gap, "omega": 16}


class SummaryTests(unittest.TestCase):
    def test_min_quartiles_median_max_are_exact(self):
        s = PS.summary([F(k) for k in (1, 2, 3, 4, 5)])
        self.assertEqual((s["n"], s["min"], s["q1"], s["median"], s["q3"], s["max"]), (5, 1, 2, 3, 4, 5))
        s = PS.summary([F(1), F(2)])
        self.assertEqual((s["q1"], s["median"], s["q3"]), (F(5, 4), F(3, 2), F(7, 4)))
        self.assertEqual(PS.summary([]), {"n": 0})


class AggregateTests(unittest.TestCase):
    def test_distances_ratios_and_categories(self):
        var = record([2, 4, 6, 8, 10, 12, 14, 16], [10, 12, 14, 16, 18, 20, 22, 24], [0] * 8, [0, 0, 1, 1, 2, 2, 3, 3], [0, 1, 0, 1, 0, 1, 0, 1])
        const = record([5] * 8, [20] * 8, [0] * 8, [1] * 8, [2] * 8)
        zero_n = record([1, 2, 3, 4, 5, 6, 7, 8], [0, 5, 6, 7, 8, 9, 10, 11], [0] * 8, [0] * 8, [0] * 8)
        agg = PS.aggregate_pair_study([[var, const], [zero_n]])
        self.assertEqual(agg["n_world_folds"], 3)
        self.assertEqual(agg["omega_size"], {"count_16": 3})
        diff = agg["pair_diff"]
        self.assertEqual(diff["M_over_n"]["constant"], 1)  # the constant world-fold is counted, never divided by its zero spread
        self.assertEqual(diff["M"]["constant"], 1)
        self.assertEqual(diff["n"]["constant"], 1)
        self.assertEqual(diff["M_over_n"]["undefined"], 1)  # n_s = 0 in one world-fold
        self.assertEqual(diff["M_over_n"]["n"], 4)  # only the first world-fold gives (four) pair values
        self.assertEqual(diff["M"]["n"], 8)  # the first and the third world-fold; 4 pairs each
        for name in ("M_over_n", "n", "M"):
            self.assertLessEqual(diff[name]["max"], 1)  # |difference| / spread never exceeds 1
        self.assertEqual(agg["pair_distance"]["pooled"]["n"], 12)
        self.assertEqual(agg["pair_distance"]["total"]["n"], 3)
        self.assertEqual(agg["gap"]["ties"], 1)  # the all-constant world-fold: every matching has total 0
        self.assertEqual(agg["access_diff"]["OC"]["max"], 0)
        self.assertEqual(agg["access_diff"]["OC"]["constant"], 3)  # r^OC is 0 for every source in all three world-folds
        self.assertEqual(agg["access_diff"]["OR"]["constant"], 2)  # the all-constant and the all-zero world-folds
        self.assertEqual(agg["oc_score_sensitivity"]["max"], 0)

    def test_access_differences_are_raw_counts_within_pairs(self):
        r = record([0] * 8, [0] * 8, [0] * 8, [0, 0, 0, 0, 0, 0, 5, 7], [0] * 8)
        agg = PS.aggregate_pair_study([[r]])
        self.assertEqual(agg["access_diff"]["OR"]["n"], 4)
        self.assertEqual(agg["access_diff"]["OR"]["max"], 2)  # sources 6 and 7 are paired: |5 - 7|
        self.assertEqual(agg["access_diff"]["OR"]["constant"], 0)
        r_varying = record([0] * 8, [0] * 8, [0, 0, 0, 0, 0, 0, 3, 4], [0] * 8, [0] * 8)
        agg = PS.aggregate_pair_study([[r_varying]])
        self.assertEqual((agg["access_diff"]["OC"]["max"], agg["access_diff"]["OC"]["constant"]), (1, 0))  # |dr^OC| in place of |dk^OC|

    def test_omega_other_than_16_stops_the_audit(self):
        r = record([1, 2, 3, 4, 5, 6, 7, 8], [1] * 8, [0] * 8, [0] * 8, [0] * 8)
        r["omega"] = 15
        with self.assertRaises(StudyCheckError):
            PS.aggregate_pair_study([[r]])


class DevelopmentWorldTests(unittest.TestCase):
    """Label-free: the audit reads the reporting structure, the estimator's counts and the frozen scorer only."""

    @classmethod
    def setUpClass(cls):
        cls.i, _, _, _, cls.inputs = dev_worlds(1, 1.0)[0]
        cls.records = PS.world_pair_study(cls.i, cls.inputs)

    def test_four_world_folds_with_sixteen_permutations_each(self):
        self.assertEqual(len(self.records), 4)
        for r in self.records:
            self.assertEqual(r["omega"], 16)
            self.assertEqual(len(r["matching"]), 4)
            self.assertEqual(sorted(x for p in r["matching"] for x in p), list(range(8)))
            self.assertGreaterEqual(r["gap"], 0)
            self.assertEqual(sum(r["distances"], F(0)), r["total"])

    def test_the_features_are_consistent_counts(self):
        for r in self.records:
            for m, n in zip(r["M"], r["n"]):
                self.assertTrue(0 <= m <= n)
            for g in ("OC", "OR", "D"):
                self.assertTrue(all(isinstance(v, int) and v >= 0 for v in r["k"][g]))
            self.assertEqual(r["k"]["OC_score_sensitivity"], [0] * 8)  # the old OC feature stays 0: class facts at degree 1

    def test_r_oc_is_computed_and_lies_between_zero_and_the_number_of_oc_claims(self):
        # label-free check on one development world; only the pass / fail of the bounds is asserted
        from audit.v06.folds import fold_reports_balanced, split_relation_atoms_balanced
        from audit.v06.groups import assign_groups
        from audit.v06.pairs import r1_accessibility
        from audit.v06.seeds import dev_seeds
        from audit.v06.universe import common_universe, evaluate_pass

        inp = self.inputs
        assignment = split_relation_atoms_balanced(inp.vocab, dev_seeds(self.i)[2], 4)
        folds = fold_reports_balanced(inp.reports, assignment, 4)
        for f in range(4):
            r = r1_accessibility(inp.class_units, folds[f], inp.rules, inp.vocab, inp.sources)
            self.assertEqual(len(r), 8)
            sup = {s: 1.0 for s in inp.sources}
            universe = common_universe(evaluate_pass(inp.class_units, folds[f], {"a": sup}, inp.rules, inp.vocab))
            n_oc = sum(1 for v in assign_groups(universe, inp.class_units, folds[f]).values() if v == "OC")
            self.assertTrue(all(isinstance(v, int) and 0 <= v <= n_oc for v in r))
            self.assertEqual(r, self.records[f]["k"]["OC"])  # the audit record carries the same r^OC

    def test_the_aggregate_passes_the_allowlist_and_the_json_roundtrip(self):
        doc = R._plain({"study": "pairs", "aggregate": PS.aggregate_pair_study([self.records])})
        validate_output(doc)
        validate_output(json.loads(json.dumps(doc)))
        self.assertEqual(doc["aggregate"]["omega_size"]["count_16"], 4)

    def test_the_audit_is_deterministic(self):
        again = PS.world_pair_study(self.i, self.inputs)
        self.assertEqual(again, self.records)


class AllowlistAndCliTests(unittest.TestCase):
    def test_new_keys_pass_and_a_label_like_key_does_not(self):
        validate_output({"aggregate": {"pair_distance": {"smallest": {"n": 3, "min": 0.1, "q1": 0.2, "median": 0.3, "q3": 0.4,
                                                                      "max": 0.5}},
                                       "pair_diff": {"M_over_n": {"constant": 1, "undefined": 0}}, "gap": {"ties": 0},
                                       "access_diff": {"OC": {"n": 4, "max": 2, "constant": 1}}, "oc_score_sensitivity": {"n": 8, "max": 0},
                                       "omega_size": {"count_16": 4}}})
        for gone in ("k_diff",):
            with self.assertRaises(OutputRefused):
                validate_output({"aggregate": {gone: {"OC": 1}}})
        for bad in ("d_s", "correct_share", "auc", "claims"):
            with self.assertRaises(OutputRefused):
                validate_output({"aggregate": {bad: 1}})
        with self.assertRaises(OutputRefused):
            validate_output({"aggregate": {"pair_distance": {"smallest": ["s0", "s1"]}}})

    def test_pairs_quick_writes_a_valid_file_refuses_prereg_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "p.json"
            with contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(R.main(["pairs", "--quick", "--out", str(out)]), 0)
                self.assertEqual(R.main(["pairs", "--quick", "--out", str(out)]), 2)
                refused = R.ROOT / "prereg" / "v06_pairs_quick_refused_test.json"
                self.assertEqual(R.main(["pairs", "--quick", "--out", str(refused)]), 2)
                refused = R.ROOT / "run" / "v06_pairs_quick_refused_test.json"
                self.assertEqual(R.main(["pairs", "--quick", "--out", str(refused)]), 2)
            self.assertFalse(refused.exists())
            doc = json.loads(out.read_text(encoding="utf-8"))
            validate_output(doc)
            self.assertEqual((doc["study"], doc["n_valid"], doc["n_folds"], doc["omega"]), ("pairs", 2, 4, 1.0))
            self.assertEqual(doc["aggregate"]["n_world_folds"], 8)
            self.assertEqual(doc["aggregate"]["omega_size"]["count_16"], 8)
            self.assertIn("refusing", err.getvalue())
            self.assertNotIn(b"\r", out.read_bytes())

    def test_the_subcommand_defaults(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                R.main(["pairs"])  # --out is required


if __name__ == "__main__":
    unittest.main()
