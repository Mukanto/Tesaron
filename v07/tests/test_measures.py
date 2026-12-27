"""S2 section 5: the measures M1 to M7 on single worlds and on a hand fixture (5.1, 5.2), and the selection rule of 5.5
on hand-made tables. The calibration grid is not generated."""

from __future__ import annotations

import inspect
import unittest
from fractions import Fraction

from worldgen import adapter, measures
from worldgen import spec2

from tests.helpers import diag_pair, full_only, size
from tests.test_s7_11_14 import RULES, VOCABULARY, fixture


class S5_1_Measures(unittest.TestCase):
    def test_identities_of_section_5_2_on_single_worlds(self):
        for seed in range(size(3, 24)):
            world = diag_pair("S5.1", seed).A
            adapted = adapter.adapt(world.system_input)
            m = measures.label_free_measures(world.system_input, method="oracle", adapted=adapted)
            signs = {}
            for r in adapted.reports:
                signs.setdefault(r.atom, []).append(r.polarity)
            implicated, conflicts = measures.local_oracle(adapted.reports,
                                                          measures.observed_classes(adapted.class_units))
            D_E = sum(len(set(v)) == 2 for v in signs.values())
            D_C = sum(a.pred == "r1" for a in conflicts)
            D_R = sum(a.pred == "r4" for a in conflicts)
            self.assertEqual((m["M3"], m["M4"], m["M4a"], m["M7"]), (D_E, D_C + D_R, 2 * D_C + 3 * D_R, D_C))
            self.assertEqual((m["M7a"], m["M7b"]), (2 * m["M7"], m["M7"]))
            self.assertEqual(m["M1"], Fraction(968, 912))
            self.assertEqual(m["M2"], Fraction(912 - 56 + 2 * D_E, 968))
            self.assertEqual(len(implicated), 2 * D_E + 2 * D_C + 3 * D_R)
            self.assertTrue(0 <= m["M6a"] <= m["M6"] <= 28 and 0 <= m["M5"] <= 1)
            self.assertTrue(all(isinstance(v, (int, Fraction)) for v in m.values()))

    def test_hand_fixture_with_known_orders(self):
        rows = [("a", "+0", "t"), ("b", "+1", "t"), ("c", "+2", "u"), ("d", "-2", "u")]
        reports, units = fixture(rows, [("c1", "t")])
        adapted = adapter.Adapted((), ("a", "b", "c", "d"), VOCABULARY, RULES, reports, units, None)
        m = measures.label_free_measures(None, adapted=adapted)
        self.assertEqual(m, {"M1": Fraction(4, 3), "M2": Fraction(1), "M3": 1, "M4": 1, "M4a": 2, "M5": Fraction(1),
                             "M6": 4, "M6a": 0, "M7": 1, "M7a": 2, "M7b": 1})

    def test_measures_read_the_system_input_only(self):
        self.assertEqual(list(inspect.signature(measures.label_free_measures).parameters),
                         ["system_input", "method", "adapted"])
        self.assertEqual([f for f in spec2.SystemInput.__dataclass_fields__],
                         ["features", "prototypes_quarters", "sigma_quarters", "reports", "rules"])

    @full_only
    def test_general_and_oracle_measures_agree(self):
        for seed in range(2):
            world = diag_pair("S5.1g", seed, 2, 40).A
            self.assertEqual(measures.label_free_measures(world.system_input, method="general"),
                             measures.label_free_measures(world.system_input, method="oracle"))


def table(**changes) -> dict:
    """Nine candidates with every mean in the middle of its range; changes = {"g3J56": {"M3": value}}."""
    inside = {"M1": Fraction(106, 100), "M2": Fraction(92, 100), "M3": 20, "M4": 140, "M4a": 350, "M5": Fraction(5, 100),
              "M6": 10, "M6a": 5, "M7": 70}
    out = {(g, J): dict(inside) for g in (2, 3, 4) for J in (40, 56, 72)}
    for name, row in changes.items():
        out[int(name[1]), int(name[3:])].update(row)
    return out


class S5_5_Selection(unittest.TestCase):
    def test_target_ranges(self):
        self.assertEqual(measures.TARGET_RANGES, {
            "M1": (Fraction("1.04"), Fraction("1.09")), "M2": (Fraction("0.89"), Fraction("0.96")), "M3": (12, 30),
            "M4": (110, 180), "M4a": (280, 460), "M5": (0, Fraction("0.12")), "M6": (3, 21), "M6a": (1, 19),
            "M7": (35, 105)})

    def test_smallest_report_total_wins(self):
        chosen = measures.select_configuration(table())
        self.assertEqual(chosen.chosen, (2, 40))
        self.assertEqual(chosen.key, (840, 0, 0, 2, 40))
        self.assertEqual([measures.report_total(3, 56), measures.report_total(4, 72)], [968, 1096])

    def test_endpoints_are_inclusive_and_anything_outside_rejects(self):
        for name, (low, high) in measures.TARGET_RANGES.items():
            step = Fraction(1, 10**9)
            for value, inside in ((low, True), (high, True), (low - step, False), (high + step, False)):
                got = measures.select_configuration(table(g2J40={name: value}))
                with self.subTest(measure=name, value=value):
                    self.assertEqual(got.chosen == (2, 40), inside)
                    self.assertEqual(got.failures[2, 40], () if inside else (name,))

    def test_tie_breaks_among_equal_totals(self):
        # (2,72) and (2,56) differ in total; equal totals need equal (g, J), so the later terms only order candidates
        # whose N_rep coincide - none does on this grid. The key is checked term by term instead.
        totals = [measures.report_total(g, J) for g in (2, 3, 4) for J in (40, 56, 72)]
        self.assertEqual(len(set(totals)), 9)
        got = measures.select_configuration(table(g2J40={"M7": 80, "M4": 150, "M3": Fraction(45, 2)}))
        self.assertEqual(got.key, (840, 5, Fraction(5, 2), 2, 40))

    def test_no_candidate_lists_every_failure(self):
        got = measures.select_configuration(table(**{f"g{g}J{J}": {"M3": 31, "M6a": 0}
                                                     for g in (2, 3, 4) for J in (40, 56, 72)}))
        self.assertIsNone(got.chosen)
        self.assertIsNone(got.key)
        self.assertEqual(set(got.failures.values()), {("M3", "M6a")})
        self.assertEqual(len(got.failures), 9)

    def test_means_must_be_exact_and_complete(self):
        with self.assertRaises(TypeError):
            measures.select_configuration(table(g2J40={"M1": 1.06}))
        partial = table()
        del partial[4, 72]
        with self.assertRaises(ValueError):
            measures.select_configuration(partial)


if __name__ == "__main__":
    unittest.main()
