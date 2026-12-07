"""PREREG_v0.6 section 6.3 ("How the streams are paired", "What the control guarantees") and Appendix A53: the declarations of the gate study and its streams as
Truth_Gate builds them (`make_sample`, `build_plan`), on fixture structures (`G.real_structures` is replaced by a fixture; no real world is built here)."""

from __future__ import annotations

import unittest
from fractions import Fraction
from unittest import mock

import numpy as np

from audit.v06.gate import certify  # noqa: F401  (resolves truth_gate and imports every gate module)
from audit.v06.gate import common as G
from audit.v06.gate import h1_study
from tests.test_v06_gate_common import fixture_structures, pattern_labels, sample_of
from truth_gate import checks
from truth_gate.sampling import stream_rng

S = fixture_structures()
STUDY = h1_study.STUDY
SEED = 20261105


def fixture_streams():
    """The study's own world functions on the fixture structures (`G.real_structures` patched for the duration of the context)."""
    return mock.patch.object(G, "real_structures", return_value=S)


class DeclarationTests(unittest.TestCase):
    def test_the_study_declares_h1_three_worlds_one_control_and_the_budget_of_the_prereg(self):
        self.assertEqual([c.id for c in STUDY.criteria], ["H1"])
        self.assertIs(STUDY.criteria[0].fn, G.judge_h1)
        self.assertEqual(sorted(STUDY.worlds), ["minus", "null", "plus"])
        self.assertEqual((STUDY.worlds["minus"].derived_from, STUDY.worlds["plus"].derived_from, STUDY.worlds["null"].derived_from), ("plus", None, None))
        self.assertIn("scores", STUDY.worlds["minus"].change)  # the declared change: the score key
        self.assertEqual([(c.id, c.criteria, c.world is None) for c in STUDY.controls], [("two_components_reversed", ["H1"], True)])
        self.assertEqual((STUDY.budget.samples, STUDY.budget.base_seed), (100, 20261105))
        self.assertEqual((STUDY.targets.power, STUDY.targets.size), (0.80, 0.05))
        self.assertEqual((STUDY.premises, STUDY.relational, STUDY.deterministic, STUDY.allow_paths), ([], [], False, []))

    def test_the_plan_has_no_one_component_reversed_and_no_probe_of_the_study(self):
        names = [sd.name for sd in checks.build_plan(STUDY)]
        self.assertEqual(names, ["world:plus", "world:minus", "world:null", "control:two_components_reversed", "probe:noise", "probe:zeros"])
        self.assertFalse(any("one_component_reversed" in n for n in names))  # the outside branch is not declared to Truth_Gate
        self.assertEqual(checks.count_comparisons(STUDY), 5)  # K2 separation, the one control, noise, zeros, the null world

    def test_the_study_file_declares_no_probe_and_no_outside_branch(self):
        with open(h1_study.__file__, encoding="utf-8") as fh:
            text = fh.read()
        self.assertNotIn("Control(\"one_component_reversed\"", text)
        self.assertNotIn("noise_probe", text)
        self.assertNotIn("zeros_probe", text)


