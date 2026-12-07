"""A26, A29, A30 (PREREG_v0.6 section 4, blocks 6 and 7; section 3.3): the H3 and H2 blocks of the report and their place in the
outcomes. Every fixed sentence is checked by reading prereg/PREREG_v0.6.md; the numbers by the hand-built fixture world (L 5/6, S 1/2,
E 1/2: dH2 = dH3 = 1/3, dHet = 0); the formatting by the rules of U4 and U5. Synthetic fixtures only."""

import re
import unittest
from unittest import mock
from fractions import Fraction as Fr
from pathlib import Path

from audit.v06.confirm import attempts as AT
from audit.v06.confirm import h2 as H2
from audit.v06.confirm import h3 as H3
from audit.v06.confirm import primary as P
from audit.v06.confirm import report as R
from audit.v06.confirm import verdict as VD
from audit.v06.confirm.failure import Failure
from audit.v06.ttest import t_crit_95
from tests.test_v06_confirm_common import make_attempts
from tests.test_v06_confirm_desc_common import fixture_labels, fixture_record, fixture_t2
from tests.test_v06_confirm_report import PREREG_N, norm

SEED = 2451656541
CRIT1 = t_crit_95(1)


def fixture_attempts(n_eligible: int, n_required: int, pad: int = 0):
    """n_eligible identical eligible fixture worlds (genuine world records, hand-written labels), then `pad` generation failures."""
    attempts = []
    for i in range(n_eligible):
        attempts.append(AT.AttemptRecord(i, "eligible", record=fixture_record(), labels=fixture_labels(), t2=fixture_t2()))
    for i in range(pad):
        attempts.append(AT.AttemptRecord(n_eligible + i, "generation_failed"))
    return AT.AttemptsResult(tuple(attempts), tuple(range(n_eligible)), (), n_required, max(n_required, len(attempts)), (), None)


def run(n_eligible, n_required, pad=0, **kw):
    res = P.analyze(fixture_attempts(n_eligible, n_required, pad), SEED, crit=CRIT1, **kw)
    return res, R.lines(res.outcome, P.report_data(res))


class FixedTextTests(unittest.TestCase):
    def test_every_fixed_sentence_occurs_verbatim_in_the_prereg(self):
        for name in ("H3_MANDATORY_TEXT", "H3_NO_INFERENCE_TEXT", "H2_IDENTITY_TEXT", "F6_WITHHELD_NOTICE"):
            self.assertIn(norm(getattr(R, name)), PREREG_N, name)
        self.assertIn(norm(R.H2_MEANING_TEXT.rstrip(".")), PREREG_N)
        self.assertIn("(its one-sided 95% Wilson upper bound was 0.3995)", PREREG_N)
        self.assertIn("(its one-sided 95% Wilson upper bound was 0.3995)", R.K0_NOTE)

    def test_the_k0_diagnostic_is_historical_and_never_presented_as_computed_on_the_runs_worlds(self):
        self.assertIn("763 of 2,000", R.H3_MANDATORY_TEXT)
        self.assertIn("0.3995", R.K0_NOTE)
        self.assertIn("historical", R.K0_NOTE)
        self.assertIn("not computed on this run's worlds", R.K0_NOTE)
        self.assertIn("Run 3", R.H3_MANDATORY_TEXT)
        for text in (R.H3_MANDATORY_TEXT, R.K0_NOTE):
            self.assertNotIn("computed on this run's worlds", text.replace("not computed on this run's worlds", ""))
        self.assertIn("is not subtracted from the H3 difference", R.H3_MANDATORY_TEXT)  # no K0 correction

    def test_the_mandatory_text_is_the_authors_not_the_run_3_sentence(self):
        self.assertTrue(R.H3_MANDATORY_TEXT.startswith("The matched within-pair H3 comparison is reported descriptively and "
                                                       "independently of H1."))
        self.assertIn("K0 is not the full H3 null, not a nominal type-I calibration, and not a correction distribution", R.H3_MANDATORY_TEXT)


class FullRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.lines = run(2, 2)  # two identical fixture worlds: a zero-variance, supported H1

    def test_the_descriptive_results_are_by_hand(self):
        h3, h2 = self.res.h3, self.res.h2
        self.assertEqual((h3.n, h2.n), (2, 2))
        s = h3.summaries["macro"]
        self.assertEqual((s.mean, s.median, s.q1, s.q3, s.sd), (Fr(1, 3), Fr(1, 3), Fr(1, 3), Fr(1, 3), 0.0))
        self.assertEqual(h3.summaries["OC"].mean, 0)
        self.assertEqual((h3.summaries["OR"].mean, h3.summaries["D"].mean), (Fr(1, 2), Fr(1, 2)))
        m = h2.summaries["macro"]
        self.assertEqual((m["H2"].mean, m["H3"].mean, m["Het"].mean), (Fr(1, 3), Fr(1, 3), Fr(0)))
        self.assertTrue(all(h2.mean_identity.values()))
        self.assertEqual(h2.intervals, {"H2": (Fr(1, 3), Fr(1, 3)), "Het": (Fr(0), Fr(0))})  # world level, two identical worlds
        self.assertTrue(self.res.f6.ok)  # the fixture check and the independent estimator on both worlds

    def test_blocks_6_and_7_come_after_the_mirror_identity_and_before_hb(self):
        text = "\n".join(self.lines)
        i_mirror, i_h3, i_h2, i_hb = (text.index(x) for x in ("Mirror identity", "H3, descriptive", "H2, descriptive", "\nHB\n"))
        self.assertLess(i_mirror, i_h3)
        self.assertLess(i_h3, i_h2)
        self.assertLess(i_h2, i_hb)
        self.assertEqual(self.res.outcome, VD.SUPPORTED)

    def test_the_h3_block_prints_the_summaries_with_three_decimals_and_the_authors_text(self):
        text = "\n".join(self.lines)
        self.assertIn("world value (macro-AUC): mean 0.333, SD 0.000, median 0.333, Q1 0.333, Q3 0.333", text)
        self.assertIn("OC: mean 0.000, SD 0.000, median 0.000, Q1 0.000, Q3 0.000", text)
        self.assertIn("OR: mean 0.500, SD 0.000, median 0.500, Q1 0.500, Q3 0.500", text)
        self.assertIn(R.H3_MANDATORY_TEXT, self.lines)
        self.assertIn(R.H3_NO_INFERENCE_TEXT, self.lines)
        self.assertIn(R.K0_NOTE, self.lines)
        block = self.lines[self.lines.index("H3, descriptive"):self.lines.index("H2, descriptive")]
        self.assertFalse(any(re.search(r"\bp\s*[=<]|bootstrap interval of|\[0\.", line) for line in block if line not in (R.H3_NO_INFERENCE_TEXT,)))

    def test_the_h2_block_states_the_identity_of_the_means_the_sentence_and_the_two_intervals(self):
        text = "\n".join(self.lines)
        self.assertIn(R.H2_IDENTITY_TEXT, self.lines)
        self.assertIn("Number of eligible worlds: 2.", self.lines)
        self.assertIn("world value (macro-AUC): identity of the means holds exactly (ΔH2 0.333 = ΔH3 0.333 + ΔHeterogeneity 0.000)", text)
        self.assertIn("  ΔH2: mean 0.333, SD 0.000, median 0.333, Q1 0.333, Q3 0.333", text)
        self.assertIn("  ΔHeterogeneity: mean 0.000, SD 0.000, median 0.000, Q1 0.000, Q3 0.000", text)
        self.assertIn("Two-sided 95% percentile bootstrap intervals, world level (descriptive; none for ΔH3, none per component):", text)
        self.assertIn("ΔH2 [0.333, 0.333]", self.lines)
        self.assertIn("ΔHeterogeneity [0.000, 0.000]", self.lines)
        block = self.lines[self.lines.index("H2, descriptive"):self.lines.index("HB")]
        self.assertEqual(sum(1 for line in block if "[" in line), 2)  # exactly two intervals, both at the world level
        self.assertFalse(any("pure architectural effect" in line and line != R.H2_IDENTITY_TEXT for line in block))
        self.assertFalse(any("ΔH3 [" in line for line in block))  # no interval for ΔH3

    def test_f6_passing_every_planned_h3_and_h2_quantity_is_published(self):
        res, lines = run(2, 2)
        self.assertTrue(res.f6.ok)
        self.assertEqual(lines.count(R.F6_WITHHELD_NOTICE), 0)  # the notice never appears when F6 passes
        self.assertNotIn("withheld", chr(10).join(lines))
        h3_block = lines[lines.index("H3, descriptive"):lines.index("H2, descriptive")]
        for name in ("world value (macro-AUC)", "OC", "OR", "D"):  # the world-level difference and the three component differences
            self.assertTrue(any(line.startswith(name + ": mean ") for line in h3_block), name)
        for text in (R.H3_MANDATORY_TEXT, R.H3_NO_INFERENCE_TEXT, R.K0_NOTE):
            self.assertIn(text, h3_block)
        h2_block = lines[lines.index("H2, descriptive"):lines.index("HB")]
        for name in ("world value (macro-AUC)", "OC", "OR", "D"):  # the identity line and the three summaries of every level
            self.assertTrue(any(line.startswith(name + ": identity of the means holds exactly") for line in h2_block), name)
        for quantity in ("ΔH2", "ΔH3", "ΔHeterogeneity"):
            self.assertEqual(sum(1 for line in h2_block if line.startswith(f"  {quantity}: mean ")), 4, quantity)  # world value + 3 components
        self.assertIn(R.H2_IDENTITY_TEXT, h2_block)
        self.assertIn("ΔH2 [0.333, 0.333]", h2_block)
        self.assertIn("ΔHeterogeneity [0.000, 0.000]", h2_block)
        self.assertEqual((res.h3.n, res.h2.n, res.outcome), (2, 2, VD.SUPPORTED))


