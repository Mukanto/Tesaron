"""v0.6 density rule with the observation share omega: the pure choice of omega, the per-world C_{w,p}, and the stop rule."""

import inspect
import unittest
from fractions import Fraction as F
from unittest import mock

from audit.v06 import density as D
from audit.v06.estimate import c_median, learn_support
from audit.v06.folds import fold_reports, split_relation_atoms
from audit.v06.seeds import dev_seeds
from tests.test_v06_common import dev_worlds


class ChooseOmegaTests(unittest.TestCase):
    def test_the_smallest_omega_with_both_passes_at_least_five(self):
        self.assertEqual(D.choose_omega({0.56: (F(4), F(6)), 0.60: (F(5), F(5)), 0.64: (F(7), F(9))}), 0.60)
        self.assertEqual(D.choose_omega({0.56: (F(5), F(5)), 0.60: (F(9), F(9))}), 0.56)

    def test_one_pass_alone_is_not_enough(self):
        medians = {0.56: (F(9), F(9, 2)), 0.60: (F(9, 2), F(9)), 0.64: (F(5), F(5))}
        self.assertEqual(D.choose_omega(medians), 0.64)

    def test_none_in_the_grid(self):
        self.assertEqual(D.choose_omega({0.56: (F(4), F(4)), 0.60: (F(9, 2), F(9, 2)), 1.0: (F(3), F(10))}),
                         "NO omega IN GRID")
        self.assertEqual(D.choose_omega({}), "NO omega IN GRID")

    def test_the_order_of_the_input_does_not_matter_and_pairs_are_accepted(self):
        pairs = [(0.72, (F(6), F(6))), (0.60, (F(5), F(5))), (0.56, (F(1), F(1)))]
        self.assertEqual(D.choose_omega(pairs), 0.60)
        self.assertEqual(D.choose_omega(dict(reversed(pairs))), 0.60)
        self.assertEqual(D.choose_omega({0.56: (5, 5)}), 0.56)  # plain numbers work too

    def test_the_grid_is_the_fixed_one(self):
        self.assertEqual(D.G_OMEGA, (0.56, 0.60, 0.64, 0.68, 0.72, 0.76, 0.80, 0.84, 0.88, 0.92, 0.96, 1.00))
        self.assertEqual(D.CRITERION, 5)

    def test_the_voided_m_grid_has_no_code_path(self):
        for name in ("choose_m", "GRID", "run_m"):
            self.assertFalse(hasattr(D, name), name)


class RunDensityTests(unittest.TestCase):
    CS = {0.56: (3, 7), 0.60: (5, 5), 0.64: (6, 6), 0.68: (9, 9)}
    GRID = (0.56, 0.60, 0.64, 0.68)

    def run_with(self, cs, grid, **kw):
        """run_density with the world draw and the per-world function replaced: the stand-in input of a world at omega is the
        omega itself, and the stand-in world_c answers the C values of that omega."""
        calls = []

        def draw(grid_, n_valid, log, max_draws, **k):
            calls.append(tuple(grid_))
            return {"worlds": [(k_, {w: w for w in self.GRID}) for k_ in range(n_valid)], "draws": n_valid + 1,
                    "generator_failed": 0, "n_rejected_draws": 1, "by_omega": {}}

        def world_c(i, omega):
            return {"C_A": F(cs[omega][0]), "C_B": F(cs[omega][1])}

        with mock.patch.object(D, "draw_valid_omega", draw), mock.patch.object(D, "world_c", world_c):
            res = D.run_density(3, lambda s: None, grid=grid, **kw)
        return res, calls

    def test_stops_after_the_first_omega_that_meets(self):
        res, calls = self.run_with(self.CS, self.GRID)
        self.assertEqual(res["chosen_omega"], 0.60)
        self.assertEqual(res["grid_computed"], [0.56, 0.60])
        self.assertEqual(calls, [self.GRID])  # the worlds were validated at the whole grid up front
        self.assertFalse(res["per_omega"][0.56]["meets"])
        self.assertTrue(res["per_omega"][0.60]["meets"])

    def test_all_computes_the_whole_grid(self):
        res, _ = self.run_with(self.CS, self.GRID, all_grid=True)
        self.assertEqual(res["grid_computed"], list(self.GRID))
        self.assertEqual(res["chosen_omega"], 0.60)
        self.assertEqual(res["per_omega"][0.68]["median_C_A"], 9)

    def test_no_omega_in_the_grid_is_reported_and_the_grid_is_not_extended(self):
        cs = {w: (1, 1) for w in self.GRID}
        res, _ = self.run_with(cs, self.GRID)
        self.assertEqual(res["grid_computed"], list(self.GRID))
        self.assertEqual(res["chosen_omega"], "NO omega IN GRID")

    def test_summary_medians_are_exact(self):
        s = D.summarize_omega(0.56, [{"C_A": F(c), "C_B": F(5)} for c in (1, 2, 4, 9)])
        self.assertEqual(s["median_C_A"], F(3))
        self.assertFalse(s["meets"])
        self.assertEqual(s["C_A_range"], {"min": 1, "max": 9})


class WorldCTests(unittest.TestCase):
    def test_world_c_is_the_median_of_the_estimators_counts_on_each_training_fold(self):
        for i, _, _, _, inp in dev_worlds(2):
            got = D.world_c(i, inp)
            folds = fold_reports(inp.reports, split_relation_atoms(inp.vocab, dev_seeds(i)[2]))
            for fold in ("A", "B"):
                _, rec = learn_support(folds[fold], inp.class_units, inp.rules, inp.vocab, inp.sources)
                self.assertEqual(got["C_" + fold], c_median(rec))
                self.assertEqual(got["n_conflict_atoms_" + fold], rec["n_conflict_atoms"])

    def test_the_per_world_function_takes_no_world(self):
        self.assertEqual(list(inspect.signature(D.world_c).parameters), ["i", "inputs"])


if __name__ == "__main__":
    unittest.main()
