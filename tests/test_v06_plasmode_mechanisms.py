"""The plasmode mechanisms on toy arrays and toy functions only: no development world, no label of one."""

import inspect
import math
import unittest
from fractions import Fraction

import numpy as np

from audit.v06.auc import tie_aware_auc
from audit.v06.estimate import equal_c, shuffled
from audit.v06.plasmode import mechanisms as MX


class ScalesTests(unittest.TestCase):
    def test_lambda_and_A_round_trip(self):
        self.assertEqual(MX.lambda_of_A(0.5), 0.0)
        self.assertEqual(MX.lambda_of_A(1.0), math.inf)
        self.assertEqual(MX.A_of_lambda(math.inf), 1.0)
        for lam in (0.1, 0.5, 1.0, 3.0):
            self.assertAlmostEqual(MX.lambda_of_A(MX.A_of_lambda(lam)), lam, places=9)
        with self.assertRaises(ValueError):
            MX.lambda_of_A(0.49)
        with self.assertRaises(ValueError):
            MX.A_of_lambda(-0.1)

    def test_r_of_u_is_exp_kappa(self):
        self.assertEqual(MX.r_of_u(0.0), 1.0)
        self.assertEqual(MX.r_of_u(1.0), math.inf)
        for kappa in (0.2, 1.0, 2.5):
            self.assertAlmostEqual(MX.r_of_u(1 - math.exp(-kappa)), math.exp(kappa), places=9)
        with self.assertRaises(ValueError):
            MX.r_of_u(1.01)


class ReassignmentTests(unittest.TestCase):
    TYP = np.sort(np.random.default_rng(3).uniform(0.01, 0.99, 60))
    TRUTH = np.random.default_rng(4).random(60) < 0.4

    def test_the_multiset_is_kept_and_the_values_stay_positive(self):
        eps = np.random.default_rng(5).standard_normal(60)
        for lam in (0.0, 0.3, 2.0, math.inf):
            out = MX.reassign_typicalities(self.TYP, self.TRUTH, eps, lam)
            self.assertEqual(sorted(out.tolist()), self.TYP.tolist())
            self.assertTrue(np.all(out > 0.0))

    def test_lambda_zero_orders_by_the_noise_alone(self):
        eps = np.random.default_rng(6).standard_normal(60)
        out = MX.reassign_typicalities(self.TYP, self.TRUTH, eps, 0.0)
        self.assertEqual(np.argsort(out).tolist(), np.argsort(eps).tolist())  # the smallest Z takes the smallest value

    def test_lambda_zero_has_no_association_with_truth(self):
        rng = np.random.default_rng(7)
        aucs = []
        for _ in range(1500):
            out = MX.reassign_typicalities(self.TYP, self.TRUTH, rng.standard_normal(60), 0.0)
            aucs.append(float(tie_aware_auc(out[self.TRUTH].tolist(), out[~self.TRUTH].tolist())))
        self.assertAlmostEqual(float(np.mean(aucs)), 0.5, delta=0.01)

    def test_lambda_infinity_puts_true_units_above_false_ones_each_group_in_noise_order(self):
        eps = np.random.default_rng(8).standard_normal(60)
        out = MX.reassign_typicalities(self.TYP, self.TRUTH, eps, math.inf)
        self.assertGreater(out[self.TRUTH].min(), out[~self.TRUTH].max())
        for mask in (self.TRUTH, ~self.TRUTH):
            self.assertEqual(np.argsort(out[mask]).tolist(), np.argsort(eps[mask]).tolist())
        big = MX.reassign_typicalities(self.TYP, self.TRUTH, eps, 1e9)
        self.assertEqual(big.tolist(), out.tolist())

    def test_the_association_grows_with_lambda(self):
        rng = np.random.default_rng(9)
        means = []
        for lam in (0.0, 0.5, 1.5, math.inf):
            aucs = []
            for _ in range(300):
                out = MX.reassign_typicalities(self.TYP, self.TRUTH, rng.standard_normal(60), lam)
                aucs.append(float(tie_aware_auc(out[self.TRUTH].tolist(), out[~self.TRUTH].tolist())))
            means.append(np.mean(aucs))
        self.assertEqual(means, sorted(means))
        self.assertEqual(means[-1], 1.0)
        # the binormal relation AUC_Z = Phi(lambda / sqrt 2) holds for the latent Z, roughly for the ranks
        self.assertAlmostEqual(means[1], MX.A_of_lambda(0.5), delta=0.03)

    def test_negative_or_invalid_lambda_is_refused(self):
        eps = np.zeros(60)
        for bad in (-0.1, -math.inf, float("nan")):
            with self.assertRaises(ValueError):
                MX.reassign_typicalities(self.TYP, self.TRUTH, eps, bad)
        with self.assertRaises(ValueError):
            MX.reassign_typicalities(self.TYP[::-1], self.TRUTH, eps, 0.0)  # not sorted
        with self.assertRaises(ValueError):
            MX.reassign_typicalities(self.TYP[:5], self.TRUTH, eps, 0.0)


