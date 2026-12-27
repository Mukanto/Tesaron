"""Task test 6: deliberately broken code of part 2, made by patching inside the tests only.

For every variant the named test is first run unchanged (it must pass) and then with the patch: it must FAIL by an
assertion, not stop with another error. The named tests work on the hand-made pair only, so that no patch can open
anything of a generated world. What each broken form gives is written in `TESTLER_ev2.md`.
"""

from __future__ import annotations

import unittest
from dataclasses import replace
from fractions import Fraction
from unittest import mock

from evaluation import arms, truth
from evaluation import pair as P
from tests import test_ev2_common as common

FRESH = "tests.test_ev2_example.FreshValues."
GATE = "tests.test_ev2_gate.FreshGateValues."
REFUSALS = "tests.test_ev2_example.Refusals."
CHANGES = "tests.test_ev2_example.ChangesOfThePair."
RENAME = tuple(common.EXAMPLE["rename_only_A"]["new_name_of_source"])

ORIGINAL_LABELS, ORIGINAL_LEARN, ORIGINAL_VALUES = truth.labels, arms.learn, P._values


# ------------------------------------------------------------------------------------------------ the variants
def degrees_learned_from_b(pair):
    return pair.B.system_input


def accuracies_from_a(pair):
    return pair.A


def half_on_the_wrong_term(value, reference):
    return value / 2 - reference


def half_forgotten(value, reference):
    return value - reference


def labels_exchanged(world, **prebuilt):
    return {key: not label for key, label in ORIGINAL_LABELS(world, **prebuilt).items()}


def neg_labelled_like_pos(channel, in_truth):
    return in_truth


def k_turned_round(with_rules, without_rules):
    return without_rules - with_rules


def names_of_a_shifted(pair):
    """A of the example with its sources under other names than in B."""
    return common.system_input(common.EXAMPLE["A_reports"], RENAME)


def vector_of_b_taken_unchecked(pair):
    return truth._named(pair.B.scoring_data.reliabilities)


def another_pair_in_its_place(pair, counts):
    return P._values(common.example_pair(), "fast", False)


def global_cache() -> tuple:
    """Labelling leaves its result in a place that the next learning reads."""
    cache = {}

    def labels(world, **prebuilt):
        out = ORIGINAL_LABELS(world, **prebuilt)
        cache["labels"] = out
        return out

    def learn(system_input_A, arm, ways):
        learned = ORIGINAL_LEARN(system_input_A, arm, ways)
        if learned.origin != "learned" or not cache:
            return learned
        n = sum(cache["labels"].values())
        return arms.Degrees({s: d * Fraction(n, n + 1) for s, d in learned.values.items()}, "learned")

    return mock.patch.object(truth, "labels", labels), mock.patch.object(arms, "learn", learn)


def narrow_c4_without_the_half(pair, ways, direct_mean, full=True, general_no_class=True):
    out = ORIGINAL_VALUES(pair, ways, direct_mean, full, general_no_class)
    if full:
        return out
    return replace(out, C4=out.delta["rules"]["Delta"] - out.delta["r"]["Delta"])


def patched(target, attribute, replacement):
    return lambda: (mock.patch.object(target, attribute, replacement),)


VARIANTS = (
    (1, "degrees learned from B", patched(P, "_learning_input", degrees_learned_from_b), FRESH + "test_learned_degrees"),
    (2, "accuracies from A", patched(P, "_accuracy_world", accuracies_from_a), FRESH + "test_accuracies_and_g"),
    (3, "r in place of L", patched(P, "SYSTEM", "r"), FRESH + "test_c2"),
    (4, "the half on the wrong term", patched(P, "_c_value", half_on_the_wrong_term), FRESH + "test_c2"),
    (5, "the half forgotten", patched(P, "_c_value", half_forgotten), FRESH + "test_c4"),
    (6, "labels exchanged", patched(truth, "labels", labels_exchanged), FRESH + "test_the_two_aucs"),
    (7, "NEG labelled like POS", patched(truth, "_is_correct", neg_labelled_like_pos), FRESH + "test_the_two_aucs"),
    (8, "K with the opposite sign", patched(P, "_k_value", k_turned_round), FRESH + "test_k"),
    (9, "names of A and B shifted", patched(P, "_learning_input", names_of_a_shifted), FRESH + "test_c2"),
    (10, "reliabilities of B permuted", patched(truth, "reliabilities", vector_of_b_taken_unchecked),
     REFUSALS + "test_reliability_vectors_must_be_the_same_by_name"),
    (11, "ineligible pair replaced silently", patched(P, "_refused", another_pair_in_its_place),
     REFUSALS + "test_an_ineligible_pair_has_counts_and_no_value"),
    (12, "a global cache reaches the learner", global_cache,
     CHANGES + "test_other_scoring_data_leaves_degrees_and_scores"),
    (13, "seal opened in development", patched(P, "_is_open", lambda pair: True),
     FRESH + "test_a_pair_that_looks_generated_is_sealed"),
    (13, "normal mode listed as open", patched(P, "OPEN_GATE_MODES", frozenset({"N1", "N5", "P1", "NORMAL"})),
     FRESH + "test_a_pair_that_looks_generated_is_sealed"),
    (14, "N5 returns an open result", patched(P, "_is_only_k", lambda pair: False),
     GATE + "test_an_n5_pair_gives_k_alone"),
    (15, "narrow C4 without the half", patched(P, "_values", narrow_c4_without_the_half), GATE + "test_the_narrow_c4"),
    (16, "Delta of a constant vector is M", patched(P, "_constant_mean", lambda value: Fraction(0)),
     GATE + "test_the_delta_of_a_constant_reference"),
)


def run(test_id: str) -> unittest.TestResult:
    result = unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromName(test_id).run(result)
    return result


class BrokenPairEvaluation(unittest.TestCase):
    def test_every_broken_variant_is_caught_by_its_named_test(self):
        self.assertEqual(sorted({v[0] for v in VARIANTS}), list(range(1, 17)))
        for number, name, patches, test_id in VARIANTS:
            with self.subTest(variant=number, name=name, test=test_id):
                clean = run(test_id)
                self.assertEqual((clean.testsRun, clean.errors, clean.failures, clean.skipped), (1, [], [], []))
                opened = patches()
                for patch in opened:
                    patch.start()
                try:
                    broken = run(test_id)
                finally:
                    for patch in reversed(opened):
                        patch.stop()
                self.assertEqual([text for _, text in broken.errors], [], "stopped with another error")
                self.assertEqual(len(broken.failures), 1, "not caught")


if __name__ == "__main__":
    unittest.main()
