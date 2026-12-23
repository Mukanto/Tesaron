"""Phase 2b integration: the T-2 labels read in the attempt loop, `confirm.further` through `primary.analyze`, and the report section.
Hand-built fixtures (the fixture world: L 5/6, S 1/2, E 1/2); every expected value worked out on paper; no real label."""

import unittest
from dataclasses import replace
from fractions import Fraction
from types import SimpleNamespace
from unittest import mock

from audit.v05 import statements as S5
from audit.v06.confirm import access as ACCESS
from audit.v06.confirm import attempts as AT
from audit.v06.confirm import fidelity as FID
from audit.v06.confirm import further as FURTHER
from audit.v06.confirm import primary as P
from audit.v06.confirm import report as R
from audit.v06.confirm import t2 as T2
from audit.v06.confirm import verdict as VD
from audit.aggregate import wilson_lower
from audit.v06.ttest import t_crit_95
from tesaron.atoms import Atom
from tesaron.enums import Belnap, Channel
from tests.test_v06_confirm_common import build_fold, claim_key
from tests.test_v06_confirm_desc_common import fixture_labels, fixture_record, fixture_t2
from tests.test_v06_confirm_report import PREREG_N, norm

F = Fraction
SEED = 2451656541
CRIT1 = t_crit_95(1)


def fixture_attempts(n_eligible, n_required, pad=0):
    attempts = [AT.AttemptRecord(i, "eligible", record=fixture_record(), labels=fixture_labels(), t2=fixture_t2()) for i in range(n_eligible)]
    attempts += [AT.AttemptRecord(n_eligible + i, "generation_failed") for i in range(pad)]
    return AT.AttemptsResult(tuple(attempts), tuple(range(n_eligible)), (), n_required, max(n_required, len(attempts)), (), None)


def run(n_eligible, n_required, pad=0, **kw):
    res = P.analyze(fixture_attempts(n_eligible, n_required, pad), SEED, crit=CRIT1, **kw)
    return res, R.lines(res.outcome, P.report_data(res))


class T2LabelsInTheLoopTests(unittest.TestCase):
    """The labels of the in-sample statements' claims are read for an eligible world only, after its folds' labels."""

    def loop(self, plan, with_t2=True):
        events = []

        class Labeler:
            def __init__(self, world):
                self.world = world

            def claim_labels(self, claims):
                claims = list(claims)
                if claims[0][1].pred == "t2":
                    events.append(("t2", self.world.i))
                    return {c: True for c in claims}
                events.append(("fold", self.world.i))
                ineligible = plan[self.world.i] == "I"
                return {c: (True if ineligible else int(c[1].args[1].split("_")[1]) % 2 == 0) for c in claims}

        def build(inputs, split_seed, true_support):
            folds = []
            for f in range(4):
                groups = {}
                for k, g in enumerate(("OC", "OR", "D", "OC", "OR", "D")):
                    groups[(Channel.POS, Atom("c0" if g == "OC" else "r0", (f"x{inputs.i}", f"f{f}_{k}")))] = g
                folds.append(SimpleNamespace(universe=tuple(groups), groups=groups))
            return SimpleNamespace(attempt=inputs.i, folds=tuple(folds))

        def statements(inputs, record, i, seeds_):
            events.append(("statements", i))  # the RAW attempt index, not the world's rank among the eligible ones
            self.assertIs(seeds_, seeds)
            one = [S5.Statement(Atom("t2", (f"e{inputs.i}",)), Belnap.T, 0.7, False)]
            return T2.WorldStatements(one, tuple(one for _ in range(20)), tuple(one for _ in range(4)))

        seeds = SimpleNamespace(world=lambda i: i, encoding=lambda i: i, split=lambda i: i)
        hooks = AT.Hooks(generate=lambda seed: SimpleNamespace(i=seed), encode=lambda w, s: ("ctx", "enc"), validate=lambda w, c, e: (True, "", 0),
                         inputs_of=lambda w, c, e: SimpleNamespace(i=w.i, sources=("s0", "s1")), build_record=build,
                         fidelity=lambda record: [FID.FidelityResult(c, True) for c in ("F1", "F2", "F3", "F4")],
                         t2_statements=statements if with_t2 else None)
        access = ACCESS.TruthAccess(labels=lambda w: Labeler(w))
        res = AT.run_attempts(seeds, access, n_required=2, max_attempts=len(plan), hooks=hooks)
        return res, events

    def test_the_t2_labels_are_read_after_the_folds_labels_and_for_an_eligible_world_only(self):
        # the label rule makes the world with plan "E" eligible (alternating correct / wrong, three components) and "I" ineligible
        res, events = self.loop("EIE")
        self.assertEqual([a.status for a in res.attempts], ["eligible", "ineligible", "eligible"])
        self.assertEqual(events, [("fold", 0)] * 4 + [("statements", 0), ("t2", 0)] + [("fold", 1)] * 4 + [("fold", 2)] * 4
                         + [("statements", 2), ("t2", 2)])
        self.assertIsNotNone(res.attempts[0].t2)
        self.assertIsNone(res.attempts[1].t2)  # an ineligible world: no T-2 label is read
        self.assertIsNotNone(res.attempts[2].t2)

    def test_without_the_t2_hook_nothing_extra_is_read(self):
        res, events = self.loop("EE", with_t2=False)
        self.assertEqual(events, [("fold", 0)] * 4 + [("fold", 1)] * 4)
        self.assertTrue(all(a.t2 is None for a in res.attempts))

    def test_the_production_hooks_carry_the_t2_statements_and_a_bare_hooks_object_does_not(self):
        self.assertIsNotNone(AT.production_hooks().t2_statements)
        self.assertIsNone(AT.Hooks().t2_statements)


class FurtherByHandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res, cls.lines = run(2, 2)
        cls.further = cls.res.further

    def test_the_results_by_hand(self):
        f = self.further
        self.assertEqual((f.n, f.s_available), (2, True))
        self.assertEqual(f.sensitivity.n_evaluable, 2)
        self.assertEqual(f.sensitivity.summaries["E_min"]["M"].mean, F(1, 2))  # every source at one degree: every AUC 1/2
        self.assertEqual(f.sensitivity.summaries["E_max"]["dH2"].mean, F(1, 3))
        self.assertEqual(f.sensitivity.summaries["E_min"]["dHet"].mean, F(0))
        self.assertEqual({a: c["n_worlds"] for a, c in f.other_arms.items()}, {"IN": 0, "TRUE": 0})  # the fixture records have no such arm
        self.assertEqual(f.pooled["summary"].mean, F(9, 10))  # 10 correct claims at 0.9; wrong: 2 at 0.9, 8 at 0.3 -> (80 + 10) / 100
        self.assertEqual(f.source_path.n_kept, {"OC": 0, "OR": 64, "D": 64})
        self.assertEqual(f.source_path.arms["L"]["OR"]["summary"].mean, F(1))
        self.assertEqual(f.source_path.arms["L"]["macro"]["n_undefined"], 2)  # the OC component is empty: stated, never imputed
        self.assertEqual(f.assignment.n_kept, {"OC": 0, "OR": 64, "D": 64})
        self.assertEqual(f.assignment.difference["OR"]["summary"].mean, F(1, 2))
        self.assertEqual(f.safety_wall.n_kept, {"OC": 0, "OR": 64, "D": 64})  # no training report: only the class facts' atoms are exposed
        self.assertEqual(f.contested.n_evaluable, {"D|OC": 0, "D|OR": 0})
        self.assertEqual((f.five_five.n_remaining, f.five_five.stat.n), (0, 0))  # the OC cells hold two correct and two wrong claims
        self.assertEqual(f.t2.decision, "insufficient worlds")
        self.assertEqual(f.t2.n_planned, 2)
        self.assertEqual(f.structure["selection"]["acceptance"], {"n_attempts": 2, "n_valid": 2, "n_eligible": 2})

    def test_the_section_comes_after_the_limitations_block_and_the_blocks_keep_their_order(self):
        lines = self.lines
        self.assertEqual(lines.count(R.FURTHER_HEADING), 1)
        i = lines.index(R.FURTHER_HEADING)
        self.assertGreater(i, lines.index("Limitations"))
        self.assertLess(lines.index("H3, descriptive"), lines.index("H2, descriptive"))
        self.assertLess(lines.index("H2, descriptive"), lines.index("HB"))
        self.assertLess(lines.index("HB"), lines.index("Limitations"))
        self.assertEqual(sum(1 for x in lines if x.startswith("Contested atoms, L arm only")), 1)  # in the section for outcomes 3 and 4

    def test_the_t2_reading_table_and_the_not_yet_evaluated_items(self):
        lines = self.lines
        for h1, t2_, reading in (("supported", "holds", "Ordinal discrimination on average over the components and non-deterioration by the "
                                                        "band criterion are both observed."),):
            self.assertIn(f"| {h1} | {t2_} | {reading} |", lines)
            self.assertIn(norm(reading), PREREG_N)
        heading = "| H1 | T-2-L (in-sample) | Reading |"
        self.assertIn(heading, lines)
        self.assertIn(heading, PREREG_N)
        self.assertIn(T2.NO_ROW_PREFIX + "T-2 has no decision (insufficient worlds).", lines)
        text = chr(10).join(lines)
        self.assertNotIn("not yet evaluated", text)  # T-2-S and the cross-fitted T-2 are computed now

    def test_nothing_in_the_verdict_changes_with_the_further_analyses(self):
        plain = P.analyze(fixture_attempts(2, 2), SEED, crit=CRIT1, descriptive=False)
        self.assertEqual((plain.outcome, plain.h1, plain.lower_bound, plain.discordant), (self.res.outcome, self.res.h1, self.res.lower_bound,
                                                                                         self.res.discordant))
        self.assertEqual(plain.world_values, self.res.world_values)


