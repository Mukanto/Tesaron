"""Eligibility (section 8.3) and the acceptance of the pairs by the frozen evaluation.

No G and no Delta is printed, and no degrees are learned: the only degrees here are the references, as synthetic ones.
"""

from __future__ import annotations

import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from worlds_common import NAMESPACE, PREFIX, pair, spec3  # noqa: E402

from evaluation import arms  # noqa: E402
from evaluation import pair as evaluation_pair  # noqa: E402
from worldgen import eligibility  # noqa: E402
from worldgen import serialize as ser  # noqa: E402

SEEDS = (0, 1, 2)


def formula_from_personal_errors(p) -> tuple:
    """(correct, wrong) statements of D in B by section 8.3, from the personal trials alone."""
    record, R = p.records["B"], p.on.reliabilities
    wrong = {(r.source, r.atom): int(v >= R[r.source]) for r, v in zip(record.own, record.trials, strict=True)}

    def error(s, predicate, x, y):
        return wrong[s, ser.AtomId(ser.RELATION, predicate, (x, y))]

    counts = [0, 0]
    for block in p.on.B.audit_data.blocks:
        if block[0] == "C":
            _, _, x, y, _, j = block
            counts[0 if error(j, 1, x, y) else 1] += 1
        elif block[0] == "R":
            _, x, y, k, i, j, bit = block
            inferred = error(i, 2 + bit, x, y) ^ error(j, 3 - bit, x, y)
            if inferred != error(k, 4, x, y):
                counts[inferred] += 1
    return tuple(counts)


class Eligibility(unittest.TestCase):
    def assert_eligibility(self, p, eligible: bool):
        expected = formula_from_personal_errors(p)
        self.assertEqual(expected[0] > 0 and expected[1] > 0, eligible)
        for version in (p.on, p.off):
            closure = eligibility.closure_counts(version.B)
            self.assertEqual((closure.d_correct, closure.d_wrong), expected)
            self.assertEqual(eligibility.formula_counts(version.B), expected)
            self.assertEqual(closure.eligible, eligible)

    def test_same_with_and_without_copying_and_equal_to_the_formula(self):
        for seed in SEEDS:
            self.assert_eligibility(pair(seed), True)

    def test_ineligible_pairs(self):
        for vector in ((1000,) * 8, (0,) * 8):
            self.assert_eligibility(spec3.generate_pair(0, namespace=NAMESPACE, prefix=PREFIX, reliabilities=vector),
                                    False)


class FrozenEvaluation(unittest.TestCase):
    def test_evaluate_given_many_accepts_the_pairs(self):
        for seed in (0, 1):
            p = pair(seed)
            for version, reference in ((p.on, p.reference_on), (p.off, p.reference_off)):
                degrees = arms.synthetic({ser.source_str(s): value for s, value in enumerate(reference)})
                result = evaluation_pair.evaluate_given_many(version, {"reference": degrees}, ways="both")["reference"]
                self.assertTrue(result.eligible)
                self.assertIsInstance(result.G, Fraction)
                self.assertIsInstance(result.delta["Delta"], Fraction)


if __name__ == "__main__":
    unittest.main()
