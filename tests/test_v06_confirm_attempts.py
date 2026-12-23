"""A9, A10, A11, A15 (PREREG_v0.6 sections 3.1, 8 step 11): the attempt loop, the order of the steps, the selection of the first N
eligible worlds, and the truth access, driven by hand-built attempt sequences (a plan string with one letter per attempt:
G generation failure, V validity rejection, I ineligible world, E eligible world) and a spy truth reader. The labels are synthetic."""

import hashlib
import unittest
from dataclasses import replace
from types import SimpleNamespace
from unittest import mock

from audit.v04.diagnosis import StudyCheckError
from audit.v06.confirm import access as ACCESS
from audit.v06.confirm import arms as ARMS
from audit.v06.confirm import attempts as AT
from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import pipeline as PIPE
from audit.v06.confirm import seeds as S
from audit.v06.confirm.failure import Failure
from audit.v06 import scores as SCORES
from audit.v06.universe import InvariantViolation
from tests.test_v06_indep_common import A1, A2, A3, A4, tiny_inputs
from tesaron.atoms import Atom
from tesaron.enums import Channel
from tesaron.worlds import WorldGenerationError

N_FOLDS = 4
CORE, SALT_HEX = "0123456789abcdef" * 4, "fedcba9876543210" * 4


class FakeSeeds:
    def world(self, i):
        return 1000 + i

    def encoding(self, i):
        return 2000 + i

    def split(self, i):
        return 3000 + i


def claim(i, f, k):
    return (Channel.POS, Atom("r0", (f"e{i}", f"x{f}_{k}")))


GROUP_OF = ["OC", "OC", "OR", "OR", "D", "D"]


class Harness:
    """Hooks, spy truth reader and bookkeeping for one plan."""

    def __init__(self, plan: str, fidelity_failure=None, invariant_at=None, encoding_scope_at=None, build_error=None):
        self.plan, self.events, self.build_error = plan, [], build_error
        self.fidelity_failure, self.invariant_at, self.encoding_scope_at = fidelity_failure, invariant_at, encoding_scope_at
        self.hooks = AT.Hooks(generate=self.generate, encode=self.encode, validate=self.validate, inputs_of=self.inputs_of,
                              build_record=self.build_record, fidelity=self.fidelity)
        self.access = ACCESS.TruthAccess(labels=self.labels, true_support=None)

    def generate(self, seed):
        i = seed - 1000
        self.events.append(("generate", i))
        if self.plan[i] == "G":
            raise WorldGenerationError("planned failure")
        return SimpleNamespace(i=i)

    def encode(self, world, enc_seed):
        self.events.append(("encode", world.i))
        assert enc_seed == 2000 + world.i
        if self.encoding_scope_at == world.i:
            raise AT.EncodingScopeError("scope")
        return "ctx", "enc"

    def validate(self, world, ctx, enc):
        self.events.append(("validate", world.i))
        return (False, "pcm_unusable", 7) if self.plan[world.i] == "V" else (True, "", 7)

    def inputs_of(self, world, ctx, enc):
        return SimpleNamespace(i=world.i, sources=("s0", "s1"))

    def build_record(self, inputs, split_seed, true_support):
        i = inputs.i
        assert split_seed == 3000 + i and true_support is None
        self.events.append(("build", i))
        if self.invariant_at == i:
            raise InvariantViolation("a planned violation")
        if self.build_error is not None and self.build_error[0] == i:
            raise self.build_error[1]
        folds = []
        for f in range(N_FOLDS):
            claims = tuple(claim(i, f, k) for k in range(6))
            folds.append(SimpleNamespace(universe=claims, groups={c: g for c, g in zip(claims, GROUP_OF)}))
        return SimpleNamespace(attempt=i, folds=tuple(folds))

    def fidelity(self, record):
        i = record.attempt
        self.events.append(("F1-F4", i))
        return [FID.FidelityResult(code, not (self.fidelity_failure == (i, code))) for code in ("F1", "F2", "F3", "F4")]

    def labels(self, world):
        self.events.append(("labeler", world.i))
        harness = self

        class Labeler:
            def claim_labels(self, claims):
                i = claims[0][1].args[0]
                i = int(i[1:])
                f = int(claims[0][1].args[1][1:].split("_")[0])
                harness.events.append(("labels", i, f))
                out = {}
                for c in claims:
                    k = int(c[1].args[1].split("_")[1])
                    out[c] = k % 2 == 0  # claim 0 correct, 1 wrong, ...: every component holds both classes
                    if harness.plan[i] == "I" and f == 0 and GROUP_OF[k] == "OC":
                        out[c] = True  # the OC claims of fold 0 are all correct: ineligible
                return out

        return Labeler()

    def run(self, **kw):
        return AT.run_attempts(FakeSeeds(), self.access, hooks=self.hooks, **kw)

    def indices(self, kind, i):
        return [n for n, e in enumerate(self.events) if e[0] == kind and e[1] == i]