class OutcomeTwoTests(unittest.TestCase):
    def test_the_contested_atom_diagnostic_is_in_the_partial_sample_report_once_with_not_computable(self):
        res, lines = run(2, 3, pad=3)
        self.assertEqual(res.outcome, VD.NOT_ENOUGH)
        self.assertEqual(sum(1 for x in lines if x.startswith("Contested atoms, L arm only")), 1)
        self.assertIn("D|OC: number of evaluable worlds 0; not computable (no evaluable world)", lines)
        i = lines.index("Contested atoms, L arm only (R1-15)")
        self.assertLess(lines.index("H2, descriptive"), i)
        self.assertLess(i, lines.index("**Prespecified H1 scope (not evaluated in this run)**"))

    def test_outcome_2_prints_neither_the_further_section_nor_the_interpretation(self):
        for n_eligible, pad in ((2, 3), (0, 64)):
            res, lines = run(n_eligible, 30 if not n_eligible else 3, pad=pad)
            self.assertEqual(res.outcome, VD.NOT_ENOUGH)
            text = chr(10).join(lines)
            for absent in (R.FURTHER_HEADING, R.INTERPRETATION_HEADING, "Sensitivity arms", "≥ 5/≥ 5", "reading table"):
                self.assertNotIn(absent, text)
            self.assertEqual(lines.count(R.LIMITATIONS_TEXT[2]), 1)  # the fixed block names T-2-L (PREREG 4, block 9); no other line may
            self.assertNotIn("T-2-L", chr(10).join(x for x in lines if x != R.LIMITATIONS_TEXT[2]))
            self.assertIsNotNone(res.further)  # computed (the contested atoms are printed from it), not printed

    def test_zero_eligible_worlds_still_compute_every_further_item_as_not_computable(self):
        res, _ = run(0, 30, pad=64)
        f = res.further
        self.assertEqual((f.five_five.stat.n, f.five_five.n_planned), (0, 0))
        self.assertEqual(f.sensitivity.n_evaluable, 0)
        self.assertEqual(f.t2.decision, "insufficient worlds")
        self.assertEqual(f.contested.n_evaluable, {"D|OC": 0, "D|OR": 0})


class F6FailureTests(unittest.TestCase):
    def test_a_failed_f6_withholds_every_s_dependent_further_item_and_computes_none_of_them(self):
        res, lines = run(2, 2, f6_check=lambda worlds, attempts: ["fold 0: x"])
        f = res.further
        self.assertFalse(f.s_available)
        self.assertIsNone(f.assignment)
        self.assertIsNone(f.subset["h3"])
        self.assertTrue(all(w.delta_het is None for w in f.sensitivity.worlds))
        self.assertIsNone(f.sensitivity.summaries["E_min"]["dHet"])
        self.assertEqual(f.source_path.arms["S"]["OR"]["n_undefined"], 2)  # the S arm and the L - S difference are undefined everywhere
        self.assertEqual(f.source_path.difference["OR"]["n_undefined"], 2)
        self.assertEqual(f.source_path.arms["L"]["OR"]["summary"].mean, F(1))  # the L and E columns stay
        text = "\n".join(lines)
        self.assertIn("withheld (the S arm is not available)", text)
        self.assertIn("E_min: ΔHeterogeneity = M_w(S) − M_w(E_min) withheld (the S arm is not available)", lines)
        self.assertNotIn("pair_distances", str(f.structure["worlds"][0]["folds"]["0"]))


