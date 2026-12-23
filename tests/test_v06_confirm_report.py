"""A25 and A26 (PREREG_v0.6 section 4) end to end on hand-built selected worlds: `confirm.primary.analyze` (the H1 statistic, the
bootstrap bound, the mirror identity, the controls F5 and F7, the outcome) and `confirm.report.lines` (the fixed sentences verbatim
from the PREREG file, the blocks of each outcome, the formatting rules). Synthetic folds only."""

import math
import re
import unittest
from fractions import Fraction as Fr
from pathlib import Path
from unittest import mock

import numpy as np

from audit.v06.confirm import primary as P
from audit.v06.confirm import report as R
from audit.v06.confirm import verdict as VD
from audit.v06.confirm.failure import Failure
from audit.v06.confirm.h1 import H1Result
from audit.v06.confirm.summary import summarize
from audit.v06.ttest import t_crit_95
from tests.test_v06_confirm_common import make_attempts

ROOT = Path(__file__).resolve().parent.parent
PREREG = (ROOT / "prereg" / "PREREG_v0.6.md").read_text(encoding="utf-8")
SEED = 2451656541
Q, H, T, O = Fr(1, 4), Fr(1, 2), Fr(3, 4), Fr(1)


def norm(text: str) -> str:
    """Whitespace collapsed, markdown quote markers removed."""
    return " ".join(re.sub(r"(?m)^\s*>\s?", "", text).split())


PREREG_N = norm(PREREG)


def prereg_sentence(start: str) -> str:
    """The quoted fixed sentence of section 4 that begins with `start`, as the PREREG file has it (placeholders included)."""
    m = re.search(r'"(' + re.escape(start) + r'.*?)"', PREREG_N)
    assert m, start
    return m.group(1)


def world(*folds):
    return list(folds)


# four worlds with the world values 5/6, 5/6, 3/4, 3/4 (every fold of a world alike): t^2 = 147 by hand (see the tests)
SUPPORTED_WORLDS = [[(O, T, T)] * 4, [(O, T, T)] * 4, [(T, T, T)] * 4, [(T, T, T)] * 4]
# values 1/2, 2/3, 1/3, 1/2: mean exactly 1/2, so t = 0
NOT_SUPPORTED_WORLDS = [[(T, Q, H)] * 4, [(T, T, H)] * 4, [(Q, Q, H)] * 4, [(H, H, H)] * 4]
# values 1/12, 1, 1, 1: t = 1.18 (no rejection at df 3) while the bootstrap lower bound is 13/24 > 1/2 (seed SEED)
DISCORDANT_WORLDS = [[(Q, Fr(0), Fr(0))] * 4, [(O, O, O)] * 4, [(O, O, O)] * 4, [(O, O, O)] * 4]


CRIT3 = t_crit_95(3)  # the four-world samples of these tests are not the protocol's N = 30: the library value stands in


def analyze(attempts, seed=SEED, failure=None):
    return P.analyze(attempts, seed, failure, crit=CRIT3, descriptive=False)  # hand-built records: no H3 or H2 (phase 2)


def independent_lower_bound(values, seed):
    index = np.random.Generator(np.random.PCG64(seed)).integers(0, len(values), size=(10000, len(values)))
    return sorted(sum(values[j] for j in row) / len(values) for row in index.tolist())[499]


