"""The whole decision at the boundary under independent normal values (task test 5). WORLDGEN_FULL=1.

C2, C4 and K have mean zero; 20,000 experiments with n = 200. Written before the first run: the rates of a false main
claim, a false K and any false claim must not exceed 0.04, 0.05 and 0.05 by more than four standard errors of a rate at
that level. Under independence they are also known: 0.04^2, 0.04^2 0.05 + (1 - 0.04^2) 0.01 and
0.04^2 + (1 - 0.04^2) 0.01, each again to four standard errors."""

from __future__ import annotations

import math
import random
import unittest

from evaluation import verdict
from tests import helpers
from tests.test_ev3_common import test_table

EXPERIMENTS, N = 20_000, 200


def four_errors(rate: float) -> float:
    return 4 * math.sqrt(rate * (1 - rate) / EXPERIMENTS)


class AtTheBoundary(unittest.TestCase):
    @helpers.full_only
    def test_false_claims(self):
        rng = random.Random(20_261_227)

        def sample() -> list:  # a normal value in units of 2^-20; the factor does not change a t statistic
            return [round(rng.gauss(0.0, 1.0) * 2 ** 20) for _ in range(N)]

        main = k = either = 0
        with test_table((N - 1,), (0.01, 0.04, 0.05)):
            for _ in range(EXPERIMENTS):
                found = verdict.decide(sample(), sample(), sample())
                main += found.main
                k += found.k_supported
                either += found.main or found.k_supported
        rates = {"main": main / EXPERIMENTS, "k": k / EXPERIMENTS, "any": either / EXPERIMENTS}
        print(f"\nfalse claims at the boundary: {rates}")
        for name, level in (("main", 0.04), ("k", 0.05), ("any", 0.05)):
            self.assertLessEqual(rates[name], level + four_errors(level), name)
        both = 0.04 ** 2
        for name, expected in (("main", both), ("k", both * 0.05 + (1 - both) * 0.01), ("any", both + (1 - both) * 0.01)):
            self.assertLessEqual(abs(rates[name] - expected), four_errors(expected), name)


if __name__ == "__main__":
    unittest.main()
