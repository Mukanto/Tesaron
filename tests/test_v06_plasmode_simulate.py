"""One synthetic world draw on toy structures: the documented random-number order, the shared noise vector, the exactness guard, an
independent re-computation with the frozen evaluation and the exact AUC, and the monotone behaviour of the three parameters.
Toy worlds only (hand-built, own truth)."""

import unittest
from unittest import mock

import numpy as np

from audit.v06.auc import macro_auc, tie_aware_auc
from audit.v06.estimate import equal_c
from audit.v06.groups import GROUPS, assign_groups
from audit.v06.plasmode import mechanisms as MX
from audit.v06.plasmode import simulate as SIM
from audit.v06.plasmode.compiled import reassigned_class_units
from audit.v06.plasmode.simulate import CAL_BASE, POWER_BASE, SCENARIO, Params, draw_generator, simulate_draws
from audit.v06.universe import evaluate_pass
from tests.test_v06_plasmode_common import eligible_seed, toy_struct

SEED = eligible_seed()
STRUCT, TRUTH, INPUTS = toy_struct(SEED)
N_PERM_SMALL = 4


def reference_draw(struct, truth, inputs, params, base, scenario, draw, n_perm):
    """The draw recomputed with frozen evaluation (`evaluate_pass`), the groups of `assign_groups`, the exact AUC and the
    documented random-number order."""
    rng = draw_generator(base, struct.index, scenario, draw)
    eps = rng.standard_normal(len(struct.class_atoms))
    class_deg = MX.reassign_typicalities(struct.typ_sorted, struct.class_truth, eps, MX.lambda_of_A(params.A))
    cu = reassigned_class_units(inputs.class_units, struct.class_atoms, class_deg)
    r = MX.r_of_u(params.u)
    fold_macros = []
    for fold in struct.folds:
        u = rng.random(fold.opp_source.size)
        rng.random((n_perm, len(struct.sources)))  # the discarded uniform matrix: the random-number order of run 2
        orders, keys = [], []
        for rows in fold.comp_rows:  # per component: the order, then its keys
            orders.append(rng.permutation(rows.size))
            keys.append(rng.random(rows.size))
        pi0, pi1 = MX.blame_probabilities(fold.M, fold.W, fold.C, r)
        c = MX.draw_blame(u, fold.opp_source, fold.opp_wrong, pi0, pi1, len(struct.sources))
        d = [float(x) for x in MX.learned_degrees(fold.n_s, c)]
        arms = {"L": dict(zip(struct.sources, d)), "E": {s: equal_c(dict(zip(struct.sources, d))) for s in struct.sources}}
        for p, perm in enumerate(fold.pair_perms):  # the enumerated within-pair permutations, identity first
            arms[f"S{p}"] = {s: d[int(perm[k])] for k, s in enumerate(struct.sources)}
        scores = evaluate_pass(cu, fold.eval_reports, arms, inputs.rules, inputs.vocab)
        claims = fold.compiled.claims
        groups = assign_groups(frozenset(claims), inputs.class_units, fold.eval_reports)
        macros = {}
        for arm, sc in scores.items():
            aucs = {}
            for g_i, g in enumerate(GROUPS):
                members = [c_ for c_ in claims if groups[c_] == g]  # sorted claim order, as the comp rows
                x = np.array([[sc[c_]] for c_ in members])
                x = MX.dilute(x, orders[g_i], keys[g_i], params.pi) if params.pi > 0 else x
                ok = [truth.truth(c_[1]) if c_[0].name == "POS" else not truth.truth(c_[1]) for c_ in members]
                aucs[g] = tie_aware_auc([x[k, 0] for k, f in enumerate(ok) if f], [x[k, 0] for k, f in enumerate(ok) if not f])
            macros[arm] = float(macro_auc(aucs))
        fold_macros.append(macros)
    mean = {arm: float(np.mean([m[arm] for m in fold_macros])) for arm in fold_macros[0]}
    return mean["L"], mean["L"] - float(np.mean([mean[f"S{p}"] for p in range(len(struct.folds[0].pair_perms))]))