class BlameFormulaTests(unittest.TestCase):
    CASES = [(30, 12, 8), (30, 12, 20), (30, 12, 30), (30, 0, 7), (30, 30, 9), (30, 5, 5), (30, 5, 6), (1, 1, 1), (10, 3, 0),
             (40, 20, 25), (12, 11, 12)]

    def expected_total(self, M, W, C, r):
        pi0, pi1 = MX.blame_probabilities(M, W, C, r)
        return (M - W) * pi0 + W * pi1, pi0, pi1

    def test_the_expected_total_is_C_in_both_regimes_and_probabilities_are_valid(self):
        for M, W, C in self.CASES:
            for r in (1.0, 1.5, 3.0, 20.0, math.inf):
                total, pi0, pi1 = self.expected_total(M, W, C, r)
                self.assertAlmostEqual(total, C, places=9, msg=str((M, W, C, r)))
                self.assertTrue(0.0 <= pi0 <= 1.0 and 0.0 <= pi1 <= 1.0, (M, W, C, r, pi0, pi1))
                self.assertGreaterEqual(pi1 + 1e-12, pi0)  # wrong reports are never safer than correct ones

    def test_unsaturated_formulas(self):
        pi0, pi1 = MX.blame_probabilities(30, 12, 8, 2.0)
        self.assertAlmostEqual(pi0, 8 / (30 + 12), places=12)  # C / (M + (r - 1) W)
        self.assertAlmostEqual(pi1, 2 * pi0, places=12)

    def test_saturation_starts_when_the_requested_pi1_would_exceed_one_not_when_C_exceeds_W(self):
        M, W, C = 30, 12, 20  # C > W; threshold r* = (M - W) / (C - W) = 18 / 8 = 2.25
        self.assertEqual(MX.blame_probabilities(M, W, C, 2.25)[1] <= 1.0, True)
        pi0, pi1 = MX.blame_probabilities(M, W, C, 2.2)  # r below the threshold: unsaturated, pi1 = r pi0
        self.assertAlmostEqual(pi1, 2.2 * pi0, places=12)
        self.assertLess(pi1, 1.0)
        pi0, pi1 = MX.blame_probabilities(M, W, C, 2.3)  # above: saturated
        self.assertEqual(pi1, 1.0)
        self.assertAlmostEqual(pi0, (C - W) / (M - W), places=12)
        # C <= W is never saturated for a finite r
        pi0, pi1 = MX.blame_probabilities(30, 12, 12, 1e6)
        self.assertAlmostEqual(pi1, 1e6 * pi0, places=6)
        self.assertLessEqual(pi1, 1.0)

    def test_kappa_infinity_is_the_limit(self):
        self.assertEqual(MX.blame_probabilities(30, 12, 8, math.inf), (0.0, 8 / 12))  # pi0 = 0, pi1 = C / W
        pi0, pi1 = MX.blame_probabilities(30, 12, 20, math.inf)
        self.assertEqual((pi0, pi1), ((20 - 12) / (30 - 12), 1.0))
        big = MX.blame_probabilities(30, 12, 8, 1e12)
        self.assertAlmostEqual(big[1], 8 / 12, places=9)
        self.assertAlmostEqual(big[0], 0.0, places=9)

    def test_boundary_cases(self):
        self.assertEqual(MX.blame_probabilities(0, 0, 0, 3.0), (0.0, 0.0))  # M = 0 needs C = 0
        with self.assertRaises(ValueError):
            MX.blame_probabilities(0, 0, 1, 3.0)
        self.assertEqual(MX.blame_probabilities(30, 12, 0, 3.0), (0.0, 0.0))  # C = 0
        for r in (1.0, 5.0, math.inf):
            self.assertEqual(MX.blame_probabilities(30, 0, 9, r), (9 / 30, 9 / 30))  # W = 0: kappa cannot matter
            self.assertEqual(MX.blame_probabilities(30, 12, 30, r)[1], 1.0)  # C = M: everything is blamed
            if r != math.inf:
                self.assertAlmostEqual(MX.blame_probabilities(30, 12, 30, r)[0], 1.0 if r > 1 else 1.0, places=12)
        with self.assertRaises(ValueError):
            MX.blame_probabilities(30, 12, 31, 2.0)  # C > M
        with self.assertRaises(ValueError):
            MX.blame_probabilities(30, 31, 5, 2.0)  # W > M
        with self.assertRaises(ValueError):
            MX.blame_probabilities(30, 12, 8, 0.5)  # r < 1

    def test_kappa_zero_blames_both_kinds_alike(self):
        pi0, pi1 = MX.blame_probabilities(30, 12, 8, 1.0)
        self.assertAlmostEqual(pi0, 8 / 30, places=12)
        self.assertAlmostEqual(pi1, 8 / 30, places=12)

    def test_g_eff_identity_and_expected_total(self):
        rng = np.random.default_rng(11)
        for _ in range(200):
            n_src = 8
            M_s = rng.integers(1, 12, n_src)
            W_s = np.array([rng.integers(0, m + 1) for m in M_s])
            M, W = int(M_s.sum()), int(W_s.sum())
            C = int(rng.integers(1, M + 1))
            for r in (1.0, 1.7, 4.0, 1e4, math.inf):
                pi0, pi1 = MX.blame_probabilities(M, W, C, r)
                b_s = ((M_s - W_s) * pi0 + W_s * pi1) / M_s
                e_s, e_bar = W_s / M_s, W / M
                if W == 0:
                    continue
                g = MX.g_eff(e_s, e_bar, MX.r_eff(pi0, pi1))
                np.testing.assert_allclose(b_s, (C / M) * g, rtol=1e-9, atol=1e-12)
                self.assertAlmostEqual(float((M_s * b_s).sum()), C, places=9)

    def test_r_eff(self):
        self.assertEqual(MX.r_eff(0.0, 0.0), 1.0)
        self.assertEqual(MX.r_eff(0.0, 0.5), math.inf)
        self.assertAlmostEqual(MX.r_eff(0.2, 0.6), 3.0, places=12)


