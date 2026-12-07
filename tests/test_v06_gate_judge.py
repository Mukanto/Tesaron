"""PREREG_v0.6 section 6.3, D3 and Appendix A52: the gate's judge `judge_h1`. HOLDS (True) iff H1 is rejected on the sample's 30-world experiment; a malformed sample is
False; an unexpected exception is never turned into False (Truth_Gate records it as a hard UNDEFINED); the result is a bool on every path. Synthetic fixtures only.
The Truth_Gate used is the one the driver resolves (the installed package, else TRUTH_GATE_DIR, else the kapi-oss checkout); if it cannot be imported these tests fail."""

from __future__ import annotations

import unittest
from fractions import Fraction
from unittest import mock

import numpy as np

from audit.v06.gate import certify  # noqa: F401  (resolves truth_gate and imports every gate module)
from audit.v06.gate import common as G
from tests.test_v06_gate_common import fixture_structures, pattern_labels, sample_of
from truth_gate import checks, probes
from truth_gate.study import Criterion

S = fixture_structures()  # 30 worlds, four folds, OC/OR/D, four claims each with the scores 0.2, 0.3, 0.5, 0.9
GOOD_PATTERN = {0: (0, 1, 0, 1), 1: (0, 1, 0, 1), 2: (0, 1, 0, 1)}  # correct at 0.3 and 0.9: each component AUC 3/4, the fold macro 3/4
BAD_PATTERN = {0: (1, 0, 1, 0), 1: (1, 0, 1, 0), 2: (1, 0, 1, 0)}  # correct at 0.2 and 0.5: each component AUC 1/4


def good() -> dict:
    return sample_of(S, pattern_labels(S, GOOD_PATTERN))


def bad() -> dict:
    return sample_of(S, pattern_labels(S, BAD_PATTERN))


def without(data: dict, drop) -> dict:
    """The sample without the rows where the boolean array `drop` is True (every array)."""
    keep = ~drop
    return {k: v[keep] for k, v in data.items()}


class JudgeDecisionTests(unittest.TestCase):
    def test_h1_rejected_gives_true_and_not_rejected_gives_false(self):
        self.assertIs(G.judge_h1(good()), True)
        self.assertIs(G.judge_h1(bad()), False)
        self.assertEqual(G._world_values(good()), [Fraction(3, 4)] * 30)  # by hand: AUC 3/4 in every component, macro 3/4
        self.assertEqual(G._world_values(bad()), [Fraction(1, 4)] * 30)

    def test_a_non_degenerate_experiment_is_decided_by_h1_test(self):
        # worlds 0..28 have the macro 3/4, world 29 has 1/4: mean 0.7167, variance > 0, t large: rejected
        labels = pattern_labels(S, GOOD_PATTERN)
        last = S.world == 29
        labels[last] = pattern_labels(S, BAD_PATTERN)[last]
        data = sample_of(S, labels)
        values = G._world_values(data)
        self.assertEqual(values[:29], [Fraction(3, 4)] * 29)
        self.assertEqual(values[29], Fraction(1, 4))
        self.assertIs(G.judge_h1(data), True)
        # fifteen worlds at 3/4 and fifteen at 1/4: the mean is exactly 1/2, not above it: not rejected
        labels = pattern_labels(S, GOOD_PATTERN)
        half = S.world >= 15
        labels[half] = pattern_labels(S, BAD_PATTERN)[half]
        data = sample_of(S, labels)
        self.assertEqual(sum(G._world_values(data)) / 30, Fraction(1, 2))
        self.assertIs(G.judge_h1(data), False)

    def test_the_result_is_a_plain_bool_on_every_fixture_path(self):
        results = [G.judge_h1(good()), G.judge_h1(bad()), G.judge_h1(None), G.judge_h1({}), G.judge_h1({"score": np.zeros(3)})]
        rng = np.random.default_rng(0)
        results += [G.judge_h1(G.plus_sample(S, np.random.default_rng(i))) for i in range(3)]
        results += [G.judge_h1(G.null_sample(S, np.random.default_rng(i))) for i in range(3)]
        results += [G.judge_h1(G.minus_sample(S, np.random.default_rng(i))) for i in range(3)]
        results += [G.judge_h1(probes.noise_probe(good(), rng)), G.judge_h1(probes.zeros_probe(good()))]
        for r in results:
            self.assertIs(type(r), bool)

    def test_the_order_of_the_keys_and_of_the_rows_is_not_examined(self):
        data = good()
        self.assertIs(G.judge_h1({k: data[k] for k in reversed(G.KEYS)}), True)  # D3 point 1 is a set and a type condition; the order belongs to the generators
        perm = np.random.default_rng(4).permutation(S.size)
        self.assertIs(G.judge_h1({k: v[perm] for k, v in data.items()}), True)
        data = bad()
        self.assertIs(G.judge_h1({k: v[perm] for k, v in data.items()}), False)

    def test_the_judge_works_through_values_then_h1_test_in_that_order(self):
        manager = mock.Mock()
        with mock.patch.object(G.VALUES, "component_aucs", wraps=G.VALUES.component_aucs) as aucs, \
                mock.patch.object(G.VALUES, "fold_macro", wraps=G.VALUES.fold_macro) as macro, \
                mock.patch.object(G.VALUES, "world_value", wraps=G.VALUES.world_value) as world, \
                mock.patch.object(G.H1, "h1_test", wraps=G.H1.h1_test) as test:
            manager.attach_mock(aucs, "aucs")
            manager.attach_mock(macro, "macro")
            manager.attach_mock(world, "world")
            manager.attach_mock(test, "test")
            self.assertIs(G.judge_h1(good()), True)
        self.assertEqual((aucs.call_count, macro.call_count, world.call_count, test.call_count), (120, 120, 30, 1))
        self.assertEqual(manager.mock_calls[-1][0], "test")  # h1_test is the last step
        (values,), _ = test.call_args
        self.assertEqual(list(values), [Fraction(3, 4)] * 30)

    def test_a_malformed_sample_reaches_neither_values_nor_h1_test(self):
        data = good()
        data["score"][0] = np.nan
        with mock.patch.object(G.VALUES, "component_aucs", side_effect=AssertionError), mock.patch.object(G.H1, "h1_test", side_effect=AssertionError):
            self.assertIs(G.judge_h1(data), False)