class AnalyzeTests(unittest.TestCase):
    def test_a_supported_outcome_by_hand(self):
        res = analyze(make_attempts(SUPPORTED_WORLDS), SEED)
        self.assertEqual(res.outcome, VD.SUPPORTED)
        self.assertEqual(res.world_values, (Fr(5, 6), Fr(5, 6), T, T))
        h = res.h1
        # mean 19/24, difference 7/24, deviations +-1/24, variance 1/432, t^2 = 4 (7/24)^2 * 432 = 147
        self.assertEqual((h.n, h.df, h.mean, h.variance), (4, 3, Fr(19, 24), Fr(1, 432)))
        self.assertAlmostEqual(h.t, math.sqrt(147.0), places=12)
        self.assertTrue(h.reject)
        self.assertEqual(res.lower_bound, independent_lower_bound([Fr(5, 6), Fr(5, 6), T, T], SEED))
        self.assertFalse(res.discordant)
        self.assertEqual(res.mirror.status, "PASS")
        self.assertEqual(res.component_means, {"OC": Fr(7, 8), "OR": T, "D": T})
        self.assertEqual(res.invalid, ())

    def test_a_not_supported_outcome_with_t_exactly_zero(self):
        res = analyze(make_attempts(NOT_SUPPORTED_WORLDS), SEED)
        self.assertEqual(res.outcome, VD.NOT_SUPPORTED)
        self.assertEqual(res.world_values, (H, Fr(2, 3), Fr(1, 3), H))
        self.assertEqual((res.h1.mean, res.h1.t, res.h1.p, res.h1.reject), (H, 0.0, 0.5, False))
        self.assertFalse(res.h1.degenerate)

    def test_zero_variance_worlds_follow_the_convention(self):
        up = analyze(make_attempts([[(O, T, T)] * 4] * 4), SEED)
        self.assertEqual((up.outcome, up.h1.t, up.h1.p, up.h1.degenerate, up.lower_bound), (VD.SUPPORTED, math.inf, 0.0, True, Fr(5, 6)))
        self.assertEqual(up.mirror.status, "PASS")
        down = analyze(make_attempts([[(Fr(0), Q, Q)] * 4] * 4), SEED)
        self.assertEqual((down.outcome, down.h1.t, down.h1.p), (VD.NOT_SUPPORTED, -math.inf, 1.0))
        flat = analyze(make_attempts([[(H, H, H)] * 4] * 4), SEED)
        self.assertEqual((flat.outcome, flat.h1.t, flat.h1.p), (VD.NOT_SUPPORTED, 0.0, 0.5))

    def test_the_discordance_flag_in_both_directions(self):
        res = analyze(make_attempts(DISCORDANT_WORLDS), SEED)
        self.assertEqual(res.outcome, VD.NOT_SUPPORTED)
        self.assertEqual(res.lower_bound, Fr(13, 24))
        self.assertEqual(res.lower_bound, independent_lower_bound([Fr(1, 12), O, O, O], SEED))
        self.assertTrue(res.discordant)  # the bootstrap bound exceeds 0.50 while the t-test does not reject
        with mock.patch.object(P.BOOT, "lower_bound", return_value=Fr(2, 5)):
            res = analyze(make_attempts(SUPPORTED_WORLDS), SEED)
        self.assertEqual(res.outcome, VD.SUPPORTED)
        self.assertTrue(res.discordant)  # the t-test rejects while the bootstrap bound does not exceed 0.50
        with mock.patch.object(P.BOOT, "lower_bound", return_value=Fr(1, 2)):  # equal to 0.50 is not above it
            self.assertTrue(analyze(make_attempts(SUPPORTED_WORLDS), SEED).discordant)
        with mock.patch.object(P.BOOT, "lower_bound", return_value=Fr(3, 5)):
            self.assertFalse(analyze(make_attempts(SUPPORTED_WORLDS), SEED).discordant)

    def test_a_partial_sample_gives_not_enough_with_descriptives_and_no_test(self):
        res = analyze(make_attempts(SUPPORTED_WORLDS[:3], n_required=4), SEED)
        self.assertEqual(res.outcome, VD.NOT_ENOUGH)
        self.assertEqual((res.attempts.n_eligible, res.attempts.n_attempts), (3, 64))
        self.assertIsNone(res.h1)
        self.assertIsNone(res.lower_bound)
        self.assertEqual(res.mirror.status, "PASS")
        self.assertEqual(res.component_means, {"OC": Fr(11, 12), "OR": T, "D": T})
        with mock.patch.object(P.MIRROR, "statistic", side_effect=AssertionError("no t-statistic in the partial sample")):
            self.assertEqual(analyze(make_attempts(SUPPORTED_WORLDS[:3], n_required=4), SEED).outcome, VD.NOT_ENOUGH)

    def test_one_world_and_zero_worlds(self):
        one = analyze(make_attempts(SUPPORTED_WORLDS[:1], n_required=4), SEED)
        self.assertEqual((one.outcome, one.h1, one.mirror.status), (VD.NOT_ENOUGH, None, "PASS"))
        self.assertEqual(one.component_means, {"OC": O, "OR": T, "D": T})
        zero = analyze(make_attempts([], n_required=4), SEED)
        self.assertEqual((zero.outcome, zero.h1, zero.component_means, zero.mirror.status), (VD.NOT_ENOUGH, None, None, "NOT_EVALUABLE"))
        self.assertEqual(zero.attempts.n_attempts, 64)

    def test_a_failed_check_before_the_loop_is_invalid_and_no_number_is_kept(self):
        with mock.patch.object(P, "_production_values", side_effect=AssertionError("no performance after a failed check")):
            res = analyze(None, SEED, Failure("CHAIN_SALT_FILE", "chain"))
        self.assertEqual((res.outcome, res.invalid), (VD.INVALID, (("CHAIN_SALT_FILE", "chain"),)))
        self.assertEqual((res.h1, res.lower_bound, res.component_means, res.world_values, res.mirror), (None, None, None, (), None))
        self.assertIsNone(res.attempts)
        res = analyze(make_attempts(SUPPORTED_WORLDS), SEED, Failure("SEED_CHECK", "seeds"))  # a failure before the loop wins
        self.assertEqual((res.outcome, res.failure.code), (VD.INVALID, "SEED_CHECK"))

    def test_an_invalid_loop_result_is_invalid(self):
        res = analyze(make_attempts(SUPPORTED_WORLDS, failure=Failure("F3", "attempt 2", 2, 1)), SEED)
        self.assertEqual((res.outcome, res.invalid), (VD.INVALID, (("F3", "attempt 2"),)))
        self.assertEqual((res.failure.attempt, res.failure.fold), (2, 1))
        self.assertIsNone(res.h1)

    def test_a_disagreeing_fidelity_control_after_the_loop_makes_the_run_invalid_without_numbers(self):
        for name, code in (("f5", "F5"), ("f7", "F7")):
            with mock.patch.object(P.FID, name, return_value=["a planned disagreement"]):
                res = analyze(make_attempts(SUPPORTED_WORLDS), SEED)
            self.assertEqual(res.outcome, VD.INVALID, name)
            self.assertIn((code, "selected worlds"), res.invalid)
            self.assertEqual((res.h1, res.lower_bound, res.component_means), (None, None, None))

    def test_a_broken_mirror_identity_makes_the_run_invalid(self):
        with mock.patch.object(P.MIRROR, "reverse_scores", side_effect=lambda s: dict(s)):
            res = analyze(make_attempts(SUPPORTED_WORLDS), SEED)
        self.assertEqual(res.outcome, VD.INVALID)
        self.assertIn(("MIRROR", "selected worlds"), res.invalid)

    def test_fail_fast_in_the_analysis_runs_no_later_check_and_records_the_fold(self):
        boom = AssertionError("a later check ran after the first failure")
        with mock.patch.object(P.FID, "f5", return_value=["world 0 fold 2: a component AUC differs"]),                 mock.patch.object(P.MIRROR, "check", side_effect=boom), mock.patch.object(P.FID, "f7", side_effect=boom),                 mock.patch.object(P.BOOT, "lower_bound", side_effect=boom):
            res = analyze(make_attempts(SUPPORTED_WORLDS), SEED)
        self.assertEqual((res.outcome, res.failure), (VD.INVALID, Failure("F5", "selected worlds", None, 2)))
        with mock.patch.object(P.MIRROR, "reverse_scores", side_effect=lambda s: dict(s)),                 mock.patch.object(P.FID, "f7", side_effect=boom), mock.patch.object(P.BOOT, "lower_bound", side_effect=boom):
            res = analyze(make_attempts(SUPPORTED_WORLDS), SEED)
        self.assertEqual(res.failure, Failure("MIRROR", "selected worlds"))  # F7 never ran
        with mock.patch.object(P.FID, "f7", return_value=["world 1 fold 0: the reversed world values differ"]),                 mock.patch.object(P.BOOT, "lower_bound", side_effect=boom):
            res = analyze(make_attempts(SUPPORTED_WORLDS), SEED)
        self.assertEqual(res.failure, Failure("F7", "selected worlds", None, 0))  # the bootstrap never ran

    def test_incomplete_attempts_are_no_outcome(self):
        from dataclasses import replace

        short = replace(make_attempts(SUPPORTED_WORLDS[:3], n_required=4, max_attempts=10), max_attempts=64)  # 10 of 64 attempts made
        with self.assertRaises(ValueError):
            analyze(short)


