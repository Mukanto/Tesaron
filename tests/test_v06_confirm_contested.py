"""A36 (PREREG_v0.6 section 3.3, R1-15, the author's text and computation; A.9 "a world with zero contested atoms of a type"): the L-arm
contested-atom diagnostic. Hand-built folds only: the claims, groups, L scores and labels are written down."""

import unittest
from fractions import Fraction

from audit.v06.confirm import contested as C
from tesaron.atoms import Atom
from tesaron.enums import Channel

F = Fraction
POS, NEG = Channel.POS, Channel.NEG


def atom(pred, k):
    return Atom(pred, (f"e{k}", f"x{k}")) if pred.startswith("r") else Atom(pred, (f"e{k}",))


def fold(spec):
    """spec: list of (pred, k, group of POS, group of NEG, correct polarity, score POS, score NEG) -> (scores, groups, labels)."""
    scores, groups, labels = {}, {}, {}
    for pred, k, g_pos, g_neg, correct, s_pos, s_neg in spec:
        a = atom(pred, k)
        groups[(POS, a)], groups[(NEG, a)] = g_pos, g_neg
        scores[(POS, a)], scores[(NEG, a)] = s_pos, s_neg
        labels[(POS, a)], labels[(NEG, a)] = correct == "POS", correct == "NEG"
    return scores, groups, labels


def world(folds):
    return C.world_proportion([f[0] for f in folds], [f[1] for f in folds], [f[2] for f in folds])


class PoolingTests(unittest.TestCase):
    def build(self):
        # D|OC atoms (a class atom: POS in OC, NEG in D): fold 0 two atoms (contributions 1 and 1/2), fold 1 one atom (0), fold 2 none,
        # fold 3 one atom (1). D|OR atoms (a relation atom: one polarity reported = OR, the other D): fold 2 two atoms (0 and 0).
        f0 = fold([("c0", 0, "OC", "D", "POS", 0.9, 0.5), ("c0", 1, "OC", "D", "POS", 0.7, 0.7)])
        f1 = fold([("c0", 2, "OC", "D", "NEG", 0.8, 0.1)])  # the correct side is NEG, the lower one: 0
        f2 = fold([("r0", 3, "OR", "D", "NEG", 0.6, 0.2), ("r0", 4, "D", "OR", "POS", 0.1, 0.4)])
        f3 = fold([("c0", 5, "OC", "D", "POS", 0.95, 0.9)])
        return [f0, f1, f2, f3]

    def test_the_pooled_proportion_by_hand_never_the_mean_of_fold_proportions(self):
        w = world(self.build())
        self.assertEqual(w.n_atoms, {"D|OC": 4, "D|OR": 2})
        self.assertEqual(w.proportion["D|OC"], F(5, 8))  # (1 + 1/2 + 0 + 1) / 4
        # the mean of the fold proportions would be (3/4 + 0 + 1) / 3 = 7/12: a different number
        self.assertNotEqual(w.proportion["D|OC"], (F(3, 4) + F(0) + F(1)) / 3)
        self.assertEqual(w.proportion["D|OR"], F(0))  # both correct sides score lower
        self.assertEqual(w.n_inconsistent, 0)

    def test_a_tie_counts_one_half_and_a_world_without_atoms_of_a_type_is_undefined(self):
        w = world([fold([("c0", 0, "OC", "D", "POS", 0.5, 0.5)])] * 4)
        self.assertEqual((w.n_atoms, w.proportion), ({"D|OC": 4, "D|OR": 0}, {"D|OC": F(1, 2), "D|OR": None}))

    def test_an_atom_whose_labels_do_not_differ_is_left_out_and_counted(self):
        scores, groups, labels = fold([("c0", 0, "OC", "D", "POS", 0.9, 0.5), ("c0", 1, "OC", "D", "POS", 0.9, 0.5)])
        labels[(NEG, atom("c0", 1))] = True  # both claims "correct": inconsistent
        w = world([(scores, groups, labels)] * 4)
        self.assertEqual((w.n_atoms["D|OC"], w.n_inconsistent), (4, 4))

    def test_other_pair_types_and_uncontested_atoms_do_not_count(self):
        f = fold([("c0", 0, "OC", "OR", "POS", 0.9, 0.5),  # OC|OR: not a type of the diagnostic
                  ("r0", 1, "D", "D", "POS", 0.9, 0.5),  # D|D
                  ("r0", 2, "OR", "OR", "POS", 0.9, 0.5)])
        scores, groups, labels = f
        scores[(POS, atom("r0", 3))], groups[(POS, atom("r0", 3))], labels[(POS, atom("r0", 3))] = 0.9, "OR", True  # one claim only
        w = world([(scores, groups, labels)] * 4)
        self.assertEqual(w.n_atoms, {"D|OC": 0, "D|OR": 0})