class BlameDrawTests(unittest.TestCase):
    def test_a_report_is_blamed_iff_its_uniform_is_below_its_probability(self):
        u = np.array([0.1, 0.5, 0.9, 0.3])
        src = np.array([0, 0, 1, 2])
        wrong = np.array([False, True, False, True])
        c = MX.draw_blame(u, src, wrong, 0.2, 0.6, 3)
        # report 0: 0.1 < 0.2 blamed (source 0); report 1: 0.5 < 0.6 blamed (source 0); report 2: 0.9 < 0.2 no; report 3: 0.3 < 0.6 yes
        self.assertEqual(c.tolist(), [2, 0, 1])
        self.assertEqual(MX.draw_blame(u, src, wrong, 0.0, 0.0, 3).tolist(), [0, 0, 0])
        self.assertEqual(MX.draw_blame(u, src, wrong, 1.0, 1.0, 3).tolist(), [2, 1, 1])

    def test_common_random_numbers_are_monotone_in_both_probabilities(self):
        rng = np.random.default_rng(12)
        u = rng.random(200)
        src = rng.integers(0, 8, 200)
        wrong = rng.random(200) < 0.4
        prev = None
        for a in np.linspace(0, 1, 11):
            blamed = u < np.where(wrong, min(1.0, 1.5 * a), a)
            if prev is not None:
                self.assertTrue(np.all(blamed >= prev))
            prev = blamed
        for p1 in (0.1, 0.5):
            lo = MX.draw_blame(u, src, wrong, 0.2, p1, 8)
            hi = MX.draw_blame(u, src, wrong, 0.3, p1 + 0.2, 8)
            self.assertTrue(np.all(hi >= lo))

    def test_degrees_are_the_s12_formula_exactly(self):
        rng = np.random.default_rng(13)
        n = rng.integers(0, 60, 500)
        c = np.array([rng.integers(0, k + 1) for k in n])
        d = MX.learned_degrees(n, c)
        for nn, cc, dd in zip(n, c, d):
            self.assertEqual(float(Fraction(int(nn - cc + 1), int(nn + 2))), float(dd))
        self.assertTrue(np.all((d > 0) & (d <= 1)))