class PartialSampleTests(unittest.TestCase):
    def test_outcome_2_reports_h3_and_h2_without_a_bootstrap_interval_or_an_h1_test(self):
        from unittest import mock

        with mock.patch.object(H2.BOOT, "interval", side_effect=AssertionError("a bootstrap interval was computed")):
            res, lines = run(2, 3, pad=3)  # two eligible of three required: not enough
        self.assertEqual(res.outcome, VD.NOT_ENOUGH)
        text = "\n".join(lines)
        self.assertIn("H3, descriptive", text)
        self.assertIn("H2, descriptive", text)
        self.assertNotIn("Two-sided 95% percentile", text)
        self.assertNotIn("bootstrap lower bound", text)  # H1's secondary bound (the Wilson bounds of T-2 are another thing)
        self.assertNotIn("p = ", text)
        self.assertIsNone(res.h1)
        self.assertIsNone(res.h2.intervals)
        i = {k: text.index(k) for k in ("Descriptive report on the eligible worlds obtained", "H3, descriptive", "H2, descriptive",
                                        "Prespecified H1 scope")}
        self.assertLess(i["Descriptive report on the eligible worlds obtained"], i["H3, descriptive"])
        self.assertLess(i["H3, descriptive"], i["H2, descriptive"])
        self.assertLess(i["H2, descriptive"], i["Prespecified H1 scope"])
        self.assertEqual(res.h3.n, 2)

    def test_partial_sample_the_h2_descriptive_report_with_the_number_of_worlds_and_no_interval(self):
        res, lines = run(2, 3, pad=3)
        block = lines[lines.index("H2, descriptive"):lines.index("", lines.index("H2, descriptive"))]
        self.assertIn(R.H2_IDENTITY_TEXT, block)
        self.assertIn("Number of eligible worlds: 2.", block)
        self.assertIn("  ΔH2: mean 0.333, SD 0.000, median 0.333, Q1 0.333, Q3 0.333", block)
        self.assertIn("world value (macro-AUC): identity of the means holds exactly (ΔH2 0.333 = ΔH3 0.333 + ΔHeterogeneity 0.000)", block)
        self.assertFalse(any("[" in line or "bootstrap" in line.lower() or "interval" in line.lower() for line in block))
        self.assertEqual(res.h2.n, 2)

    def test_zero_eligible_worlds_are_not_computable_and_nothing_is_imputed(self):
        res, lines = run(0, 30, pad=64)
        text = "\n".join(lines)
        self.assertEqual(res.outcome, VD.NOT_ENOUGH)
        self.assertIn("Delta_H3 = M_w(L) − M_w(S): not computable (no eligible world).", text)
        self.assertIn("ΔH2, ΔH3 and ΔHeterogeneity: not computable (no eligible world).", text)
        self.assertEqual((res.h3.n, res.h2.n), (0, 0))

    def test_one_eligible_world_has_a_single_value_and_an_undefined_sd(self):
        _, lines = run(1, 30, pad=63)
        text = "\n".join(lines)
        self.assertIn("world value (macro-AUC): mean 0.333, SD undefined, median 0.333, Q1 0.333, Q3 0.333", text)


