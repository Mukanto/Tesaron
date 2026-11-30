"""v0.6 AUC: toy lists only. No generator world is scored here or anywhere in the v0.6 tests."""

import unittest
from fractions import Fraction as F

from audit.v06.auc import macro_auc, tie_aware_auc


class TieAwareAucTests(unittest.TestCase):
    def test_perfect_and_reversed(self):
        self.assertEqual(tie_aware_auc([0.9, 0.8], [0.3, 0.2, 0.1]), F(1))
        self.assertEqual(tie_aware_auc([0.1, 0.2], [0.3, 0.8, 0.9]), F(0))

    def test_all_ties_are_one_half(self):
        self.assertEqual(tie_aware_auc([0.5, 0.5, 0.5], [0.5, 0.5]), F(1, 2))

    def test_a_mixed_hand_computed_case(self):
        # pairs (c, w): (3,2) 1, (3,0) 1, (1,2) 0, (1,0) 1, (2,2) 1/2, (2,0) 1 -> 4.5 / 6
        self.assertEqual(tie_aware_auc([3, 1, 2], [2, 0]), F(3, 4))

    def test_empty_side_is_undefined(self):
        self.assertIsNone(tie_aware_auc([], [0.1]))
        self.assertIsNone(tie_aware_auc([0.1], []))
        self.assertIsNone(tie_aware_auc([], []))

    def test_matches_the_brute_force_definition(self):
        c, w = [0.1, 0.4, 0.4, 0.9, 0.2], [0.4, 0.3, 0.1, 0.4]
        brute = sum((1 if x > y else F(1, 2) if x == y else 0) for x in c for y in w) / F(len(c) * len(w))
        self.assertEqual(tie_aware_auc(c, w), brute)

    def test_the_result_is_an_exact_fraction_independent_of_order(self):
        self.assertIsInstance(tie_aware_auc([1, 2], [1]), F)
        self.assertEqual(tie_aware_auc([2, 1, 3], [1, 0]), tie_aware_auc([3, 2, 1], [0, 1]))


class MacroAucTests(unittest.TestCase):
    def test_equal_weight_mean(self):
        self.assertEqual(macro_auc({"OC": F(1), "OR": F(1, 2), "D": F(0)}), F(1, 2))

    def test_undefined_component_gives_none_and_is_never_renormalized(self):
        self.assertIsNone(macro_auc({"OC": F(1), "OR": None, "D": F(1)}))
        self.assertIsNone(macro_auc({"OC": F(1), "D": F(1)}))
        self.assertIsNone(macro_auc({"OC": None, "OR": None, "D": None}))


if __name__ == "__main__":
    unittest.main()
