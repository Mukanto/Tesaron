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


def world(seed, t2=HOLDS, given=HOLDS, nt2=FAILS, spearman=0.5, arm=HOLDS, c=HOLDS):
    return {
        "world_seed": seed,
        "learned": {"t2": outcome(t2), "arms": {k: outcome(arm) for k in A.SIDE_ARMS}},
        "given": {"t2": outcome(given), "arms": {k: outcome(arm) for k in A.SIDE_ARMS}},
        "learned_c": {"t2": outcome(c)},
        "nt2": outcome(nt2),
        "counts": {"learned": [(10, 1), (10, 1), (10, 0)], "given": [(10, 2), (10, 1), (10, 0)]},
        "spearman": spearman,
    }


def worlds(n_holds, n_fails, n_undefined, start=1000, **kw):
    outs = [HOLDS] * n_holds + [FAILS] * n_fails + [UNDEFINED] * n_undefined
    return [world(start + i, t2=o, **kw) for i, o in enumerate(outs)]


def present(template: str) -> bool:
    """The template appears in the PREREG with its <placeholders>, whitespace normalised."""
    return norm(template) in NORMALISED


class WordingTests(unittest.TestCase):
    def test_the_constants_are_the_text_of_prereg_section_4(self):
        for name in ("HOLDS_TEMPLATE", "FAILS_TEMPLATE", "INSUFFICIENT_TEMPLATE", "GIVEN_TEMPLATE", "TWIN_TEMPLATE",
                     "SPEARMAN_TEMPLATE", "EXPECTED_PARAGRAPH", "LIMITATION"):
            text = getattr(R, name)
            quoted = f'"{text}"' if name.endswith("TEMPLATE") and name not in ("INSUFFICIENT_TEMPLATE",) else text
            self.assertTrue(present(text) or present(quoted), name)
        self.assertIn(R.QUALIFIER_TEMPLATE, NORMALISED)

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
                         "T-2 holds on at least 80% of worlds (one-sided Wilson bound, approximately 95%): in the system's "
                         "output, statements of higher degree are not less often correct than statements of lower degree (three "
                         "degree bands, tolerance 1/20), with source degrees learned from consistency with the rules. 48 of 50 "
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
        self.assertIn("The degree-reversal twin held on 3 of the 50 worlds where T-2 is defined; T-2 and the twin both held "
                      "on 3 of them.", doc["report"]["additional_sentences"])

    def test_the_qualifier_counts_only_worlds_where_both_hold(self):
        ws = worlds(48, 2, 0, nt2=FAILS)
        for w in ws[-2:]:
            w["nt2"] = outcome(HOLDS)  # the twin holds only where T-2 FAILS
        doc = R.build_verdicts(ws)
        self.assertIsNone(doc["report"]["qualifier"])
        self.assertIn("The degree-reversal twin held on 2 of the 50 worlds where T-2 is defined; T-2 and the twin both held "
                      "on 0 of them.", doc["report"]["additional_sentences"])

    def test_the_twin_on_undefined_worlds_does_not_count(self):
        ws = worlds(40, 4, 6, nt2=HOLDS)  # the twin holds everywhere, T-2 is undefined on 6
        doc = R.build_verdicts(ws)
        self.assertIn("The degree-reversal twin held on 44 of the 44 worlds where T-2 is defined; T-2 and the twin both held "
                      "on 40 of them.", doc["report"]["additional_sentences"])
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
        self.assertEqual(len(doc["report"]["additional_sentences"]), 3)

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
        self.assertEqual(doc["report"]["additional_sentences"][2],
                         "Learned source degrees against true reliabilities (descriptive, computed after the verdict): median "
                         "Spearman correlation 0.500 over 49 worlds where it is defined; positive on 48 of them.")
        self.assertEqual(doc["verdict_table"]["spearman"], {"median": 0.5, "n_defined": 49, "n_positive": 48, "n_undefined": 1})
        none = R.build_verdicts(worlds(48, 2, 0, spearman=None))
        self.assertIn("median Spearman correlation n/a over 0 worlds", none["report"]["additional_sentences"][2])

    def test_the_sentences_come_in_the_prereg_order_and_the_paragraphs_are_present(self):
        doc = R.build_verdicts(worlds(48, 2, 0))
        s = doc["report"]["additional_sentences"]
        self.assertTrue(s[0].startswith("With the given degrees") and s[1].startswith("The degree-reversal twin")
                        and s[2].startswith("Learned source degrees against true reliabilities"))
        self.assertEqual(doc["report"]["expected_verdict"], R.EXPECTED_PARAGRAPH)
        self.assertEqual(doc["report"]["limitation"], R.LIMITATION)
        lines = R.print_lines(doc)
        self.assertEqual(lines[0], doc["report"]["verdict_sentence"])
        self.assertIn(R.EXPECTED_PARAGRAPH, lines)
        self.assertEqual(lines[-1], R.LIMITATION)

    def test_the_arms_table_has_every_row_and_no_verdict_field(self):
        doc = R.build_verdicts(worlds(40, 5, 5))
        arms = doc["verdict_table"]["arms"]
        self.assertEqual(sorted(arms), sorted(["R", "C", "U", *[f"{a}_{s}" for a in A.SIDE_ARMS for s in ("learned", "given")]]))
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

    def test_the_bound_is_printed_with_three_decimals(self):
        self.assertEqual(R.fmt_bound(0.8), "0.800")
        self.assertEqual(R.fmt_bound(0.84999), "0.850")
        self.assertEqual(R.fmt_bound(None), "n/a")


if __name__ == "__main__":
    unittest.main()