class FixedTextTests(unittest.TestCase):
    """Every fixed text of the report is compared with PREREG_v0.6.md, whitespace and quote markers aside."""

    def test_the_scope_text_is_the_authors_text_of_section_1(self):
        for paragraph in R.SCOPE_TEXT:
            self.assertIn(norm(paragraph), PREREG_N)
        self.assertEqual(len(R.SCOPE_TEXT), 5)

    def test_the_expected_result_text_is_the_authors_text_of_section_2(self):
        for paragraph in R.EXPECTED_TEXT:
            self.assertIn(norm(paragraph), PREREG_N)
        self.assertEqual(len(R.EXPECTED_TEXT), 3)

    def test_the_paragraphs_come_in_the_order_of_the_prereg(self):
        for paragraphs, count in ((R.SCOPE_TEXT, 5), (R.EXPECTED_TEXT, 3), (R.LIMITATIONS_TEXT, 3)):
            positions = [PREREG_N.find(norm(paragraph)) for paragraph in paragraphs]
            self.assertEqual(len(positions), count)
            self.assertNotIn(-1, positions)
            self.assertEqual(positions, sorted(set(positions)))

    def test_the_sentences_of_section_4(self):
        self.assertEqual(R.INVALID_SENTENCE, prereg_sentence("No verdict: the prespecified validity check"))
        self.assertEqual(R.NOT_ENOUGH_SENTENCE, prereg_sentence("Not enough eligible worlds:"))
        self.assertEqual(R.SUPPORTED_SENTENCE, prereg_sentence("H1 is supported:"))
        self.assertEqual(R.NOT_SUPPORTED_SENTENCE, prereg_sentence("H1 is not supported:"))
        self.assertIn(norm(R.CONDITIONAL_SENTENCE), PREREG_N)
        self.assertIn(R.SCOPE_HEADING_PARTIAL, PREREG_N)
        self.assertIn(norm(R.COMPONENT_NOTE), PREREG_N)

    def test_the_blocks_of_section_4(self):
        self.assertIn(norm(R.MIRROR_TEXT), PREREG_N)
        self.assertIn(norm(R.DISCORDANCE_TEXT), PREREG_N)
        self.assertIn(norm(R.HB_TEXT), PREREG_N)
        for paragraph in R.LIMITATIONS_TEXT:
            self.assertIn(norm(paragraph), PREREG_N)
        self.assertEqual(len(R.LIMITATIONS_TEXT), 3)

    def test_the_prereg_has_only_these_four_outcome_sentences(self):
        self.assertEqual(len(re.findall(r'"H1 is (?:not )?supported:', PREREG_N)), 2)


