"""PREREG_v0.6 section 6.3 ("At n = 100 and a = 0.005") and Appendix A55: the thresholds of the gate, pinned with the tag's own Wilson function
(`truth_gate.stats.wilson_bounds`, Truth_Gate v0.5.1), so that a change of parameters cannot pass silently with old thresholds. No new threshold code is written;
if truth_gate cannot be imported (neither installed, nor TRUTH_GATE_DIR, nor the kapi-oss checkout) these tests fail, they are never skipped."""

from __future__ import annotations

import unittest

from audit.v06.gate import certify  # noqa: F401  (resolves truth_gate: installed, else TRUTH_GATE_DIR, else the kapi-oss checkout)
from truth_gate import stats
import truth_gate

N, A = 100, 0.005  # samples, the per-bound level 0.05 / (2 * 5)


class ThresholdTests(unittest.TestCase):
    def test_the_tool_is_truth_gate_0_5_1(self):
        self.assertEqual(truth_gate.__version__, "0.5.1")

    def test_the_per_bound_level_is_alpha_over_two_m_with_m_5(self):
        self.assertEqual(stats.bonferroni_a(0.05, 5), A)
        self.assertAlmostEqual(stats.z_value(A), 2.5758, places=4)

    def test_plus_avoids_weak_from_70_holds_on_not_from_69(self):
        self.assertLess(stats.wilson_bounds(69, N, A)[1], 0.80)  # upper(69) about 0.7941
        self.assertLessEqual(0.80, stats.wilson_bounds(70, N, A)[1])  # upper(70) about 0.8025
        self.assertAlmostEqual(stats.wilson_bounds(69, N, A)[1], 0.7941, delta=5e-4)
        self.assertAlmostEqual(stats.wilson_bounds(70, N, A)[1], 0.8025, delta=5e-4)

    def test_a_stream_must_have_at_most_10_holds(self):
        self.assertLessEqual(stats.wilson_bounds(10, N, A)[0], 0.05)  # lower(10) about 0.0460
        self.assertLess(0.05, stats.wilson_bounds(11, N, A)[0])  # lower(11) about 0.0525
        self.assertAlmostEqual(stats.wilson_bounds(10, N, A)[0], 0.0460, delta=5e-4)
        self.assertAlmostEqual(stats.wilson_bounds(11, N, A)[0], 0.0525, delta=5e-4)

    def test_the_other_parameters_do_not_give_the_same_thresholds(self):
        # a change of the sample size or of the level moves the thresholds, so the pinned numbers above would fail
        self.assertNotEqual(round(stats.wilson_bounds(70, N, 0.025)[1], 4), round(stats.wilson_bounds(70, N, A)[1], 4))
        self.assertGreater(stats.wilson_bounds(10, N, 0.025)[0], stats.wilson_bounds(10, N, A)[0])  # a laxer level raises the lower bound

    def test_the_binding_limit_is_10_not_the_separation_from_plus(self):
        plus_lower = stats.wilson_bounds(100, N, A)[0]
        self.assertAlmostEqual(plus_lower, 0.9378, delta=5e-4)
        self.assertLess(stats.wilson_bounds(87, N, A)[1], plus_lower)  # SL holds for a stream with at most 87 HOLDS
        self.assertGreaterEqual(stats.wilson_bounds(88, N, A)[1], plus_lower)


if __name__ == "__main__":
    unittest.main()
