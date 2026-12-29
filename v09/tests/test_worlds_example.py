"""The worked example of the supplement (section 11) through injected streams, down to the bytes of its rows."""

from __future__ import annotations

import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from worlds_common import NAMESPACE, PREFIX, Tape, identity_words, shuffle_words, spec3  # noqa: E402

L = 18446744073709551615
K = 6148914691236517205  # L / 3
RELIABILITIES = (900, 700, 700, 600, 700, 700, 700, 700)
TOPICS = ((2, 17), (4, 11), (8, 19), (16, 3))
TRUTH = (1, 0, 0, 1)  # POS, NEG, NEG, POS
FINAL_POSITION = {(0, 0): 0, (0, 1): 7, (1, 1): 12, (2, 0): 18, (1, 0): 31, (3, 1): 46, (2, 1): 50, (3, 0): 59}
E_START = 112 * 2 + 168 * 3  # arrangement E follows C and R before the row shuffle; (topic, 0 = s0 | 1 = s3)


def table(*rows) -> bytes:
    return "".join("\t".join(row.split()) + "\n" for row in rows).encode("utf-8")


def injected() -> dict:
    canonical = [(x, y) for x in range(20) for y in range(20) if x != y]
    others = [p for p in canonical if p not in TOPICS]
    topics = others[:168] + list(TOPICS) + others[168:]  # the four topics open the 212 available ones

    special = {position: E_START + 2 * t + side for (t, side), position in FINAL_POSITION.items()}
    fillers = iter(range(1080))  # arrangement C comes first: no E report of s0 or s3 precedes R0060
    order = [special[position] if position in special else next(fillers) for position in range(60)]
    used = set(order)
    order += [index for index in range(1080) if index not in used]

    relations = [0] * (3 * len(canonical))
    for atom, b in zip(TOPICS, TRUTH):
        relations[3 * canonical.index(atom) + 1] = b

    words = {
        "pair/structure/matching": shuffle_words(range(8), [0, 3, 1, 2, 4, 5, 6, 7]),
        "pair/structure/extra-sources": shuffle_words(range(8), [0, 1, 2, 4, 3, 5, 6, 7]),
        "pair/copy/selection": shuffle_words(range(4), [0, 1, 2, 3]),
        "pair/copy/direction": [0, 0],
        "pair/copy/probability": [K, K],
        "A/structure/relation-topics": shuffle_words(canonical, topics),
        "A/structure/extra-topics": identity_words(212),
        "A/structure/row-order": shuffle_words(range(1080), order),
        "A/truth/relations": relations,
        "A/errors/extra/s0": [900, 0, 899, 955] + [0] * 36,  # by final order: topics 0, 2, 1, 3
        "A/errors/extra/s3": [599, 600, 611, 1] + [0] * 41,  # by final order: topics 0, 1, 3, 2
        "A/copy/decisions": [0, K, K - 1, L - 1] + [0] * 76,
    }
    return {name: Tape(values) for name, values in words.items()}


class WorkedExample(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pair = spec3.generate_pair(0, namespace=NAMESPACE, prefix=PREFIX, reliabilities=RELIABILITIES,
                                       overrides=injected())
        cls.private = spec3.private_tables(cls.pair)

    def lines(self, data: bytes, keep) -> bytes:
        return b"".join(line for line in data.splitlines(keepends=True) if keep(line.decode("utf-8").rstrip("\n")))

    def test_the_pair_is_admissible(self):
        spec3.check_pair(self.pair)

    def test_pair_row(self):
        data = self.private["pairs.tsv"].splitlines(keepends=True)
        self.assertEqual(b"".join(data[:2]), table(
            "pair low high active original copier c_num c_den",
            "0 s0 s3 1 s0 s3 6148914691236517205 18446744073709551615"))

    def test_public_report_rows(self):
        atoms = {"r2(e02,e17)", "r2(e04,e11)", "r2(e08,e19)", "r2(e16,e03)"}
        rows = self.lines(spec3.public_tables(self.pair.on.A)["reports"], lambda line: line.split("\t")[2] in atoms)
        self.assertEqual(rows, table(
            "R0000 s0 r2(e02,e17) NEG",
            "R0007 s3 r2(e02,e17) NEG",
            "R0012 s3 r2(e04,e11) POS",
            "R0018 s0 r2(e08,e19) NEG",
            "R0031 s0 r2(e04,e11) NEG",
            "R0046 s3 r2(e16,e03) NEG",
            "R0050 s3 r2(e08,e19) NEG",
            "R0059 s0 r2(e16,e03) NEG"))

    def test_private_common_rows(self):
        data = self.private["A/common.tsv"].splitlines(keepends=True)
        self.assertEqual(b"".join(data[:5]), table(
            "pair topic x y low_report high_report q would_copy used_on used_off",
            "0 0 e02 e17 R0000 R0007 0 1 1 0",
            "0 1 e04 e11 R0031 R0012 6148914691236517205 0 0 0",
            "0 2 e08 e19 R0018 R0050 6148914691236517204 1 1 0",
            "0 3 e16 e03 R0059 R0046 18446744073709551614 0 0 0"))

    def test_personal_trials_and_signs(self):
        ids = {"R0000", "R0007", "R0012", "R0018", "R0031", "R0046", "R0050", "R0059"}
        rows = self.lines(self.private["A/own.tsv"], lambda line: line.split("\t")[0] in ids)
        self.assertEqual(rows, table(
            "R0000 900 NEG", "R0007 599 POS", "R0012 600 POS", "R0018 0 NEG", "R0031 899 NEG", "R0046 611 NEG",
            "R0050 1 NEG", "R0059 955 NEG"))

    def test_copying_off_changes_back_one_sign(self):
        on = {r.id: r.polarity for r in self.pair.on.A.system_input.reports}
        off = {r.id: r.polarity for r in self.pair.off.A.system_input.reports}
        ids = ("R0000", "R0007", "R0012", "R0018", "R0031", "R0046", "R0050", "R0059")
        self.assertEqual([i for i in ids if on[i] != off[i]], ["R0007"])
        self.assertEqual(off["R0007"], "POS")

    def test_source_rows_and_reference(self):
        data = self.private["sources.tsv"].splitlines(keepends=True)
        self.assertEqual(data[0], table("source own_milli single_E reports on_num on_den off_num off_den"))
        self.assertEqual(data[1], table("s0 900 0 131 9 10 9 10"))
        self.assertEqual(data[4], table("s3 600 5 136 107 170 3 5"))
        self.assertEqual(self.pair.reference_on[3], Fraction(107, 170))
        self.assertEqual(self.pair.reference_on[0], Fraction(9, 10))


if __name__ == "__main__":
    unittest.main()