class DrawTests(unittest.TestCase):
    def test_a_draw_is_a_function_of_its_seed(self):
        p = Params(0.4, 0.8, 0.0)
        a = simulate_draws(STRUCT, p, CAL_BASE, 0, range(5), True, False, N_PERM_SMALL)
        b = simulate_draws(STRUCT, p, CAL_BASE, 0, range(5), True, False, N_PERM_SMALL)
        self.assertTrue(np.array_equal(a, b))
        self.assertTrue(np.array_equal(a[2:4], simulate_draws(STRUCT, p, CAL_BASE, 0, [2, 3], True, False, N_PERM_SMALL)))
        self.assertFalse(np.array_equal(a, simulate_draws(STRUCT, p, POWER_BASE, 0, range(5), True, False, N_PERM_SMALL)))
        self.assertFalse(np.array_equal(a, simulate_draws(STRUCT, p, CAL_BASE, 1, range(5), True, False, N_PERM_SMALL)))
        self.assertEqual(len(set(a[:, 0].tolist())), 5)

    def test_the_seed_sequence_is_entropy_plus_world_index_with_spawn_key_scenario_draw(self):
        g = draw_generator(CAL_BASE, 7, SCENARIO["H"], 3)
        ref = np.random.Generator(np.random.PCG64(np.random.SeedSequence(entropy=760007, spawn_key=(1, 3))))
        self.assertEqual(g.random(5).tolist(), ref.random(5).tolist())
        g = draw_generator(POWER_BASE, 7, SCENARIO["K0"], 0)
        ref = np.random.Generator(np.random.PCG64(np.random.SeedSequence(entropy=770007, spawn_key=(2, 0))))
        self.assertEqual(g.random(5).tolist(), ref.random(5).tolist())
        self.assertEqual(SCENARIO, {"J": 0, "H": 1, "K0": 2, "HB": 3})

    def test_the_documented_random_number_order(self):
        rng = draw_generator(CAL_BASE, STRUCT.index, 0, 4)
        ref = draw_generator(CAL_BASE, STRUCT.index, 0, 4)
        eps, per_fold = SIM._draw_randomness(STRUCT, rng, N_PERM_SMALL)
        self.assertEqual(eps.tolist(), ref.standard_normal(len(STRUCT.class_atoms)).tolist())
        for fold, (u, orders, keys) in zip(STRUCT.folds, per_fold):
            self.assertEqual(u.tolist(), ref.random(fold.opp_source.size).tolist())
            ref.random((N_PERM_SMALL, len(STRUCT.sources)))  # drawn and discarded
            for rows, order, key in zip(fold.comp_rows, orders, keys):
                self.assertEqual(order.tolist(), ref.permutation(rows.size).tolist())
                self.assertEqual(key.tolist(), ref.random(rows.size).tolist())

    def test_one_noise_vector_per_draw_serves_all_four_folds(self):
        seen = []
        real = SIM.evaluate

        def spy(compiled, class_deg, source_deg):
            seen.append(np.array(class_deg))
            return real(compiled, class_deg, source_deg)

        with mock.patch.object(SIM, "evaluate", spy):
            simulate_draws(STRUCT, Params(0.3, 0.9, 0.0), CAL_BASE, 0, [0], False, False, N_PERM_SMALL)
        self.assertEqual(len(seen), len(STRUCT.folds))
        for other in seen[1:]:
            self.assertTrue(np.array_equal(seen[0], other))
        self.assertEqual(sorted(seen[0].tolist()), STRUCT.typ_sorted.tolist())  # the real multiset, reassigned

    def test_the_documented_order_is_independent_of_the_parameters(self):
        # the same draw index gives the same noise whatever the parameters: lambda_T = 0 orders by eps alone
        for params in (Params(0, 0.5, 0), Params(1, 0.5, 0.5)):
            seen = []
            real = SIM.evaluate
            with mock.patch.object(SIM, "evaluate", lambda c, cd, sd: (seen.append(np.array(cd)), real(c, cd, sd))[1]):
                simulate_draws(STRUCT, params, CAL_BASE, 0, [3], False, False, N_PERM_SMALL)
            eps = draw_generator(CAL_BASE, STRUCT.index, 0, 3).standard_normal(len(STRUCT.class_atoms))
            self.assertEqual(np.argsort(seen[0]).tolist(), np.argsort(eps).tolist())

    def test_l_only_and_full_batches_give_the_same_macro_l(self):
        for p in (Params(0, 0.5, 0), Params(0.7, 0.9, 0), Params(0, 0.5, 0.6)):
            full = simulate_draws(STRUCT, p, CAL_BASE, 0, range(8), True, False, N_PERM_SMALL)
            only = simulate_draws(STRUCT, p, CAL_BASE, 0, range(8), False, False, N_PERM_SMALL)
            self.assertTrue(np.array_equal(full[:, 0], only[:, 0]))
            self.assertTrue(np.all(np.isnan(only[:, 1])))
            self.assertFalse(np.any(np.isnan(full[:, 1])))

    def test_the_exactness_guard_runs_and_does_not_change_a_value(self):
        p = Params(0.5, 0.9, 0.0)
        guarded = simulate_draws(STRUCT, p, CAL_BASE, 0, range(6), True, True, N_PERM_SMALL)
        plain = simulate_draws(STRUCT, p, CAL_BASE, 0, range(6), True, False, N_PERM_SMALL)
        self.assertTrue(np.array_equal(guarded, plain))
        calls = []
        real = SIM.assert_equal_frozen
        with mock.patch.object(SIM, "assert_equal_frozen", lambda *a: (calls.append(1), real(*a))[1]):
            simulate_draws(STRUCT, p, CAL_BASE, 0, range(3), False, True, N_PERM_SMALL)
        self.assertEqual(len(calls), 3 * len(STRUCT.folds))  # every fold of every draw

    def test_a_wrong_compiled_value_is_caught_by_the_guard(self):
        real = SIM.evaluate

        def broken(compiled, class_deg, source_deg):
            s = real(compiled, class_deg, source_deg).copy()
            s[0, 0] = np.nextafter(s[0, 0], 2.0)
            return s

        with mock.patch.object(SIM, "evaluate", broken):
            with self.assertRaises(Exception) as ctx:
                simulate_draws(STRUCT, Params(0, 0.5, 0), CAL_BASE, 0, [0], False, True, N_PERM_SMALL)
        self.assertEqual(type(ctx.exception).__name__, "CompiledMismatch")

    def test_equal_to_an_independent_recomputation_with_the_frozen_evaluation(self):
        for params in (Params(0.0, 0.5, 0.0), Params(0.6, 0.85, 0.0), Params(0.9, 0.5, 0.5), Params(0.0, 0.5, 1.0),
                       Params(1.0, 1.0, 0.0)):
            got = simulate_draws(STRUCT, params, CAL_BASE, 0, [0, 1], True, False, N_PERM_SMALL)
            for k, draw in enumerate((0, 1)):
                macro, delta = reference_draw(STRUCT, TRUTH, INPUTS, params, CAL_BASE, 0, draw, N_PERM_SMALL)
                self.assertAlmostEqual(got[k, 0], macro, places=12, msg=str(params))
                self.assertAlmostEqual(got[k, 1], delta, places=12, msg=str(params))


