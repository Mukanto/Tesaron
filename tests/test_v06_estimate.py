"""v0.6 estimate: the learned support is the frozen S-12 output; the closure is the estimator's closure."""

import unittest

from audit.v05.estimator import ALPHA_E, _evidence, estimate_support, implicated_cone
from audit.v06.estimate import c_median, equal_c, learn_support, median_fraction, s12_closure, shuffled
from audit.v06.folds import fold_reports, split_relation_atoms
from audit.v06.seeds import dev_seeds
from tests.test_v06_common import dev_worlds


class EstimateTests(unittest.TestCase):
    def test_learn_support_is_the_frozen_estimator(self):
        for i, _, _, _, inp in dev_worlds(2):
            folds = fold_reports(inp.reports, split_relation_atoms(inp.vocab, dev_seeds(i)[2]))
            for fold in ("A", "B"):
                support, rec = learn_support(folds[fold], inp.class_units, inp.rules, inp.vocab, inp.sources)
                ref, ref_rec = estimate_support(folds[fold], inp.class_units, inp.rules, inp.vocab, inp.sources)
                self.assertEqual(sorted(support), sorted(ref))
                for s in ref:
                    self.assertEqual(support[s], ref[s].value)
                    self.assertTrue(0.0 < support[s] <= 1.0)
                    self.assertIsInstance(support[s], float)
                self.assertEqual(rec, ref_rec)
                self.assertEqual(sorted(support), list(inp.sources))

    def test_s12_closure_is_the_closure_of_the_estimators_evidence(self):
        for i, _, _, _, inp in dev_worlds(2):
            folds = fold_reports(inp.reports, split_relation_atoms(inp.vocab, dev_seeds(i)[2]))
            for fold in ("A", "B"):
                supply, class_facts = _evidence(folds[fold], inp.class_units, ALPHA_E)
                _, closure, _ = implicated_cone(folds[fold], supply, inp.rules, inp.vocab)
                ours = s12_closure(folds[fold], inp.class_units, inp.rules, inp.vocab)
                self.assertEqual(ours, closure)
                self.assertTrue(class_facts <= ours)

    def test_equal_c_is_the_median(self):
        self.assertEqual(equal_c({"a": 0.5, "b": 0.9, "c": 0.7}), 0.7)
        self.assertEqual(equal_c({"a": 0.5, "b": 0.9, "c": 0.7, "d": 0.6}), (0.6 + 0.7) / 2)

    def test_shuffled_permutes_the_values_deterministically(self):
        sup = {f"s{k}": 0.5 + 0.05 * k for k in range(8)}
        a, b = shuffled(sup, 730001), shuffled(sup, 730001)
        self.assertEqual(a, b)
        self.assertEqual(sorted(a), sorted(sup))
        self.assertEqual(sorted(a.values()), sorted(sup.values()))
        self.assertNotEqual(shuffled(sup, 730001), shuffled(sup, 730002))
        self.assertTrue(any(shuffled(sup, 730000 + k) != sup for k in range(5)))

    def test_c_median_is_exact(self):
        rec = {"sources": {f"s{k}": {"c_s": v} for k, v in enumerate((1, 2, 4, 9))}}
        self.assertEqual(str(c_median(rec)), "3")
        self.assertEqual(str(median_fraction([1, 2])), "3/2")

    def test_sources_outside_the_list_are_refused(self):
        _, _, _, _, inp = dev_worlds(1)[0]
        with self.assertRaises(ValueError):
            learn_support(inp.reports, inp.class_units, inp.rules, inp.vocab, inp.sources[:2])


if __name__ == "__main__":
    unittest.main()