class ValidationTests(unittest.TestCase):
    """The seven points of D3, each broken alone: the result is False, no exception, and the unbroken baseline is True."""

    def check(self, name, data):
        self.assertIs(G.is_valid_sample(data), False, name)
        self.assertIs(G.judge_h1(data), False, name)

    def test_the_baseline_is_valid(self):
        self.assertIs(G.is_valid_sample(good()), True)
        self.assertIs(G.is_valid_sample(bad()), True)

    def test_point_1_the_key_set_and_the_types(self):
        for name, data in (("not a dict", None), ("a list", [1, 2]), ("a string", "x"), ("an empty dict", {})):
            self.check(name, data)
        extra = good()
        extra["extra"] = np.zeros(S.size)
        self.check("an extra key", extra)
        for key in G.KEYS:
            data = good()
            del data[key]
            self.check(f"missing {key}", data)
            data = good()
            data["other"] = data.pop(key)
            self.check(f"{key} renamed", data)
        wrong_dtypes = {"score": (np.float32, np.int64, np.float16, np.bool_, np.complex128), "label": (np.int64, np.int16, np.bool_, np.float64, np.uint8),
                        "world": (np.int32, np.int8, np.int64, np.float64, np.uint16), "fold": (np.int16, np.int64, np.uint8, np.float64, np.bool_),
                        "component": (np.int16, np.int64, np.uint8, np.float64, np.bool_)}
        for key, dtypes in wrong_dtypes.items():
            for dtype in dtypes:
                data = good()
                data[key] = data[key].astype(dtype)
                self.check(f"{key} as {np.dtype(dtype)}", data)
        data = good()
        data["score"] = data["score"].tolist()
        self.check("a list instead of an array", data)
        data = good()
        data["label"] = data["label"].astype(str)
        self.check("a string array", data)

    def test_point_2_one_dimensional_arrays_of_equal_length(self):
        data = good()
        data["score"] = data["score"].reshape(-1, 1)
        self.check("a two-dimensional array", data)
        data = good()
        data["label"] = data["label"][:-1]
        self.check("unequal lengths", data)
        data = good()
        data["fold"] = np.array(1, dtype=np.int8)
        self.check("a zero-dimensional array", data)
        self.check("empty arrays", {k: v[:0] for k, v in good().items()})

    def test_point_3_the_worlds_are_exactly_0_to_29(self):
        data = good()
        self.check("world 29 missing", without(data, data["world"] == 29))
        data = good()
        data["world"][:12] = 30
        self.check("a world 30", data)
        data = good()
        data["world"][:12] = -1
        self.check("a negative world", data)
        data = good()
        data["world"][data["world"] == 29] = 28  # 29 absent, 28 doubled
        self.check("world 29 replaced by 28", data)

    def test_point_4_every_world_has_the_four_folds(self):
        data = good()
        self.check("fold 3 of world 0 missing", without(data, (data["world"] == 0) & (data["fold"] == 3)))
        data = good()
        data["fold"][:12] = 4
        self.check("a fold 4", data)
        data = good()
        data["fold"][:12] = -1
        self.check("a negative fold", data)

    def test_point_5_every_world_fold_has_the_three_components(self):
        data = good()
        self.check("component 2 of world 1, fold 2 missing", without(data, (data["world"] == 1) & (data["fold"] == 2) & (data["component"] == 2)))
        data = good()
        self.check("component 0 of world 29, fold 0 missing", without(data, (data["world"] == 29) & (data["fold"] == 0) & (data["component"] == 0)))
        data = good()
        data["component"][:4] = 3
        self.check("a component 3", data)

    def test_point_6_two_claims_and_both_label_classes_in_every_component_fold(self):
        data = good()
        cell = (data["world"] == 2) & (data["fold"] == 1) & (data["component"] == 0)
        drop = cell.copy()
        drop[np.flatnonzero(cell)[0]] = False  # drop all but the first claim of the cell: exactly one claim stays
        self.check("one claim in a component-fold", without(data, drop))
        data = good()
        data["label"][cell] = 1
        self.check("only correct labels in a component-fold", data)
        data = good()
        data["label"][cell] = 0
        self.check("only wrong labels in a component-fold", data)
        data = good()
        self.check("zero claims in a component-fold (it is point 5 too)", without(data, cell))

    def test_point_7_scores_finite_in_the_unit_interval_and_labels_zero_or_one(self):
        for value in (np.nan, np.inf, -np.inf, -0.1, 1.0000001, 2.0, -1e-9):
            data = good()
            data["score"][5] = value
            self.check(f"score {value}", data)
        for value in (2, -1, 5, 127, -128):
            data = good()
            data["label"][5] = value
            self.check(f"label {value}", data)
        for edge in (0.0, 1.0):  # the interval is closed
            data = good()
            data["score"][5] = edge
            self.assertIs(G.is_valid_sample(data), True, edge)