class ArmTests(unittest.TestCase):
    def test_equal_degree_is_the_median_like_equal_c(self):
        rng = np.random.default_rng(14)
        for size in (3, 4, 8):
            d = rng.uniform(0.2, 0.9, size)
            self.assertEqual(MX.equal_degree(d), equal_c({f"s{k}": float(v) for k, v in enumerate(d)}))

    def test_arm_columns(self):
        d = np.array([0.3, 0.5, 0.7, 0.9])
        rng = np.random.default_rng(15)
        perms = np.argsort(rng.random((6, 4)), axis=1)
        arms = MX.arm_degrees(d, perms)
        self.assertEqual(arms.shape, (4, 8))
        self.assertEqual(arms[:, 0].tolist(), d.tolist())
        self.assertEqual(arms[:, 1].tolist(), [0.6] * 4)
        sup = {f"s{k}": float(v) for k, v in enumerate(d)}
        for j in range(6):
            sh = shuffled(sup, 1)  # same rule: the value of source k is values[perm[k]]
            expect = [d[perms[j][k]] for k in range(4)]
            self.assertEqual(arms[:, 2 + j].tolist(), expect)
            self.assertEqual(sorted(arms[:, 2 + j].tolist()), sorted(d.tolist()))
            self.assertEqual(sorted(sh.values()), sorted(sup.values()))
        self.assertEqual(MX.arm_degrees(d, None).shape, (4, 1))