class ParameterBehaviourTests(unittest.TestCase):
    N = 300

    def means(self, params, col=0, need_delta=False):
        out = simulate_draws(STRUCT, params, CAL_BASE, 0, range(self.N), need_delta, False, 20)
        return float(out[:, col].mean())

    def test_macro_l_grows_with_u_and_with_A_and_falls_with_pi(self):
        by_u = [self.means(Params(u, 0.5, 0.0)) for u in (0.0, 0.5, 1.0)]
        by_a = [self.means(Params(0.0, a, 0.0)) for a in (0.5, 0.7, 1.0)]
        by_pi = [self.means(Params(0.0, 1.0, p)) for p in (0.0, 0.5, 1.0)]
        self.assertEqual(by_u, sorted(by_u))
        self.assertEqual(by_a, sorted(by_a))
        self.assertEqual(by_pi, sorted(by_pi, reverse=True))
        self.assertGreater(by_u[-1] - by_u[0], 0.005)
        self.assertGreater(by_a[-1] - by_a[0], 0.005)
        self.assertAlmostEqual(by_pi[-1], 0.5, delta=0.02)  # pi = 1: the H1 boundary

    def test_delta_is_larger_at_the_strongest_blame_than_at_none_and_vanishes_at_pi_one(self):
        d = [self.means(Params(u, 0.5, 0.0), 1, True) for u in (0.0, 1.0)]
        self.assertGreater(d[1], d[0])  # the conditional H3 contrast need not be monotone in between
        self.assertAlmostEqual(self.means(Params(0.0, 0.5, 1.0), 1, True), 0.0, delta=0.01)

    def test_common_random_numbers_make_the_mean_smooth_in_the_parameter(self):
        vals = [self.means(Params(0.0, a, 0.0)) for a in np.linspace(0.5, 1.0, 11)]
        steps = np.diff(vals)
        self.assertTrue(np.all(steps > -0.002))  # CRN: no sampling noise between neighbouring parameter values


def run2_randomness(struct, rng, n_perm):
    """Run 2's random-number consumption, verbatim: eps; per fold the blame uniforms, the (P, n_sources) uniform matrix that became
    the random S-arm permutations, and per component the order and the keys."""
    eps = rng.standard_normal(len(struct.class_atoms))
    per_fold = []
    for fold in struct.folds:
        u = rng.random(fold.opp_source.size)
        perms = np.argsort(rng.random((n_perm, len(struct.sources))), axis=1)
        orders, keys = [], []
        for rows in fold.comp_rows:
            orders.append(rng.permutation(rows.size))
            keys.append(rng.random(rows.size))
        per_fold.append((u, perms, orders, keys))
    return eps, per_fold