class FullSampleIntervalTests(unittest.TestCase):
    def test_full_sample_exactly_two_h2_bootstrap_intervals_both_world_level(self):
        from unittest import mock

        real = H2.BOOT.interval
        calls = []
        with mock.patch.object(H2.BOOT, "interval", lambda values, index: calls.append(list(values)) or real(values, index)):
            res, lines = run(2, 2)
        self.assertEqual(len(calls), 2)  # one for the world-level dH2, one for the world-level dHeterogeneity
        self.assertEqual(sorted(calls), sorted([[Fr(1, 3)] * 2, [Fr(0)] * 2]))  # the hand values of the two identical fixture worlds
        self.assertEqual(set(res.h2.intervals), {"H2", "Het"})
        block = lines[lines.index("H2, descriptive"):lines.index("HB")]
        self.assertEqual([line for line in block if "[" in line], ["ΔH2 [0.333, 0.333]", "ΔHeterogeneity [0.000, 0.000]"])
        # the components keep their summaries, with no interval
        for g in ("OC", "OR", "D"):
            self.assertTrue(any(line.startswith(f"{g}: identity of the means") for line in block))


class BrokenIdentityTests(unittest.TestCase):
    """A broken H2 identity is a mathematical-implementation invariant (section 4, outcome 1; U6): a coded invalid run, never an
    uncaught exception and never a printed "FAILS"."""

    def check_invalid(self, res, lines, where):
        self.assertEqual(res.outcome, VD.INVALID)
        self.assertEqual(res.failure.code, "H2_IDENTITY")
        self.assertIn(where, res.failure.stage)
        self.assertEqual(res.invalid, (("H2_IDENTITY", res.failure.stage),))
        self.assertIsNone(res.h1)
        self.assertIsNone(res.h2)
        self.assertEqual(lines[0], f"No verdict: the prespecified validity check H2_IDENTITY failed at {res.failure.stage}.")
        text = chr(10).join(lines)
        for absent in ("0.333", "AUC", "t(", "p =", "H2, descriptive", "H3, descriptive", "supported", "FAILS"):
            self.assertNotIn(absent, text)
        self.assertEqual(lines[-1], "Run-validity status: invalid.")

    def test_a_broken_identity_of_one_world_is_an_invalid_run_with_its_own_code_and_place(self):
        broken = lambda l, s, e: {"H2": Fr(1), "H3": Fr(0), "Het": Fr(0)}  # dH2 != dH3 + dHet
        with mock.patch.object(H2, "decomposition", broken):
            res, lines = run(2, 2)
        self.check_invalid(res, lines, "level macro")
        self.assertEqual(res.failure.attempt, 0)  # the first selected world, by its attempt index

    def test_a_broken_identity_inside_the_decomposition_is_the_same_invalid_run(self):
        def raising(l, s, e):
            raise H2.IdentityBroken("broken")

        with mock.patch.object(H2, "decomposition", raising):
            res, lines = run(2, 2)
        self.check_invalid(res, lines, "level macro")

    def test_a_broken_identity_of_the_means_is_an_invalid_run(self):
        real = H2.summarize

        def summarize(worlds):
            summaries, identity = real(worlds)
            return summaries, {**identity, "OR": False}

        with mock.patch.object(H2, "summarize", summarize):
            res, lines = run(2, 2)
        self.check_invalid(res, lines, "(means), level OR")
        self.assertIsNone(res.failure.attempt)

    def test_the_report_has_no_fails_branch_and_refuses_a_broken_identity_data_object(self):
        res, lines = run(2, 2)
        h2 = lines[lines.index("H2, descriptive"):lines.index("HB")]  # the T-2 rows below legitimately use v0.5's HOLDS / FAILS words
        self.assertNotIn("FAILS", chr(10).join(h2))
        data = P.report_data(res)
        data.h2 = H2.H2Result(data.h2.worlds, data.h2.summaries, {**data.h2.mean_identity, "macro": False}, data.h2.intervals, data.h2.n)
        with self.assertRaises(ValueError):
            R.lines(res.outcome, data)
        import inspect

        self.assertNotIn("FAILS", inspect.getsource(R.h2_block))


