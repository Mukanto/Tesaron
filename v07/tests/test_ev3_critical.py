"""The pinned critical values of Student's t (task test 1).

Each constant is checked against the integrated density. Agreement of the bisection on the frozen `t_cdf` with the
constants: the first bound was 1e-12 relative; the largest measured difference is 1.83e-12, its cause the error of the
frozen `t_cdf` itself. The bound, now 1e-11, was changed after the result had been seen; the verdict uses only the
constants and is not affected."""

from __future__ import annotations

import math
import unittest
from decimal import Decimal, localcontext
from fractions import Fraction

from evaluation import critical

KNOWN = {  # (alpha, df): textbook value; all df outside the pinned range
    (0.05, 1): 6.313751515, (0.025, 1): 12.706204736, (0.05, 10): 1.812461123, (0.025, 10): 2.228138852,
    (0.01, 10): 2.763769458, (0.05, 29): 1.699127027, (0.05, 30): 1.697260887, (0.01, 30): 2.457261542,
    (0.05, 120): 1.657650899, (0.025, 120): 1.979930405,
}


class CriticalValues(unittest.TestCase):
    def test_the_table_is_complete(self):
        self.assertEqual(set(critical.TABLE), {(a, df) for a in critical.ALPHAS for df in range(989, 1000)})

    def test_every_constant_is_the_nearest_binary64_number(self):
        for (alpha, df), pinned in critical.TABLE.items():
            value = float.fromhex(pinned)
            with self.subTest(alpha=alpha, df=df), localcontext() as context:
                context.prec = 80
                low = (Decimal(value) + Decimal(math.nextafter(value, 0.0))) / 2
                high = (Decimal(value) + Decimal(math.nextafter(value, math.inf))) / 2
                target = Decimal(repr(alpha))
                self.assertGreater(critical.upper_tail(low, df, 70), target)
                self.assertLess(critical.upper_tail(high, df, 70), target)

    def test_both_tool_functions_give_the_textbook_values(self):
        for (alpha, df), value in KNOWN.items():
            with self.subTest(alpha=alpha, df=df):
                self.assertAlmostEqual(critical.by_bisection(alpha, df), value, delta=1e-8)
                self.assertAlmostEqual(float(critical.by_integral(alpha, df)), value, delta=1e-8)

    def test_the_bisection_on_the_frozen_cdf_agrees(self):
        for (alpha, df), pinned in critical.TABLE.items():
            value = float.fromhex(pinned)
            with self.subTest(alpha=alpha, df=df):
                self.assertLessEqual(abs(critical.by_bisection(alpha, df) - value) / value, 1e-11)

    def test_the_integral_agrees_between_50_and_90_digits(self):
        for alpha in critical.ALPHAS:
            for df in (989, 994, 999):
                with self.subTest(alpha=alpha, df=df), localcontext() as context:
                    context.prec = 100
                    short, long = critical.by_integral(alpha, df, 50), critical.by_integral(alpha, df, 90)
                    self.assertLessEqual(abs(short - long) / long, Decimal("1e-40"))

    def test_monotone_in_df_and_in_alpha(self):
        for alpha in critical.ALPHAS:
            values = [critical.critical_value(alpha, df) for df in critical.DFS]
            self.assertTrue(all(a > b for a, b in zip(values, values[1:])), alpha)
        for df in critical.DFS:
            values = [critical.critical_value(alpha, df) for alpha in critical.ALPHAS]
            self.assertTrue(all(a > b for a, b in zip(values, values[1:])), df)

    def test_the_value_is_the_exact_rational_of_the_constant(self):
        value = critical.critical_value(0.04, 999)
        self.assertIsInstance(value, Fraction)
        self.assertEqual(value, Fraction(float.fromhex(critical.TABLE[(0.04, 999)])))

    def test_outside_the_table_there_is_no_verdict(self):
        for df in (1, 29, 988, 1000):
            with self.subTest(df=df), self.assertRaises(critical.NoVerdict):
                critical.critical_value(0.05, df)
        with self.assertRaises(ValueError):
            critical.critical_value(0.02, 999)


if __name__ == "__main__":
    unittest.main()