class ConditionalSArmTests(unittest.TestCase):
    def test_every_random_number_is_bit_identical_to_run_2_and_the_generator_ends_in_the_same_state(self):
        for draw in (0, 1, 7):
            new = draw_generator(CAL_BASE, STRUCT.index, 0, draw)
            old = draw_generator(CAL_BASE, STRUCT.index, 0, draw)
            eps_n, per_n = SIM._draw_randomness(STRUCT, new, 100)
            eps_o, per_o = run2_randomness(STRUCT, old, 100)
            self.assertTrue(np.array_equal(eps_n, eps_o))
            for (u, orders, keys), (u2, _, orders2, keys2) in zip(per_n, per_o):
                self.assertTrue(np.array_equal(u, u2))
                for a, b in zip(orders, orders2):
                    self.assertTrue(np.array_equal(a, b))
                for a, b in zip(keys, keys2):
                    self.assertTrue(np.array_equal(a, b))
            self.assertEqual(new.bit_generator.state, old.bit_generator.state)  # nothing was consumed differently

    def test_the_l_arm_statistics_are_unchanged_by_the_s_arm_switch(self):
        # macro_L from the L-only batch (no S arm at all) equals macro_L of the full batch and equals an independent recomputation that
        # follows run 2's random-number order; so the H and HB scenarios (L arm only) reproduce run 2
        for p in (Params(0, 0.5, 0), Params(0.6, 0.9, 0), Params(0, 0.5, 0.5), Params(1.0, 1.0, 0.0)):
            only = simulate_draws(STRUCT, p, CAL_BASE, 1, range(6), False, False, 100)
            full = simulate_draws(STRUCT, p, CAL_BASE, 1, range(6), True, False, 100)
            self.assertTrue(np.array_equal(only[:, 0], full[:, 0]))
            for k, draw in enumerate(range(6)):
                macro, _ = reference_draw(STRUCT, TRUTH, INPUTS, p, CAL_BASE, 1, draw, 100)
                self.assertAlmostEqual(only[k, 0], macro, places=12)

    def test_the_s_arm_is_the_enumerated_within_pair_permutations_identity_first(self):
        seen = []
        real = SIM.evaluate

        def spy(compiled, class_deg, source_deg):
            seen.append(np.array(source_deg))
            return real(compiled, class_deg, source_deg)

        with mock.patch.object(SIM, "evaluate", spy):
            simulate_draws(STRUCT, Params(0.5, 0.8, 0.0), CAL_BASE, 0, [2], True, False, 100)
        self.assertEqual(len(seen), len(STRUCT.folds))
        for degrees, fold in zip(seen, STRUCT.folds):
            n_perm = len(fold.pair_perms)
            self.assertEqual(degrees.shape, (len(STRUCT.sources), 2 + n_perm))  # L, E and the enumerated S columns
            d = degrees[:, 0]
            for j in range(n_perm):
                self.assertEqual(degrees[:, 2 + j].tolist(), d[fold.pair_perms[j]].tolist())  # source k receives d[perm[k]]
            self.assertEqual(degrees[:, 2].tolist(), d.tolist())  # identity first
            self.assertEqual(degrees[:, 1].tolist(), [float(np.median(d))] * len(d))

    def test_the_aucs_are_averaged_per_permutation_never_the_degrees(self):
        # the statistic equals the mean of the per-permutation macros and differs from the macro of the mean degree vector
        p = Params(0.8, 0.9, 0.0)
        got = simulate_draws(STRUCT, p, CAL_BASE, 0, [3], True, False, 100)
        macro, delta = reference_draw(STRUCT, TRUTH, INPUTS, p, CAL_BASE, 0, 3, 100)  # per-arm exact AUCs, then the mean
        self.assertAlmostEqual(got[0, 1], delta, places=12)
        self.assertAlmostEqual(got[0, 0], macro, places=12)

    def test_a_permutation_applies_to_the_whole_fold(self):
        # one source-degree matrix per fold feeds all three components: the component AUCs of a permutation share its columns
        calls = []
        real = SIM.MX.fold_macro

        def spy(scores, comp_rows, comp_correct, orders=None, keys=None, pi=0.0):
            calls.append(scores.shape)
            return real(scores, comp_rows, comp_correct, orders, keys, pi)

        with mock.patch.object(SIM.MX, "fold_macro", spy):
            simulate_draws(STRUCT, Params(0.3, 0.7, 0.0), CAL_BASE, 0, [0], True, False, 100)
        self.assertEqual(len(calls), len(STRUCT.folds))  # one call per fold: the three components see the same columns
        self.assertTrue(all(shape[1] == 2 + len(STRUCT.folds[0].pair_perms) for shape in calls))

    def test_the_constants(self):
        self.assertEqual((SIM.N_S_PERM, SIM.N_PERM), (16, 100))


if __name__ == "__main__":
    unittest.main()
