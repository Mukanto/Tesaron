"""v0.6 structural study: invariants of the per-world record and the pooling, on one development world at m = 4."""

import unittest

from audit.v06.dev_runner import _plain, validate_output
from audit.v06.groups import GROUPS
from audit.v06.structural import aggregate_structural, summarize, world_structure
from tests.test_v06_common import dev_worlds


class WorldStructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        i, _, _, _, inp = dev_worlds(1)[0]
        cls.rec = world_structure(i, inp)

    def test_record_shape_and_invariants(self):
        w, passes = self.rec["world"], self.rec["passes"]
        self.assertEqual(len(passes), 2)
        self.assertEqual(w["atom_report_overlap"], 0)  # the folds share no atom
        self.assertEqual(sum(w["n_reports_fold"].values()), w["n_reports"])
        for p in passes:
            self.assertEqual(sum(p["n_claims"].values()), p["n_universe"])
            self.assertEqual(set(p["n_claims"]), set(GROUPS))
            self.assertEqual(sum(p["d_composition"].values()), p["n_claims"]["D"])
            for g in GROUPS:
                self.assertEqual(sum(p["tie_histogram"][g][k] * int(k) for k in p["tie_histogram"][g]), p["n_claims"][g])
                excl = p["wall_excluded"][g]
                self.assertEqual(excl["class_atoms"] + excl["relation_atoms"] + p["wall_remaining"][g], p["n_claims"][g])
                for key in ("variability_share", "path_sensitive_share", "closure_overlap_share"):
                    v = p[key][g]
                    self.assertTrue(v is None or 0.0 <= v <= 1.0)
        both, once = w["claims_scored_twice"], w["claims_scored_once"]
        self.assertEqual(2 * both + once, passes[0]["n_universe"] + passes[1]["n_universe"])
        self.assertEqual(w["r4_instances_passes"], sum(p["r4_instances"] for p in passes))
        self.assertEqual(w["C_trainA"], passes[0]["C"])
        self.assertEqual(w["C_trainB"], passes[1]["C"])

    def test_no_identity_is_in_the_record(self):
        validate_output(_plain({"world": self.rec["world"], "pass": self.rec["passes"][0]}))
        validate_output(_plain({"world": self.rec["world"], "pass": self.rec["passes"][1]}))

    def test_aggregation_pools_numbers_and_sums_histograms(self):
        agg = aggregate_structural([self.rec, self.rec])
        self.assertEqual(agg["world"]["n_reports"]["n"], 2)
        self.assertEqual(agg["pass"]["n_universe"]["n"], 4)
        hist = self.rec["passes"][0]["tie_histogram"]["D"]
        pooled = agg["pass"]["tie_histogram"]["D"]
        for k, v in pooled.items():
            self.assertEqual(v, 2 * (self.rec["passes"][0]["tie_histogram"]["D"].get(k, 0)
                                     + self.rec["passes"][1]["tie_histogram"]["D"].get(k, 0)))
        self.assertTrue(hist)
        validate_output(_plain(agg))

    def test_summarize_counts_undefined_values(self):
        self.assertEqual(summarize([1, 3, None, 2]), {"n": 3, "n_undefined": 1, "min": 1, "median": 2, "max": 3})
        self.assertEqual(summarize([None]), {"n": 0, "n_undefined": 1})


if __name__ == "__main__":
    unittest.main()
