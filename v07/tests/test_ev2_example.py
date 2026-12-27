"""Task tests 1 and 2: the hand-made pair against its absolute values, and the changes of that pair. The named tests of
the broken variants (`test_ev2_broken.py`) are here too."""

from __future__ import annotations

import unittest
from dataclasses import fields
from fractions import Fraction as F

from worldgen import adapter
from worldgen import serialize as ser

from evaluation import arms, learn_process, seal
from evaluation import pair as P
from evaluation.degrees import LEARNED_ARMS
from tests import test_ev2_common as common

EXPECTED = common.EXPECTED
RENAME = tuple(common.EXAMPLE["rename_only_A"]["new_name_of_source"])
RENAMED = common.EXAMPLE["rename_only_A"]["expected"]


def values(degrees) -> list:
    return [degrees.values[s] for s in sorted(degrees.values)]


def statement(entry):
    component, polarity, a = entry
    return component, P.Channel[polarity], adapter.atom(common.atom(a))


class HandMadePair(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = common.example_result()

    def test_the_copy_of_the_example_is_unchanged(self):
        self.assertEqual(common.example_sha256(), common.EXAMPLE_SHA256)

    def test_degrees_counts_and_accuracies(self):
        r = self.result
        self.assertTrue(r.eligible)
        counts = values(r.degrees["count"])
        for arm in LEARNED_ARMS:
            expected = EXPECTED["arms"][arm]
            with self.subTest(arm=arm):
                self.assertEqual(values(r.degrees[arm]), common.fractions(expected["d"]))
                self.assertEqual(r.degrees[arm].origin, "learned")
                n = [int(d / (1 - d)) for d in counts]
                self.assertEqual(n, expected["n"])
                c = [n_s + 1 - d * (n_s + 2) for n_s, d in zip(n, values(r.degrees[arm]))]
                self.assertEqual(c, expected["c"])
        self.assertEqual(r.accuracies, common.by_name(common.fractions(EXPECTED["accuracy_B"])))
        self.assertEqual(values(r.degrees["r"]),
                         [F(v, 1000) for v in common.EXAMPLE["reliabilities_thousandths"]])

    def test_all_33_statements_under_both_vectors(self):
        r = self.result
        for arm, side in (("rules", "learned"), ("r", "true")):
            listed = EXPECTED[side]["statements"]
            self.assertEqual(len(listed), 33)
            self.assertEqual({statement(e[:3]) for e in listed}, set(r.scores[arm]))
            self.assertEqual(len(r.scores[arm]), 33)
            for component, polarity, a, score, label in listed:
                key = statement((component, polarity, a))
                with self.subTest(arm=arm, statement=(component, polarity, a)):
                    self.assertAlmostEqual(r.scores[arm][key], score, delta=1e-9)
                    self.assertIs(r.labels[key], label)

    def test_aucs_means_and_values(self):
        r = self.result
        for arm, side in (("rules", "learned"), ("r", "true")):
            expected = EXPECTED[side]
            with self.subTest(arm=arm):
                self.assertEqual(tuple(r.auc[arm][part] for part in ("OR", "D", "OC")),
                                 tuple(F(expected[k]) for k in ("AUC_OR", "AUC_D", "AUC_OC")))
                delta = r.delta[arm]
                self.assertEqual((delta["mean_or"], delta["mean_d"]),
                                 (F(expected["mean_AUC_OR"]), F(expected["mean_AUC_D"])))
                self.assertEqual((delta["auc_or"], delta["auc_d"]), (r.auc[arm]["OR"], r.auc[arm]["D"]))
                self.assertEqual((r.M[arm], delta["M"], delta["Delta"], r.G[arm]),
                                 (F(expected["M"]), F(expected["M"]), F(expected["Delta"]), F(expected["G"])))
                self.assertEqual(delta["method"], "table")
                for part in ("OR", "D"):
                    self.assertEqual(list(r.counts[part]), expected["counts"][part])
        self.assertEqual(r.G["no_rules"], F(EXPECTED["G_no_rules"]))
        self.assertEqual(r.C2, F(EXPECTED["C2"]))
        self.assertEqual(r.C4, F(EXPECTED["C4"]))
        self.assertEqual(r.K, F(EXPECTED["K"]))

    def test_parts_of_the_descriptive_aucs(self):
        """Not in the example file: counted by hand from its 33 statements (the two weak D statements are NEG r1(0,2),
        wrong, and NEG r1(3,0), correct)."""
        r = self.result
        self.assertEqual(r.counts, {
            "OC": (4, 4), "OR": (14, 6), "D": (3, 2), "OR_POS": (8, 2), "OR_NEG": (6, 4), "OR_SINGLE": (14, 6),
            "D_WEAK": (1, 1), "D_REST": (2, 1), "ALL": (21, 12)})
        self.assertEqual((r.auc["rules"]["D_WEAK"], r.auc["rules"]["D_REST"]), (1, 1))
        self.assertEqual((r.auc["r"]["D_WEAK"], r.auc["r"]["D_REST"]), (1, 0))
        # by hand from the listed scores: OR POS, 8 correct against .8333 and .6 (rules)
        self.assertEqual(r.auc["rules"]["OR_POS"], F(17, 32))
        self.assertEqual(r.auc["rules"]["OR_NEG"], F(17, 24))
        self.assertEqual(r.auc["rules"]["OR_SINGLE"], r.auc["rules"]["OR"])  # every atom has one reporter per sign
        self.assertEqual((r.auc["equal"]["OR"], r.auc["equal"]["OR_POS"], r.auc["equal"]["D_WEAK"]), (F(1, 2), F(1, 2), 1))

    def test_every_field_is_there(self):
        r = self.result
        self.assertTrue(all(getattr(r, f.name) is not None for f in fields(r)))
        self.assertEqual(set(r.degrees), set(P.M_ARMS))
        self.assertEqual(set(r.G), set(P.G_ARMS))
        self.assertEqual(set(r.M), set(P.M_ARMS))
        self.assertEqual(set(r.auc), set(P.SPLIT_ARMS))
        self.assertEqual(set(r.delta), {"rules", "r"})

    def test_fast_ways_give_the_same_result(self):
        self.assertEqual(common.fast(common.example_pair()), self.result)

    def test_a_part_without_a_wrong_statement_has_no_auc(self):
        """Every OR POS atom of B made true: OR_POS has no wrong statement, the pair stays eligible."""
        true = common.true_atoms_b() + tuple(common.atom(a) for _, polarity, a in common.EXAMPLE["B_reports"]
                                             if polarity == "POS")
        r = common.fast(common.example_pair(true_atoms=true))
        self.assertTrue(r.eligible)
        self.assertEqual(r.counts["OR_POS"][1], 0)
        self.assertIsNone(r.auc["rules"]["OR_POS"])
        self.assertIsNotNone(r.auc["rules"]["OR"])


class ChangesOfThePair(unittest.TestCase):
    def test_renamed_together_nothing_changes(self):
        base, renamed = common.fast(common.example_pair()), common.fast(
            common.example_pair(rename_a=RENAME, rename_b=RENAME))
        for name in ("eligible", "counts", "labels", "scores", "auc", "G", "M", "delta", "C2", "C4", "K"):
            with self.subTest(field=name):
                self.assertEqual(getattr(renamed, name), getattr(base, name))
        for arm, degrees in base.degrees.items():
            with self.subTest(arm=arm):
                self.assertEqual(values(renamed.degrees[arm]), list(common.moved(values(degrees), RENAME)))
        self.assertEqual([renamed.accuracies[s] for s in sorted(renamed.accuracies)],
                         list(common.moved([base.accuracies[s] for s in sorted(base.accuracies)], RENAME)))

    def test_only_a_renamed(self):
        r = P.evaluate(common.example_pair(rename_a=RENAME), ways="both", direct_mean=True)
        for arm in LEARNED_ARMS:
            with self.subTest(arm=arm):
                self.assertEqual(values(r.degrees[arm]), common.fractions(RENAMED["arms"][arm]["d"]))
        self.assertEqual(r.accuracies, common.by_name(common.fractions(RENAMED["accuracy_B"])))
        learned = RENAMED["learned"]
        self.assertEqual((r.G["rules"], r.delta["rules"]["Delta"], r.auc["rules"]["OR"], r.auc["rules"]["D"]),
                         tuple(F(learned[k]) for k in ("G", "Delta", "AUC_OR", "AUC_D")))
        self.assertEqual((r.C2, r.C4, r.K), tuple(F(RENAMED[k]) for k in ("C2", "C4", "K")))

    def test_another_b_leaves_the_learned_degrees(self):
        base = common.example_result()
        other = common.fast(common.example_pair(reports_b=common.EXAMPLE["A_reports"]))
        self.assertNotEqual(set(other.labels), set(base.labels))
        for arm in (*LEARNED_ARMS, "count", "equal"):
            with self.subTest(arm=arm):
                self.assertEqual(other.degrees[arm], base.degrees[arm])
                self.assertEqual([v.hex() for v in other.degrees[arm].numbers().values()],
                                 [v.hex() for v in base.degrees[arm].numbers().values()])

    def test_other_scoring_data_leaves_degrees_and_scores(self):
        """The changed pair is evaluated before and after the original one, so that nothing carried over from the call
        before it can go unseen. The degrees are also held against the written ones."""
        other_true = tuple(common.atom(a) for a in common.EXAMPLE["B_true_atoms"][::2]) + tuple(
            common.atom(a) for _, _, a in common.EXAMPLE["B_reports"][::3])
        changed = common.example_pair(true_atoms=other_true, reliabilities=(600, 650, 700, 750, 800, 850, 900, 950))
        first = common.fast(changed)
        base = common.fast(common.example_pair())
        again = common.fast(changed)
        self.assertNotEqual(first.labels, base.labels)
        self.assertNotEqual(first.degrees["r"], base.degrees["r"])
        written = common.fractions(EXPECTED["arms"]["rules"]["d"])
        for result in (first, base, again):
            self.assertEqual(values(result.degrees["rules"]), written)
        for result in (first, again):
            for arm in (*LEARNED_ARMS, "equal"):
                self.assertEqual(result.degrees[arm], base.degrees[arm])
            for arm in ("rules", "equal"):
                self.assertEqual({k: v.hex() for k, v in result.scores[arm].items()},
                                 {k: v.hex() for k, v in base.scores[arm].items()})

    def test_the_separate_process_learns_the_same_degrees(self):
        """Hand-made A, both ways in the child; then A of one diagnostic pair (learned degrees only, compared, not
        printed)."""
        for name, system_input, ways in (("hand-made", common.example_pair().A.system_input, "both"),
                                         ("diagnostic", common.normal_pair(1).A.system_input, "fast")):
            child = learn_process.learn_separately(system_input, ways=ways)
            self.assertEqual(set(child), set(LEARNED_ARMS))
            for arm in LEARNED_ARMS:
                same = child[arm] == arms.learn(system_input, arm, "fast")
                self.assertTrue(same, f"{name} world, arm {arm}: the two processes differ")

    def test_the_process_receives_the_five_fields_of_a_system_input(self):
        system_input = common.example_pair().A.system_input
        back = learn_process.loads(learn_process.dumps(system_input))
        for name in ("features", "prototypes_quarters", "sigma_quarters", "reports", "rules"):
            with self.subTest(field=name):
                self.assertEqual(getattr(back, name), getattr(system_input, name))
        self.assertEqual(sorted(vars(back)), ["features", "prototypes_quarters", "reports", "rules", "sigma_quarters"])


class FreshValues(unittest.TestCase):
    """Written numbers from a call made in the test itself (never from a kept result): the named tests of the broken
    variants."""

    def result(self, **pair):
        r = common.fast(common.example_pair(**pair))
        self.assertTrue(type(r) is P.Result and r.eligible)
        return r

    def test_learned_degrees(self):
        self.assertEqual(values(self.result().degrees["rules"]), common.fractions(EXPECTED["arms"]["rules"]["d"]))

    def test_accuracies_and_g(self):
        r = self.result(true_atoms_a=common.true_atoms_b())  # A carries atoms too, so that they could be taken
        self.assertEqual(r.accuracies, common.by_name(common.fractions(EXPECTED["accuracy_B"])))
        self.assertEqual((r.G["rules"], r.G["r"]), (F(41, 168), F(19, 56)))

    def test_the_two_aucs(self):
        r = self.result()
        self.assertEqual((r.auc["rules"]["OR"], r.auc["rules"]["D"]), (F(37, 56), F(5, 6)))

    def test_c2(self):
        self.assertEqual(self.result().C2, F(25, 336))

    def test_c4(self):
        self.assertEqual(self.result().C4, F(6017, 40320))

    def test_k(self):
        self.assertEqual(self.result().K, F(1, 56))

    def test_a_pair_that_looks_generated_is_sealed(self):
        out = common.fast(common.like_a_generated_pair(common.example_pair(), "diagnostic"))
        self.assertIs(type(out), seal.Sealed)


class Refusals(unittest.TestCase):
    def test_reliability_vectors_must_be_the_same_by_name(self):
        with self.assertRaises(ValueError):
            common.fast(common.permuted_reliabilities_pair())

    def test_an_ineligible_pair_has_counts_and_no_value(self):
        r = common.fast(common.ineligible_pair())
        self.assertFalse(r.eligible)
        self.assertEqual((r.counts["OR"], r.counts["D"]), ((5, 3), (0, 0)))
        self.assertTrue(all(getattr(r, f.name) is None for f in fields(r) if f.name not in ("eligible", "counts")))
        given = P.evaluate_given(common.ineligible_pair(), arms.synthetic(common.by_name([0.5] * 8)))
        self.assertEqual((given.eligible, given.G, given.M, given.delta, given.C2, given.C4),
                         (False, None, None, None, None, None))

    def test_an_unusable_class_fit_stops(self):
        hand = common.example_pair()
        flat = hand.A.system_input
        flat = type(flat)(tuple(ser.FeatureRec(f.id, f.entity, (-8,)) for f in flat.features),
                          flat.prototypes_quarters, flat.sigma_quarters, flat.reports, flat.rules)
        for W in ("A", "B"):
            broken = hand._replace(**{W: getattr(hand, W)._replace(system_input=flat)})
            with self.subTest(world=W):
                with self.assertRaises(P.UnusableFit):
                    common.fast(broken)

    def test_evaluate_given_refuses_learned_degrees_and_bare_mappings(self):
        hand, r = common.example_pair(), common.example_result()
        for arm in (*LEARNED_ARMS, "equal"):
            with self.subTest(arm=arm):
                with self.assertRaises(ValueError):
                    P.evaluate_given(hand, r.degrees[arm])
        shuffled = arms.reassigned(r.degrees["rules"], (1, 0, 3, 2, 5, 4, 7, 6))
        self.assertEqual(shuffled.origin, "learned")
        with self.assertRaises(ValueError):
            P.evaluate_given(hand, shuffled)
        with self.assertRaises(TypeError):
            P.evaluate_given(hand, dict(r.degrees["r"].values))
        with self.assertRaises(ValueError):
            common.P.evaluate(hand, ways="general", direct_mean=False)

    def test_evaluate_given_on_the_hand_made_pair(self):
        hand, result = common.example_pair(), common.example_result()
        given = P.evaluate_given(hand, result.degrees["r"], ways="both", direct_mean=True)
        true = EXPECTED["true"]
        self.assertEqual((given.G, given.M, given.delta["Delta"]), tuple(F(true[k]) for k in ("G", "M", "Delta")))
        self.assertEqual((given.C2, given.C4), (F(true["G"]) / 2, F(true["Delta"]) / 2))

    def test_degrees_cannot_be_changed(self):
        degrees = arms.synthetic(common.by_name([F(k + 1, 10) for k in range(8)]))
        with self.assertRaises(TypeError):
            degrees.values["s0"] = F(1, 2)
        with self.assertRaises(AttributeError):
            degrees._origin = "learned"
        moved = arms.reassigned(degrees, range(7, -1, -1))
        self.assertEqual((moved.origin, moved.values["s0"], moved.values["s7"]), ("synthetic", F(8, 10), F(1, 10)))
        with self.assertRaises(ValueError):
            arms.reassigned(degrees, (0,) * 8)


if __name__ == "__main__":
    unittest.main()
