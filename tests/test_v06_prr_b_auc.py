"""Part 3c-2 B (B-K3): `audit.v06.auc.pair_counts` against hand cases, and `tie_aware_auc` against the implementation it replaced (the old body is copied
below as the oracle). Hand-made score lists only."""

import inspect
import random
import unittest
from bisect import bisect_left, bisect_right
from fractions import Fraction

from audit.v06 import auc as AUC
from audit.v06.auc import macro_auc, pair_counts, tie_aware_auc


def old_tie_aware_auc(scores_correct, scores_wrong):
    """The body of `tie_aware_auc` before part 3c-2 B (copied unchanged): the oracle."""
    correct, wrong = list(scores_correct), sorted(scores_wrong)
    if not correct or not wrong:
        return None
    twice_u = 0
    for x in correct:
        below = bisect_left(wrong, x)
        equal = bisect_right(wrong, x) - below
        twice_u += 2 * below + equal
    return Fraction(twice_u, 2 * len(correct) * len(wrong))


class PairCountsTests(unittest.TestCase):
    def test_hand_cases(self):
        self.assertEqual(pair_counts([0.9, 0.8], [0.2, 0.1]), (2, 2, 4, 0))  # four wins
        self.assertEqual(pair_counts([0.9, 0.3], [0.5, 0.2]), (2, 2, 3, 0))  # 0.9 beats both, 0.3 beats 0.2
        self.assertEqual(pair_counts([0.1, 0.2], [0.8, 0.9]), (2, 2, 0, 0))  # no win, no tie
        self.assertEqual(pair_counts([0.5, 0.5], [0.5, 0.5, 0.5]), (2, 3, 0, 6))  # every pair a tie
        self.assertEqual(pair_counts([1.0], [1.0]), (1, 1, 0, 1))

    def test_the_second_tie_case_by_hand(self):
        # correct 0.5 vs wrong {0.5, 0.2, 0.5}: below 1 (0.2), ties 2; correct 0.7: below 3, ties 0
        self.assertEqual(pair_counts([0.5, 0.7], [0.5, 0.2, 0.5]), (2, 3, 4, 2))

    def test_empty_sides(self):
        self.assertEqual(pair_counts([], [0.1, 0.2]), (0, 2, 0, 0))
        self.assertEqual(pair_counts([0.1, 0.2], []), (2, 0, 0, 0))
        self.assertEqual(pair_counts([], []), (0, 0, 0, 0))

    def test_the_counts_are_integers_and_unsorted_input_is_fine(self):
        n_c, n_w, wins, ties = pair_counts((0.3, 0.9, 0.3), iter([0.5, 0.1, 0.3]))
        self.assertEqual((n_c, n_w, wins, ties), (3, 3, 5, 2))
        self.assertTrue(all(type(x) is int for x in (n_c, n_w, wins, ties)))

    def test_all_exports(self):
        self.assertIn("pair_counts", AUC.__all__)
        self.assertEqual(sorted(AUC.__all__), ["macro_auc", "pair_counts", "tie_aware_auc"])


class TieAwareAucTests(unittest.TestCase):
    def test_empty_side_is_none_never_one_half(self):
        self.assertIsNone(tie_aware_auc([], [0.1]))
        self.assertIsNone(tie_aware_auc([0.1], []))
        self.assertIsNone(tie_aware_auc([], []))

    def test_the_signature_is_unchanged(self):
        sig = inspect.signature(tie_aware_auc)
        self.assertEqual(list(sig.parameters), ["scores_correct", "scores_wrong"])
        self.assertEqual(list(inspect.signature(macro_auc).parameters), ["components"])
        self.assertEqual(list(inspect.signature(pair_counts).parameters), ["scores_correct", "scores_wrong"])

    def test_equal_to_the_old_implementation_on_many_generated_inputs(self):
        rng = random.Random(20261222)
        for trial in range(1500):
            n_c, n_w = rng.randint(0, 9), rng.randint(0, 9)
            pool = [rng.choice([0.0, 0.25, 0.5, 0.5, 0.75, 1.0, rng.random()]) for _ in range(12)]  # many ties
            correct = [rng.choice(pool) for _ in range(n_c)]
            wrong = [rng.choice(pool) for _ in range(n_w)]
            new, old = tie_aware_auc(correct, wrong), old_tie_aware_auc(correct, wrong)
            self.assertEqual(new, old, (correct, wrong))
            if new is not None:
                self.assertEqual(type(new), type(old))
                n_c2, n_w2, wins, ties = pair_counts(correct, wrong)
                self.assertEqual(new, Fraction(2 * wins + ties, 2 * n_c2 * n_w2))
                # the counts are the pair counts by definition
                self.assertEqual(wins, sum(1 for c in correct for w in wrong if c > w))
                self.assertEqual(ties, sum(1 for c in correct for w in wrong if c == w))

    def test_the_hand_values_of_the_confirm_tests(self):
        self.assertEqual(tie_aware_auc([0.9, 0.8], [0.2, 0.1]), Fraction(1))
        self.assertEqual(tie_aware_auc([0.9, 0.3], [0.5, 0.2]), Fraction(3, 4))
        self.assertEqual(tie_aware_auc([0.1, 0.2], [0.8, 0.9]), Fraction(0))
        self.assertEqual(tie_aware_auc([0.5], [0.5]), Fraction(1, 2))

    def test_there_is_one_comparison_loop(self):
        """No second comparison path: `tie_aware_auc` calls `pair_counts` and does not call `bisect` itself."""
        source = inspect.getsource(tie_aware_auc)
        self.assertIn("pair_counts(", source)
        self.assertNotIn("bisect", source)
        self.assertEqual(inspect.getsource(AUC).count("bisect_left("), 1)


if __name__ == "__main__":
    unittest.main()
