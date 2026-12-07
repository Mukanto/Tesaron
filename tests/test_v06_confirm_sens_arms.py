"""A31 (PREREG_v0.6 section 3.3 T5; A.8 T5; A.9 "E_min and E_max: the local set" and "transitions kept apart"): the descriptive sensitivity arms
E_min and E_max. By hand: the eight-estimate fixture, two passes with different estimate sets, the fixture world."""

import ast
import statistics
import unittest
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

from audit.v06.confirm import h3 as H3
from audit.v06.confirm import sensitivity_arms as SA
from audit.v06.confirm.arms import FoldArms
from audit.v06.confirm.pipeline import WorldRecord
from tests.test_v06_confirm_desc_common import fixture_labels, fixture_record

F = Fraction
ESTIMATES = (0.31, 0.9, 0.5, 0.7, 0.2, 0.8, 0.6, 0.4)  # eight hand-written training estimates


class LocalSetTests(unittest.TestCase):
    def test_min_median_max_of_eight_estimates_and_one_common_value_for_all_eight_sources(self):
        (c_min, c_max), = SA.extremes([ESTIMATES])
        self.assertEqual((c_min, c_max), (0.2, 0.9))
        self.assertEqual(statistics.median(ESTIMATES), 0.55)  # the mean of the two middle values 0.5 and 0.6: the baseline c
        self.assertTrue(c_min <= 0.55 <= c_max)
        sources = tuple(f"s{k}" for k in range(8))
        for value in (c_min, c_max):
            support = SA.common_support(value, sources)
            self.assertEqual(set(support), set(sources))
            self.assertEqual(set(support.values()), {value})  # one common value, the same for all eight sources

    def test_the_baseline_median_is_not_touched(self):
        before = list(ESTIMATES)
        SA.extremes([ESTIMATES])
        self.assertEqual(list(ESTIMATES), before)


class TransitionSeparationTests(unittest.TestCase):
    def test_two_passes_with_different_estimate_sets_each_use_their_own_extremes(self):
        first = (0.31, 0.9, 0.5, 0.7, 0.2, 0.8, 0.6, 0.4)
        second = (0.55, 0.65, 0.6, 0.62, 0.58, 0.7, 0.52, 0.66)
        got = SA.extremes([first, second])
        self.assertEqual(got, [(0.2, 0.9), (0.52, 0.7)])  # never the other pass's, never pooled
        self.assertNotEqual(got[0], got[1])

    def test_a_world_record_keeps_its_transitions_apart(self):
        record = fixture_record()
        sets = [(0.9, 0.3) * 4, (0.8, 0.4) * 4, (0.95, 0.5) * 4, (0.7, 0.35) * 4]
        folds = []
        for fr, est in zip(record.folds, sets):
            folds.append(replace(fr, arms=FoldArms(fr.arms.supports, {}, {}, 0.6, tuple(est))))
        rec = WorldRecord(record.inputs, 0, {}, tuple(folds))
        w = SA.evaluate_world(rec, fixture_labels(), F(5, 6), F(1, 2))
        self.assertEqual(w.c_min, (0.3, 0.4, 0.5, 0.35))
        self.assertEqual(w.c_max, (0.9, 0.8, 0.95, 0.7))

    def test_the_baseline_c_outside_the_extremes_is_refused(self):
        record = fixture_record()
        fr = record.folds[0]
        bad = replace(fr, arms=FoldArms(fr.arms.supports, {}, {}, 0.99, fr.arms.estimates))  # c = 0.99 > max = 0.9
        rec = WorldRecord(record.inputs, 0, {}, (bad,) + record.folds[1:])
        with self.assertRaises(ValueError):
            SA.evaluate_world(rec, fixture_labels(), F(5, 6), F(1, 2))


class WorldTests(unittest.TestCase):
    def test_the_fixture_world_by_hand(self):
        """Every source at one degree makes every score of a component tie (the OC claims at their class degree, the others at that
        degree): AUC 1/2 in every component, so M_w(E_*) = 1/2; dH2 = 5/6 - 1/2 = 1/3 and dHet = M_w(S) - 1/2 = 0."""
        w = SA.evaluate_world(fixture_record(), fixture_labels(), F(5, 6), F(1, 2))
        self.assertEqual(w.m, {"E_min": F(1, 2), "E_max": F(1, 2)})
        self.assertEqual(w.delta_h2, {"E_min": F(1, 3), "E_max": F(1, 3)})
        self.assertEqual(w.delta_het, {"E_min": F(0), "E_max": F(0)})

    def test_without_the_s_arm_there_is_no_heterogeneity(self):
        w = SA.evaluate_world(fixture_record(), fixture_labels(), F(5, 6), None)
        self.assertIsNone(w.delta_het)
        res = SA.analyze([w])
        self.assertIsNone(res.summaries["E_min"]["dHet"])
        self.assertEqual(res.summaries["E_min"]["dH2"].mean, F(1, 3))

    def test_the_summaries_and_the_number_of_evaluable_worlds(self):
        w1 = SA.evaluate_world(fixture_record(), fixture_labels(), F(5, 6), F(1, 2))
        w2 = SA.WorldSensitivity((0.3,) * 4, (0.9,) * 4, {"E_min": F(1, 4), "E_max": F(3, 4)}, {"E_min": F(1, 2), "E_max": F(0)},
                                 {"E_min": F(1, 4), "E_max": F(1, 4)})
        res = SA.analyze([w1, w2])
        self.assertEqual(res.n_evaluable, 2)
        self.assertEqual(res.summaries["E_min"]["M"].mean, F(3, 8))  # (1/2 + 1/4) / 2
        self.assertEqual(res.summaries["E_max"]["M"].mean, F(5, 8))  # (1/2 + 3/4) / 2
        self.assertEqual(res.summaries["E_min"]["dH2"].mean, F(5, 12))  # (1/3 + 1/2) / 2
        self.assertEqual(SA.analyze([]).n_evaluable, 0)


class NoInferenceNoLeakTests(unittest.TestCase):
    def test_no_p_value_interval_threshold_or_decision_in_the_result(self):
        fields = set(SA.SensitivityResult.__dataclass_fields__) | set(SA.WorldSensitivity.__dataclass_fields__)
        for forbidden in ("p", "p_value", "interval", "ci", "threshold", "decision", "reject", "outcome"):
            self.assertNotIn(forbidden, fields)
        tree = ast.parse(Path(SA.__file__).read_text(encoding="utf-8"))
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} | {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        for forbidden in ("t_cdf", "interval", "lower_bound", "resamples", "h1_test", "outcome"):
            self.assertNotIn(forbidden, names)

    def test_nothing_of_the_verdict_h1_or_the_mirror_reads_it(self):
        from audit.v06.confirm import bootstrap, h1, mirror, verdict

        for module in (verdict, h1, mirror, bootstrap, H3):
            text = Path(module.__file__).read_text(encoding="utf-8")
            self.assertNotIn("sensitivity_arms", text, module.__name__)
        text = Path(__import__("audit.v06.confirm.primary", fromlist=["x"]).__file__).read_text(encoding="utf-8")
        self.assertNotIn("sensitivity_arms", text)  # primary reaches it only through confirm.further, after every verdict step


if __name__ == "__main__":
    unittest.main()