class OrderAndSelectionTests(unittest.TestCase):
    def test_the_steps_run_in_the_order_of_section_8_step_11_for_every_valid_world(self):
        h = Harness("GVIEEI" + "E" * 3)
        res = h.run(n_required=4, max_attempts=9)
        for i in range(9):
            kinds = [e[0] for e in h.events if len(e) > 1 and e[1] == i]
            if h.plan[i] == "G":
                self.assertEqual(kinds, ["generate"])
            elif h.plan[i] == "V":
                self.assertEqual(kinds, ["generate", "encode", "validate"])
        # a valid world: generation, encoding, validity, the truth-free record, F1 to F4, only then the label reader
        for i, kind in enumerate(h.plan):
            if kind in "IE" and i in range(len(res.attempts)):
                first = lambda name: h.indices(name, i)[0]
                self.assertLess(first("generate"), first("encode"))
                self.assertLess(first("encode"), first("validate"))
                self.assertLess(first("validate"), first("build"))
                self.assertLess(first("build"), first("F1-F4"))
                self.assertLess(first("F1-F4"), first("labeler"))
                self.assertLess(first("labeler"), h.indices("labels", i)[0])
        # F1 to F4 also ran on the ineligible world, before its labels
        self.assertTrue(h.indices("F1-F4", 2) and h.indices("labels", 2))
        self.assertLess(h.indices("F1-F4", 2)[0], h.indices("labels", 2)[0])
        # a generation failure or a validity rejection never reaches the label reader
        for i in (0, 1):
            self.assertEqual(h.indices("labeler", i), [])
            self.assertEqual(h.indices("F1-F4", i), [])

    def test_no_label_is_read_of_a_world_before_its_own_controls(self):
        h = Harness("EEIE")
        h.run(n_required=3, max_attempts=6)
        for n, e in enumerate(h.events):
            if e[0] in ("labeler", "labels"):
                self.assertIn(("F1-F4", e[1]), h.events[:n])

    def test_the_run_stops_after_the_required_number_of_eligible_worlds(self):
        h = Harness("GVIE" * 5 + "E" * 25 + "E" * 10)  # the 30th eligible world is attempt 44
        res = h.run()
        self.assertEqual((res.n_eligible, res.n_attempts), (30, 45))
        self.assertEqual(res.selected[-1], 44)
        self.assertEqual(sorted({e[1] for e in h.events if e[0] == "generate"}), list(range(45)))  # nothing generated after it
        self.assertEqual(res.invalid, ())
        self.assertEqual(res.counts(), {"generation_failed": 5, "invalid": 5, "ineligible": 5, "eligible": 30, "run_invalid": 0})
        self.assertEqual(res.fidelity[0].code, "F8")
        self.assertTrue(res.fidelity[0].ok)

    def test_the_thirtieth_eligible_world_exactly_at_the_last_attempt(self):
        h = Harness("I" * 34 + "E" * 30)
        res = h.run()
        self.assertEqual((res.n_eligible, res.n_attempts, res.selected[0], res.selected[-1]), (30, 64, 34, 63))
        self.assertEqual(res.invalid, ())

    def test_sixty_four_attempts_without_thirty_eligible_worlds(self):
        h = Harness("E" * 29 + "I" * 35 + "E" * 5)
        res = h.run()
        self.assertEqual((res.n_eligible, res.n_attempts), (29, 64))
        self.assertEqual(max(e[1] for e in h.events if e[0] == "generate"), 63)  # attempt 64 never made
        self.assertEqual(res.invalid, ())

    def test_failures_and_rejections_count_against_the_maximum_and_are_never_replaced(self):
        h = Harness("G" * 10 + "V" * 10 + "E" * 25 + "I" * 19 + "E" * 9)
        res = h.run()
        self.assertEqual(res.n_attempts, 64)
        self.assertEqual(res.counts()["generation_failed"], 10)
        self.assertEqual(res.counts()["invalid"], 10)
        self.assertEqual(res.n_eligible, 25)
        self.assertEqual([a.reason for a in res.attempts if a.status == "invalid"], ["pcm_unusable"] * 10)
        self.assertEqual(res.selected, tuple(range(20, 45)))

    def test_the_selected_worlds_are_the_first_eligible_ones_in_attempt_order(self):
        h = Harness("GEIEVEEIE")
        res = h.run(n_required=4, max_attempts=9)
        self.assertEqual(res.selected, (1, 3, 5, 6))
        self.assertEqual([a.attempt for a in res.selected_attempts], [1, 3, 5, 6])
        self.assertEqual(res.n_attempts, 7)  # stopped after the fourth eligible world

    def test_an_ineligible_world_records_its_failing_component_and_fold(self):
        h = Harness("IE")
        res = h.run(n_required=1, max_attempts=2)
        self.assertEqual(res.attempts[0].status, "ineligible")
        self.assertEqual(res.attempts[0].failures, ((0, "OC"),))
        self.assertEqual(res.attempts[1].status, "eligible")
        self.assertEqual(res.attempts[1].failures, ())

    def test_labels_are_kept_for_valid_worlds_only(self):
        h = Harness("GVIE")
        res = h.run(n_required=1, max_attempts=4)
        self.assertIsNone(res.attempts[0].labels)
        self.assertIsNone(res.attempts[1].labels)
        self.assertEqual(len(res.attempts[2].labels), 4)
        self.assertEqual(len(res.attempts[3].labels), 4)


