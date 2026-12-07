"""A32, A33, A37 (PREREG_v0.6 section 3.3; A.8 T6; A.9 "the >= 5/>= 5 subset with N < 2"): the other arms' summaries, the pooled AUC and the
>= 5/>= 5 sensitivity. Hand-built data; expected values worked out on paper."""

import math
import unittest
from fractions import Fraction

from audit.v06.confirm import arms as ARMS
from audit.v06.confirm import descriptive as D
from audit.v06.confirm import report as R
from audit.v06.confirm import sensitivity as S
from audit.v06.groups import GROUPS
from tesaron.atoms import Atom
from tesaron.enums import Channel
from tests.test_v06_confirm_desc_common import fixture_labels, fixture_record

F = Fraction
POS = Channel.POS


def claim(k):
    return (POS, Atom("c0", (f"e{k}",)))


class PooledAucTests(unittest.TestCase):
    def test_pooled_auc_by_hand(self):
        # correct scores 0.9 and 0.5, wrong scores 0.5 and 0.1: wins (0.9,0.5) (0.9,0.1) (0.5,0.1), one tie (0.5,0.5): (3 + 1/2) / 4
        scores = {claim(0): 0.9, claim(1): 0.5, claim(2): 0.5, claim(3): 0.1}
        labels = {claim(0): True, claim(1): True, claim(2): False, claim(3): False}
        self.assertEqual(D.pooled_auc(scores, labels), F(7, 8))

    def test_it_equals_the_component_auc_when_one_component_holds_every_claim(self):
        from audit.v06.confirm import values as V

        scores = {claim(0): 0.9, claim(1): 0.5, claim(2): 0.5, claim(3): 0.1}
        labels = {claim(0): True, claim(1): True, claim(2): False, claim(3): False}
        groups = {c: "OR" for c in scores}
        self.assertEqual(D.pooled_auc(scores, labels), V.component_aucs(scores, groups, labels)["OR"])

    def test_it_is_not_the_equal_weight_macro(self):
        record, labels = fixture_record(), fixture_labels()
        fr = record.folds[0]
        # 10 correct claims at 0.9; 10 wrong: two OC at 0.9, eight at 0.3: (10 * 8 + 10 * 2 / 2) / 100 = 9/10, the macro is 5/6
        self.assertEqual(D.pooled_auc(fr.scores["L"], labels[0]), F(9, 10))

    def test_a_world_is_the_mean_of_its_four_folds_and_none_if_one_is_undefined(self):
        record, labels = fixture_record(), fixture_labels()
        scores = [fr.scores["L"] for fr in record.folds]
        self.assertEqual(D.world_pooled(scores, labels), F(9, 10))
        bad = dict(labels[2])
        for c in bad:
            bad[c] = True  # no wrong claim in fold 2
        self.assertIsNone(D.world_pooled(scores, [labels[0], labels[1], bad, labels[3]]))
        with self.assertRaises(ValueError):
            D.world_pooled(scores[:3], labels[:3])

    def test_the_summary_counts_the_undefined_worlds(self):
        res = D.pooled_summary([F(9, 10), None, F(7, 10)])
        self.assertEqual((res["summary"].mean, res["n_undefined"]), (F(4, 5), 1))


class OtherArmsTests(unittest.TestCase):
    def test_the_in_sample_arm_summaries_of_one_world_by_hand(self):
        record, labels = fixture_record(), fixture_labels()
        scores = [fr.scores["L"] for fr in record.folds]  # stand-in scores of the arm: the fixture's L scores
        out = ARMS.summaries("IN", scores, [fr.groups for fr in record.folds], labels)
        self.assertEqual(out, {"OC": F(1, 2), "OR": F(1), "D": F(1), "macro": F(5, 6)})

    def test_an_undefined_component_gives_no_macro(self):
        record, labels = fixture_record(), fixture_labels()
        scores = [fr.scores["L"] for fr in record.folds]
        only_correct = [{c: True for c in lab} for lab in labels]
        out = ARMS.summaries("IN", scores, [fr.groups for fr in record.folds], only_correct)
        self.assertEqual(out["macro"], None)
        self.assertTrue(all(out[g] is None for g in GROUPS))


def cells(correct_wrong=(5, 5), failing=()):
    """A world's {(fold, group): (correct, wrong)}: every cell at `correct_wrong` except the cells of `failing` {cell: (c, w)}."""
    out = {(f, g): correct_wrong for f in range(4) for g in GROUPS}
    out.update(dict(failing))
    return out