class StreamTests(unittest.TestCase):
    def setUp(self):
        self.patch = fixture_streams()
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.plan = {sd.name: sd for sd in checks.build_plan(STUDY)}

    def plus_sample(self, i):
        return checks.Sample(STUDY.worlds["plus"].generate(stream_rng(SEED, "world:plus", i)), None)

    def make(self, name, i, plus):
        return checks.make_sample(STUDY, self.plan[name], i, plus)

    def test_every_stream_returns_the_five_keys_in_order_with_their_types(self):
        for i in range(2):
            plus = self.plus_sample(i)
            for name in self.plan:
                sample = plus if name == "world:plus" else self.make(name, i, plus)
                self.assertIsNone(sample.error, name)
                self.assertEqual(list(sample.data), list(G.KEYS), name)  # the order Truth_Gate's noise probe walks in
                if not name.startswith("probe:"):
                    for key, dtype in G.DTYPES.items():
                        self.assertEqual(sample.data[key].dtype, dtype, (name, key))
                        self.assertEqual(sample.data[key].shape, (S.size,), (name, key))
                else:
                    self.assertEqual({str(a.dtype) for a in sample.data.values()}, {"float64"})  # the probes replace every numeric array

    def test_minus_is_the_plus_procedure_with_its_own_generator_with_only_the_scores_reversed(self):
        for i in range(3):
            plus = self.plus_sample(i)
            minus = self.make("world:minus", i, plus).data
            twin = G.plus_sample(S, stream_rng(SEED, "world:minus", i))  # the plus procedure, the minus stream's generator
            for key in ("label", "world", "fold", "component"):
                self.assertTrue(np.array_equal(minus[key], twin[key]), key)
            self.assertTrue(np.array_equal(minus["score"], 1.0 - twin["score"]))
            self.assertTrue(np.array_equal(minus["score"], 1.0 - S.score))

    def test_minus_sample_i_is_not_a_copy_of_plus_sample_i(self):
        differing = 0
        for i in range(3):
            plus = self.plus_sample(i)
            minus = self.make("world:minus", i, plus).data
            differing += int(not np.array_equal(minus["label"], plus.data["label"]))
        self.assertEqual(differing, 3)  # a copy with reversed scores would share the labels

    def test_the_identical_minus_pairing_uses_the_plus_generator_for_index_zero(self):
        paired = STUDY.worlds["minus"].generate(stream_rng(SEED, "world:plus", 0))
        plus = self.plus_sample(0).data
        for key in ("label", "world", "fold", "component"):
            self.assertTrue(np.array_equal(paired[key], plus[key]), key)  # the same generator, the same draws
        self.assertTrue(np.array_equal(paired["score"], 1.0 - plus["score"]))  # only the scores differ: the declared change
        self.assertEqual([k for k in G.KEYS if not np.array_equal(paired[k], plus[k])], ["score"])

    def test_minus_is_a_pure_function_of_its_generator(self):
        first = STUDY.worlds["minus"].generate(stream_rng(SEED, "world:minus", 4))
        STUDY.worlds["plus"].generate(stream_rng(SEED, "world:plus", 4))  # other draws in between change nothing: no hidden state
        STUDY.worlds["minus"].generate(stream_rng(SEED, "world:minus", 5))
        second = STUDY.worlds["minus"].generate(stream_rng(SEED, "world:minus", 4))
        for key in G.KEYS:
            self.assertTrue(np.array_equal(first[key], second[key]), key)

    def test_the_control_is_the_plus_sample_with_or_and_d_reversed_and_changes_nothing_else(self):
        plus = self.plus_sample(1)
        original = {k: v.copy() for k, v in plus.data.items()}
        control = self.make("control:two_components_reversed", 1, plus).data
        for key in G.KEYS:
            self.assertTrue(np.array_equal(plus.data[key], original[key]), key)  # the plus sample is not touched
        oc = plus.data["component"] == 0
        self.assertTrue(np.array_equal(control["score"][oc], plus.data["score"][oc]))
        self.assertTrue(np.array_equal(control["score"][~oc], 1.0 - plus.data["score"][~oc]))
        for key in ("label", "world", "fold", "component"):
            self.assertTrue(np.array_equal(control[key], plus.data[key]), key)

    def test_null_is_a_world_of_its_own_generator(self):
        null = self.make("world:null", 2, self.plus_sample(2)).data
        twin = G.null_sample(S, stream_rng(SEED, "world:null", 2))
        for key in G.KEYS:
            self.assertTrue(np.array_equal(null[key], twin[key]), key)


class ControlScenarioTests(unittest.TestCase):
    """The control is not a mathematical check that must fail: its macro is (A_OC + (1 - A_OR) + (1 - A_D)) / 3, K4 decides (PREREG 6.3)."""

    def test_in_a_balanced_scenario_the_control_does_not_reject_h1(self):
        data = sample_of(S, pattern_labels(S, {0: (0, 1, 0, 1), 1: (0, 1, 0, 1), 2: (0, 1, 0, 1)}))  # every component AUC 3/4
        control = G.two_components_reversed(data, None)
        self.assertEqual(G._world_values(data), [Fraction(3, 4)] * 30)
        self.assertEqual(G._world_values(control), [Fraction(5, 12)] * 30)  # (3/4 + 1/4 + 1/4) / 3
        self.assertIs(G.judge_h1(data), True)
        self.assertIs(G.judge_h1(control), False)

    def test_in_an_oc_dominant_scenario_the_control_can_reject_h1_as_well(self):
        # OC AUC 1 (correct at the two highest scores); OR and D AUC 1/2 (correct at 0.2 and 0.9): plus macro 2/3; reversed OR and D keep AUC 1/2
        data = sample_of(S, pattern_labels(S, {0: (0, 0, 1, 1), 1: (1, 0, 0, 1), 2: (1, 0, 0, 1)}))
        control = G.two_components_reversed(data, None)
        self.assertEqual(G._world_values(data), [Fraction(2, 3)] * 30)
        self.assertEqual(G._world_values(control), [Fraction(2, 3)] * 30)  # (1 + 1/2 + 1/2) / 3
        self.assertIs(G.judge_h1(data), True)
        self.assertIs(G.judge_h1(control), True)  # the control HOLDS: it does not fail by construction; Truth_Gate's K4 decides

    def test_the_outside_branch_with_the_oc_scores_reversed_still_rejects_h1(self):
        data = sample_of(S, pattern_labels(S, {0: (0, 1, 0, 1), 1: (0, 1, 0, 1), 2: (0, 1, 0, 1)}))
        outside = G.one_component_reversed(data)
        self.assertEqual(G._world_values(outside), [Fraction(7, 12)] * 30)  # (1/4 + 3/4 + 3/4) / 3 = 0.5833
        self.assertIs(G.judge_h1(outside), True)


if __name__ == "__main__":
    unittest.main()