class FormatTests(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(R.fmt_auc(Fr(5, 9)), "0.556")
        self.assertEqual(R.fmt_auc(Fr(1, 2)), "0.500")
        self.assertEqual(R.fmt_auc(Fr(1)), "1.000")
        self.assertEqual(R.fmt_t(3.4567), "3.46")
        self.assertEqual(R.fmt_t(-1.15), "-1.15")
        self.assertEqual(R.fmt_t(-0.004), "0.00")
        self.assertEqual(R.fmt_t(0.0), "0.00")
        self.assertEqual(R.fmt_t(math.inf, 30, True), "+∞ (all 30 world values equal)")
        self.assertEqual(R.fmt_t(-math.inf, 30, True), "−∞ (all 30 world values equal)")
        self.assertEqual(R.fmt_t(0.0, 30, True), "0.00 (zero-variance convention)")
        self.assertEqual(R.fmt_t(0.0, 30, False), "0.00")
        self.assertEqual(R.p_clause(0.05), "p = 0.0500")
        self.assertEqual(R.p_clause(0.0001), "p = 0.0001")
        self.assertEqual(R.p_clause(0.00009999), "p < 0.0001")
        self.assertEqual(R.p_clause(0.0), "p < 0.0001")
        self.assertEqual(R.p_clause(1.0), "p = 1.0000")
        self.assertEqual(R.p_clause(0.5), "p = 0.5000")
        self.assertEqual(R.fmt_p(0.05), "0.0500")
        self.assertEqual(R.fmt_p(0.0001), "0.0001")
        self.assertEqual(R.fmt_p(0.00009999), "< 0.0001")
        self.assertEqual(R.fmt_p(0.0), "< 0.0001")
        self.assertEqual(R.fmt_p(1.0), "1.0000")
        self.assertEqual(R.fmt_rate(Fr(29, 64)), "0.4531")


def expected_sentence(template: str, **values) -> str:
    out = template
    if "p" in values:  # the fixed sentence reads "p = ⟨p⟩"; a value below 0.0001 reads "p < 0.0001", never "p = < 0.0001"
        out = out.replace("p = ⟨p⟩", values.pop("p"))
    for key, value in values.items():
        out = out.replace(f"⟨{key}⟩", str(value))
    return out


class ReportTests(unittest.TestCase):
    def report(self, worlds, seed=SEED, **kw):
        res = analyze(make_attempts(worlds, **kw), seed)
        return res, R.lines(res.outcome, P.report_data(res), h3_lines=(), h2_lines=(), further_lines_=())  # hand-built records: no phase-2 blocks

    def test_the_supported_report(self):
        res, lines = self.report(SUPPORTED_WORLDS)
        p_text = R.fmt_p(res.h1.p)
        expected = expected_sentence(prereg_sentence("H1 is supported:"), a="0.792", N=4, t="12.12", p="p = " + p_text,
                                     b=R.fmt_auc(res.lower_bound), **{"N−1": 3})
        self.assertEqual(lines[:3], [R.FIRST_LINE, "", expected])
        self.assertIn("mean 0.792 over 4 eligible worlds", lines[2])
        self.assertIn("t(3) = 12.12", lines[2])
        # p from the closed form of the Student distribution with 3 degrees of freedom
        u = math.sqrt(147.0) / math.sqrt(3.0)
        p = 0.5 - (u / (1 + u * u) + math.atan(u)) / math.pi
        self.assertEqual(p_text, f"{p:.4f}")
        self.assertEqual(lines[3], "Zero-variance case: did not occur.")  # directly after the verdict sentence
        text = "\n".join(lines)
        for block in R.SCOPE_TEXT + R.EXPECTED_TEXT + R.LIMITATIONS_TEXT + (R.MIRROR_TEXT, R.HB_TEXT, R.COMPONENT_NOTE):
            self.assertIn(block, lines)
        self.assertNotIn(R.DISCORDANCE_TEXT, text)  # only if it occurs
        self.assertNotIn("Not enough eligible worlds", text)

    def test_the_blocks_come_in_the_order_of_section_4(self):
        _, lines = self.report(DISCORDANT_WORLDS)
        order = [R.SCOPE_TEXT[0], R.EXPECTED_TEXT[0], R.COMPONENT_NOTE, R.MIRROR_TEXT, R.DISCORDANCE_TEXT, R.HB_TEXT, R.LIMITATIONS_TEXT[0]]
        positions = [lines.index(x) for x in order]
        self.assertEqual(positions, sorted(positions))
        self.assertTrue(lines[2].startswith("H1 is not supported:"))

    def test_the_later_phase_hooks_print_nothing_unless_filled(self):
        res = analyze(make_attempts(SUPPORTED_WORLDS), SEED)
        data = P.report_data(res)
        plain = R.lines(res.outcome, data, h3_lines=(), h2_lines=(), further_lines_=())
        filled = R.lines(res.outcome, data, h3_lines=["H3 block"], h2_lines=["H2 block"], further_lines_=())
        self.assertEqual([x for x in filled if x not in plain and x != ""], ["H3 block", "H2 block"])
        self.assertLess(filled.index("H3 block"), filled.index("H2 block"))
        self.assertLess(filled.index(R.MIRROR_TEXT), filled.index("H3 block"))
        self.assertLess(filled.index("H2 block"), filled.index(R.HB_TEXT))

    def test_the_not_supported_report_and_the_degenerate_sentence(self):
        res, lines = self.report(NOT_SUPPORTED_WORLDS)
        self.assertEqual(lines[2], expected_sentence(prereg_sentence("H1 is not supported:"), a="0.500", N=4, t="0.00", p="p = 0.5000",
                                                     b=R.fmt_auc(res.lower_bound), **{"N−1": 3}))
        res, lines = self.report([[(O, T, T)] * 4] * 4)
        self.assertEqual(lines[2], expected_sentence(prereg_sentence("H1 is supported:"), a="0.833", N=4,
                                                     t="+∞ (all 4 world values equal)", p="p < 0.0001", b="0.833", **{"N−1": 3}))
        self.assertEqual(lines[3], "Zero-variance case: occurred (all world values equal); the convention of §3.2 was applied.")
        _, lines = self.report([[(H, H, H)] * 4] * 4)  # t = 0 at the reference: the convention, p = 0.5
        self.assertEqual(lines[2], expected_sentence(prereg_sentence("H1 is not supported:"), a="0.500", N=4,
                                                     t="0.00 (zero-variance convention)", p="p = 0.5000", b="0.500", **{"N−1": 3}))
        _, lines = self.report([[(Fr(0), Q, Q)] * 4] * 4)
        self.assertIn("t(3) = −∞ (all 4 world values equal), p = 1.0000;", lines[2])

    def test_the_discordance_block_appears_only_when_it_occurs_in_either_direction(self):
        _, lines = self.report(DISCORDANT_WORLDS)
        self.assertIn(R.DISCORDANCE_TEXT, lines)
        with mock.patch.object(P.BOOT, "lower_bound", return_value=Fr(2, 5)):
            _, lines = self.report(SUPPORTED_WORLDS)
        self.assertIn(R.DISCORDANCE_TEXT, lines)
        _, lines = self.report(SUPPORTED_WORLDS)
        self.assertNotIn(R.DISCORDANCE_TEXT, lines)

    def test_the_partial_sample_report(self):
        res, lines = self.report(SUPPORTED_WORLDS[:3], n_required=4)
        text = "\n".join(lines)
        self.assertEqual(lines[:3], [R.FIRST_LINE, "", expected_sentence(prereg_sentence("Not enough eligible worlds:"), n_e=3, M=64, N=4)])
        self.assertIn(R.CONDITIONAL_SENTENCE, lines)
        self.assertIn(R.SCOPE_HEADING_PARTIAL, lines)
        self.assertLess(lines.index(R.SCOPE_HEADING_PARTIAL), lines.index(R.SCOPE_TEXT[0]))
        self.assertIn(R.HB_TEXT, lines)
        self.assertEqual(lines.count(R.LIMITATIONS_TEXT[2]), 1)
        self.assertIn("Attempts: 64 of at most 64; eligible: 3; eligibility rate: 0.0469.", lines)
        self.assertIn("Rejection reasons: generation failures 61; validity rejections 0; ineligible worlds 0.", lines)
        # OC values 1, 1, 3/4: mean 11/12, SD 0.1443, median 1, hinges 7/8 and 1; OR and D are 3/4 in every world
        self.assertIn("OC: mean 0.917, SD 0.144, median 1.000, Q1 0.875, Q3 1.000", lines)
        self.assertIn("OR: mean 0.750, SD 0.000, median 0.750, Q1 0.750, Q3 0.750", lines)
        self.assertIn("D: mean 0.750, SD 0.000, median 0.750, Q1 0.750, Q3 0.750", lines)
        for absent in (R.EXPECTED_TEXT[0], "t(", "p =", "p <", "bootstrap lower bound", "H1 is supported", "H1 is not supported"):
            self.assertNotIn(absent, text)
        self.assertIn("Mirror identity (AUCs only; no t-statistic): verified.", lines)

    def test_the_partial_report_with_zero_worlds(self):
        _, lines = self.report([], n_required=4)
        self.assertEqual(lines[:3], [R.FIRST_LINE, "", "Not enough eligible worlds: 0 of 64 attempts were eligible, 4 required; no verdict on H1."])
        self.assertIn("Component AUCs: not computable (no eligible world).", lines)
        self.assertIn("Mirror identity: not evaluable (no eligible world).", lines)
        self.assertNotIn("Mirror identity (AUCs only; no t-statistic): verified.", lines)

    def test_the_partial_report_lists_the_rejection_reasons(self):
        from audit.v06.confirm.attempts import AttemptRecord, AttemptsResult

        attempts = tuple([AttemptRecord(i, "generation_failed") for i in range(3)] + [AttemptRecord(3 + i, "invalid", reason="pcm_unusable")
                                                                                      for i in range(2)]
                         + [AttemptRecord(5, "invalid", reason="h_too_small"),
                            AttemptRecord(6, "ineligible", failures=((0, "OC"), (2, "OC"), (1, "D")))])
        res = P.analyze(AttemptsResult(attempts, (), (), 30, 7), SEED)
        lines = R.lines(res.outcome, P.report_data(res))
        self.assertIn("Rejection reasons: generation failures 3; validity rejections 3; ineligible worlds 1.", lines)
        self.assertIn("Validity rejections by reason: h_too_small 1, pcm_unusable 2.", lines)
        self.assertIn("Ineligible worlds that failed in a component: OC 1, OR 0, D 1.", lines)

    def test_the_invalid_report_prints_only_the_first_failure_and_the_counters(self):
        res = analyze(make_attempts(SUPPORTED_WORLDS), SEED, Failure("F3", "attempt 2", 2, 1))
        lines = R.lines(res.outcome, P.report_data(res))
        self.assertEqual(lines, [
            "No verdict: the prespecified validity check F3 failed at attempt 2.",
            "Failed check: F3; stage: attempt 2; attempt: 2; fold: 1.",
            "Attempts made: 4.", "Generation failures: 0.", "Validity rejections: 0.", "Ineligible worlds: 0.", "Eligible worlds: 4.",
            "Eligibility of attempt 2: not yet evaluated.",
            "Run-validity status: invalid."])

    def test_even_a_data_object_full_of_numbers_prints_no_performance_number(self):
        full = P.report_data(analyze(make_attempts(SUPPORTED_WORLDS), SEED))  # a valid result: h1, bounds and summaries present
        full.invalid, full.failure = (("MIRROR", "selected worlds"),), Failure("MIRROR", "selected worlds")
        lines = R.lines(VD.INVALID, full)
        text = "\n".join(lines)
        for absent in ("0.792", "12.12", "AUC", "t(", "p =", "p <", "bootstrap", "supported", "0.5000", "scope", "expected", "mean"):
            self.assertNotIn(absent, text)
        self.assertEqual(lines[1], "Failed check: MIRROR; stage: selected worlds; attempt: not applicable; fold: not applicable.")
        self.assertNotIn("Eligibility of attempt", text)  # the failure has no attempt

    def test_a_failure_before_any_attempt_prints_every_counter_as_not_yet_evaluated(self):
        res = analyze(None, SEED, Failure("CHAIN_SALT_FILE", "chain"))
        lines = R.lines(res.outcome, P.report_data(res))
        self.assertEqual(lines, [
            "No verdict: the prespecified validity check CHAIN_SALT_FILE failed at chain.",
            "Failed check: CHAIN_SALT_FILE; stage: chain; attempt: not applicable; fold: not applicable.",
            "Attempts made: not yet evaluated.", "Generation failures: not yet evaluated.",
            "Validity rejections: not yet evaluated.", "Ineligible worlds: not yet evaluated.",
            "Eligible worlds: not yet evaluated.", "Run-validity status: invalid."])
        self.assertNotIn("0", "\n".join(lines).replace("CHAIN_SALT_FILE", ""))  # never a zero for a counter not computed

    def test_fold_not_applicable_only_for_a_check_that_is_not_tied_to_a_fold(self):
        from audit.v06.confirm import fidelity as FID

        # the fold is read from the first problem: a particular fold prints its id, a split or a world-level problem prints none
        cases = [("F1", ["the fold assignment differs on 3 atom(s)"], None), ("F2", ["fold 0 training: n_s, c_s or d_s differs"], 0),
                 ("F3", ["fold 2: 1 score(s) differ"], 2), ("F4", ["fold 3: arm L: 2 group(s) differ"], 3),
                 ("F5", ["world 4 fold 1: a component AUC differs"], 1), ("F5", ["world 4: the world value differs"], None),
                 ("F7", ["world 0 fold 3: the reversed AUC is not 1 - AUC"], 3), ("F7", ["the reversed t statistic is not the negative"], None)]
        for code, problems, fold in cases:
            self.assertEqual(FID.result(code, problems).fold, fold, problems)
            res = analyze(make_attempts(SUPPORTED_WORLDS), SEED, Failure(code, "attempt 3", 3, fold))
            lines = R.lines(res.outcome, P.report_data(res))
            expected = "not applicable" if fold is None else str(fold)
            self.assertEqual(lines[1], f"Failed check: {code}; stage: attempt 3; attempt: 3; fold: {expected}.")

    def test_counters_up_to_the_stop_when_f1_to_f4_fail_at_attempt_i(self):
        from audit.v06.confirm.attempts import AttemptRecord, AttemptsResult

        failure = Failure("F2", "attempt 5", 5, 3)
        attempts = tuple([AttemptRecord(0, "generation_failed"), AttemptRecord(1, "invalid", reason="pcm_unusable"),
                          AttemptRecord(2, "eligible"), AttemptRecord(3, "ineligible", failures=((0, "OC"),)),
                          AttemptRecord(4, "generation_failed"), AttemptRecord(5, "run_invalid")])
        res = analyze(AttemptsResult(attempts, (2,), (failure.as_pair(),), 30, 64, (), failure), SEED)
        lines = R.lines(res.outcome, P.report_data(res))
        self.assertEqual(lines[1:], [
            "Failed check: F2; stage: attempt 5; attempt: 5; fold: 3.",
            "Attempts made: 6.", "Generation failures: 2.", "Validity rejections: 1.", "Ineligible worlds: 1.", "Eligible worlds: 1.",
            "Eligibility of attempt 5: not yet evaluated.", "Run-validity status: invalid."])

    def test_an_unknown_outcome_is_refused(self):
        with self.assertRaises(ValueError):
            R.lines("maybe", R.ReportData())

    def test_report_data_of_an_h1_result_built_by_hand(self):
        sums = {"OC": summarize([Fr(7, 10)] * 30), "OR": summarize([Fr(6, 10)] * 30), "D": summarize([Fr(5, 10)] * 30)}
        data = R.ReportData(n_attempts=41, n_eligible=30, n_required=30, max_attempts=64, h1=H1Result(
            30, 29, Fr(61, 100), Fr(1, 400), 3.456, 0.00123, 1.699, True, False), lower_bound=Fr(571, 1000),
            component_summaries=sums, mirror_status="PASS")
        lines = R.lines(VD.SUPPORTED, data, h3_lines=(), h2_lines=(), further_lines_=())  # a hand-built ReportData has no phase-2 result
        self.assertEqual(lines[2], expected_sentence(prereg_sentence("H1 is supported:"), a="0.610", N=30, t="3.46", p="p = 0.0012",
                                                     b="0.571", **{"N−1": 29}))
        self.assertIn("OC: mean 0.700, SD 0.000, median 0.700, Q1 0.700, Q3 0.700", lines)
        self.assertIn("Zero-variance case: did not occur.", lines)


class RepairTextTests(unittest.TestCase):
    """The repairs after the final blind review (2026-12-23): the first line, the stop sentence and the line under block 3."""

    def report(self, worlds, **kw):
        res = analyze(make_attempts(worlds, **kw), SEED)
        return R.lines(res.outcome, P.report_data(res), h3_lines=(), h2_lines=(), further_lines_=())

    def test_the_first_line_of_outcomes_2_to_4_is_the_prereg_sentence_and_an_invalid_report_has_none(self):
        self.assertIn(f'"{R.FIRST_LINE}"', PREREG_N)
        for worlds, kw in ((SUPPORTED_WORLDS, {}), (NOT_SUPPORTED_WORLDS, {}), (SUPPORTED_WORLDS[:3], {"n_required": 4})):
            lines = self.report(worlds, **kw)
            self.assertEqual(lines[:2], [R.FIRST_LINE, ""])
            self.assertEqual(lines.count(R.FIRST_LINE), 1)
        res = analyze(make_attempts(SUPPORTED_WORLDS), SEED, Failure("F3", "attempt 2", 2, 1))
        self.assertNotIn(R.FIRST_LINE, R.lines(res.outcome, P.report_data(res)))

    def test_a_crash_or_an_interruption_stopped_the_run_and_no_check_failed(self):
        self.assertEqual(R.STOPPED_SENTENCE, prereg_sentence("No verdict: the run stopped at"))
        for code in ("CRASH_ValueError", "CRASH_RunLogError", "INTERRUPT"):
            res = analyze(None, SEED, Failure(code, "execution"))
            lines = R.lines(res.outcome, P.report_data(res))
            self.assertEqual(lines[0], f"No verdict: the run stopped at execution ({code}).")
            self.assertNotIn("validity check", " ".join(lines))
        for code in ("F3", "CHAIN_SALT_FILE", "PRERUN_OSError", "SCORE_INVARIANT", "PYTHON_PATH"):  # a check, or a failed pre-run check
            res = analyze(None, SEED, Failure(code, "somewhere"))
            self.assertEqual(R.lines(res.outcome, P.report_data(res))[0],
                             f"No verdict: the prespecified validity check {code} failed at somewhere.")

    def test_the_line_under_block_3_names_the_components_at_or_below_one_half(self):
        self.assertIn('"' + R.COMPONENT_LOW_SENTENCE + '"', PREREG_N)
        data = R.ReportData(n_attempts=30, n_eligible=30, h1=H1Result(30, 29, Fr(61, 100), Fr(1, 400), 3.456, 0.00123, 1.699, True, False),
                            lower_bound=Fr(571, 1000), mirror_status="PASS")
        cases = [(("0.7", "0.6", "0.51"), None), (("0.5", "0.6", "0.7"), "OC"), (("0.6", "0.4", "0.5"), "OR and D"),
                 (("0.1", "0.2", "0.3"), "OC, OR and D"), (("0.6", "1/2 + 1e-30", "0.6"), None)]
        for values, names in cases:
            means = [Fr(1, 2) + Fr(1, 10 ** 30) if "+" in v else Fr(v) for v in values]  # compared exactly, not as printed
            data.component_summaries = {g: summarize([m] * 30) for g, m in zip(("OC", "OR", "D"), means)}
            for outcome in (VD.SUPPORTED, VD.NOT_SUPPORTED):
                lines = R.lines(outcome, data, h3_lines=(), h2_lines=(), further_lines_=())
                after = lines[lines.index(R.COMPONENT_NOTE) + 1]
                self.assertEqual(after, "" if names is None else f"The mean AUC of {names} is at or below 0.50.", values)

    def test_the_line_under_block_3_is_not_printed_in_the_partial_sample(self):
        lines = self.report([[(Fr(0), Q, Q)] * 4] * 3, n_required=4)
        self.assertNotIn("is at or below 0.50", " ".join(lines))


class SummaryLineTests(unittest.TestCase):
    def test_fmt_summary(self):
        self.assertEqual(R.fmt_summary(summarize([])), "not computable (no value)")
        self.assertEqual(R.fmt_summary(summarize([Fr(3, 5)])), "mean 0.600, SD undefined, median 0.600, Q1 0.600, Q3 0.600")
        self.assertEqual(R.fmt_summary(summarize([Fr(1, 2), Fr(3, 4)])), "mean 0.625, SD 0.177, median 0.625, Q1 0.500, Q3 0.750")

    def test_thirty_values_print_the_eighth_and_the_twenty_third_as_the_hinges(self):
        s = summarize([Fr(k, 64) for k in range(1, 31)])
        # mean 31/128 = 0.2422, sample SD of 1..30 = sqrt(30 * 31 / 12) = 8.8034, over 64 = 0.1376, median 0.2422, Q1 = 8/64 = 0.125, Q3 = 23/64 = 0.3594
        self.assertEqual(R.fmt_summary(s), "mean 0.242, SD 0.138, median 0.242, Q1 0.125, Q3 0.359")

    def test_the_zero_variance_lines(self):
        self.assertEqual(R.zero_variance_line(False), "Zero-variance case: did not occur.")
        self.assertEqual(R.zero_variance_line(True),
                         "Zero-variance case: occurred (all world values equal); the convention of §3.2 was applied.")
        self.assertIn("Zero-variance case: did not occur.", PREREG_N)
        self.assertIn("Zero-variance case: occurred (all world values equal); the convention of §3.2 was applied.", PREREG_N)

    def test_the_subset_line(self):
        self.assertEqual(R.subset_zero_variance_line([]), "Zero-variance status: not evaluable (N < 2).")
        self.assertEqual(R.subset_zero_variance_line([Fr(1, 2)]), "Zero-variance status: not evaluable (N < 2).")
        self.assertEqual(R.subset_zero_variance_line([Fr(3, 5), Fr(3, 5)]), R.zero_variance_line(True))
        self.assertEqual(R.subset_zero_variance_line([Fr(3, 5), Fr(3, 5) + Fr(1, 10 ** 30)]), R.zero_variance_line(False))
        self.assertIn("Zero-variance status: not evaluable (N < 2).", PREREG_N)


if __name__ == "__main__":
    unittest.main()