class WithheldAndAbsentTests(unittest.TestCase):
    def test_f6_failing_withholds_the_h3_block_and_the_s_dependent_h2_quantities_the_run_stays_valid(self):
        res, lines = run(2, 2, f6_check=lambda worlds, attempts: ["fold 0: a permutation's macro-AUC differs"])
        self.assertFalse(res.f6.ok)
        self.assertEqual(res.outcome, VD.SUPPORTED)  # the run and the H1 verdict are untouched
        self.assertEqual(res.invalid, ())
        self.assertIsNone(res.h3)  # no H3 number is kept
        self.assertEqual(set(res.h2.summaries["macro"]), {"H2"})  # nor any S-dependent H2 number
        self.assertIsNone(res.h2.mean_identity)
        self.assertEqual(set(res.h2.intervals), {"H2"})
        i3, i2, ihb = lines.index("H3, descriptive"), lines.index("H2, descriptive"), lines.index("HB")
        self.assertEqual(lines[i3:i3 + 2], ["H3, descriptive", R.F6_WITHHELD_NOTICE])  # the H3 block is the notice and nothing else
        h2_block = lines[i2:ihb]
        self.assertEqual(lines.count(R.F6_WITHHELD_NOTICE), 1)  # exactly once in the whole report, in block 6
        self.assertNotIn(R.F6_WITHHELD_NOTICE, h2_block)
        self.assertIn("ΔH2 [0.333, 0.333]", h2_block)  # ΔH2 and its interval remain
        self.assertIn("world value (macro-AUC): ΔH2 mean 0.333, SD 0.000, median 0.333, Q1 0.333, Q3 0.333", h2_block)
        self.assertIn("OR: ΔH2 mean 0.500, SD 0.000, median 0.500, Q1 0.500, Q3 0.500", h2_block)
        rest = h2_block
        for absent in ("ΔH3", "ΔHeterogeneity", "identity", "pure architectural effect", "Δ_", "Delta_H3"):
            self.assertFalse(any(absent in line for line in rest), absent)
        self.assertEqual(sum(1 for line in h2_block if "[" in line), 1)  # one interval: ΔH2
        text = "\n".join(lines)
        self.assertNotIn(R.H3_MANDATORY_TEXT, text)
        self.assertNotIn("Delta_H3,w", text)
        self.assertNotIn("identity of the means", text)
        self.assertNotIn(R.H2_IDENTITY_TEXT, text)

    def test_the_missing_data_rule_with_a_failed_f6_h3_and_the_s_dependent_h2_data_may_be_absent_dh2_may_not(self):
        res, _ = run(2, 2, f6_check=lambda worlds, attempts: ["x"])
        data = P.report_data(res)
        self.assertIsNone(data.h3)
        self.assertTrue(R.lines(res.outcome, data))  # H3 absent and H2 reduced to dH2: accepted
        data.h2 = None
        with self.assertRaises(ValueError):
            R.lines(res.outcome, data)  # dH2 may not be absent
        data = P.report_data(res)
        data.f6_ok = True  # F6 passed but the S-dependent quantities are missing: refused
        with self.assertRaises(ValueError):
            R.lines(res.outcome, data)

    def test_an_invalid_run_prints_neither_block_nor_any_number(self):
        ar = fixture_attempts(2, 2)
        failure = Failure("F3", "attempt 1", 1, 2)
        res = P.analyze(AT.AttemptsResult(ar.attempts, ar.selected, (failure.as_pair(),), 2, 2, (), failure), SEED, crit=CRIT1)
        lines = R.lines(res.outcome, P.report_data(res))
        self.assertEqual(res.outcome, VD.INVALID)
        self.assertIsNone(res.h3)
        self.assertFalse(any("H3" in line or "H2" in line for line in lines))

    def test_hand_built_records_are_refused_unless_the_caller_says_so_explicitly(self):
        worlds = [[(Fr(1), Fr(3, 4), Fr(3, 4))] * 4] * 2
        with self.assertRaises(TypeError):  # descriptive=True (the default, the runner's only mode): never a silent skip
            P.analyze(make_attempts(worlds), SEED, crit=CRIT1)
        with self.assertRaises(TypeError):
            P.analyze(make_attempts(worlds), SEED, crit=CRIT1, descriptive=True)
        res = P.analyze(make_attempts(worlds), SEED, crit=CRIT1, descriptive=False)  # the unit-test mode
        self.assertEqual((res.h3, res.h2, res.f6), (None, None, None))

    def test_the_runner_never_passes_descriptive_false(self):
        import ast
        import inspect

        from audit.v06.confirm import runner

        calls = [n for n in ast.walk(ast.parse(inspect.getsource(runner))) if isinstance(n, ast.Call)
                 and getattr(n.func, "attr", "") == "analyze"]
        self.assertEqual(len(calls), 1)
        self.assertNotIn("descriptive", [k.arg for k in calls[0].keywords])

    def test_a_valid_report_without_h3_or_h2_data_is_refused(self):
        res = P.analyze(make_attempts([[(Fr(1), Fr(3, 4), Fr(3, 4))] * 4] * 2), SEED, crit=CRIT1, descriptive=False)
        data = P.report_data(res)
        self.assertEqual(res.outcome, VD.SUPPORTED)
        with self.assertRaises(ValueError):
            R.lines(res.outcome, data)  # outcomes 3 and 4
        with self.assertRaises(ValueError):
            R.lines(res.outcome, data, h3_lines=("h3",))  # H2 still missing
        with self.assertRaises(ValueError):
            R.lines(res.outcome, data, h2_lines=("h2",))  # H3 still missing
        self.assertTrue(R.lines(res.outcome, data, h3_lines=(), h2_lines=(), further_lines_=()))  # explicit lines count as given
        partial = P.analyze(make_attempts([[(Fr(1), Fr(3, 4), Fr(3, 4))] * 4], n_required=3), SEED, crit=CRIT1, descriptive=False)
        self.assertEqual((partial.outcome, partial.attempts.n_eligible), (VD.NOT_ENOUGH, 1))
        with self.assertRaises(ValueError):
            R.lines(partial.outcome, P.report_data(partial))  # outcome 2 with at least one eligible world
        empty = P.analyze(make_attempts([], n_required=30), SEED, crit=CRIT1, descriptive=False)
        self.assertEqual((empty.outcome, empty.attempts.n_eligible), (VD.NOT_ENOUGH, 0))
        self.assertTrue(R.lines(empty.outcome, P.report_data(empty)))  # zero eligible worlds: nothing to compute, no refusal

    def test_a_withheld_h3_block_because_of_a_failed_f6_is_not_a_missing_block(self):
        res, _ = run(2, 2, f6_check=lambda worlds, attempts: ["fold 0: x"])
        data = P.report_data(res)
        self.assertFalse(data.f6_ok)
        self.assertTrue(R.lines(res.outcome, data))  # H3 withheld, dH2 present: no refusal
        data.h3, data.f6_ok = None, None
        with self.assertRaises(ValueError):  # F6 not failed and no H3 result: block 6 is missing
            R.lines(res.outcome, data, h2_lines=("h2",))

    def test_an_invalid_run_needs_neither_block(self):
        data = R.ReportData(invalid=(("F3", "attempt 1"),), failure=Failure("F3", "attempt 1", 1, 2))
        self.assertTrue(R.lines(VD.INVALID, data))

    def test_explicit_lines_override_the_built_blocks(self):
        res, _ = run(2, 2)
        data = P.report_data(res)
        lines = R.lines(res.outcome, data, h3_lines=("custom h3",), h2_lines=())
        self.assertIn("custom h3", lines)
        self.assertNotIn("H2, descriptive", lines)


