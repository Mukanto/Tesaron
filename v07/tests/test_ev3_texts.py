"""`texts.json`: the approved texts are those of Appendix A of the pre-registration, the labels are not approved."""

from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from evaluation import verdict

PREREG = Path(__file__).resolve().parents[2] / "prereg" / "PREREG_v0.7.md"
SENTENCES = ("main_supported", "main_not_supported", "k_supported", "k_not_supported")  # in the order of Appendix A
LINES = {  # the lines with placeholders, in the order of Appendix A, with their names in the order in which they stand
    "c4_shares": ["part_or", "part_d"],
    "delta_parts": ["or_l", "d_l", "or_r", "d_r"],
    "aucs": ["or_pos", "n_pos", "or_neg", "n_neg", "d"],
}
BOUNDS = ("bound_g", "bound_delta")  # one line of Appendix A, written for G; "the same with Δ"
SAME_FOR_DELTA = " (Δ için aynı biçimde.)"
UNCHANGED = {"no_verdict": "Hüküm yok: "}
FORBIDDEN = ("etki yok", "kanıtladı")
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def quoted_lines() -> list:
    """The quoted lines of Appendix A: the four sentences, the three lines next to the verdict, the line of a bound."""
    section = PREREG.read_text(encoding="utf-8").split("## Appendix A. Printed texts")[1]
    return [line[2:] for line in section.splitlines() if line.startswith("> ")]


def sentences() -> dict:
    return dict(zip(SENTENCES, quoted_lines()[:4]))  # main holds, main does not, K holds, K does not


def entries() -> dict:
    return json.loads(verdict.TEXTS.read_text(encoding="utf-8"))


class Texts(unittest.TestCase):
    def test_the_approved_sentences_are_those_of_the_appendix(self):
        self.assertEqual(len(quoted_lines()), 8)
        for key, text in sentences().items():
            self.assertEqual(entries()[key]["text"], text, key)

    def test_the_lines_next_to_the_verdict_are_those_of_the_appendix(self):
        for key, quoted in zip(LINES, quoted_lines()[4:7]):
            text = entries()[key]["text"]
            self.assertEqual(PLACEHOLDER.sub("{…}", text), quoted, key)
            self.assertEqual(PLACEHOLDER.findall(text), LINES[key], key)

    def test_the_lines_of_the_bounds_are_those_of_the_appendix(self):
        quoted = quoted_lines()[7]
        self.assertTrue(quoted.endswith(SAME_FOR_DELTA) and quoted.startswith("G için "))
        of_g = quoted.removesuffix(SAME_FOR_DELTA)
        for key, expected in zip(BOUNDS, (of_g, "Δ" + of_g.removeprefix("G"))):
            text = entries()[key]["text"]
            self.assertEqual(PLACEHOLDER.sub("{…}", text), expected, key)
            self.assertEqual(PLACEHOLDER.findall(text), ["bound"], key)

    def test_only_the_texts_of_the_appendix_are_approved(self):
        approved = {key for key, entry in entries().items() if entry["status"] == "approved"}
        self.assertEqual(approved, {*SENTENCES, *LINES, *BOUNDS})
        self.assertEqual({entry["status"] for entry in entries().values()}, {"approved", "label"})

    def test_the_label_that_opens_no_verdict(self):
        for key, text in UNCHANGED.items():
            self.assertEqual(entries()[key]["text"], text, key)

    def test_no_forbidden_wording(self):
        for key, entry in entries().items():
            for wording in FORBIDDEN:
                self.assertNotIn(wording, entry["text"].lower(), key)


if __name__ == "__main__":
    unittest.main()