class HandBuiltRecordsTests(unittest.TestCase):
    def test_hand_built_records_without_t2_data_are_refused_in_the_descriptive_mode(self):
        attempts = fixture_attempts(2, 2)
        stripped = AT.AttemptsResult(tuple(AT.AttemptRecord(a.attempt, a.status, record=a.record, labels=a.labels) for a in attempts.attempts),
                                     attempts.selected, (), 2, 2, (), None)
        with self.assertRaises(TypeError):
            P.analyze(stripped, SEED, crit=CRIT1)

    def test_a_valid_report_without_the_further_section_is_refused(self):
        res, _ = run(2, 2)
        data = P.report_data(res)
        data.further = None
        with self.assertRaises(ValueError):
            R.lines(res.outcome, data)
        self.assertTrue(R.lines(res.outcome, data, further_lines_=()))  # explicit lines, even none, count as given


def _further_inputs(selected):
    from audit.v06.confirm import h2 as H2
    from audit.v06.confirm import h3 as H3

    w_h3 = [H3.world_h3(a.record, a.labels) for a in selected]
    h2_worlds = [H2.world_h2(w, *H2.e_world_values(a.record, a.labels)) for w, a in zip(w_h3, selected)]
    return w_h3, h2_worlds, [{"OC": Fraction(1, 2), "OR": Fraction(1), "D": Fraction(1)}] * len(selected)


class FiveArmsTests(unittest.TestCase):
    """2b-4 (b): A34 and A38 are reported for the five arms L, S, E, IN and TRUE, with arm-independent masks; A35 (a): one L-derived mask per world-fold, the same object in all five arms."""

    @classmethod
    def setUpClass(cls):
        record = fixture_record(extra_arms=True)
        cls.attempts = AT.AttemptsResult(
            tuple(AT.AttemptRecord(i, "eligible", record=record, labels=fixture_labels(), t2=fixture_t2()) for i in range(2)), (0, 1), (), 2, 2, (), None)
        cls.res = P.analyze(cls.attempts, SEED, crit=CRIT1)

    def test_the_source_path_and_the_safety_wall_subsets_carry_five_arms_with_the_same_mask(self):
        f = self.res.further
        for sub in (f.source_path, f.safety_wall):
            self.assertEqual(list(sub.arms), ["L", "S", "E", "IN", "TRUE"])
            self.assertEqual(sub.unavailable, ())
            # IN and TRUE are stand-ins at L's degrees: on the same kept claims (the mask does not depend on the arm) they equal L
            for level in ("macro", "OC", "OR", "D"):
                for arm in ("IN", "TRUE"):
                    self.assertEqual(sub.arms[arm][level]["summary"], sub.arms["L"][level]["summary"], (arm, level))
            self.assertEqual(sub.arms["IN"]["OR"]["summary"].mean, F(1))
        self.assertEqual(f.source_path.n_kept, {"OC": 0, "OR": 64, "D": 64})  # one mask, counted once

    def test_the_assignment_subset_carries_five_arms_too(self):
        sub = self.res.further.assignment
        self.assertEqual(list(sub.arms), ["L", "S", "E", "IN", "TRUE"])
        self.assertEqual(sub.unavailable, ())
        for level in ("macro", "OC", "OR", "D"):  # IN and TRUE are stand-ins at L's degrees, on the same kept claims they equal L
            for arm in ("IN", "TRUE"):
                self.assertEqual(sub.arms[arm][level]["summary"], sub.arms["L"][level]["summary"], (arm, level))

    def test_the_a35_mask_is_built_once_per_world_fold_and_passed_as_the_same_object_to_all_five_arms(self):
        from audit.v06.confirm import further as FURTHER
        from audit.v06.confirm import masks as MASKS

        attempts = self.attempts  # the five-arm fixture
        selected = list(attempts.selected_attempts)
        w_h3, h2_worlds, comps = _further_inputs(selected)
        built, used = [], []
        real_assignment, real_components = MASKS.assignment, MASKS.subset_components

        def assignment(perm_scores):
            mask = real_assignment(perm_scores)
            built.append(mask)  # kept alive, so that no id is reused
            return mask

        def components(scores, groups, labels, keep):
            used.append((id(keep), dict(keep), tuple(sorted(scores.items()))))
            return real_components(scores, groups, labels, keep)

        with mock.patch.object(MASKS, "assignment", assignment), mock.patch.object(MASKS, "subset_components", components):
            further = FURTHER.analyze(attempts, w_h3, h2_worlds, comps)
        self.assertEqual(len(built), 2 * 4)  # one construction per world-fold, never per arm
        ids = {id(m) for m in built}
        self.assertEqual(len(ids), 8)
        calls = [u for u in used if u[0] in ids]
        # per world-fold: L, E, IN, TRUE and the 16 permutations of S = 20 evaluations, all on that one object with the same values
        self.assertEqual(len(calls), 8 * 20)
        for mask in built:
            mine = [u for u in calls if u[0] == id(mask)]
            self.assertEqual(len(mine), 20)
            self.assertTrue(all(u[1] == mask for u in mine))
        self.assertTrue(further.assignment.n_removed > 0 and sum(further.assignment.n_kept.values()) > 0)

    def test_an_arm_specific_mask_would_be_empty_for_e_but_e_is_evaluated_on_the_nonempty_l_derived_subset(self):
        from audit.v06.confirm import masks as MASKS

        record = fixture_record(extra_arms=True)
        for fr in record.folds:  # E's own scores are one map: its "permutations" cannot differ, so an E-derived A35 mask is empty
            self.assertFalse(any(MASKS.assignment([fr.scores["E"]] * 16).values()))
        res, _ = run(2, 2)
        sub = res.further.assignment
        self.assertGreater(sum(sub.n_kept.values()), 0)  # the L-derived subset is not empty
        for level in ("macro", "OC", "OR", "D"):
            self.assertIsNotNone(sub.arms["E"][level]["summary"])  # and E is evaluated on it (no value asserted: it is computed)

    def test_the_report_prints_the_five_arms_and_where_the_access_does_not_provide_them_says_so(self):
        lines = R.lines(self.res.outcome, P.report_data(self.res))
        text = chr(10).join(lines)
        for arm in ("L", "S", "E", "IN", "TRUE"):
            self.assertIn(f"arm {arm}, OR: mean 1.000" if arm in ("L", "IN", "TRUE") else f"arm {arm}, OR: mean 0.500", text)
        plain, _ = run(2, 2)  # the fixture without IN and TRUE
        self.assertEqual(plain.further.source_path.unavailable, ("IN", "TRUE"))
        self.assertIn("arm IN: not available in this run.", chr(10).join(R.lines(plain.outcome, P.report_data(plain))))