class RealWorldRunTests(unittest.TestCase):
    """Two real development worlds through the production hooks (generation, encoding, validity, the truth-free record, F1 to F4)
    with SYNTHETIC labels (a hash bit per claim) and a synthetic truth access; the descriptive analyses and F6 on the real records.
    Nothing here is a real label or a real AUC."""

    def test_the_descriptive_blocks_on_real_records(self):
        import hashlib

        from audit.v06.confirm.access import TruthAccess
        from audit.v06.seeds import dev_seeds

        from audit.v06.confirm.seeds import SeedTable

        table = SeedTable.from_salt("0123456789abcdef" * 4, "fedcba9876543210" * 4)

        class Seeds:
            seeder = staticmethod(table.seeder)
            world = staticmethod(lambda i: dev_seeds(i)[0])
            encoding = staticmethod(lambda i: dev_seeds(i)[1])
            split = staticmethod(lambda i: dev_seeds(i)[2])

        class Labeler:
            def claim_labels(self, claims):
                return {c: bool(hashlib.sha256(repr(c).encode("utf-8")).digest()[0] & 1) for c in claims}

        result = AT.run_attempts(Seeds(), TruthAccess(labels=lambda world: Labeler()), n_required=2, max_attempts=6)
        self.assertEqual(result.n_eligible, 2)
        res = P.analyze(result, SEED, crit=CRIT1)
        self.assertIsNone(res.failure)
        self.assertTrue(res.f6.ok)  # F6: the fixture checks and the independent estimator on both real worlds
        self.assertEqual((res.h3.n, res.h2.n), (2, 2))
        for w3, w2, a in zip(res.h3.worlds, res.h2.worlds, result.selected_attempts):
            self.assertEqual(len(w3.folds), 4)
            for f in w3.folds:
                self.assertEqual(len(f.perm_macros), 16)
                self.assertEqual(sorted(x for pair in f.matching for x in pair), list(range(8)))
            self.assertEqual(w2.values["macro"]["H2"], w2.values["macro"]["H3"] + w2.values["macro"]["Het"])
            self.assertEqual(w3.delta, w2.values["macro"]["H3"])
        self.assertTrue(all(res.h2.mean_identity.values()))
        self.assertEqual(set(res.h2.intervals), {"H2", "Het"})
        lines = R.lines(res.outcome, P.report_data(res))
        self.assertIn("H3, descriptive", lines)
        self.assertIn("H2, descriptive", lines)
        self.assertIn(R.H3_MANDATORY_TEXT, lines)
        # phase 2b on the same real records: the T-2 labels were read in the loop, every further item is there, the structural report
        # of each world passes the output allowlist (counts only)
        from audit.v06 import allowlist
        from audit.v06.confirm import structure as STRUCT

        self.assertTrue(all(a.t2 is not None and a.t2.outcome in ("HOLDS", "FAILS", "UNDEFINED") for a in result.selected_attempts))
        self.assertTrue(all(len(a.t2.s_outcomes) == 20 and len(a.t2.fold_outcomes) == 4 for a in result.selected_attempts))
        further = res.further
        self.assertEqual((further.n, further.t2.n_planned, len(further.structure["worlds"])), (2, 2, 2))
        for report in further.structure["worlds"]:
            allowlist.validate(report, STRUCT.ALLOWED_KEYS)
        self.assertIn(R.FURTHER_HEADING, lines)
        self.assertEqual(further.sensitivity.n_evaluable, 2)
        self.assertTrue(all(w.c_min[f] <= w.c_max[f] for w in further.sensitivity.worlds for f in range(4)))


if __name__ == "__main__":
    unittest.main()