class FiveFiveTests(unittest.TestCase):
    def test_the_threshold_is_five_and_the_subset_by_hand(self):
        self.assertEqual(S.MIN_EACH, 5)
        self.assertEqual(S.failing_cells(cells((5, 5))), [])
        self.assertEqual(S.failing_cells(cells((5, 5), {(2, "OR"): (4, 6)})), [(2, "OR")])  # four correct claims
        self.assertEqual(S.failing_cells(cells((5, 5), {(0, "D"): (6, 4), (3, "OC"): (9, 0)})), [(0, "D"), (3, "OC")])

    def test_removals_by_component_and_fold_and_the_remaining_worlds(self):
        worlds = [cells(), cells(failing={(2, "OR"): (4, 6)}), cells(failing={(2, "OR"): (3, 7), (0, "D"): (6, 4)}), cells((8, 9))]
        values = [F(3, 4), F(1, 2), F(2, 3), F(5, 6)]
        res = S.five_five(worlds, values)
        self.assertEqual((res.n_planned, res.n_remaining, res.n_removed, res.kept), (4, 2, 2, (0, 3)))
        self.assertEqual(res.removals[(2, "OR")], 2)  # two worlds fail in that cell
        self.assertEqual(res.removals[(0, "D")], 1)
        self.assertEqual(sum(res.removals.values()), 3)
        self.assertEqual((res.stat.n, res.stat.mean), (2, F(19, 24)))  # worlds 0 and 3: values 3/4 and 5/6

    def test_the_standardized_size_by_hand_with_no_p_value_and_no_decision(self):
        res = S.five_five([cells(), cells()], [F(3, 4), F(5, 6)])
        # mean 19/24, difference 7/24, deviations +-1/24, variance 1/288, t^2 = 2 (7/24)^2 * 288 = 49
        self.assertEqual(res.stat.n, 2)
        self.assertAlmostEqual(res.stat.sd, math.sqrt(1 / 288), places=12)
        self.assertAlmostEqual(res.stat.t, 7.0, places=12)
        self.assertFalse(res.stat.degenerate)
        fields = set(S.SubsetStat.__dataclass_fields__) | set(S.FiveFive.__dataclass_fields__)
        for forbidden in ("p", "p_value", "crit", "critical", "reject", "decision", "outcome"):
            self.assertNotIn(forbidden, fields)

    def test_the_zero_variance_convention(self):
        for values, t, mean in (([F(3, 4)] * 3, math.inf, F(3, 4)), ([F(1, 4)] * 3, -math.inf, F(1, 4)), ([F(1, 2)] * 3, 0.0, F(1, 2))):
            res = S.five_five([cells()] * 3, values)
            self.assertEqual((res.stat.t, res.stat.sd, res.stat.degenerate, res.stat.mean), (t, 0.0, True, mean))
        self.assertEqual(R.subset_zero_variance_line([F(3, 4)] * 3), "Zero-variance case: occurred (all world values equal); the convention of §3.2 was applied.")

    def test_n_zero_and_one_are_not_computable_and_the_threshold_is_never_lowered(self):
        none = S.five_five([cells((4, 9)), cells((9, 4))], [F(3, 4), F(5, 6)])  # every world fails somewhere: nothing remains
        self.assertEqual((none.n_remaining, none.stat), (0, S.SubsetStat(0, None, None, None, None)))
        self.assertEqual(R.subset_zero_variance_line([]), "Zero-variance status: not evaluable (N < 2).")
        one = S.five_five([cells(), cells((4, 9))], [F(3, 4), F(5, 6)])
        self.assertEqual((one.n_remaining, one.stat), (1, S.SubsetStat(1, F(3, 4), None, None, None)))  # M, but no SD and no t
        self.assertEqual(R.subset_zero_variance_line([F(3, 4)]), "Zero-variance status: not evaluable (N < 2).")

    def test_cell_counts_from_groups_and_labels(self):
        groups = {claim(0): "OC", claim(1): "OC", claim(2): "OR", claim(3): "D", claim(4): "D"}
        labels = {claim(0): True, claim(1): False, claim(2): True, claim(3): False, claim(4): False}
        self.assertEqual(S.cell_counts(groups, labels), {"OC": (1, 1), "OR": (1, 0), "D": (0, 2)})

    def test_the_subset_is_chosen_without_a_score(self):
        import inspect

        self.assertEqual(list(inspect.signature(S.five_five).parameters), ["worlds_cells", "world_values"])
        self.assertEqual(list(inspect.signature(S.world_cells).parameters), ["folds_groups", "folds_labels"])
        with self.assertRaises(ValueError):
            S.five_five([cells()], [F(1, 2), F(1, 2)])


if __name__ == "__main__":
    unittest.main()