class ProbeAndExceptionTests(unittest.TestCase):
    def test_truth_gates_noise_and_zeros_probes_are_false_without_an_exception(self):
        rng = np.random.default_rng(9)
        for name, probe in (("noise", lambda d: probes.noise_probe(d, rng)), ("zeros", probes.zeros_probe)):
            data = probe(G.plus_sample(S, np.random.default_rng(1)))
            self.assertEqual({k: str(v.dtype) for k, v in data.items()}, {k: "float64" for k in G.KEYS}, name)  # every array is replaced by float64
            self.assertIs(G.is_valid_sample(data), False, name)
            self.assertIs(G.judge_h1(data), False, name)

    def test_arrays_of_any_dtype_and_shape_give_false_never_an_exception(self):
        shapes = ((0,), (1,), (7,), (3, 4), (2, 2, 2), ())
        dtypes = (np.bool_, np.int8, np.int16, np.int32, np.int64, np.uint8, np.float16, np.float32, np.float64, np.complex128, np.dtype("U3"), np.dtype("S3"),
                  np.dtype("datetime64[s]"), np.dtype("timedelta64[s]"), np.dtype(object), np.dtype([("a", np.int8)]))
        rng = np.random.default_rng(0)
        for dtype in dtypes:
            for shape in shapes:
                arrays = {}
                for key in G.KEYS:
                    try:
                        arrays[key] = np.zeros(shape, dtype=dtype)
                    except (TypeError, ValueError):
                        arrays[key] = np.zeros(shape)
                self.assertIs(G.judge_h1(arrays), False, (dtype, shape))
        for _ in range(5):  # random noise of the right dtypes but nonsense values
            data = {"score": rng.normal(size=100), "label": rng.integers(-3, 3, 100).astype(np.int8), "world": rng.integers(-5, 40, 100).astype(np.int16),
                    "fold": rng.integers(-2, 6, 100).astype(np.int8), "component": rng.integers(-1, 4, 100).astype(np.int8)}
            self.assertIs(G.judge_h1(data), False)

    def test_an_exception_injected_into_values_or_h1_test_comes_out_unchanged(self):
        injected = RuntimeError("injected")
        for target, name in ((G.VALUES, "component_aucs"), (G.VALUES, "fold_macro"), (G.VALUES, "world_value"), (G.H1, "h1_test")):
            with mock.patch.object(target, name, side_effect=injected):
                with self.assertRaises(RuntimeError) as cm:
                    G.judge_h1(good())
                self.assertIs(cm.exception, injected, name)

    def test_an_unexpected_error_in_the_judges_own_code_is_not_swallowed(self):
        boom = ZeroDivisionError("own code")
        with mock.patch.object(G, "_world_values", side_effect=boom):
            with self.assertRaises(ZeroDivisionError):
                G.judge_h1(good())

    def test_the_exception_does_not_depend_on_the_sample_being_a_plus_sample(self):
        for data in (G.null_sample(S, np.random.default_rng(1)), G.minus_sample(S, np.random.default_rng(1)), bad()):
            with mock.patch.object(G.H1, "h1_test", side_effect=KeyError("x")):
                with self.assertRaises(KeyError):
                    G.judge_h1(data)


