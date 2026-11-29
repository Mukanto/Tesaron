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


def world(seed, t2=HOLDS, given=HOLDS, nt2=FAILS, spearman=0.5, arm=HOLDS, c=HOLDS, o=HOLDS, h=F(1, 2), flat=F(3, 4)):
    return {
        "world_seed": seed,
        "learned": {"t2": outcome(t2), "arms": {k: outcome(arm) for k in A.SIDE_ARMS}},
        "given": {"t2": outcome(given), "arms": {k: outcome(arm) for k in A.SIDE_ARMS}},
        "learned_c": {"t2": outcome(c)},
        "nt2": outcome(nt2),
        "counts": {"learned": [(10, 1), (10, 1), (10, 0)], "given": [(10, 2), (10, 1), (10, 0)]},
        "spearman": spearman,
        "arm_s": {"outcomes": [HOLDS] * 10 + [FAILS] * 10, "h": h},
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
                     "FLAT_BEYOND", "FLAT_NOT_DISTINGUISHABLE", "SHUFFLE_TEMPLATE", "SPEARMAN_TEMPLATE", "EXPECTED_PARAGRAPH",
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

    def test_the_flat_profile_sentence_and_its_follow_ups(self):
        # 50 worlds, 45 hold, each with P_w = 3/4: sum = 37.5, the 95% quantile of Binomial(50, 3/4) is 42 (P(X <= 42) >= 0.95)
        doc = R.build_verdicts(worlds(45, 5, 0, flat=F(3, 4)))
        flat = doc["verdict_table"]["flat"]["learned"]
        q = flat["q95"]
        self.assertEqual((flat["n_defined"], flat["n_holds"], flat["sum_p"], flat["n_statements"], flat["n_wrong"]),
                         (50, 45, "37.5", 1500, 100))
        self.assertEqual(flat["pooled_error"], F(1, 15))
        expected = A.poisson_binomial([F(3, 4)] * 50)
        self.assertGreaterEqual(sum(expected[:q + 1]), F(95, 100))
        self.assertLess(sum(expected[:q]), F(95, 100))
        sentence = doc["report"]["additional_sentences"][2]
        self.assertEqual(sentence, "Against a flat error profile (the same band sizes and numbers of wrong statements, placed at "
                                   f"random), 37.50 HOLDS were expected over the 50 defined worlds (95% quantile {q}); 45 were observed; "
                                   "the pooled statement error is 1/15 (0.067).")
        beyond = doc["report"]["additional_sentences"][3]
        self.assertEqual(beyond, R.FLAT_BEYOND if 45 > q else R.FLAT_NOT_DISTINGUISHABLE)
        self.assertEqual(beyond, R.FLAT_BEYOND)  # 45 > 42
        # at P_w = 0.95 the quantile is 49 or 50: 45 observed is not beyond a flat profile
        low = R.build_verdicts(worlds(45, 5, 0, flat=F(19, 20)))
        self.assertEqual(low["report"]["additional_sentences"][3], R.FLAT_NOT_DISTINGUISHABLE)
        # n_holds equal to q95 is not beyond
        eq = R.build_verdicts(worlds(q, 50 - q, 0, flat=F(3, 4)))
        self.assertEqual(eq["verdict_table"]["flat"]["learned"]["q95"], q)
        self.assertEqual(eq["report"]["additional_sentences"][3], R.FLAT_NOT_DISTINGUISHABLE)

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

    def test_the_shuffled_sentence(self):
        ws = worlds(45, 5, 0, h=F(1, 2))
        doc = R.build_verdicts(ws)
        s = doc["verdict_table"]["s"]
        self.assertEqual((s["n_defined_t2"], s["n_holds"], s["sum_h"]), (50, 45, F(25)))
        expected = sum(A.poisson_binomial([F(1, 2)] * 50)[45:])
        self.assertEqual(s["p_at_least"], repr(A.exact_double(expected)))
        self.assertEqual(doc["report"]["additional_sentences"][4],
                         "With the learned degrees shuffled among the sources (20 permutations per world), 25.00 HOLDS were expected "
                         f"over the 50 worlds where T-2 is defined (one-sided Poisson-binomial probability of at least 45: "
                         f"{format(A.exact_double(expected), '.3g')}).")
        self.assertNotIn("E", doc["verdict_table"]["arms"])  # the equal-degree arm is dropped (PREREG 3.4)
        self.assertNotIn("equal", doc["report"]["additional_sentences"][4])

    def test_arm_s_aggregates_over_the_worlds_where_t2_is_defined_only(self):
        ws = worlds(30, 5, 15, h=F(1, 4))
        s = R.build_verdicts(ws)["verdict_table"]["s"]
        self.assertEqual((s["n_defined_t2"], s["n_holds"], s["sum_h"]), (35, 30, F(35, 4)))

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