class WithheldFurtherTests(unittest.TestCase):
    """PREREG section 4, K1 (a) (2026-12-23): an Exception while the further analyses are computed or formatted withholds them and the interpretation,
    one notice stands in their place, and the verdict and blocks 1 to 9 stand."""

    NOTICE = ("The further descriptive analyses (§3.3) and the interpretation section are withheld: their computation ended with an error "
              "(ZeroDivisionError). The H1 verdict and blocks 1 to 9 do not depend on them and stand.")

    @classmethod
    def setUpClass(cls):
        cls.res, cls.lines = run(2, 2)
        cls.before = cls.lines[:cls.lines.index(R.FURTHER_HEADING)]

    def test_the_notice_is_the_text_of_the_prereg(self):
        self.assertIn(norm(R.FURTHER_WITHHELD_NOTICE), PREREG_N)

    def test_an_error_of_the_computation_withholds_the_section_and_the_interpretation_only(self):
        with mock.patch.object(FURTHER.MASKS, "source_path", side_effect=ZeroDivisionError("secret 0.83")):
            res, lines = run(2, 2)
        self.assertEqual((res.outcome, res.h1, res.world_values), (self.res.outcome, self.res.h1, self.res.world_values))
        self.assertEqual(res.further.error, "ZeroDivisionError")
        self.assertIsNone(res.further.t2)
        self.assertEqual(res.further.contested, self.res.further.contested)  # computed first: it is part of RESULTS.json
        self.assertEqual(lines, self.before + [self.NOTICE])
        self.assertEqual(P.report_data(res).further_error, "ZeroDivisionError")

    def test_an_error_of_the_formatting_is_caught_and_its_type_recorded(self):
        data = P.report_data(self.res)
        with mock.patch.object(R, "interpretation_lines", side_effect=ZeroDivisionError("secret 0.83")):
            lines = R.lines(self.res.outcome, data)
        self.assertEqual(lines, self.before + [self.NOTICE])
        self.assertEqual(data.further_error, "ZeroDivisionError")

    def test_a_base_exception_is_not_caught(self):
        with mock.patch.object(FURTHER.MASKS, "source_path", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            run(2, 2)
        with mock.patch.object(R, "further_lines", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            R.lines(self.res.outcome, P.report_data(self.res))

    def test_the_contested_atoms_stand_outside_the_guard(self):
        with mock.patch.object(FURTHER.CONTESTED, "analyze", side_effect=ZeroDivisionError), self.assertRaises(ZeroDivisionError):
            run(2, 2)

    def test_in_outcome_2_nothing_printed_changes(self):
        plain = run(2, 3, pad=3)[1]
        with mock.patch.object(FURTHER.MASKS, "source_path", side_effect=ZeroDivisionError):
            res, lines = run(2, 3, pad=3)
        self.assertEqual((res.further.error, lines), ("ZeroDivisionError", plain))


class LevelsOfTheControlArmsTests(unittest.TestCase):
    """PREREG section 4, block 7 (2026-12-23): the levels of the arms E and S at its head. By hand on the fixture world: M_w is 1/2 in E and in S; the
    OR component is 1/2 in E (every source has the same degree) and 1/2 in S (L 1, ΔH3 1/2)."""

    def test_the_levels_stand_at_the_head_of_block_7(self):
        res, lines = run(2, 2)
        self.assertEqual({arm: res.arm_levels[arm]["macro"].mean for arm in ("E", "S")}, {"E": F(1, 2), "S": F(1, 2)})
        self.assertEqual((res.arm_levels["E"]["OR"].mean, res.arm_levels["S"]["OR"].mean), (F(1, 2), F(1, 2)))
        for g in ("macro", "OC", "OR", "D"):  # level of the arm = level of L - the difference block 7 prints
            d = res.h2.summaries[g]
            self.assertEqual(res.arm_levels["E"][g].mean + d["H2"].mean, res.arm_levels["S"][g].mean + d["H3"].mean, g)
        i = lines.index("H2, descriptive")
        self.assertEqual(lines[i + 1], "Levels of the arms E and S over 2 eligible worlds:")
        self.assertEqual(lines[i + 2], "E, world value (macro-AUC): mean 0.500, SD 0.000, median 0.500, Q1 0.500, Q3 0.500")
        self.assertEqual(lines[i + 4], "E, OR: mean 0.500, SD 0.000, median 0.500, Q1 0.500, Q3 0.500")
        self.assertTrue(lines[i + 6].startswith("S, world value (macro-AUC): mean 0.500,"), lines[i + 6])
        self.assertEqual(lines[i + 10], R.LEVELS_NOTE)
        self.assertIn(norm(R.LEVELS_NOTE), PREREG_N)

    def test_with_f6_failed_only_the_levels_of_e_are_printed(self):
        res, lines = run(2, 2, f6_check=lambda worlds, attempts: ["a difference"])
        self.assertIsNone(res.arm_levels["S"])
        i = lines.index("H2, descriptive")
        self.assertEqual(lines[i + 1], "Levels of the arm E over 2 eligible worlds:")
        self.assertEqual(lines[i + 6], R.LEVELS_NOTE)
        self.assertFalse([x for x in lines if x.startswith("S, ")])

    def test_a_report_without_the_levels_is_refused(self):
        res, _ = run(2, 2)
        data = P.report_data(res)
        data.arm_levels = None
        with self.assertRaises(ValueError):
            R.lines(res.outcome, data)


class NoBootstrapOnTheSubsetTests(unittest.TestCase):
    """2b-5 (a): no bootstrap interval of any kind on the >= 5/>= 5 subset (and none anywhere in the further analyses)."""

    def test_the_bootstrap_is_never_called_by_the_further_analyses(self):
        from audit.v06.confirm import bootstrap as BOOT
        from audit.v06.confirm import further as FURTHER
        from audit.v06.confirm import h2 as H2
        from audit.v06.confirm import h3 as H3

        attempts = fixture_attempts(2, 2)
        selected = list(attempts.selected_attempts)
        w_h3 = [H3.world_h3(a.record, a.labels) for a in selected]
        h2_worlds = [H2.world_h2(w, *H2.e_world_values(a.record, a.labels)) for w, a in zip(w_h3, selected)]
        comps = [{"OC": F(1, 2), "OR": F(1), "D": F(1)}] * 2
        with mock.patch.object(BOOT, "interval", side_effect=AssertionError("interval")), \
                mock.patch.object(BOOT, "lower_bound", side_effect=AssertionError("lower_bound")), \
                mock.patch.object(BOOT, "replicates", side_effect=AssertionError("replicates")), \
                mock.patch.object(BOOT, "resamples", side_effect=AssertionError("resamples")), \
                mock.patch.object(H2, "interval_of", side_effect=AssertionError("interval_of")):
            further = FURTHER.analyze(attempts, w_h3, h2_worlds, comps)
        self.assertIsNone(further.subset["h2"].intervals)  # the subset's H2 has none
        self.assertEqual(further.subset["h2"].n, further.five_five.n_remaining)

    def test_the_subset_has_no_interval_p_value_or_verdict_field_and_the_report_prints_none(self):
        res, lines = run(2, 2)
        sub = res.further.subset
        self.assertIsNone(sub["h2"].intervals)
        block = lines[lines.index("≥ 5/≥ 5 sensitivity (a descriptive size; no p-value, no critical value, no decision, no bootstrap interval)"):
                      lines.index("Safety-wall sensitivity (both polarities of every target atom of the training S-12 closure removed; the same mask "
                                  "in every arm; arms L, S, E, IN, TRUE)")]
        text = chr(10).join(block)
        for absent in ("p =", "p <", "bootstrap interval of", "[", "supported", "reject"):
            self.assertNotIn(absent, text)
        self.assertEqual(res.outcome, VD.SUPPORTED)  # and the verdict is the same without the further analyses (checked elsewhere)


class LayoutTests(unittest.TestCase):
    """2b-6 (a): after block 9, outcomes 3 and 4: "Further descriptive analyses (§3.3)" in §3.3's order, then "Interpretation"."""

    ORDER = ("Sensitivity arms E_min and E_max", "Other arms", "Pooled AUC of the L arm only", "Source-path-sensitive subset",
             "Assignment-sensitive subset", "Contested atoms, L arm only", "≥ 5/≥ 5 sensitivity", "Safety-wall sensitivity", "T-2 (secondary",
             "Structural reports")

    def test_the_sections_follow_block_9_in_the_order_of_section_3_3_and_the_interpretation_comes_last(self):
        res, lines = run(2, 2)
        starts = [next(i for i, x in enumerate(lines) if x.startswith(t)) for t in self.ORDER]
        self.assertEqual(starts, sorted(starts))
        self.assertLess(lines.index("Limitations"), lines.index(R.FURTHER_HEADING))
        self.assertLess(starts[-1], lines.index(R.INTERPRETATION_HEADING))
        self.assertEqual(lines.count(R.INTERPRETATION_HEADING), 1)
        self.assertTrue(any(x.startswith("| ") for x in lines[lines.index(R.INTERPRETATION_HEADING):]))  # the table is in that section
        self.assertFalse(any(x.startswith("| H1 |") for x in lines[:lines.index(R.INTERPRETATION_HEADING)]))  # and nowhere before it

    def test_the_composition_of_d_is_printed_by_rule_and_by_polarity(self):
        lines = run(2, 2)[1]
        self.assertIn("D by deriving rule (a claim derived by several rules counts under each): Rd min 8, median 8.0, max 8", lines)
        self.assertIn("D by polarity: POS min 8, median 8.0, max 8", lines)

    def test_the_headings_are_those_of_the_prereg(self):
        self.assertEqual(R.FURTHER_HEADING, "Further descriptive analyses (§3.3)")
        self.assertEqual(R.INTERPRETATION_HEADING, "Interpretation")
        self.assertIn('a section "Further descriptive analyses (§3.3)"', PREREG_N)
        self.assertIn('then a section "Interpretation"', PREREG_N)

    def test_t2_s_and_the_four_cross_fitted_rows_are_printed_with_their_status(self):
        res, lines = run(2, 2)
        text = chr(10).join(lines)
        self.assertEqual((res.outcome, lines.count("T-2 (secondary, descriptive; never merged with H1)")), (VD.SUPPORTED, 1))
        self.assertEqual([x.split(" (")[0] for x in lines if x.startswith("T-2") and "in-sample" in x], ["T-2-L"])  # only T-2-L is in-sample
        # T-2-S by hand: both worlds have T-2-L HOLDS and 12 HOLDS of 20 permutations: corrected 13/21 each; P(X >= 2) = 169/441 = 0.3832
        self.assertIn("T-2-S (the learned degrees shuffled among the sources, 20 permutations per world; the seeds of the perm role): over "
                      "2 worlds with a defined T-2-L, HOLDS in 2; sum of h_w = H_w / 20 1.20; undefined permutations 4; one-sided "
                      "Poisson-binomial probability of at least 2 HOLDS (corrected probabilities (H_w + 1) / 21) 0.3832", text)
        for f in range(4):
            self.assertEqual(sum(1 for x in lines if x.startswith(f"  fold {f}: HOLDS")), 1)
        self.assertEqual(sum(1 for x in lines if x.endswith("descriptive; not a T-2 decision; not compared with v0.5")), 4)
        lower = lambda h, n: f"{wilson_lower(h, n):.4f}"
        self.assertIn(f"  fold 0: HOLDS 2, FAILS 0, undefined 0, evaluable 2; Wilson lower bound of the HOLDS proportion over the defined results "
                      f"{lower(2, 2)}; descriptive; not a T-2 decision; not compared with v0.5", lines)
        self.assertIn(f"  fold 2: HOLDS 0, FAILS 2, undefined 0, evaluable 2; Wilson lower bound of the HOLDS proportion over the defined results "
                      f"{lower(0, 2)}; descriptive; not a T-2 decision; not compared with v0.5", lines)
        self.assertIn("  fold 3: HOLDS 0, FAILS 0, undefined 2, evaluable 0; Wilson lower bound of the HOLDS proportion over the defined results "
                      "not computable; descriptive; not a T-2 decision; not compared with v0.5", lines)

    def test_the_sentence_follows_the_t2_s_probability_and_only_a_printed_probability(self):
        note = R.T2_S_PROBABILITY_NOTE
        self.assertIn(norm(note), PREREG_N)
        res, lines = run(2, 2)
        self.assertEqual((chr(10).join(lines).count(note), lines.count(note)), (1, 1))
        before = lines[lines.index(note) - 1]
        self.assertTrue(before.startswith("T-2-S (") and "Poisson-binomial probability of at least" in before, before)
        data = P.report_data(res)
        world = lambda outcome, s: T2.WorldT2(outcome, (20, 20, 20), None, 60, 0, F(1), s_outcomes=s)
        for w, start, reason in ((world("HOLDS", ()), "T-2-S: not available", "permutation outcome"),
                                 (world(T2.A.UNDEFINED, ("HOLDS",) * 20), "T-2-S (", "not computable")):
            other = R.lines(res.outcome, replace(data, further=replace(data.further, t2=T2.run([w]))))
            self.assertEqual([reason in x for x in other if x.startswith(start)], [True])
            self.assertNotIn(note, chr(10).join(other))

    def test_the_four_interpretation_cases_by_fixture(self):
        # 1. a row applies: 30 worlds of which 28 HOLDS (T-2-L holds) with H1 supported -> row (supported, holds)
        class Furthers:
            def __init__(self, worlds):
                self.t2 = T2.run(worlds)

        from audit.v06.confirm.h1 import H1Result

        def h1(reject):
            return H1Result(30, 29, F(3, 5), F(1, 100), 5.0, 0.0, 1.7, reject, False)

        w = lambda outcome: T2.WorldT2(outcome, (20, 20, 20), None, 60, 0, F(1), s_outcomes=("HOLDS",) * 20, fold_outcomes=("HOLDS",) * 4)
        holding = [w("HOLDS")] * 28 + [w("FAILS")] * 2
        lines = R.interpretation_lines(R.ReportData(h1=h1(True), further=Furthers(holding)))
        self.assertIn("Applicable row: H1 supported, T-2 holds: " + T2.READING_ROWS[0][2], lines)
        # 2. H1 has no verdict (function level: outcome 2's report does not print this section)
        lines = R.interpretation_lines(R.ReportData(h1=None, further=Furthers(holding)))
        self.assertEqual(lines[-1], "No row of the H1 × T-2 reading table applies: H1 has no verdict.")
        # 3. T-2 has no decision
        lines = R.interpretation_lines(R.ReportData(h1=h1(False), further=Furthers([w("HOLDS")] * 5)))
        self.assertEqual(lines[-1], "No row of the H1 × T-2 reading table applies: T-2 has no decision (insufficient worlds).")
        # 4. both
        lines = R.interpretation_lines(R.ReportData(h1=None, further=Furthers([w("HOLDS")] * 5)))
        self.assertEqual(lines[-1], "No row of the H1 × T-2 reading table applies: H1 has no verdict. T-2 has no decision (insufficient worlds).")
        # 5. both have a result and no row covers the combination (a decision outside HOLDS / not HOLDS)
        stub = type("F", (), {"t2": type("T", (), {"decision": "unexpected"})()})()
        lines = R.interpretation_lines(R.ReportData(h1=h1(True), further=stub))
        self.assertEqual(lines[-1], "No prespecified row of the H1 × T-2 reading table covers the observed combination.")
        for sentence in ("No row of the H1 × T-2 reading table applies:", "H1 has no verdict.", "T-2 has no decision (insufficient worlds).",
                         "No prespecified row of the H1 × T-2 reading table covers the observed combination."):
            self.assertIn(norm(sentence), PREREG_N)


if __name__ == "__main__":
    unittest.main()
