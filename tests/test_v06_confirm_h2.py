"""A30 (PREREG_v0.6 section 3.3 H2, section 3.4, A.8 T4): the decomposition dH2 = dH3 + dHet and its bootstrap intervals. Expected
values by hand: the fixture world (L 5/6, S 1/2, E 1/2), small hand-built value sets, and a hand-built index array whose sorted
replicate means are known."""

import unittest
from fractions import Fraction
from unittest import mock

import numpy as np

from audit.v06.confirm import bootstrap as BOOT
from audit.v06.confirm import h2 as H2
from audit.v06.confirm import h3 as H3
from audit.v06.groups import GROUPS
from tests.test_v06_confirm_desc_common import fixture_labels, fixture_record

F = Fraction


def world(macro, comps=None):
    """A WorldH2 whose every level holds the same triple (H2, H3, Het) unless `comps` gives the levels."""
    values = {"macro": macro}
    for g in GROUPS:
        values[g] = (comps or {}).get(g, macro)
    return H2.WorldH2(values)


class DecompositionTests(unittest.TestCase):
    def test_the_identity_by_hand(self):
        self.assertEqual(H2.decomposition(F(5, 6), F(1, 2), F(1, 2)), {"H2": F(1, 3), "H3": F(1, 3), "Het": F(0)})
        self.assertEqual(H2.decomposition(F(7, 10), F(6, 10), F(3, 10)), {"H2": F(4, 10), "H3": F(1, 10), "Het": F(3, 10)})
        self.assertEqual(H2.decomposition(F(1, 4), F(1, 2), F(3, 4)), {"H2": F(-1, 2), "H3": F(-1, 4), "Het": F(-1, 4)})
        self.assertEqual(H2.decomposition(None, F(1, 2), F(1, 2)), {"H2": None, "H3": None, "Het": None})  # undefined, not imputed

    def test_the_fixture_world_by_hand(self):
        record, labels = fixture_record(), fixture_labels()
        m_e, comp_e = H2.e_world_values(record, labels)
        self.assertEqual(m_e, F(1, 2))  # every source at one degree: every score ties, every AUC is 1/2
        self.assertEqual(comp_e, {"OC": F(1, 2), "OR": F(1, 2), "D": F(1, 2)})
        w = H2.world_h2(H3.world_h3(record, labels), m_e, comp_e)
        self.assertEqual(w.values["macro"], {"H2": F(1, 3), "H3": F(1, 3), "Het": F(0)})
        self.assertEqual(w.values["OC"], {"H2": F(0), "H3": F(0), "Het": F(0)})  # OC does not depend on the sources
        self.assertEqual(w.values["OR"], {"H2": F(1, 2), "H3": F(1, 2), "Het": F(0)})
        self.assertEqual(w.values["D"], {"H2": F(1, 2), "H3": F(1, 2), "Het": F(0)})


class SummaryTests(unittest.TestCase):
    def test_the_means_add_exactly_but_medians_and_quartiles_need_not(self):
        # three worlds (dH2, dH3, dHet): (3/10, 1/10, 2/10), (1/10, 0, 1/10), (6/10, 5/10, 1/10)
        worlds = [world({"H2": F(3, 10), "H3": F(1, 10), "Het": F(2, 10)}), world({"H2": F(1, 10), "H3": F(0), "Het": F(1, 10)}),
                  world({"H2": F(6, 10), "H3": F(5, 10), "Het": F(1, 10)})]
        summaries, identity = H2.summarize(worlds)
        s = summaries["macro"]
        self.assertEqual((s["H2"].mean, s["H3"].mean, s["Het"].mean), (F(1, 3), F(1, 5), F(2, 15)))
        self.assertEqual(s["H2"].mean, s["H3"].mean + s["Het"].mean)  # an identity of the means
        self.assertTrue(all(identity[level] for level in ("macro",) + GROUPS))
        self.assertEqual((s["H2"].median, s["H3"].median, s["Het"].median), (F(3, 10), F(1, 10), F(1, 10)))
        self.assertNotEqual(s["H2"].median, s["H3"].median + s["Het"].median)  # medians need not add
        self.assertNotEqual(s["H2"].sd, s["H3"].sd + s["Het"].sd)  # SDs are not expected to add
        self.assertEqual((s["H2"].q1, s["H2"].q3), (F(2, 10), F(45, 100)))  # hinges of 1/10, 3/10, 6/10

    def test_no_world_gives_no_summary_and_no_identity(self):
        summaries, identity = H2.summarize([])
        self.assertFalse(summaries["macro"]["H2"].computable)
        self.assertEqual(identity["macro"], None)
        self.assertIsNone(H2.analyze([]).intervals)


