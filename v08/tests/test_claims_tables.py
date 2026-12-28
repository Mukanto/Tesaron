"""The descriptive tables against independent computations on made-up results, and once on real ones."""

from __future__ import annotations

import json
import unittest
from fractions import Fraction
from types import SimpleNamespace

from tests import claims_stats as S
from tests.claims_common import example_pair, ineligible_pair, made_result

from claims import tables, values

F = Fraction
N = 990
RESULTS = [made_result(i) for i in range(N)] + [made_result(N, eligible=False)] * 2
ELIGIBLE = RESULTS[:N]
BUILT = tables.build(RESULTS)
ENTRIES = {e["key"]: e for _, entries in BUILT["sections"] for e in entries}
RATIOS = {r["key"]: r["ratio"] for r in BUILT["ratios"]}


def column(arm: str, name: str) -> list:
    if name in ("G", "M"):
        return [getattr(r.arms[arm], name) for r in ELIGIBLE]
    return [r.arms[arm].delta[name] for r in ELIGIBLE]


class Tables(unittest.TestCase):
    def same(self, key: str, expected: list):
        entry = ENTRIES[key]
        mean, variance = S.moments(expected)
        self.assertEqual((entry["mean"], entry["pairs"], entry["of"]), (mean, N, N), key)
        half = float(S.critical(0.025, N - 1)) * float(variance / N) ** 0.5
        self.assertAlmostEqual(float(entry["lower"]), float(mean) - half, delta=2e-6, msg=key)
        self.assertAlmostEqual(float(entry["upper"]), float(mean) + half, delta=2e-6, msg=key)

    def test_g_m_delta_and_auc_of_all_six_arms(self):
        self.assertEqual(values.ARMS, ("s13", "s14", "r", "s12", "count", "equal"))
        for arm in values.ARMS:
            for name in ("G", "M", "Delta", "auc_or", "auc_d"):
                self.same(f"{name}_{arm}", column(arm, name))

    def test_differences_and_ratios(self):
        for name in ("G", "Delta"):
            self.same(f"{name}_s13_minus_s12", [a - b for a, b in zip(column("s13", name), column("s12", name))])
            for arm in ("s12", "s13", "s14"):
                self.assertEqual(RATIOS[f"{name}_{arm}"], sum(column(arm, name)) / sum(column("r", name)))
        self.assertEqual(len(RATIOS), 6)

    def test_steps_and_degrees_below_a_half(self):
        steps = sorted(r.steps for r in ELIGIBLE)
        self.assertEqual(ENTRIES["s14_steps_median"]["value"], F(steps[N // 2 - 1] + steps[N // 2], 2))
        self.assertEqual(ENTRIES["s14_steps_max"]["value"], steps[-1])
        self.assertEqual(ENTRIES["s14_at_limit"]["value"], sum(1 for i in range(N) if i % 97 == 0))
        for k, arm in enumerate(values.ARMS):
            key = f"below_half_{arm}"
            if arm in ("s12", "s13", "s14"):
                self.assertEqual(ENTRIES[key]["value"], sum(1 for i in range(N) if (i * (k + 3)) % 17 < k), arm)
            else:
                self.assertNotIn(key, ENTRIES)
        self.assertEqual((BUILT["pairs"], BUILT["dropped"]), (N, 2))

    def test_the_median_of_the_steps(self):
        for steps, expected in (([8, 1, 4, 2], F(3)), ([1, 2, 4, 9, 30], F(4)), ([7, 2], F(9, 2)), ([], None)):
            results = [made_result(i) for i in range(len(steps))]
            for result, number in zip(results, steps):
                result.steps = number
            built = tables.build(results or [made_result(0, eligible=False)])
            found = {e["key"]: e for _, part in built["sections"] for e in part}["s14_steps_median"]["value"]
            self.assertEqual(found, expected, steps)
        self.assertIn(": 4,5", tables.render(tables.build(
            [SimpleNamespace(**{**vars(made_result(i)), "steps": 4 + i}) for i in range(2)])))

    def test_text_and_json(self):
        lines = tables.render(BUILT).split("\n")
        self.assertEqual(lines[0], "BETİMSEL TABLOLAR: buradaki hiçbir sayı hüküm taşımaz.")
        self.assertEqual(lines[1], f"Uygun çift sayısı: {N}. Uygun olmadığı için atılan çift sayısı: 2.")
        for key in ("s14_steps_median", "s14_steps_max", "s14_at_limit", "below_half_s13"):
            value = ENTRIES[key]["value"]
            shown = str(int(value)) if value == int(value) else f"{int(value)},5"
            self.assertIn(f"  {ENTRIES[key]['label']}: {shown}", lines, key)
        entry = ENTRIES["G_s14"]
        mean, lower, upper = S.interval(column("s14", "G"))
        self.assertIn(f"  {entry['label']}: ortalama {mean}, %95 aralık [{lower}; {upper}]; "
                      f"tanımlı çift {N} / {N}", lines)
        ratio = BUILT["ratios"][0]
        self.assertIn(f"  {ratio['label']}: {S.number(ratio['ratio'])}", lines)
        self.assertNotIn("desteklen", "\n".join(lines))
        self.assertEqual(json.loads(json.dumps(tables.as_json(BUILT)))["pairs"], N)

    def test_results_of_evaluate(self):
        results = [values.evaluate(example_pair(), ways="fast", direct_mean=False),
                   values.evaluate(ineligible_pair(), ways="fast", direct_mean=False)]
        built = tables.build(results)
        self.assertEqual((built["pairs"], built["dropped"]), (1, 1))
        entries = {e["key"]: e for _, part in built["sections"] for e in part}
        self.assertEqual(entries["G_s13"]["mean"], results[0].arms["s13"].G)
        self.assertEqual(entries["s14_steps_max"]["value"], 248)
        self.assertEqual(entries["below_half_s13"]["value"], 1)  # 2/5 is a degree of the hand-made example
        self.assertIsNone(entries["G_s13"]["lower"])
        tables.render(built)
        tables.render(tables.build([results[1]]))

    def test_results_without_steps_are_refused(self):
        vectors = {name: of.degrees for name, of in
                   values.evaluate(example_pair(), ways="fast", direct_mean=False).arms.items()}
        bare = values.evaluate_vectors(example_pair(), vectors, ways="fast", direct_mean=False)
        with self.assertRaisesRegex(ValueError, "step count"):
            tables.build([bare])
