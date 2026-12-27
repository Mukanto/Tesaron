"""Deliberately broken verdict code (task test 7), made by patching inside the tests only.

For every variant each named test is first run unchanged (it must pass) and then with the patch: it must FAIL by an
assertion, not stop with another error."""

from __future__ import annotations

import unittest
from dataclasses import replace
from unittest import mock

from evaluation import critical, verdict
from tests import helpers

S = "tests.test_ev3_statistic.ExactDecision."
D = "tests.test_ev3_decide.Table."
R = "tests.test_ev3_ratio.Guard."
ORIGINAL_TEST, ORIGINAL_DECIDE = verdict.test, verdict.decide


# ------------------------------------------------------------------------------------------------ the variants
def two_sided(values, alpha):
    found = ORIGINAL_TEST(values, alpha)
    limit = critical.critical_value({0.05: 0.025}[alpha], found.n - 1)
    rejected = found.variance != 0 and found.n * found.mean ** 2 >= limit ** 2 * found.variance
    return replace(found, passed=rejected)


def df_equals_n(n):
    return n


def population_variance(spread, n, common):
    return ORIGINAL_VARIANCE(spread, n, common) * (n - 1) / n


def k_enters_the_main_verdict(c2, c4, k):
    found = ORIGINAL_DECIDE(c2, c4, k)
    return replace(found, main=found.main and found.k_supported)


def either_is_enough(c2, c4):
    return c2.passed or c4.passed


def zero_variance_passes(mean, variance, n, crit):
    return mean > 0 and n * mean * mean >= crit * crit * variance


def strict_inequality(mean, variance, n, crit):
    return variance != 0 and mean > 0 and n * mean * mean > crit * crit * variance


def no_guard(x, y, alpha):
    return None


def p_decides(values, alpha):
    found = ORIGINAL_TEST(values, alpha)
    return replace(found, passed=found.variance != 0 and found.p <= alpha)


def undefined_counted_as_zero(values):
    return [0 if v is None else v for v in values]


def dropped_not_reported(texts, n, dropped):
    return f"Uygun çift sayısı: {n}."


ORIGINAL_VARIANCE = verdict._variance
VARIANTS = (  # name, {attribute of verdict: replacement}, named tests
    ("two-sided test", {"test": two_sided},
     (S + "test_one_sided_level", S + "test_a_negative_mean_never_passes")),
    ("df = n", {"_df": df_equals_n}, (S + "test_degrees_of_freedom_are_n_minus_one",)),
    ("population variance", {"_variance": population_variance}, (S + "test_the_variance_is_the_sample_variance",)),
    ("K's two levels exchanged", {"K_ALPHA_IF_MAIN": 0.01, "K_ALPHA_ALONE": 0.05},
     (D + "test_every_combination", D + "test_the_k_levels_at_the_boundary")),
    ("K enters the main verdict", {"decide": k_enters_the_main_verdict}, (D + "test_every_combination",)),
    ("or in place of and", {"_main_holds": either_is_enough}, (D + "test_every_combination",)),
    ("zero variance passes", {"_passes": zero_variance_passes}, (S + "test_zero_variance_never_passes",)),
    ("strict inequality", {"_passes": strict_inequality}, (S + "test_t_equal_to_the_critical_value_passes",)),
    ("ratio bound without its guard", {"_guard": no_guard},
     (R + "test_a_negative_y_with_spread", R + "test_the_task_example",
      R + "test_a_constant_difference_opens_a_hole")),
    ("p used for the decision", {"test": p_decides}, (S + "test_the_decision_does_not_use_p",)),
    ("dropped pairs not reported", {"_pairs_line": dropped_not_reported},
     ("tests.test_ev3_report.Numbers.test_the_dropped_pairs_are_reported",)),
    ("undefined AUCs counted as zero", {"_defined": undefined_counted_as_zero},
     ("tests.test_ev3_report.Aucs.test_undefined_pairs_are_left_out_of_the_mean",
      "tests.test_ev3_report.Aucs.test_no_defined_pair")),
)


def run(test_id: str) -> unittest.TestResult:
    """The named test with the sample sizes of the normal suite (also when the full set is running)."""
    result = unittest.TestResult()
    with mock.patch.object(helpers, "FULL", False):
        unittest.defaultTestLoader.loadTestsFromName(test_id).run(result)
    return result


class BrokenVerdict(unittest.TestCase):
    def test_every_broken_variant_is_caught_by_its_named_test(self):
        self.assertEqual(len(VARIANTS), 12)
        passing = set()
        for name, patches, tests in VARIANTS:
            for test_id in tests:
                with self.subTest(variant=name, test=test_id):
                    if test_id not in passing:
                        clean = run(test_id)
                        self.assertEqual((clean.testsRun, clean.failures, clean.errors), (1, [], []))
                        passing.add(test_id)
                    with mock.patch.multiple(verdict, **patches):
                        broken = run(test_id)
                    self.assertEqual(broken.testsRun, 1)
                    self.assertEqual([e[1][-800:] for e in broken.errors], [], "the variant crashed the test")
                    self.assertTrue(broken.failures, f"variant '{name}' was not caught")


if __name__ == "__main__":
    unittest.main()
