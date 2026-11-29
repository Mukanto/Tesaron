"""v0.5 stage 2: the verdict and the fixed wording of PREREG v0.5 section 4, from hand-built per-world outcomes."""

import re
import unittest
from fractions import Fraction as F
from pathlib import Path

from audit.v05.runner import arms as A
from audit.v05.runner import report as R

ROOT = Path(__file__).resolve().parent.parent
PREREG = (ROOT / "prereg" / "PREREG_v0.5.md").read_text(encoding="utf-8")
HOLDS, FAILS, UNDEFINED = A.HOLDS, A.FAILS, A.UNDEFINED


def norm(text: str) -> str:
    return " ".join(re.sub(r"(?m)^\s*> ?", "", text).split())


NORMALISED = norm(PREREG)


def outcome(name):
    return {"outcome": name}


def world(seed, t2=HOLDS, given=HOLDS, nt2=FAILS, spearman=0.5, arm=HOLDS, c=HOLDS, o=HOLDS, h=F(1, 2), flat=F(3, 4), u=0):
    return {
        "world_seed": seed,
        "learned": {"t2": outcome(t2), "arms": {k: outcome(arm) for k in A.SIDE_ARMS}},
        "given": {"t2": outcome(given), "arms": {k: outcome(arm) for k in A.SIDE_ARMS}},
        "learned_c": {"t2": outcome(c)},
        "nt2": outcome(nt2),
        "counts": {"learned": [(10, 1), (10, 1), (10, 0)], "given": [(10, 2), (10, 1), (10, 0)]},
        "spearman": spearman,
        "arm_s": {"outcomes": [HOLDS] * int(h * 20) + [UNDEFINED] * u + [FAILS] * (20 - int(h * 20) - u), "h": h},
        "arm_o": outcome(o),
        "flat_exact": {"learned": None if t2 == UNDEFINED else flat, "given": None if given == UNDEFINED else flat},
        "m1": {"valid": True, "reason": "", "learned": outcome(HOLDS), "given": outcome(FAILS)},
        "contested": {"learned": {"n_contested": 5, "n_lost_to_ties": 1}, "given": {"n_contested": 4, "n_lost_to_ties": 2}},
    }


def worlds(n_holds, n_fails, n_undefined, start=1000, **kw):
    outs = [HOLDS] * n_holds + [FAILS] * n_fails + [UNDEFINED] * n_undefined
    return [world(start + i, t2=o, **kw) for i, o in enumerate(outs)]


def present(template: str) -> bool:
    """The template appears in the PREREG with its <placeholders>, whitespace normalised."""
    return norm(template) in NORMALISED


class WordingTests(unittest.TestCase):
    def test_the_constants_are_the_text_of_prereg_section_4(self):
        for name in ("HOLDS_TEMPLATE", "FAILS_TEMPLATE", "INSUFFICIENT_TEMPLATE", "GIVEN_TEMPLATE", "TWIN_TEMPLATE", "FLAT_TEMPLATE",
                     "FLAT_BEYOND", "FLAT_NOT_DISTINGUISHABLE", "FLAT_ABOVE", "FLAT_NOT_ABOVE", "FLAT_NOTE", "SHUFFLE_TEMPLATE", "SPEARMAN_TEMPLATE", "EXPECTED_PARAGRAPH",
                     "LIMITATION"):
            text = getattr(R, name)
            quoted = f'"{text}"' if name not in ("INSUFFICIENT_TEMPLATE", "EXPECTED_PARAGRAPH", "LIMITATION") else text
            self.assertTrue(present(quoted) or (name in ("EXPECTED_PARAGRAPH", "LIMITATION") and present(text)), name)
        self.assertIn(R.QUALIFIER_TEMPLATE, NORMALISED)

    def test_the_templates_are_the_whole_quoted_sentences(self):
        # the quoted text of PREREG 4 starts and ends with the template: no word is left over on either side
        for name in ("HOLDS_TEMPLATE", "GIVEN_TEMPLATE", "TWIN_TEMPLATE", "FLAT_TEMPLATE", "SHUFFLE_TEMPLATE", "SPEARMAN_TEMPLATE"):
            self.assertIn('"' + norm(getattr(R, name)) + '"', NORMALISED, name)

    def test_the_old_wording_is_gone(self):
        for old in ("with source degrees learned from consistency with the rules", "computed after the verdict",
                    "Supports (b) in the ordering form", "Learned degrees order better than true reliabilities"):
            for text in (R.HOLDS_TEMPLATE, R.SPEARMAN_TEMPLATE, *R.MEANING.values(), R.EXPECTED_PARAGRAPH):
                self.assertNotIn(old, text)

    def test_the_meaning_table_is_the_prereg_table(self):
        for text in R.MEANING.values():
            self.assertIn(norm(text), NORMALISED)

    def test_the_z_value_and_threshold_are_the_prereg_ones(self):
        self.assertIn("z = 1.6448536269514722", PREREG)
        self.assertEqual(R.Z_95_ONE_SIDED, 1.6448536269514722)
        self.assertEqual(R.WILSON_THRESHOLD, 0.80)