class InvalidRunTests(unittest.TestCase):
    def test_a_failed_control_ends_the_run_before_any_label_of_that_world_is_read(self):
        h = Harness("EEEEE", fidelity_failure=(2, "F3"))
        res = h.run(n_required=4, max_attempts=5)
        self.assertEqual(res.invalid, (("F3", "attempt 2"),))
        self.assertEqual(res.attempts[-1].status, "run_invalid")
        self.assertEqual(res.n_attempts, 3)
        self.assertEqual(h.indices("labeler", 2), [])
        self.assertEqual(max(e[1] for e in h.events if e[0] == "generate"), 2)
        self.assertEqual(res.fidelity, ())  # F8 does not run on an invalid run
        self.assertEqual(res.selected, (0, 1))

    def test_only_the_first_failed_control_is_recorded_with_its_attempt_and_fold(self):
        h = Harness("E")
        results = [FID.FidelityResult("F1", True), FID.FidelityResult("F2", False, "x", 2), FID.FidelityResult("F4", False, "y", 3)]
        h.hooks = replace(h.hooks, fidelity=lambda record: results)
        res = h.run(n_required=1, max_attempts=1)
        self.assertEqual(res.invalid, (("F2", "attempt 0"),))
        self.assertEqual(res.failure, Failure("F2", "attempt 0", 0, 2))
        self.assertEqual(h.indices("labeler", 0), [])

    def test_the_failure_of_f1_to_f4_at_attempt_i_leaves_the_counters_of_the_attempts_before_it(self):
        from audit.v06.confirm import primary as PRIMARY
        from audit.v06.confirm import report as REPORT

        h = Harness("GVIEEE", fidelity_failure=(4, "F3"))
        res = h.run(n_required=4, max_attempts=6)
        self.assertEqual((res.failure.code, res.failure.attempt), ("F3", 4))
        self.assertEqual(res.n_attempts, 5)  # attempts 0..4 were made; attempt 5 never
        self.assertEqual(h.indices("labeler", 4), [])  # no label of the failing attempt ...
        self.assertEqual([e for e in h.events if e[0] == "generate" and e[1] > 4], [])  # ... and no later attempt
        result = PRIMARY.analyze(res, 1)
        lines = REPORT.lines(result.outcome, PRIMARY.report_data(result))
        self.assertEqual(lines[2:], ["Attempts made: 5.", "Generation failures: 1.", "Validity rejections: 1.", "Ineligible worlds: 1.",
                                     "Eligible worlds: 1.", "Eligibility of attempt 4: not yet evaluated.", "Run-validity status: invalid."])

    def test_a_normal_attempt_outcome_never_triggers_fail_fast(self):
        h = Harness("GVIGVIEE")
        res = h.run(n_required=2, max_attempts=8)
        self.assertIsNone(res.failure)
        self.assertEqual(res.invalid, ())
        self.assertEqual(res.n_attempts, 8)

    def test_the_real_controls_stop_at_the_first_failure(self):
        from unittest import mock

        calls = []
        rec = SimpleNamespace()
        with mock.patch.object(FID, "f1", lambda r: calls.append("F1") or []),                 mock.patch.object(FID, "f2", lambda r: calls.append("F2") or ["fold 3 training: c_s differs"]),                 mock.patch.object(FID, "independent_scores", lambda r: calls.append("scores") or []),                 mock.patch.object(FID, "f3", lambda r, m=None: calls.append("F3") or []),                 mock.patch.object(FID, "f4", lambda r, m=None: calls.append("F4") or []):
            results = FID.run_f1_f4(rec)
        self.assertEqual(calls, ["F1", "F2"])  # no later check ran
        self.assertEqual([(r.code, r.ok, r.fold) for r in results], [("F1", True, None), ("F2", False, 3)])
        calls.clear()
        with mock.patch.object(FID, "f1", lambda r: calls.append("F1") or []), mock.patch.object(FID, "f2", lambda r: calls.append("F2") or []),                 mock.patch.object(FID, "independent_scores", lambda r: calls.append("scores") or []),                 mock.patch.object(FID, "f3", lambda r, m=None: calls.append("F3") or ["fold 1: a score differs"]),                 mock.patch.object(FID, "f4", lambda r, m=None: calls.append("F4") or []):
            results = FID.run_f1_f4(rec)
        self.assertEqual(calls, ["F1", "F2", "scores", "F3"])
        self.assertEqual([(r.code, r.fold) for r in results], [("F1", None), ("F2", None), ("F3", 1)])

    def test_a_universe_invariant_violation_is_an_invalid_run(self):
        h = Harness("EEE", invariant_at=1)
        res = h.run(n_required=3, max_attempts=3)
        self.assertEqual(res.invalid, (("SCORE_INVARIANT", "attempt 1"),))
        self.assertEqual(h.indices("labeler", 1), [])
        self.assertEqual(h.indices("F1-F4", 1), [])

    def test_the_two_shared_path_invariants_have_their_own_codes_with_the_attempt_and_the_fold(self):
        broken = InvariantViolation("a planned violation")
        broken.fold = 2
        for error, code, fold in ((broken, "SCORE_INVARIANT", 2), (PIPE.ScoreDisagreement(3), "SCORE_DISAGREEMENT", 3)):
            h = Harness("EEE", build_error=(1, error))
            res = h.run(n_required=3, max_attempts=3)
            self.assertEqual(res.invalid, ((code, "attempt 1"),))
            self.assertEqual((res.failure.code, res.failure.stage, res.failure.attempt, res.failure.fold), (code, "attempt 1", 1, fold))
            self.assertEqual(h.indices("labeler", 1), [])
            self.assertEqual(h.indices("generate", 2), [])

    def test_a_disagreement_of_the_two_score_computations_in_the_shared_path_is_named_with_its_fold(self):
        inputs = tiny_inputs((A1, A2, A3, A4))
        real = PIPE.evaluate_pass
        calls = []

        def third_fold_disagrees(*args):
            calls.append(1)
            if len(calls) != 3:
                return real(*args)
            with mock.patch.object(SCORES, "survival_fixpoint", lambda *a: {}):  # the second computation gives another map
                return real(*args)

        with mock.patch.object(PIPE, "evaluate_pass", third_fold_disagrees), self.assertRaises(PIPE.ScoreDisagreement) as cm:
            PIPE.build_world_record(inputs, 1)
        self.assertEqual(cm.exception.fold, 2)

    def test_any_other_study_check_error_of_that_path_stays_what_it_is(self):
        with mock.patch.object(PIPE, "evaluate_pass", side_effect=StudyCheckError("another check")):
            with self.assertRaises(StudyCheckError) as cm:
                PIPE.build_world_record(tiny_inputs((A1, A2, A3, A4)), 1)
        self.assertIs(type(cm.exception), StudyCheckError)

    def test_an_invariant_violation_of_the_shared_path_carries_the_fold(self):
        real, calls = PIPE.evaluate_pass, []

        def second_fold_breaks(*args):
            calls.append(1)
            if len(calls) == 2:
                raise InvariantViolation("an arm differs")
            return real(*args)

        with mock.patch.object(PIPE, "evaluate_pass", second_fold_breaks), self.assertRaises(InvariantViolation) as cm:
            PIPE.build_world_record(tiny_inputs((A1, A2, A3, A4)), 1)
        self.assertEqual(cm.exception.fold, 1)

    def test_a_refused_encoding_scope_is_an_invalid_run(self):
        h = Harness("EEE", encoding_scope_at=0)
        res = h.run(n_required=3, max_attempts=3)
        self.assertEqual(res.invalid, (("ENCODING_SCOPE", "attempt 0"),))
        self.assertEqual(h.indices("validate", 0), [])

    def test_a_mismatch_found_by_f8_is_an_invalid_run(self):
        h = Harness("IEE")
        real = FID.f8
        try:
            FID.f8 = lambda attempts, selected, n, m: ["tampered"]
            res = h.run(n_required=2, max_attempts=3)
        finally:
            FID.f8 = real
        self.assertEqual(res.invalid, (("F8", "selection"),))