class DilutionTests(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(21)
        self.n = 40
        self.scores = np.round(self.rng.random((self.n, 5)) * 6) / 6  # many ties, 5 arms
        self.order = self.rng.permutation(self.n)
        self.keys = self.rng.random(self.n)

    def test_the_subset_size_rule(self):
        self.assertEqual([MX.dilution_subset_size(7, p) for p in (0.0, 0.5, 1.0)], [0, 4, 7])
        self.assertEqual(MX.dilution_subset_size(10, 0.25), 3)  # floor(2.5 + 0.5)
        with self.assertRaises(ValueError):
            MX.dilution_subset_size(7, 1.1)

    def test_pi_zero_is_the_identity_and_every_pi_is_bijective(self):
        self.assertTrue(np.array_equal(MX.dilute(self.scores, self.order, self.keys, 0.0), self.scores))
        for pi in (0.1, 0.37, 0.8, 1.0):
            out = MX.dilute(self.scores, self.order, self.keys, pi)
            for j in range(self.scores.shape[1]):
                self.assertEqual(sorted(out[:, j].tolist()), sorted(self.scores[:, j].tolist()))  # multiset and ties kept

    def test_only_the_subset_changes_and_the_same_permutation_serves_every_arm(self):
        pi = 0.5
        k = MX.dilution_subset_size(self.n, pi)
        out = MX.dilute(self.scores, self.order, self.keys, pi)
        subset = set(self.order[:k].tolist())
        changed_rows = {i for i in range(self.n) if not np.array_equal(out[i], self.scores[i])}
        self.assertTrue(changed_rows <= subset)
        # one row mapping for all columns: probe it with an index column
        probe = np.tile(np.arange(self.n, dtype=float)[:, None], (1, 3))
        mapped = MX.dilute(probe, self.order, self.keys, pi)
        self.assertTrue(np.array_equal(mapped[:, 0], mapped[:, 1]) and np.array_equal(mapped[:, 0], mapped[:, 2]))
        self.assertEqual(sorted(mapped[:, 0].tolist()), list(map(float, range(self.n))))
        rows = mapped[:, 0].astype(int)
        for j in range(self.scores.shape[1]):
            self.assertTrue(np.array_equal(out[:, j], self.scores[rows, j]))

    def test_subsets_are_nested_in_pi(self):
        probe = np.arange(self.n, dtype=float)[:, None]
        moved = []
        for pi in (0.1, 0.3, 0.6, 1.0):
            m = MX.dilute(probe, self.order, self.keys, pi)[:, 0].astype(int)
            moved.append({i for i in range(self.n) if m[i] != i})
            k = MX.dilution_subset_size(self.n, pi)
            self.assertTrue(moved[-1] <= set(self.order[:k].tolist()))
        for p1, p2 in ((0.1, 0.3), (0.3, 0.6), (0.6, 1.0)):
            k1, k2 = MX.dilution_subset_size(self.n, p1), MX.dilution_subset_size(self.n, p2)
            self.assertTrue(set(self.order[:k1].tolist()) <= set(self.order[:k2].tolist()))

    def test_fixed_points_are_allowed_and_pi_one_gives_auc_one_half_in_expectation(self):
        correct = np.arange(self.n) < self.n // 2
        sep = np.where(correct, 1.0, 0.0)[:, None] + 0.001 * np.arange(self.n)[:, None] % 0.01  # perfectly separated scores
        aucs = []
        rng = np.random.default_rng(22)
        for _ in range(2000):
            order, keys = rng.permutation(self.n), rng.random(self.n)
            out = MX.dilute(sep, order, keys, 1.0)
            aucs.append(MX.auc_columns(out, correct)[0])
        self.assertAlmostEqual(float(np.mean(aucs)), 0.5, delta=0.01)
        probe = np.arange(self.n, dtype=float)[:, None]
        n_fixed = [int((MX.dilute(probe, rng.permutation(self.n), rng.random(self.n), 1.0)[:, 0] == np.arange(self.n)).sum())
                   for _ in range(200)]
        self.assertGreater(sum(n_fixed), 0)  # fixed points occur (a uniform permutation has one on average)
        self.assertAlmostEqual(float(np.mean(n_fixed)), 1.0, delta=0.25)

    def test_the_function_never_receives_a_label(self):
        self.assertEqual(list(inspect.signature(MX.dilute).parameters), ["scores", "order", "keys", "pi"])
        self.assertEqual(list(inspect.signature(MX.dilution_subset_size).parameters), ["n", "pi"])


class AucTests(unittest.TestCase):
    def test_equals_the_exact_tie_aware_auc_with_heavy_ties(self):
        rng = np.random.default_rng(31)
        for trial in range(200):
            n = int(rng.integers(4, 40))
            levels = int(rng.integers(1, 8))
            x = rng.integers(0, levels, (n, 6)).astype(float) / 7
            correct = rng.random(n) < rng.uniform(0.2, 0.8)
            if correct.all() or not correct.any():
                correct[0], correct[-1] = True, False
            got = MX.auc_columns(x, correct)
            for j in range(6):
                exact = tie_aware_auc(x[correct, j].tolist(), x[~correct, j].tolist())
                self.assertEqual(float(exact), float(got[j]), (trial, j))

    def test_hand_computed_case_and_all_ties(self):
        x = np.array([[3.0], [1.0], [2.0], [2.0], [0.0]])  # correct: 3, 1, 2; wrong: 2, 0 (see test_v06_auc)
        self.assertEqual(MX.auc_columns(x, np.array([True, True, True, False, False]))[0], 0.75)
        self.assertEqual(MX.auc_columns(np.full((4, 1), 0.5), np.array([True, True, False, False]))[0], 0.5)

    def test_one_sided_input_is_refused(self):
        with self.assertRaises(ValueError):
            MX.auc_columns(np.ones((3, 1)), np.array([True, True, True]))

    def test_fold_macro_is_the_mean_of_the_three_components(self):
        rng = np.random.default_rng(32)
        n = 30
        scores = rng.random((n, 3))
        rows = (np.arange(0, 10), np.arange(10, 20), np.arange(20, 30))
        correct = tuple(rng.random(10) < 0.5 for _ in range(3))
        for c in correct:
            c[0], c[1] = True, False
        macro = MX.fold_macro(scores, rows, correct)
        for j in range(3):
            parts = [float(tie_aware_auc(scores[r, j][c].tolist(), scores[r, j][~c].tolist())) for r, c in zip(rows, correct)]
            self.assertAlmostEqual(macro[j], sum(parts) / 3, places=12)
        orders = tuple(rng.permutation(10) for _ in range(3))
        keys = tuple(rng.random(10) for _ in range(3))
        diluted = MX.fold_macro(scores, rows, correct, orders, keys, 1.0)
        self.assertEqual(diluted.shape, (3,))
        self.assertTrue(np.array_equal(MX.fold_macro(scores, rows, correct, orders, keys, 0.0), macro))


if __name__ == "__main__":
    unittest.main()