class TruthGateRecordingTests(unittest.TestCase):
    """The same cases through Truth_Gate's real `evaluate_detailed`: a malformed sample FAILS, an exception is a HARD UNDEFINED."""

    CRITERION = Criterion("H1", G.judge_h1)

    def evaluate(self, data):
        return checks.evaluate_detailed(self.CRITERION, checks.Sample(data, None))

    def test_h1_rejected_holds_and_not_rejected_fails(self):
        self.assertEqual(self.evaluate(good()).outcomes, {"H1": checks.HOLDS})
        self.assertEqual(self.evaluate(bad()).outcomes, {"H1": checks.FAILS})

    def test_a_malformed_sample_is_fails_and_not_undefined(self):
        ev = self.evaluate(probes.noise_probe(good(), np.random.default_rng(2)))
        self.assertEqual((ev.outcomes, ev.kinds, ev.error), ({"H1": checks.FAILS}, {}, None))
        ev = self.evaluate(probes.zeros_probe(good()))
        self.assertEqual((ev.outcomes, ev.kinds, ev.error), ({"H1": checks.FAILS}, {}, None))

    def test_an_unexpected_exception_is_a_hard_undefined_not_fails(self):
        with mock.patch.object(G.H1, "h1_test", side_effect=RuntimeError("injected")):
            ev = self.evaluate(good())
        self.assertEqual(ev.outcomes, {"H1": checks.UNDEFINED})
        self.assertEqual(ev.kinds, {"H1": checks.HARD})
        self.assertEqual(ev.error, "RuntimeError")
        with mock.patch.object(G.VALUES, "component_aucs", side_effect=ValueError("injected")):
            ev = self.evaluate(good())
        self.assertEqual((ev.outcomes, ev.kinds, ev.error), ({"H1": checks.UNDEFINED}, {"H1": checks.HARD}, "ValueError"))

    def test_the_judge_never_returns_none_so_it_is_never_a_soft_undefined(self):
        for data in (good(), bad(), {}, None, probes.zeros_probe(good())):
            ev = self.evaluate(data) if data is not None else self.evaluate({})
            self.assertNotEqual(ev.kinds.get("H1"), checks.SOFT)
            self.assertIn(ev.outcomes["H1"], (checks.HOLDS, checks.FAILS))


if __name__ == "__main__":
    unittest.main()
