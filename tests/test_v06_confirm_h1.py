"""A22 (PREREG_v0.6 section 3.2, A.8 T2 and T3): H1's t-test with the exact zero-variance convention, against hand-computed
values, tabulated critical values and the closed forms of the Student distribution for 1, 2 and 3 degrees of freedom."""

import math
import unittest
from fractions import Fraction as Fr
from unittest import mock

from audit.v06.confirm import h1 as H1
from audit.v06.ttest import t_cdf, t_crit_95

# tabulated one-sided 95% critical values of Student's t (standard tables, six decimals)
CRIT_TABLE = {1: 6.313752, 2: 2.919986, 3: 2.353363, 4: 2.131847, 5: 2.015048, 10: 1.812461, 29: 1.699127, 30: 1.697261}
# tabulated upper-tail probabilities at tabulated quantiles, df = 29
QUANTILES_29 = {0.05: 1.699127, 0.025: 2.045230, 0.01: 2.462021, 0.005: 2.756386}


def h1(values, **kw):
    """H1's test with the pinned threshold at df = 29 and the library's critical value for the small hand-built samples."""
    values = list(values)
    if "crit" not in kw and len(values) != 30:
        kw["crit"] = t_crit_95(len(values) - 1)
    return H1.h1_test(values, **kw)


def upper_tail_closed_form(t: float, df: int) -> float:
    """P(T >= t), the exact closed forms for df = 1, 2, 3."""
    if df == 1:
        return 0.5 - math.atan(t) / math.pi
    if df == 2:
        return 0.5 - t / (2.0 * math.sqrt(2.0 + t * t))
    if df == 3:
        u = t / math.sqrt(3.0)
        return 0.5 - (u / (1.0 + u * u) + math.atan(u)) / math.pi
    raise ValueError(df)


class DistributionReferenceTests(unittest.TestCase):
    def test_critical_values_against_the_table(self):
        for df, expected in CRIT_TABLE.items():
            self.assertAlmostEqual(t_crit_95(df), expected, delta=1.5e-6, msg=f"df {df}")
        self.assertAlmostEqual(t_crit_95(29), 1.69913, places=5)  # PREREG section 3.2

    def test_upper_tail_at_the_tabulated_quantiles(self):
        for p, q in QUANTILES_29.items():
            self.assertAlmostEqual(t_cdf(-q, 29), p, delta=2e-6, msg=f"p {p}")
            self.assertAlmostEqual(1 - t_cdf(q, 29), p, delta=2e-6)

    def test_upper_tail_against_the_closed_forms(self):
        for df in (1, 2, 3):
            for t in (0.0, 0.25, 0.7746, 1.0, 2.0, 5.196152, 12.124356, 40.0):
                self.assertAlmostEqual(t_cdf(-t, df), upper_tail_closed_form(t, df), delta=1e-11, msg=f"df {df} t {t}")


class PinnedThresholdTests(unittest.TestCase):
    def test_the_constant_is_the_binary64_number_of_the_text(self):
        self.assertEqual(H1.T_CRIT_29, float.fromhex("0x1.b2f9fd22b609ap+0"))
        self.assertEqual(H1.T_CRIT_29.as_integer_ratio(), (3826093921775693, 2251799813685248))
        self.assertEqual(repr(H1.T_CRIT_29), "1.6991270265334948")

    def test_it_equals_the_library_value_and_the_table(self):
        self.assertEqual(H1.T_CRIT_29, t_crit_95(29))
        self.assertAlmostEqual(H1.T_CRIT_29, 1.699127, delta=1e-6)
        self.assertEqual(H1.critical_value(29), H1.T_CRIT_29)
        self.assertEqual(H1.PINNED_CRIT, {29: H1.T_CRIT_29})

    def test_the_decision_at_thirty_worlds_uses_the_pinned_number_without_the_library(self):
        from unittest import mock

        import audit.v06.ttest as T

        values = [Fr(1, 2) + Fr(1, 100)] * 15 + [Fr(1, 2) + Fr(3, 100)] * 15
        with mock.patch.object(T, "t_crit_95", side_effect=AssertionError("a threshold was generated at run time")):
            self.assertEqual(H1.h1_test(values).crit, H1.T_CRIT_29)

    def test_other_degrees_of_freedom_have_no_pinned_value(self):
        with self.assertRaises(ValueError):
            H1.h1_test([Fr(3, 5), Fr(3, 5), Fr(7, 10), Fr(7, 10)])
        with self.assertRaises(ValueError):
            H1.critical_value(3)
        self.assertEqual(H1.statistic([Fr(3, 5), Fr(3, 5), Fr(7, 10), Fr(7, 10)]).df, 3)  # the statistic itself needs no threshold

    def test_the_exact_rational_of_the_pinned_number(self):
        # N = 30 values whose t^2 is exactly the square of the pinned rational: reject (equality); a hair below: no rejection
        crit = Fr(H1.T_CRIT_29)
        d = Fr(1, 100)
        n = 30
        # 15 values at 1/2 + d + a and 15 at 1/2 + d - a: variance = 30 a^2 / 29, t^2 = n d^2 / variance = 29 d^2 / a^2 -> a^2 = 29 d^2 / crit^2
        a2 = 29 * d * d / (crit * crit)
        # a is irrational in general; scale the values instead: choose a rational a close to sqrt(a2) and test both sides
        a_hi = Fr(math.isqrt(int(a2 * 10 ** 40)) + 1, 10 ** 20)  # a bit too wide: t below the threshold
        a_lo = Fr(math.isqrt(int(a2 * 10 ** 40)) - 1, 10 ** 20)  # a bit too narrow: t above the threshold
        wide = [Fr(1, 2) + d + a_hi] * 15 + [Fr(1, 2) + d - a_hi] * 15
        narrow = [Fr(1, 2) + d + a_lo] * 15 + [Fr(1, 2) + d - a_lo] * 15
        self.assertFalse(H1.h1_test(wide).reject)
        self.assertTrue(H1.h1_test(narrow).reject)
        self.assertEqual(H1.h1_test(narrow).crit, H1.T_CRIT_29)
        self.assertEqual(n, 30)