class TruthAccessTests(unittest.TestCase):
    def test_without_a_granted_access_nothing_is_generated(self):
        h = Harness("EEE")
        for bad in (None, object(), "granted", {"labels": h.labels}):
            with self.assertRaises(ACCESS.TruthRefused):
                AT.run_attempts(FakeSeeds(), bad, hooks=h.hooks, n_required=1, max_attempts=3)
        self.assertEqual(h.events, [])

    def test_the_true_reliability_arm_refuses_without_an_access_and_a_missing_reader_gives_none(self):
        with self.assertRaises(ACCESS.TruthRefused):
            ARMS.true_support_of(None, SimpleNamespace(), ("s0", "s1"))
        self.assertIsNone(ARMS.true_support_of(ACCESS.TruthAccess(labels=lambda w: None), SimpleNamespace(), ("s0", "s1")))

    def test_a_granted_reader_supplies_a_validated_support(self):
        acc = ACCESS.TruthAccess(labels=lambda w: None, true_support=lambda w: {"s0": 0.6, "s1": 0.97})
        self.assertEqual(ARMS.true_support_of(acc, SimpleNamespace(), ("s0", "s1")), {"s0": 0.6, "s1": 0.97})
        for bad in ({"s0": 0.6}, {"s0": 0.6, "s1": 0.0}, {"s0": 0.6, "s1": 1.5}, {"s0": 0.6, "s1": True}, {"s0": 0.6, "s1": float("nan")},
                    {"s0": 0.6, "s1": 0.7, "s2": 0.7}):
            acc = ACCESS.TruthAccess(labels=lambda w: None, true_support=lambda w, b=bad: b)
            with self.assertRaises(ValueError):
                ARMS.true_support_of(acc, SimpleNamespace(), ("s0", "s1"))

    def test_the_true_support_is_passed_to_the_record_builder_before_any_label(self):
        h = Harness("E")
        seen = []
        h.access = ACCESS.TruthAccess(labels=h.labels, true_support=lambda w: seen.append(("support", len(h.events))) or {"s0": 0.7, "s1": 0.8})

        def build(inputs, split_seed, true_support):
            seen.append(("build", true_support))
            return Harness.build_record(h, inputs, split_seed, None)

        h.hooks = replace(h.hooks, build_record=build)
        h.run(n_required=1, max_attempts=1)
        self.assertEqual(seen[1], ("build", {"s0": 0.7, "s1": 0.8}))
        self.assertEqual(h.indices("labeler", 0)[0] > seen[0][1], True)  # the support was read before the label reader was made