class SummaryTests(unittest.TestCase):
    def test_summaries_are_over_the_evaluable_worlds_with_their_number(self):
        a = C.WorldContested({"D|OC": 4, "D|OR": 0}, {"D|OC": F(1, 4), "D|OR": None}, 0)
        b = C.WorldContested({"D|OC": 2, "D|OR": 3}, {"D|OC": F(3, 4), "D|OR": F(1, 3)}, 0)
        c = C.WorldContested({"D|OC": 0, "D|OR": 1}, {"D|OC": None, "D|OR": F(1)}, 0)
        res = C.analyze([a, b, c])
        self.assertEqual(res.n_evaluable, {"D|OC": 2, "D|OR": 2})
        s = res.summaries["D|OC"]
        self.assertEqual((s.mean, s.median, s.q1, s.q3, s.n), (F(1, 2), F(1, 2), F(1, 4), F(3, 4), 2))  # worlds a and b only
        self.assertEqual(res.summaries["D|OR"].mean, F(2, 3))  # worlds b and c only
        self.assertEqual([w.n_atoms["D|OC"] for w in res.worlds], [4, 2, 0])  # the number of eligible atoms of every world is kept

    def test_zero_evaluable_worlds_is_not_computable(self):
        res = C.analyze([C.WorldContested({"D|OC": 0, "D|OR": 0}, {"D|OC": None, "D|OR": None}, 0)] * 3)
        self.assertEqual(res.n_evaluable, {"D|OC": 0, "D|OR": 0})
        self.assertFalse(res.summaries["D|OC"].computable)
        self.assertFalse(C.analyze([]).summaries["D|OR"].computable)

    def test_one_evaluable_world_has_no_sd(self):
        res = C.analyze([C.WorldContested({"D|OC": 3, "D|OR": 0}, {"D|OC": F(1, 3), "D|OR": None}, 0)])
        self.assertEqual((res.summaries["D|OC"].mean, res.summaries["D|OC"].sd), (F(1, 3), None))


class ReportTests(unittest.TestCase):
    def test_the_count_of_atoms_with_no_correct_side_is_reported_separately(self):
        from audit.v06.confirm import report as R

        res = C.analyze([C.WorldContested({"D|OC": 2, "D|OR": 0}, {"D|OC": F(1, 2), "D|OR": None}, 3),
                         C.WorldContested({"D|OC": 1, "D|OR": 1}, {"D|OC": F(1), "D|OR": F(0)}, 0)])

        class Data:
            further = type("Further", (), {"contested": res})()

        lines = R.contested_block(Data())
        self.assertIn("Contested atom-passes with no correct side (not eligible, left out of every denominator), per world: 3, 0", lines)

    def test_the_block_says_not_computable_with_zero_evaluable_worlds(self):
        from audit.v06.confirm import report as R

        class Data:
            further = type("Further", (), {"contested": C.analyze([C.WorldContested({"D|OC": 0, "D|OR": 0}, {"D|OC": None, "D|OR": None}, 0)])})()

        lines = R.contested_block(Data())
        self.assertIn("D|OC: number of evaluable worlds 0; not computable (no evaluable world)", lines)
        self.assertIn("D|OR: number of evaluable worlds 0; not computable (no evaluable world)", lines)
        self.assertEqual(R.contested_block(type("D", (), {"further": None})()), [])


if __name__ == "__main__":
    unittest.main()