class StatisticTests(unittest.TestCase):
    def test_a_rejected_sample_by_hand(self):
        # four worlds at 0.60, 0.60, 0.70, 0.70: mean 13/20, deviations +-1/20, variance (4/400)/3 = 1/300,
        # t^2 = 4 (3/20)^2 / (1/300) = 27, t = sqrt(27) = 5.196152, df 3 (critical value 2.353363)
        r = h1([Fr(3, 5), Fr(3, 5), Fr(7, 10), Fr(7, 10)])
        self.assertEqual((r.n, r.df, r.mean, r.variance), (4, 3, Fr(13, 20), Fr(1, 300)))
        self.assertAlmostEqual(r.t, math.sqrt(27.0), places=12)
        self.assertTrue(r.reject)
        self.assertFalse(r.degenerate)
        self.assertAlmostEqual(r.crit, 2.353363, delta=1e-6)
        self.assertAlmostEqual(r.p, upper_tail_closed_form(math.sqrt(27.0), 3), delta=1e-11)
        self.assertTrue(0.005 < r.p < 0.01)  # between t_{.995,3} = 5.841 and t_{.99,3} = 4.541

    def test_a_non_rejected_sample_by_hand(self):
        # 0.51, 0.49, 0.52, 0.50: mean 0.505, squared deviations 1/40000 ... sum 1/2000, variance 1/6000, t^2 = 0.6
        r = h1([Fr(51, 100), Fr(49, 100), Fr(52, 100), Fr(50, 100)])
        self.assertEqual((r.mean, r.variance), (Fr(101, 200), Fr(1, 6000)))
        self.assertAlmostEqual(r.t, math.sqrt(0.6), places=12)
        self.assertFalse(r.reject)
        self.assertAlmostEqual(r.p, upper_tail_closed_form(math.sqrt(0.6), 3), delta=1e-11)
        self.assertTrue(0.20 < r.p < 0.25)

    def test_the_mirror_sample_has_the_negative_statistic(self):
        up = h1([Fr(51, 100), Fr(49, 100), Fr(52, 100), Fr(50, 100)])
        down = h1([1 - v for v in (Fr(51, 100), Fr(49, 100), Fr(52, 100), Fr(50, 100))])
        self.assertEqual(down.t, -up.t)
        self.assertAlmostEqual(down.p, 1 - up.p, delta=1e-12)
        self.assertFalse(down.reject)

    def test_zero_variance_three_cases_on_thirty_worlds(self):
        above = h1([Fr(11, 20)] * 30)
        self.assertEqual((above.t, above.p, above.reject, above.degenerate), (math.inf, 0.0, True, True))
        below = h1([Fr(9, 20)] * 30)
        self.assertEqual((below.t, below.p, below.reject, below.degenerate), (-math.inf, 1.0, False, True))
        at = h1([Fr(1, 2)] * 30)
        self.assertEqual((at.t, at.p, at.reject, at.degenerate), (0.0, 0.5, False, True))
        self.assertEqual(above.df, 29)

    def test_zero_variance_is_decided_exactly_not_by_a_float_tolerance(self):
        tiny = Fr(1, 10 ** 40)
        values = [Fr(11, 20)] * 29 + [Fr(11, 20) + tiny]
        self.assertEqual(float(values[-1]), float(values[0]))  # equal as doubles, different as fractions
        r = h1(values)
        self.assertFalse(r.degenerate)
        self.assertGreater(r.variance, 0)
        self.assertTrue(math.isfinite(r.t))
        self.assertTrue(r.reject)

    def test_t_exactly_at_the_critical_value_rejects(self):
        # [3/4, 11/20, 11/20, 11/20]: mean 3/5, variance 1/100 exactly, t = 2 * (1/10) / (1/10) = 2 exactly
        values = [Fr(3, 4), Fr(11, 20), Fr(11, 20), Fr(11, 20)]
        at = h1(values, crit=2.0)
        self.assertEqual((at.mean, at.variance, at.t), (Fr(3, 5), Fr(1, 100), 2.0))
        self.assertTrue(at.reject)  # t >= crit with equality
        self.assertFalse(h1(values, crit=math.nextafter(2.0, 3.0)).reject)  # one unit in the last place above
        self.assertTrue(h1(values, crit=math.nextafter(2.0, 0.0)).reject)

    def test_the_comparison_is_exact_even_where_the_float_t_would_round_to_the_critical_value(self):
        # t^2 = 4 (1 + 2^-100)-ish: the double t is 2.0 either way, yet the exact t is above or below 2
        base = [Fr(3, 4), Fr(11, 20), Fr(11, 20), Fr(11, 20)]
        eps = Fr(1, 2 ** 100)
        shrunk = [Fr(3, 5) + (v - Fr(3, 5)) * (1 - eps) for v in base]  # same mean, deviations scaled down: t grows slightly
        self.assertEqual(h1(shrunk, crit=2.0).t, 2.0)  # the double cannot tell
        self.assertTrue(h1(shrunk, crit=2.0).reject)  # exactly above
        grown = [Fr(3, 5) + (v - Fr(3, 5)) * (1 + eps) for v in base]
        self.assertEqual(h1(grown, crit=2.0).t, 2.0)
        self.assertFalse(h1(grown, crit=2.0).reject)  # exactly below, although its double is also 2.0

    def test_the_p_value_comes_from_the_unrounded_t(self):
        r = h1([Fr(3, 5), Fr(3, 5), Fr(7, 10), Fr(7, 10)])
        self.assertEqual(r.p, t_cdf(-r.t, 3))
        rounded = round(r.t, 2)
        self.assertNotEqual(t_cdf(-rounded, 3), r.p)

    def test_the_real_critical_value_decides_at_thirty_worlds(self):
        # N = 30, df 29: t = 1.7 rejects and t = 1.69 does not (t_crit = 1.699127); worlds 0.5 + d +- s with sample SD s chosen so
        # that t^2 = N d^2 / s^2 hits the target exactly: s^2 = N d^2 / t^2
        def sample(t2):
            d = Fr(1, 100)
            s2 = 30 * d * d / t2
            # 30 values: 15 at mean + a and 15 at mean - a, variance = 30 a^2 / 29  -> a^2 = 29 s2 / 30 (a rational square needed)
            a = Fr(math.isqrt(int(29 * s2 / 30 * 10 ** 12)), 10 ** 6)
            return [Fr(1, 2) + d + a] * 15 + [Fr(1, 2) + d - a] * 15

        high = h1(sample(Fr(17, 10) ** 2))
        low = h1(sample(Fr(169, 100) ** 2))
        self.assertAlmostEqual(high.t, 1.7, delta=1e-3)
        self.assertAlmostEqual(low.t, 1.69, delta=1e-3)
        self.assertTrue(high.reject)
        self.assertFalse(low.reject)

    def test_inputs_must_be_exact(self):
        for bad in ([0.6, 0.7], [Fr(1, 2), 0.7], [True, Fr(1, 2)], ["1/2", "2/3"]):
            with self.assertRaises(TypeError):
                h1(bad)
        for short in ([], [Fr(1, 2)]):
            with self.assertRaises(ValueError):
                h1(short)
        self.assertEqual(H1.statistic([1, 1, 1]).mean, 1)  # integers are exact too

    def test_p_very_near_t_zero(self):
        # the sample of K4's finding (t about 9e-6, df 29): P(T >= t) = 1/2 - f(0) t + O(t^3), f(0) = Gamma(15) / (sqrt(29 pi) Gamma(14.5))
        d, a = Fr(167, 10 ** 9), Fr(1, 10)
        r = h1([Fr(1, 2) + d + a] * 15 + [Fr(1, 2) + d - a] * 15)
        self.assertTrue(8e-6 < r.t < 1e-5, r.t)
        density = math.exp(math.lgamma(15.0) - math.lgamma(14.5)) / math.sqrt(29 * math.pi)
        self.assertAlmostEqual(r.p, 0.5 - density * r.t, delta=1e-14)
        mirrored = h1([Fr(1, 2) - d + a] * 15 + [Fr(1, 2) - d - a] * 15)
        self.assertAlmostEqual(mirrored.p, 0.5 + density * r.t, delta=1e-14)

    def test_the_old_float_function_is_not_used(self):
        import ast
        import inspect

        names = set()
        for node in ast.walk(ast.parse(inspect.getsource(H1))):
            if isinstance(node, ast.Name):
                names.add(node.id)
            elif isinstance(node, ast.Attribute):
                names.add(node.attr)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                names.update(a.name.split(".")[-1] for a in node.names)
        self.assertFalse({"t_test_one_sided", "t_stat", "t_crit_95"} & names)  # no threshold is generated at run time
        self.assertIn("t_cdf", names)


if __name__ == "__main__":
    unittest.main()