class SeedUseTests(unittest.TestCase):
    def test_attempt_i_uses_the_world_encoding_and_split_seeds_of_index_i(self):
        table = S.SeedTable.from_salt(CORE, SALT_HEX)
        used = []
        h = Harness("EEE")

        def generate(seed):
            used.append(("world", seed))
            return SimpleNamespace(i=sum(1 for u in used if u[0] == "world") - 1)

        def encode(world, seed):
            used.append(("encoding", seed))
            return "c", "e"

        def build(inputs, seed, true_support):
            used.append(("split", seed))
            return Harness.build_record(h, inputs, 3000 + inputs.i, None)

        hooks = replace(h.hooks, generate=generate, encode=encode, build_record=build)
        AT.run_attempts(table, h.access, hooks=hooks, n_required=2, max_attempts=3)
        self.assertEqual(used[:3], [("world", table.world(0)), ("encoding", table.encoding(0)), ("split", table.split(0))])
        self.assertEqual(used[3:6], [("world", table.world(1)), ("encoding", table.encoding(1)), ("split", table.split(1))])
        self.assertEqual(len(used), 6)


class RealWorldRunTests(unittest.TestCase):
    """One run of the production hooks on confirmatory-style seeds (derived from fixed test values of core and salt) with synthetic
    labels: a hash of the claim. The labels are not a world's truth; nothing here is a performance result."""

    @classmethod
    def setUpClass(cls):
        table = S.SeedTable.from_salt(CORE, SALT_HEX)

        class Labeler:
            def __init__(self, seed):
                self.seed = seed

            def claim_labels(self, claims):
                return {c: hashlib.sha256(f"{self.seed}{c[0].name}{c[1]}".encode()).digest()[0] % 2 == 0 for c in claims}

        cls.calls = []
        access = ACCESS.TruthAccess(labels=lambda world: Labeler(world.seed),
                                    true_support=lambda world: {f"s{k}": 0.8 for k in range(world.params.n_sources)})
        cls.table = table
        cls.result = AT.run_attempts(table, access, n_required=2, max_attempts=4)

    def test_the_run_is_valid_and_the_controls_passed_on_every_valid_world(self):
        res = self.result
        self.assertEqual(res.invalid, ())
        self.assertGreaterEqual(res.n_eligible, 1)
        for a in res.attempts:
            if a.status in ("eligible", "ineligible"):
                self.assertEqual([r.code for r in a.fidelity], ["F1", "F2", "F3", "F4"])
                self.assertTrue(all(r.ok for r in a.fidelity))
                self.assertEqual(sorted(a.record.folds[0].scores), ["E", "IN", "L", "TRUE"])
        self.assertEqual(res.fidelity[0].code, "F8")

    def test_the_encoding_is_the_omega_one_scope(self):
        from audit.v06.confirm.attempts import _encode, _generate

        world = _generate(self.table.world(0)) if self.result.attempts[0].status != "generation_failed" else None
        if world is not None:
            ctx, enc = _encode(world, self.table.encoding(0))
            self.assertEqual((ctx.sampling_ratio, ctx.derive_fraction, tuple(enc.validate_ids)), (1.0, 1.0, ()))
            self.assertEqual(len(enc.derive_ids), len(enc.selected_ids))


if __name__ == "__main__":
    unittest.main()
