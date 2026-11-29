"""v0.5 stage 2: the bands for B bands, the arms, NT2, the pooled counts and the Spearman correlation, on hand-built data."""

import random
import unittest
from fractions import Fraction as F

from audit.v05 import t2
from audit.v05.runner import arms as A
from audit.v05.runner import twin as TW
from tesaron.atoms import Atom
from tesaron.enums import Belnap

HOLDS, FAILS, UNDEFINED = A.HOLDS, A.FAILS, A.UNDEFINED


def degrees_with_ties(rng, n):
    levels = [0.5, 0.55, 0.6, 0.7, 0.75, 0.8, 0.9, 0.95, 1.0]
    return [rng.choice(levels) for _ in range(n)]


class BandTests(unittest.TestCase):
    def test_three_bands_equal_the_stage_one_bands(self):
        rng = random.Random(900101)
        for _ in range(60):
            degrees = degrees_with_ties(rng, rng.randint(5, 200))
            self.assertEqual(A.bands_b(degrees, 3), t2.bands_of(degrees))

    def test_the_assert_fires_if_the_two_disagreed(self):
        from unittest import mock

        with mock.patch.object(t2, "bands_of", lambda d: [0] * len(d)):
            with self.assertRaises(AssertionError):
                A.bands_b([0.5, 0.6, 0.7, 0.8], 3)

    def test_two_and_five_bands_by_u_thresholds(self):
        degrees = [0.5 + i / 1000 for i in range(100)]  # distinct: u = (2 i + 1) / 200
        b2, b5 = A.bands_b(degrees, 2), A.bands_b(degrees, 5)
        self.assertEqual(b2, [0] * 50 + [1] * 50)
        self.assertEqual(b5, [i // 20 for i in range(100)])
        self.assertEqual(A.band_sizes_of(degrees, 5), (20,) * 5)

    def test_ties_stay_in_one_band_and_a_monotone_transform_keeps_the_bands(self):
        rng = random.Random(900102)
        degrees = degrees_with_ties(rng, 120)
        for n_bands in (2, 3, 5):
            bands = A.bands_b(degrees, n_bands)
            for x in set(degrees):
                self.assertEqual(len({b for d, b in zip(degrees, bands) if d == x}), 1)
            self.assertEqual(A.bands_b([x * x for x in degrees], n_bands), bands)

    def test_the_boundary_u_goes_to_the_upper_band(self):
        # 6 distinct degrees: u = 1/12, 3/12, 5/12, 7/12, 9/12, 11/12; thirds at 4/12 and 8/12
        self.assertEqual(A.bands_b([1, 2, 3, 4, 5, 6], 3), [0, 0, 1, 1, 2, 2])
        # two ties of 3: u = 3/12 and 9/12 -> bands 0 and 2 for B = 3, 0 and 1 for B = 2
        self.assertEqual(A.bands_b([1, 1, 1, 2, 2, 2], 2), [0, 0, 0, 1, 1, 1])
        self.assertEqual(A.bands_b([1, 1, 2, 2], 2), [0, 0, 1, 1])  # u = 1/4 and 3/4
        self.assertEqual(A.bands_b([1, 2], 2), [0, 1])  # u = 1/4, 3/4
        self.assertEqual(A.bands_b([1, 1], 2), [1, 1])  # one tie group: u = 1/2, the boundary, goes up

    def test_too_few_bands_are_refused(self):
        with self.assertRaises(ValueError):
            A.bands_b([0.5, 0.6], 1)


class OutcomeTests(unittest.TestCase):
    def flags_for(self, degrees, n_bands, errors_by_band):
        """Correctness flags that give exactly `errors_by_band` wrong statements in each band."""
        bands = A.bands_b(degrees, n_bands)
        left = list(errors_by_band)
        flags = []
        for b in bands:
            if left[b] > 0:
                left[b] -= 1
                flags.append(False)
            else:
                flags.append(True)
        return flags

    def test_the_t2_outcome_equals_the_stage_one_world_outcome(self):
        rng = random.Random(900103)
        for _ in range(40):
            degrees = degrees_with_ties(rng, rng.randint(40, 180))
            flags = [rng.random() < 0.7 for _ in degrees]
            mine = A.band_outcome(degrees, flags, 3, A.TOLERANCE)
            theirs = t2.world_outcome(degrees, flags)
            self.assertEqual((mine["n"], mine["band_sizes"], mine["defined"], mine["outcome"]),
                             (theirs["n"], theirs["band_sizes"], theirs["defined"], theirs["outcome"]))
            self.assertEqual(mine["errors"], theirs["errors"])

    def test_holds_fails_undefined_on_a_hand_built_population(self):
        degrees = [0.5 + i / 1000 for i in range(120)]  # 40 per band
        ok = self.flags_for(degrees, 3, (10, 8, 5))  # errors 1/4, 1/5, 1/8: decreasing
        out = A.band_outcome(degrees, ok, 3, A.TOLERANCE)
        self.assertEqual((out["outcome"], out["errors"]), (HOLDS, (F(1, 4), F(1, 5), F(1, 8))))
        bad = self.flags_for(degrees, 3, (0, 0, 8))  # e2 = 1/5 > e1 + 1/20
        self.assertEqual(A.band_outcome(degrees, bad, 3, A.TOLERANCE)["outcome"], FAILS)
        small = degrees[:50]  # bands of 16-17 statements: undefined
        out = A.band_outcome(small, [True] * 50, 3, A.TOLERANCE)
        self.assertEqual((out["outcome"], out["defined"], out["errors"]), (UNDEFINED, False, None))

    def test_the_tolerance_boundary_is_exact(self):
        degrees = [0.5 + i / 1000 for i in range(120)]
        # 40 per band: e0 = 0, e1 = 2/40 = 1/20 (equal to the tolerance: holds), e2 = 4/40
        flags = self.flags_for(degrees, 3, (0, 2, 4))
        self.assertEqual(A.band_outcome(degrees, flags, 3, A.TOLERANCE)["outcome"], HOLDS)
        flags = self.flags_for(degrees, 3, (0, 3, 3))  # e1 = 3/40 > 1/20
        self.assertEqual(A.band_outcome(degrees, flags, 3, A.TOLERANCE)["outcome"], FAILS)
        # no tolerance (arm Z): e1 = 1/20 > e0 = 0 fails
        flags = self.flags_for(degrees, 3, (0, 2, 4))
        self.assertEqual(A.band_outcome(degrees, flags, 3, F(0))["outcome"], FAILS)
        self.assertEqual(A.band_outcome(degrees, self.flags_for(degrees, 3, (4, 4, 4)), 3, F(0))["outcome"], HOLDS)

    def test_two_and_five_bands(self):
        degrees = [0.5 + i / 1000 for i in range(100)]
        flags = self.flags_for(degrees, 2, (10, 5))
        out = A.band_outcome(degrees, flags, 2, A.TOLERANCE)
        self.assertEqual((out["n_bands"], out["band_sizes"], out["outcome"]), (2, (50, 50), HOLDS))
        flags = self.flags_for(degrees, 5, (4, 3, 2, 1, 0))
        out = A.band_outcome(degrees, flags, 5, A.TOLERANCE)
        self.assertEqual((out["band_sizes"], out["outcome"]), ((20,) * 5, HOLDS))
        flags = self.flags_for(degrees, 5, (0, 0, 0, 0, 2))  # e4 = 1/10 > e3 + 1/20
        self.assertEqual(A.band_outcome(degrees, flags, 5, A.TOLERANCE)["outcome"], FAILS)
        # B5 needs 20 per band: 99 statements leave a band of 19
        out = A.band_outcome(degrees[:99], [True] * 99, 5, A.TOLERANCE)
        self.assertEqual(out["outcome"], UNDEFINED)

    def test_flags_and_degrees_must_match(self):
        with self.assertRaises(ValueError):
            A.band_outcome([0.5, 0.6], [True], 3, A.TOLERANCE)

    def test_pooled_counts(self):
        degrees = [0.5 + i / 1000 for i in range(60)]
        flags = self.flags_for(degrees, 3, (5, 2, 0))
        self.assertEqual(A.pooled_band_counts(degrees, flags), [(20, 5), (20, 2), (20, 0)])
        pooled = A.pool([A.pooled_band_counts(degrees, flags), [(10, 1), (10, 1), (10, 1)]])
        self.assertEqual([(p["n"], p["wrong"], p["error"]) for p in pooled], [(30, 6, F(1, 5)), (30, 3, F(1, 10)), (30, 1, F(1, 30))])
        self.assertIsNone(A.pool([[(0, 0), (0, 0), (0, 0)]])[0]["error"])


def st(pred, args, degree, derived):
    from audit.v05.statements import Statement

    return Statement(Atom(pred, args), Belnap.T, degree, derived)


class ArmTests(unittest.TestCase):
    def build(self):
        out = []
        for i in range(150):  # distinct degrees; class atoms c0, relation atoms r0; every third derived
            pred = "c0" if i % 5 == 0 else "r0"
            out.append(st(pred, (f"e{i:02d}",), 0.5 + i / 400, i % 3 == 0))
        return out

    def test_populations(self):
        stm = self.build()
        self.assertEqual(len(A.population(stm, "all")), 150)
        self.assertEqual(len(A.population(stm, "derived")), 50)
        self.assertEqual(len(A.population(stm, "relation")), 120)
        self.assertEqual(A.population(stm, "relation"), [i for i in range(150) if i % 5])
        with self.assertRaises(ValueError):
            A.population(stm, "nonsense")

    def test_the_arm_specifications(self):
        self.assertEqual(A.ARM_SPECS, {"T2": ("all", 3, F(1, 20)), "D": ("derived", 3, F(1, 20)), "L": ("relation", 3, F(1, 20)),
                                      "B2": ("all", 2, F(1, 20)), "B5": ("all", 5, F(1, 20)), "Z": ("all", 3, F(0))})

    def test_sizes_use_only_degrees_and_bands_are_within_the_sub_population(self):
        stm = self.build()
        sizes = A.system_sizes(stm)
        self.assertEqual(sizes["T2"]["band_sizes"], (50, 50, 50))
        self.assertEqual(sizes["D"]["n"], 50)
        self.assertEqual(sizes["D"]["band_sizes"], (17, 16, 17))  # 50 distinct degrees split by u
        self.assertFalse(sizes["D"]["defined"])  # each band needs 20
        self.assertEqual(sizes["L"]["n"], 120)
        self.assertEqual(sizes["B2"]["band_sizes"], (75, 75))
        self.assertEqual(sizes["B5"]["band_sizes"], (30,) * 5)
        self.assertTrue(sizes["T2"]["defined"] and sizes["B5"]["defined"] and sizes["Z"]["defined"])

    def test_outcomes_of_every_arm(self):
        stm = self.build()
        flags = [True] * 150  # nothing wrong: every defined arm holds
        outs = A.system_outcomes(stm, flags)
        self.assertEqual({k: v["outcome"] for k, v in outs.items()},
                         {"T2": HOLDS, "D": UNDEFINED, "L": HOLDS, "B2": HOLDS, "B5": HOLDS, "Z": HOLDS})
        # errors only in the top band: T2 fails, B2 fails, B5 fails, Z fails
        flags = [i < 100 for i in range(150)]
        outs = A.system_outcomes(stm, flags)
        self.assertEqual([outs[k]["outcome"] for k in ("T2", "B2", "B5", "Z")], [FAILS] * 4)

    def test_the_aggregate_rows(self):
        row = A.wilson_row([HOLDS] * 45 + [FAILS] * 5)
        self.assertEqual((row["n_holds"], row["n_fails"], row["n_undefined"], row["n_defined"]), (45, 5, 0, 50))
        self.assertTrue(row["holds"])  # 45 of 50: the bound is above 0.80
        self.assertFalse(A.wilson_row([HOLDS] * 44 + [FAILS] * 6)["holds"])
        few = A.wilson_row([HOLDS] * 15 + [UNDEFINED] * 35)
        self.assertEqual(few["n_defined"], 15)
        self.assertFalse(few["holds"])  # fewer than 16 defined
        self.assertIsNone(A.wilson_row([UNDEFINED] * 3)["wilson_lower"])
        with self.assertRaises(ValueError):
            A.wilson_row(["MAYBE"])

    def test_arm_u_counts_undefined_as_fails(self):
        outs = [HOLDS] * 40 + [UNDEFINED] * 10
        self.assertTrue(A.wilson_row(outs)["holds"])  # 40 of the 40 defined worlds hold
        u = A.undefined_as_fails_row(outs)
        self.assertEqual((u["n_holds"], u["n_fails"], u["n_undefined"], u["n_defined"]), (40, 10, 0, 50))
        self.assertFalse(u["holds"])  # 40 of 50 = 0.8: the bound is below 0.80

    def test_twin_counts(self):
        t2o = [HOLDS, HOLDS, FAILS, UNDEFINED, HOLDS]
        nt2 = [FAILS, HOLDS, HOLDS, HOLDS, UNDEFINED]
        self.assertEqual(A.twin_counts(t2o, nt2), {"n_defined_t2": 4, "n_nt2_holds_on_t2_defined": 2, "n_both_hold": 1})


class TwinTests(unittest.TestCase):
    def test_the_reversal_is_exact_and_strictly_decreasing(self):
        rng = random.Random(900104)
        xs = sorted({rng.uniform(0.5, 1.0) for _ in range(500)} | {0.5, 1.0})
        ys = TW.twin_degrees(xs)
        self.assertEqual(len(set(ys)), len(xs))  # no tie created
        self.assertEqual(ys, sorted(ys, reverse=True))
        from fractions import Fraction

        for x, y in zip(xs, ys):
            self.assertEqual(Fraction(y), 1 - Fraction(x))  # exact

    def test_a_degree_outside_the_range_is_refused(self):
        for bad in (0.49, 1.01, -0.1):
            with self.assertRaises(ValueError):
                TW.twin_degrees([0.7, bad])

    def test_the_twin_fails_where_the_system_holds(self):
        degrees = [0.5 + i / 1000 for i in range(150)]
        bands = A.bands_b(degrees, 3)
        flags = [b != 0 for b in bands]  # wrong only in band 0: the system holds
        self.assertEqual(A.band_outcome(degrees, flags, 3, A.TOLERANCE)["outcome"], HOLDS)
        self.assertEqual(TW.twin_outcome(degrees, flags)["outcome"], FAILS)

    def test_the_twin_holds_where_the_error_is_flat(self):
        degrees = [0.5 + i / 1000 for i in range(150)]
        flags = [i % 4 != 0 for i in range(150)]
        # the same error share (a quarter) in every band, up to rounding: both hold
        self.assertEqual(A.band_outcome(degrees, flags, 3, A.TOLERANCE)["outcome"], HOLDS)
        self.assertEqual(TW.twin_outcome(degrees, flags)["outcome"], HOLDS)

    def test_the_twin_size_record_is_truth_free(self):
        degrees = [0.5 + i / 1000 for i in range(150)]
        self.assertEqual(TW.twin_size_record(degrees)["band_sizes"], (50, 50, 50))
        import inspect

        self.assertNotIn("flags", inspect.signature(TW.twin_size_record).parameters)


class SpearmanTests(unittest.TestCase):
    def test_perfect_and_reversed(self):
        self.assertEqual(A.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertEqual(A.spearman([1, 2, 3, 4], [40, 30, 20, 10]), -1.0)

    def test_average_ranks_with_ties(self):
        self.assertEqual(A.average_ranks([5, 1, 5, 3]), [F(7, 2), F(1), F(7, 2), F(2)])
        self.assertEqual(A.average_ranks([2, 2, 2]), [F(2)] * 3)

    def test_a_value_with_ties_against_a_hand_computation(self):
        # x ranks 1, 2.5, 2.5, 4 ; y ranks 1, 2, 3, 4: mean 2.5; cov = (-1.5)(-1.5)+(0)(-0.5)+(0)(0.5)+(1.5)(1.5) = 4.5
        # vx = 2.25 + 0 + 0 + 2.25 = 4.5 ; vy = 5 ; rho = 4.5 / sqrt(22.5)
        import math

        self.assertAlmostEqual(A.spearman([F(1), F(2), F(2), F(3)], [0.1, 0.2, 0.3, 0.4]), 4.5 / math.sqrt(22.5), places=14)

    def test_exact_fractions_are_ranked_exactly(self):
        # 1/3 and 0.3333333333333333 are different as fractions: the order is exact
        self.assertEqual(A.average_ranks([F(1, 3), F(333333333333333, 10**15)]), [F(2), F(1)])

    def test_undefined_if_a_list_is_constant(self):
        self.assertIsNone(A.spearman([F(1, 2)] * 8, list(range(8))))
        self.assertIsNone(A.spearman(list(range(8)), [0.7] * 8))
        with self.assertRaises(ValueError):
            A.spearman([1], [1])
        with self.assertRaises(ValueError):
            A.spearman([1, 2], [1, 2, 3])

    def test_summary_median_positive_and_undefined(self):
        s = A.spearman_summary([0.5, None, -0.25, 0.75, None, 0.25])
        self.assertEqual((s["n_defined"], s["n_positive"], s["n_undefined"]), (4, 3, 2))
        self.assertEqual(s["median"], 0.375)  # the mean of 0.25 and 0.5
        self.assertEqual(A.spearman_summary([0.1, 0.9, 0.5])["median"], 0.5)
        empty = A.spearman_summary([None, None])
        self.assertEqual((empty["median"], empty["n_defined"], empty["n_undefined"]), (None, 0, 2))


def brute_flat(sizes, wrong, tol=F(1, 20)):
    """P_w by enumerating every placement of `wrong` wrong statements on the n statements (small n only)."""
    import itertools

    n = sum(sizes)
    edges = [sum(sizes[:k]) for k in range(len(sizes) + 1)]
    holds = total = 0
    for chosen in itertools.combinations(range(n), wrong):
        w = [sum(1 for c in chosen if edges[k] <= c < edges[k + 1]) for k in range(len(sizes))]
        errs = [F(w[k], sizes[k]) for k in range(len(sizes))]
        total += 1
        holds += all(errs[k + 1] <= errs[k] + tol for k in range(len(sizes) - 1))
    return F(holds, total)


class FlatProfileTests(unittest.TestCase):
    def test_the_exact_sum_equals_the_enumeration_over_all_placements(self):
        for sizes in ((4, 3, 5), (6, 6, 6), (2, 5, 3), (20, 1, 1)):
            for wrong in range(0, sum(sizes) + 1, 2):
                self.assertEqual(A.flat_profile_probability(sizes, wrong), brute_flat(sizes, wrong), (sizes, wrong))

    def test_two_and_five_bands_and_a_zero_tolerance(self):
        self.assertEqual(A.flat_profile_probability((5, 6), 4), brute_flat((5, 6), 4))
        self.assertEqual(A.flat_profile_probability((3, 2, 3, 2, 3), 5), brute_flat((3, 2, 3, 2, 3), 5))
        self.assertEqual(A.flat_profile_probability((4, 4, 4), 3, F(0)), brute_flat((4, 4, 4), 3, F(0)))

    def test_the_tolerance_is_exact_not_floating(self):
        # 20 per band: one wrong statement in the top band and none below is e = 1/20 against 0: HOLDS exactly (<=)
        p = A.flat_profile_probability((20, 20, 20), 1)
        self.assertEqual(p, F(1))  # every placement of a single wrong statement holds: its band error is 1/20 <= e_below + 1/20
        # two wrong in the top band, none elsewhere: 1/10 > 1/20, FAILS; so P < 1
        self.assertLess(A.flat_profile_probability((20, 20, 20), 2), F(1))

    def test_the_corner_cases(self):
        self.assertEqual(A.flat_profile_probability((20, 20, 20), 0), F(1))
        self.assertEqual(A.flat_profile_probability((20, 20, 20), 60), F(1))  # all wrong: a flat profile of 1
        for bad in ((20,), (0, 5, 5)):
            with self.assertRaises(ValueError):
                A.flat_profile_probability(bad, 1)
        with self.assertRaises(ValueError):
            A.flat_profile_probability((5, 5, 5), 16)

    def test_a_realistic_world_in_reasonable_time_and_the_prereg_rate(self):
        # PREREG 2: bands of 100 with a base error of 0.10 hold in about 0.80 of the worlds
        p = A.flat_profile_probability((100, 100, 100), 30)
        self.assertTrue(0.7 < float(p) < 0.9, float(p))


class PoissonBinomialTests(unittest.TestCase):
    def test_the_distribution_of_equal_probabilities_is_binomial(self):
        from math import comb

        pmf = A.poisson_binomial([F(1, 3)] * 6)
        for k in range(7):
            self.assertEqual(pmf[k], comb(6, k) * F(1, 3) ** k * F(2, 3) ** (6 - k))
        self.assertEqual(sum(pmf), 1)

    def test_unequal_probabilities_and_the_tail(self):
        pmf = A.poisson_binomial([F(1, 2), F(1, 4), F(3, 4)])
        self.assertEqual(sum(pmf), 1)
        self.assertEqual(pmf[0], F(1, 2) * F(3, 4) * F(1, 4))
        self.assertEqual(pmf[3], F(1, 2) * F(1, 4) * F(3, 4))
        self.assertEqual(A.tail_at_least([F(1, 2), F(1, 4), F(3, 4)], 2), pmf[2] + pmf[3])
        self.assertEqual(A.tail_at_least([F(1, 2)], 0), 1)
        self.assertEqual(A.tail_at_least([F(1, 2)], 2), 0)
        self.assertEqual(A.tail_at_least([], 0), 1)
        with self.assertRaises(ValueError):
            A.poisson_binomial([F(3, 2)])

    def test_the_95_percent_quantile_is_the_smallest_q_reaching_the_level(self):
        ps = [F(1, 2)] * 10  # Binomial(10, 1/2): P(X <= 7) = 968/1024 = 0.945, P(X <= 8) = 1013/1024 = 0.989
        self.assertEqual(A.quantile_95(ps), 8)
        self.assertEqual(A.quantile_95([]), 0)
        self.assertEqual(A.quantile_95([F(0)] * 5), 0)
        self.assertEqual(A.quantile_95([F(1)] * 5), 5)
        pmf = A.poisson_binomial([F(1, 3), F(1, 5), F(4, 5), F(1, 2)])
        q = A.quantile_95([F(1, 3), F(1, 5), F(4, 5), F(1, 2)])
        self.assertGreaterEqual(sum(pmf[:q + 1]), F(95, 100))
        self.assertTrue(q == 0 or sum(pmf[:q]) < F(95, 100))
        # exactly 95/100 counts as reaching it
        self.assertEqual(A.quantile_95([F(1, 20)]), 0)  # P(X <= 0) = 19/20

    def test_the_double_of_an_exact_fraction_is_correctly_rounded(self):
        big = F(10 ** 30 + 1, 3 * 10 ** 30)
        self.assertEqual(A.exact_double(big), float(big))
        self.assertEqual(A.exact_double(F(1, 3)), 1 / 3)
        self.assertEqual(A.exact_double(F(3, 4)), 0.75)
        self.assertEqual(repr(A.exact_double(F(75, 2))), "37.5")


if __name__ == "__main__":
    unittest.main()