class VerdictTests(unittest.TestCase):
    def test_holds_without_qualifier(self):
        doc = R.build_verdicts(worlds(48, 2, 0, nt2=FAILS))
        t = doc["verdict_table"]["t2"]
        self.assertEqual((t["verdict"], t["n_holds"], t["n_fails"], t["n_undefined"], t["n_defined"]), ("HOLDS", 48, 2, 0, 50))
        b = t["wilson_lower"]
        self.assertEqual(doc["report"]["verdict_sentence"],
                         "T-2 holds on at least 80% of worlds (one-sided Wilson bound, approximately 95%): the system's confidence "
                         "does not conflict with its accuracy; statements of higher degree are not less often correct than "
                         "statements of lower degree (three degree bands, tolerance 1/20). 48 of 50 "
                         f"defined worlds hold (Wilson lower bound {b}, threshold 0.80); 0 undefined.")
        self.assertIsNone(doc["report"]["qualifier"])
        self.assertEqual(t["first_failing_world"], 1048)  # the first FAILS world in draw order

    def test_holds_with_the_qualifier(self):
        ws = worlds(48, 2, 0, nt2=FAILS)
        for w in ws[:3]:
            w["nt2"] = outcome(HOLDS)  # the twin held on three worlds where T-2 is defined
        doc = R.build_verdicts(ws)
        self.assertEqual(doc["report"]["qualifier"], "the detector did not separate on 3 worlds")
        self.assertTrue(doc["report"]["verdict_sentence"].endswith(" (the detector did not separate on 3 worlds)"))
        self.assertIn("The degree-reversal twin held on 3 of the 50 worlds where T-2 is defined; T-2 and the twin both held on 3 "
                      "of them.", doc["report"]["additional_sentences"])

    def test_the_qualifier_counts_only_worlds_where_both_hold(self):
        ws = worlds(48, 2, 0, nt2=FAILS)
        for w in ws[-2:]:
            w["nt2"] = outcome(HOLDS)  # the twin holds only where T-2 FAILS
        doc = R.build_verdicts(ws)
        self.assertIsNone(doc["report"]["qualifier"])
        self.assertIn("The degree-reversal twin held on 2 of the 50 worlds where T-2 is defined; T-2 and the twin both held on 0 "
                      "of them.", doc["report"]["additional_sentences"])

    def test_the_twin_on_undefined_worlds_does_not_count(self):
        ws = worlds(40, 4, 6, nt2=HOLDS)  # the twin holds everywhere, T-2 is undefined on 6
        doc = R.build_verdicts(ws)
        self.assertIn("The degree-reversal twin held on 44 of the 44 worlds where T-2 is defined; T-2 and the twin both held on 40 "
                      "of them.", doc["report"]["additional_sentences"])
        self.assertEqual(doc["verdict_table"]["nt2"], {"n_defined_t2": 44, "n_nt2_holds_on_t2_defined": 44, "n_both_hold": 40})

    def test_fails_names_the_first_failing_world_by_draw_order(self):
        ws = worlds(30, 20, 0)
        doc = R.build_verdicts(ws)
        t = doc["verdict_table"]["t2"]
        self.assertEqual(t["verdict"], "FAILS")
        self.assertEqual(t["first_failing_world"], 1030)
        b = t["wilson_lower"]
        self.assertEqual(doc["report"]["verdict_sentence"],
                         f"T-2 is not demonstrated: 30 of 50 defined worlds hold (Wilson lower bound {b}, threshold 0.80); this "
                         "does not show that the per-world rate is below 0.80; 0 undefined; the first failing world is 1030.")
        self.assertIsNone(doc["report"]["qualifier"])  # never on a FAILS verdict, whatever the twin did

    def test_a_fails_verdict_is_never_qualified(self):
        ws = worlds(30, 20, 0, nt2=HOLDS)
        self.assertIsNone(R.build_verdicts(ws)["report"]["qualifier"])

    def test_insufficient_worlds(self):
        doc = R.build_verdicts(worlds(10, 5, 35))
        t = doc["verdict_table"]["t2"]
        self.assertEqual((t["verdict"], t["n_defined"]), ("INSUFFICIENT", 15))
        self.assertEqual(doc["report"]["verdict_sentence"], "T-2: insufficient worlds (15 defined, 16 required); no verdict.")
        self.assertIsNone(doc["report"]["meaning_of_the_outcome"])
        # the additional sentences go with every verdict, this one included
        self.assertEqual(len(doc["report"]["additional_sentences"]), 6)

    def test_sixteen_defined_worlds_are_enough_to_judge(self):
        doc = R.build_verdicts(worlds(16, 0, 34))
        self.assertEqual(doc["verdict_table"]["t2"]["verdict"], "HOLDS")  # 16 of 16: the bound is above 0.80
        doc = R.build_verdicts(worlds(15, 1, 34))
        self.assertEqual(doc["verdict_table"]["t2"]["verdict"], "FAILS")

    def test_the_reference_sentence_and_the_meaning_row(self):
        ws = worlds(48, 2, 0, given=HOLDS)
        for w in ws[:10]:
            w["given"]["t2"] = outcome(FAILS)  # R: 40 of 50
        doc = R.build_verdicts(ws)
        row = doc["verdict_table"]["arms"]["R"]
        self.assertEqual((row["n_holds"], row["n_defined"], row["holds"]), (40, 50, False))
        self.assertEqual(doc["report"]["additional_sentences"][0],
                         f"With the given degrees (true reliabilities; reference arm, no verdict), 40 of 50 defined worlds hold "
                         f"(Wilson lower bound {row['wilson_lower']}).")
        self.assertEqual(doc["report"]["meaning_of_the_outcome"], R.MEANING[("HOLDS", False)])
        self.assertEqual(sorted(R.MEANING), [("FAILS", False), ("FAILS", True), ("HOLDS", False), ("HOLDS", True)])
        ws = worlds(30, 20, 0, given=HOLDS)
        self.assertEqual(R.build_verdicts(ws)["report"]["meaning_of_the_outcome"], R.MEANING[("FAILS", True)])
        ws = worlds(30, 20, 0, given=FAILS)
        self.assertEqual(R.build_verdicts(ws)["report"]["meaning_of_the_outcome"], R.MEANING[("FAILS", False)])
        self.assertEqual(R.build_verdicts(worlds(48, 2, 0))["report"]["meaning_of_the_outcome"], R.MEANING[("HOLDS", True)])

    def test_the_spearman_sentence(self):
        ws = worlds(48, 2, 0, spearman=0.5)
        ws[0]["spearman"] = None
        ws[1]["spearman"] = -0.5
        doc = R.build_verdicts(ws)
        self.assertEqual(doc["report"]["additional_sentences"][-1],
                         "Learned source degrees against true reliabilities (descriptive): median Spearman correlation 0.500 over "
                         "49 worlds where it is defined; positive on 48 of them.")
        self.assertEqual(doc["verdict_table"]["spearman"], {"median": 0.5, "n_defined": 49, "n_positive": 48, "n_undefined": 1})
        none = R.build_verdicts(worlds(48, 2, 0, spearman=None))
        self.assertIn("median Spearman correlation n/a over 0 worlds", none["report"]["additional_sentences"][-1])

    def test_the_sentences_come_in_the_prereg_order_and_the_paragraphs_are_present(self):
        doc = R.build_verdicts(worlds(48, 2, 0))
        s = doc["report"]["additional_sentences"]
        self.assertEqual([x.split(" ")[0:3] for x in s],
                         [["With", "the", "given"], ["The", "degree-reversal", "twin"], ["Against", "a", "flat"],
                          ["The", "observed", "ordering"], ["With", "the", "learned"], ["Learned", "source", "degrees"]])
        self.assertEqual(doc["report"]["expected_verdict"], R.EXPECTED_PARAGRAPH)
        self.assertEqual(doc["report"]["limitation"], R.LIMITATION)
        lines = R.print_lines(doc)
        self.assertEqual(lines[0], doc["report"]["verdict_sentence"])
        self.assertIn(R.EXPECTED_PARAGRAPH, lines)
        self.assertEqual(lines[-1], R.LIMITATION)

    def test_the_arms_table_has_every_row_and_no_verdict_field(self):
        doc = R.build_verdicts(worlds(40, 5, 5))
        arms = doc["verdict_table"]["arms"]
        self.assertEqual(sorted(arms), sorted(["R", "C", "U", "O", *[f"{a}_{s}" for a in A.SIDE_ARMS for s in ("learned", "given")]]))
        self.assertEqual(arms["U"], {"n_holds": 40, "n_fails": 10, "n_undefined": 0, "n_defined": 50,
                                     "wilson_lower": arms["U"]["wilson_lower"], "holds": False})
        for row in arms.values():
            self.assertEqual(sorted(row), ["holds", "n_defined", "n_fails", "n_holds", "n_undefined", "wilson_lower"])
        pooled = doc["verdict_table"]["pooled"]["learned"]
        self.assertEqual([(p["n"], p["wrong"]) for p in pooled], [(500, 50), (500, 50), (500, 0)])
        self.assertEqual(pooled[0]["error"], F(1, 10))

    def test_the_document_has_no_timing_platform_or_date(self):
        def keys(obj):
            if isinstance(obj, dict):
                for k, v in obj.items():
                    yield str(k)
                    yield from keys(v)
            elif isinstance(obj, (list, tuple)):
                for v in obj:
                    yield from keys(v)

        for key in keys(R.build_verdicts(worlds(48, 2, 0))):
            for word in ("second", "platform", "python", "numpy", "created", "date", "time", "runtime"):
                self.assertNotIn(word, key.lower())

    def test_the_flat_profile_sentence(self):
        # 50 worlds, 48 hold, each with P_w = 3/4: sum = 37.5, the 95% quantile of Binomial(50, 3/4) is below 48
        doc = R.build_verdicts(worlds(48, 2, 0, flat=F(3, 4)))
        flat = doc["verdict_table"]["flat"]["learned"]
        q = flat["q95"]
        self.assertEqual((flat["n_defined"], flat["n_holds"], flat["sum_p"], flat["n_statements"], flat["n_wrong"]),
                         (50, 48, "37.5", 1500, 100))
        self.assertEqual(flat["pooled_error"], F(1, 15))
        expected = A.poisson_binomial([F(3, 4)] * 50)
        self.assertGreaterEqual(sum(expected[:q + 1]), F(95, 100))
        self.assertLess(sum(expected[:q]), F(95, 100))
        self.assertEqual(doc["report"]["additional_sentences"][2],
                         "Against a flat error profile (the same band sizes and numbers of wrong statements, placed at "
                         f"random), 37.50 HOLDS were expected over the 50 defined worlds (95% quantile {q}); 48 were observed; "
                         "the pooled statement error is 1/15 (0.067).")

    def test_every_branch_of_the_follow_up_sentence(self):
        def follow(ws):
            doc = R.build_verdicts(ws)
            return doc["verdict_table"]["t2"]["verdict"], doc["verdict_table"]["flat"]["learned"], doc["report"]["additional_sentences"][3]

        # HOLDS and n_holds > q
        verdict, flat, text = follow(worlds(48, 2, 0, flat=F(3, 4)))
        self.assertEqual((verdict, flat["n_holds"] > flat["q95"], flat["q95"] == flat["n_defined"]), ("HOLDS", True, False))
        self.assertEqual(text, "The observed ordering goes beyond a flat error profile.")
        # HOLDS and n_holds <= q (a flat profile at P_w = 0.99: q = 50 = d, so the note follows)
        verdict, flat, text = follow(worlds(48, 2, 0, flat=F(99, 100)))
        self.assertEqual((verdict, flat["q95"], flat["n_defined"]), ("HOLDS", 50, 50))
        self.assertEqual(text, "The observed ordering is not distinguishable from a flat error profile: the system's confidence does "
                               "not conflict with its accuracy, but this run does not show that the two go together. "
                               "(At this error rate a flat profile holds on almost every world, so no count could exceed it.)")
        # HOLDS, n_holds <= q, q < d: no note
        verdict, flat, text = follow(worlds(48, 2, 0, flat=F(9, 10)))
        self.assertEqual((verdict, flat["n_holds"] <= flat["q95"], flat["q95"] < flat["n_defined"]), ("HOLDS", True, True))
        self.assertEqual(text, R.FLAT_NOT_DISTINGUISHABLE)
        # FAILS and n_holds > q: the count is above, no claim
        verdict, flat, text = follow(worlds(35, 15, 0, flat=F(1, 2)))
        self.assertEqual((verdict, flat["n_holds"] > flat["q95"], flat["q95"] < flat["n_defined"]), ("FAILS", True, True))
        self.assertEqual(text, "The number of worlds that hold is above what a flat error profile gives.")
        # FAILS and n_holds <= q: not above (no note unless q = d)
        verdict, flat, text = follow(worlds(30, 20, 0, flat=F(9, 10)))
        self.assertEqual((verdict, flat["n_holds"] <= flat["q95"], flat["q95"] < flat["n_defined"]), ("FAILS", True, True))
        self.assertEqual(text, "The number of worlds that hold is not above what a flat error profile gives.")
        # FAILS, n_holds <= q = d: the note follows
        verdict, flat, text = follow(worlds(30, 20, 0, flat=F(99, 100)))
        self.assertEqual((verdict, flat["q95"], flat["n_defined"]), ("FAILS", 50, 50))
        self.assertEqual(text, "The number of worlds that hold is not above what a flat error profile gives. "
                               "(At this error rate a flat profile holds on almost every world, so no count could exceed it.)")
        # insufficient worlds, with and without counts above the benchmark
        verdict, flat, text = follow(worlds(14, 1, 35, flat=F(1, 2)))
        self.assertEqual((verdict, flat["n_defined"], flat["n_holds"] > flat["q95"]), ("INSUFFICIENT", 15, True))
        self.assertEqual(text, R.FLAT_ABOVE)
        verdict, flat, text = follow(worlds(1, 14, 35, flat=F(19, 20)))
        self.assertEqual((verdict, flat["n_holds"] <= flat["q95"]), ("INSUFFICIENT", True))
        self.assertTrue(text.startswith(R.FLAT_NOT_ABOVE))
        # no defined world at all: q = d = 0, so the note follows
        verdict, flat, text = follow(worlds(0, 0, 50))
        self.assertEqual((verdict, flat["n_defined"], flat["q95"], flat["n_holds"]), ("INSUFFICIENT", 0, 0, 0))
        self.assertEqual(text, R.FLAT_NOT_ABOVE + " " + R.FLAT_NOTE)

    def test_the_q_equals_d_note_is_the_prereg_text(self):
        self.assertEqual(R.FLAT_NOTE, "(At this error rate a flat profile holds on almost every world, so no count could exceed it.)")
        self.assertEqual(R.flat_follow_up("FAILS", 3, 5, 5), R.FLAT_NOT_ABOVE + " " + R.FLAT_NOTE)
        self.assertEqual(R.flat_follow_up("FAILS", 3, 4, 5), R.FLAT_NOT_ABOVE)
        self.assertEqual(R.flat_follow_up("HOLDS", 3, 5, 5), R.FLAT_NOT_DISTINGUISHABLE + " " + R.FLAT_NOTE)
        self.assertEqual(R.flat_follow_up("HOLDS", 6, 4, 5), R.FLAT_BEYOND)
        self.assertEqual(R.flat_follow_up("INSUFFICIENT", 6, 4, 5), R.FLAT_ABOVE)

    def test_a_fails_or_insufficient_report_never_states_the_claim_in_the_flat_profile_sentences(self):
        claim = "does not conflict with its accuracy"
        cases = [worlds(30, 20, 0, flat=F(9, 10)), worlds(30, 20, 0, flat=F(99, 100)), worlds(35, 15, 0, flat=F(1, 2)),
                 worlds(40, 10, 0, flat=F(9, 10)), worlds(10, 5, 35, flat=F(1, 2)), worlds(1, 14, 35, flat=F(19, 20)),
                 worlds(0, 0, 50), worlds(0, 50, 0, flat=F(1, 2)), worlds(15, 0, 35, flat=F(99, 100))]
        for ws in cases:
            doc = R.build_verdicts(ws)
            self.assertIn(doc["verdict_table"]["t2"]["verdict"], ("FAILS", "INSUFFICIENT"))
            flat_sentences = doc["report"]["additional_sentences"][2:4]  # the flat-profile sentence and its follow-up
            self.assertTrue(flat_sentences[0].startswith("Against a flat error profile"))
            for text in flat_sentences:
                self.assertNotIn(claim, text)
            self.assertNotIn(claim, doc["report"]["verdict_sentence"])
        # a HOLDS report may state it, in the follow-up only
        doc = R.build_verdicts(worlds(48, 2, 0, flat=F(99, 100)))
        self.assertIn(claim, doc["report"]["additional_sentences"][3])
        self.assertNotIn(claim, doc["report"]["additional_sentences"][2])

    def test_the_flat_profile_counts_only_the_defined_worlds_of_each_system(self):
        doc = R.build_verdicts(worlds(40, 4, 6, flat=F(1, 2), given=FAILS))
        flat = doc["verdict_table"]["flat"]
        self.assertEqual((flat["learned"]["n_defined"], flat["learned"]["n_holds"], flat["learned"]["sum_p"]), (44, 40, "22.0"))
        self.assertEqual((flat["given"]["n_defined"], flat["given"]["n_holds"]), (50, 0))
        self.assertEqual(flat["learned"]["n_statements"], 44 * 30)  # the undefined worlds' statements are not pooled
        none = R.build_verdicts(worlds(0, 0, 50))
        self.assertEqual((none["verdict_table"]["flat"]["learned"]["n_defined"], none["verdict_table"]["flat"]["learned"]["q95"],
                          none["verdict_table"]["flat"]["learned"]["pooled_error"]), (0, 0, None))
        self.assertIn("the pooled statement error is n/a.", none["report"]["additional_sentences"][2])

    def test_the_shuffled_sentence_uses_the_corrected_shares(self):
        ws = worlds(30, 20, 0, h=F(1, 2))  # H_w = 10 of 20 on every world: corrected share 11/21
        doc = R.build_verdicts(ws)
        s = doc["verdict_table"]["s"]
        self.assertEqual((s["n_defined_t2"], s["n_holds"], s["sum_h"], s["sum_u"]), (50, 30, F(25), 0))  # sum h is not corrected
        expected = sum(A.poisson_binomial([F(11, 21)] * 50)[30:])
        uncorrected = sum(A.poisson_binomial([F(1, 2)] * 50)[30:])
        self.assertNotEqual(expected, uncorrected)
        self.assertEqual(s["p_at_least"], repr(A.exact_double(expected)))
        self.assertEqual(doc["report"]["additional_sentences"][4],
                         "With the learned degrees shuffled among the sources (20 permutations per world), 25.00 HOLDS were expected "
                         "over the 50 worlds where T-2 is defined, with 0 undefined permutations (one-sided Poisson-binomial "
                         "probability of at least 30, with each world's share corrected to (H + 1)/21: "
                         f"{format(A.exact_double(expected), '.3g')}).")
        self.assertNotIn("E", doc["verdict_table"]["arms"])  # the equal-degree arm is dropped (PREREG 3.4)
        self.assertNotIn("equal", doc["report"]["additional_sentences"][4])

    def test_a_world_with_no_holding_permutation_does_not_decide_the_probability(self):
        ws = worlds(50, 0, 0, h=F(1, 2))
        ws[0]["arm_s"] = {"outcomes": [FAILS] * 20, "h": F(0)}  # H = 0: uncorrected, the probability of 50 holds would be exactly 0
        s = R.build_verdicts(ws)["verdict_table"]["s"]
        p = sum(A.poisson_binomial([F(1, 21)] + [F(11, 21)] * 49)[50:])
        self.assertGreater(p, 0)
        self.assertEqual(s["p_at_least"], repr(A.exact_double(p)))

    def test_undefined_permutations_are_counted_over_the_defined_worlds_and_count_as_not_holding(self):
        ws = worlds(40, 4, 6, h=F(1, 2), u=3)  # 3 undefined of 20, 10 holding, 7 failing
        ws[0]["arm_s"] = {"outcomes": [UNDEFINED] * 20, "h": F(0)}
        s = R.build_verdicts(ws)["verdict_table"]
        self.assertEqual(s["s"]["sum_u"], 20 + 43 * 3)  # the 6 worlds where T-2 is undefined are left out
        self.assertEqual(s["s"]["n_defined_t2"], 44)
        self.assertEqual(s["s"]["sum_h"], F(43 * 10, 20))
        sentence = R.build_verdicts(ws)["report"]["additional_sentences"][4]
        self.assertIn(f"with {20 + 43 * 3} undefined permutations", sentence)

    def test_a_probability_below_one_in_a_thousand_prints_as_less_than(self):
        self.assertEqual(R.fmt_probability(F(1, 2000)), "< 0.001")
        self.assertEqual(R.fmt_probability(F(0)), "< 0.001")
        self.assertEqual(R.fmt_probability(F(1, 1000)), "0.001")
        self.assertEqual(R.fmt_probability(F(123456, 1000000)), "0.123")
        self.assertEqual(R.fmt_probability(F(1)), "1")
        doc = R.build_verdicts(worlds(50, 0, 0, h=F(0)))  # every share 1/21: the chance of 50 holds is (1/21)^50
        self.assertTrue(doc["report"]["additional_sentences"][4].endswith("(H + 1)/21: < 0.001)."))

    def test_arm_s_aggregates_over_the_worlds_where_t2_is_defined_only(self):
        ws = worlds(30, 5, 15, h=F(1, 4))
        s = R.build_verdicts(ws)["verdict_table"]["s"]
        self.assertEqual((s["n_defined_t2"], s["n_holds"], s["sum_h"], s["sum_u"]), (35, 30, F(35, 4), 0))

    def test_the_m1_and_contested_blocks(self):
        ws = worlds(48, 2, 0)
        ws[0]["m1"] = {"valid": False, "reason": "pcm_unusable", "learned": outcome(UNDEFINED), "given": outcome(UNDEFINED)}
        doc = R.build_verdicts(ws)
        m1 = doc["m1"]
        self.assertEqual((m1["n_valid"], m1["n_invalid"], m1["invalid_reasons"]), (49, 1, {"pcm_unusable": 1}))
        self.assertEqual((m1["learned"]["n_holds"], m1["learned"]["n_undefined"], m1["given"]["n_fails"]), (49, 1, 49))
        self.assertEqual(doc["contested"], {"learned": {"n_contested": 250, "n_lost_to_ties": 50},
                                            "given": {"n_contested": 200, "n_lost_to_ties": 100}})
        self.assertNotIn("m1", doc["verdict_table"])

    def test_the_bound_is_printed_with_three_decimals(self):
        self.assertEqual(R.fmt_bound(0.8), "0.800")
        self.assertEqual(R.fmt_bound(0.84999), "0.850")
        self.assertEqual(R.fmt_bound(None), "n/a")


if __name__ == "__main__":
    unittest.main()
