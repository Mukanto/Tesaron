"""v0.6 F-fold atom-cluster cross-fitting: the balanced assignment and the truth-free training-sufficiency study."""

import unittest
from fractions import Fraction as F
from unittest import mock

from audit.v06 import foldstudy as FS
from audit.v06.estimate import c_median, learn_support
from audit.v06.folds import (fold_reports_balanced, split_relation_atoms, split_relation_atoms_balanced)
from audit.v06.seeds import dev_seeds
from tests.test_v06_common import dev_worlds


class BalancedSplitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.i, _, _, _, cls.inp = dev_worlds(1, 1.0)[0]
        cls.seed = dev_seeds(cls.i)[2]

    def test_every_relation_atom_has_a_fold_with_equal_counts_up_to_one(self):
        rel = sorted(a for a in self.inp.vocab if not a.pred.startswith("c"))
        for n_folds in range(2, 9):
            asg = split_relation_atoms_balanced(self.inp.vocab, self.seed, n_folds)
            self.assertEqual(sorted(asg), rel)
            self.assertEqual(set(asg.values()), set(range(n_folds)))
            sizes = [sum(1 for v in asg.values() if v == f) for f in range(n_folds)]
            self.assertLessEqual(max(sizes) - min(sizes), 1)

    def test_the_atom_at_position_j_of_the_permuted_order_gets_fold_j_mod_f(self):
        import numpy as np

        rel = sorted(a for a in self.inp.vocab if not a.pred.startswith("c"))
        perm = np.random.Generator(np.random.PCG64(self.seed)).permutation(len(rel))
        for n_folds in (2, 5, 7):
            asg = split_relation_atoms_balanced(self.inp.vocab, self.seed, n_folds)
            self.assertEqual(asg, {rel[int(perm[j])]: j % n_folds for j in range(len(rel))})

    def test_deterministic_and_the_seed_alone_decides(self):
        a = split_relation_atoms_balanced(self.inp.vocab, self.seed, 4)
        self.assertEqual(a, split_relation_atoms_balanced(self.inp.vocab, self.seed, 4))
        self.assertNotEqual(a, split_relation_atoms_balanced(self.inp.vocab, self.seed + 1, 4))

    def test_the_same_permutation_serves_every_f(self):
        a2 = split_relation_atoms_balanced(self.inp.vocab, self.seed, 2)
        a4 = split_relation_atoms_balanced(self.inp.vocab, self.seed, 4)
        self.assertTrue(all(a4[x] % 2 == a2[x] for x in a2))  # fold j mod 4 refines j mod 2

    def test_all_reports_of_an_atom_go_to_its_fold(self):
        for n_folds in (3, 8):
            asg = split_relation_atoms_balanced(self.inp.vocab, self.seed, n_folds)
            folds = fold_reports_balanced(self.inp.reports, asg, n_folds)
            self.assertEqual(len(folds), n_folds)
            self.assertEqual(sum(len(f) for f in folds), len(self.inp.reports))
            for f, part in enumerate(folds):
                self.assertTrue(all(asg[r.atom] == f for r in part))
            atoms = [{r.atom for r in part} for part in folds]
            for x in range(n_folds):
                for y in range(x + 1, n_folds):
                    self.assertFalse(atoms[x] & atoms[y])

    def test_bad_fold_counts_are_refused_and_the_two_fold_function_is_unchanged(self):
        for bad in (1, 0, True, 2.0):
            with self.assertRaises(ValueError):
                split_relation_atoms_balanced(self.inp.vocab, self.seed, bad)
        two = split_relation_atoms(self.inp.vocab, self.seed)
        self.assertEqual(set(two.values()), {"A", "B"})


class FoldStudyTests(unittest.TestCase):
    def test_world_fold_study_matches_the_estimator_on_the_training_reports(self):
        i, _, _, _, inp = dev_worlds(1, 1.0)[0]
        rec = FS.world_fold_study(i, inp, (2, 3))
        self.assertEqual(set(rec), {2, 3})
        for n_folds in (2, 3):
            r = rec[n_folds]
            asg = split_relation_atoms_balanced(inp.vocab, dev_seeds(i)[2], n_folds)
            self.assertEqual(sum(r["eval_reports"]), len(inp.reports))
            for f in range(n_folds):
                training = tuple(x for x in inp.reports if asg[x.atom] != f)
                _, est = learn_support(training, inp.class_units, inp.rules, inp.vocab, inp.sources)
                self.assertEqual(r["C"][f], c_median(est))
                self.assertEqual(r["eval_reports"][f], sum(1 for x in inp.reports if asg[x.atom] == f))
                self.assertLessEqual(r["eval_source_min"][f], r["eval_source_median"][f])

    def test_aggregation_applies_the_rule_to_the_minimum_fold_median(self):
        def rec(cs):
            return {2: {"C": [F(c) for c in cs], "eval_reports": [10, 12], "eval_source_min": [1, 2],
                        "eval_source_median": [2, 3]}}

        ok = FS.aggregate_fold_study([rec((5, 6)), rec((7, 5)), rec((5, 9))], (2,))[2]
        self.assertEqual(ok["fold_median_C"], {"0": F(5), "1": F(6)})
        self.assertEqual(ok["min_fold_median_C"], F(5))
        self.assertTrue(ok["E_train"])
        self.assertEqual(ok["fold_C_range"]["1"], {"min": F(5), "max": F(9)})
        bad = FS.aggregate_fold_study([rec((5, 4)), rec((7, 4)), rec((9, 9))], (2,))[2]
        self.assertEqual(bad["min_fold_median_C"], F(4))
        self.assertFalse(bad["E_train"])  # one fold below 5 is enough
        self.assertEqual(ok["eval_reports"]["n"], 6)

    def test_every_f_of_the_grid_is_computed_and_the_grid_is_fixed(self):
        self.assertEqual(FS.G_F, (2, 3, 4, 5, 6, 7, 8))
        i, _, _, _, inp = dev_worlds(1, 1.0)[0]
        calls = []
        with mock.patch.object(FS, "learn_support", side_effect=lambda *a, **k: (calls.append(1) or ({}, {"sources": {"s": {"c_s": 9}}}))):
            rec = FS.world_fold_study(i, inp, (2, 3, 4))
        self.assertEqual(len(calls), 2 + 3 + 4)
        self.assertEqual(sorted(rec), [2, 3, 4])

    def test_the_per_world_function_takes_no_world(self):
        import inspect

        self.assertEqual(list(inspect.signature(FS.world_fold_study).parameters), ["i", "inputs", "grid"])


if __name__ == "__main__":
    unittest.main()