class IntervalTests(unittest.TestCase):
    def index(self):
        rows = [[0, 0]] * 300 + [[0, 1]] * 9600 + [[1, 1]] * 100
        index = np.array(rows, dtype=np.int64)
        self.assertEqual(index.shape, (BOOT.B, 2))
        return index

    def test_the_intervals_are_the_250th_and_the_9750th_replicates_with_the_arms_carried_together(self):
        # dH2 = [0, 1], dHet = [1, 0] per world: the same resampled worlds feed both statistics
        worlds = [world({"H2": F(0), "H3": F(0), "Het": F(1)}), world({"H2": F(1), "H3": F(0), "Het": F(0)})]
        res = H2.analyze(worlds, self.index())
        # dH2 replicate means: 300 x 0, 9600 x 1/2, 100 x 1 -> b_[250] = 0, b_[9750] = 1/2
        self.assertEqual(res.intervals["H2"], (F(0), F(1, 2)))
        # dHet replicate means: 300 x 1, 9600 x 1/2, 100 x 0 -> b_[250] = 1/2, b_[9750] = 1
        self.assertEqual(res.intervals["Het"], (F(1, 2), F(1)))

    def test_exactly_two_intervals_both_world_level_none_per_component_none_for_dh3(self):
        worlds = [world({"H2": F(0), "H3": F(0), "Het": F(1)}, {"OC": {"H2": F(1), "H3": F(1), "Het": F(1)}}),
                  world({"H2": F(1), "H3": F(0), "Het": F(0)}, {"OC": {"H2": F(0), "H3": F(0), "Het": F(0)}})]
        calls = []
        real = BOOT.interval
        with mock.patch.object(H2.BOOT, "interval", lambda values, index: calls.append(list(values)) or real(values, index)):
            res = H2.analyze(worlds, self.index())
        self.assertEqual(set(res.intervals), {"H2", "Het"})  # no level keys: world level only
        self.assertEqual(len(calls), 2)
        self.assertEqual(sorted(calls), sorted([[F(0), F(1)], [F(1), F(0)]]))  # the macro-level dH2 and dHet values, nothing per component

    def test_without_an_index_array_no_interval_is_computed(self):
        calls = []
        worlds = [world({"H2": F(0), "H3": F(0), "Het": F(0)})]
        with mock.patch.object(H2.BOOT, "interval", lambda *a: calls.append(1)):
            res = H2.analyze(worlds)
        self.assertIsNone(res.intervals)
        self.assertEqual((res.n, calls), (1, []))

    def test_the_index_array_is_the_one_of_the_bootstrap_role(self):
        a = BOOT.resamples(123, 5)
        self.assertEqual(a.shape, (10000, 5))
        np.testing.assert_array_equal(a, np.random.Generator(np.random.PCG64(123)).integers(0, 5, size=(10000, 5)))


class WithoutSTests(unittest.TestCase):
    """F6 failed (Q1 (a)): nothing that depends on the S arm is kept."""

    def test_only_dh2_survives_with_its_summaries_and_its_interval(self):
        record, labels = fixture_record(), fixture_labels()
        wh3 = H3.world_h3(record, labels)
        m_e, comp_e = H2.e_world_values(record, labels)
        w = H2.world_h2_without_s(wh3.m_l, wh3.comp_l, m_e, comp_e)
        self.assertEqual(w.values["macro"], {"H2": F(1, 3)})  # 5/6 - 1/2
        self.assertEqual({g: w.values[g] for g in GROUPS}, {"OC": {"H2": F(0)}, "OR": {"H2": F(1, 2)}, "D": {"H2": F(1, 2)}})
        index = np.array([[0, 0]] * 300 + [[0, 1]] * 9600 + [[1, 1]] * 100, dtype=np.int64)
        other = H2.WorldH2({lv: {"H2": F(1)} for lv in ("macro",) + GROUPS})
        res = H2.analyze([H2.WorldH2({lv: {"H2": F(0)} for lv in ("macro",) + GROUPS}), other], index)
        self.assertEqual(set(res.summaries["macro"]), {"H2"})
        self.assertIsNone(res.mean_identity)
        self.assertEqual(res.intervals, {"H2": (F(0), F(1, 2))})


if __name__ == "__main__":
    unittest.main()
