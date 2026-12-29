"""The descriptive tables on made-up results: every entry and every ratio is computed here again."""

from __future__ import annotations

import json
import sys
import unittest
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal, localcontext
from fractions import Fraction

from finding_common import F, as_spec3_pair, example_pair, ineligible_pair, made_results

from evaluation import critical

from finding import tables, values

ARMS = ("s16f", "rho", "s14rf", "s14f", "s13", "s14", "s14r", "s15c", "s15", "s16", "s17", "own", "count", "equal")
RATIO_ARMS = ("s16f", "s14rf", "s14f", "s13", "s14", "s14r", "s15c", "s15", "s16", "s17", "own")
CONTRASTS = ("s14rf", "s14f", "s14", "s14r", "s15c", "s16")
RANGE_KEYS = ("below", "middle", "above")


def mean(x: list):
    return sum(x, Fraction(0)) / len(x) if x else None


def interval(x: list) -> tuple:
    """(lower, upper) rounded outward to six decimals; None outside the table."""
    if not 990 <= len(x) <= 1000:
        return None, None
    with localcontext() as context:
        context.prec = 80
        m = mean(x)
        c = Fraction(float.fromhex(critical.TABLE[0.025, len(x) - 1]))
        variance = sum(((a - m) ** 2 for a in x), Fraction(0)) / (len(x) - 1)
        square = c * c * variance / len(x)
        half = (Decimal(square.numerator) / Decimal(square.denominator)).sqrt()
        centre = Decimal(m.numerator) / Decimal(m.denominator)
        six = Decimal("0.000001")
        return (Fraction((centre - half).quantize(six, rounding=ROUND_FLOOR)),
                Fraction((centre + half).quantize(six, rounding=ROUND_CEILING)))


def value(version, arm: str, name: str):
    of = version.arms[arm]
    return getattr(of, name) if name in ("G", "M") else of.delta[name]


def copy_sum(i: int) -> Fraction:
    """With the borders 2/3 and 4/3 exactly, and values just beside them."""
    special = {0: F(2, 3), 1: F(4, 3), 2: F(2, 3) - F(1, 10 ** 30), 3: F(4, 3) + F(1, 10 ** 30),
               4: F(2, 3) + F(1, 10 ** 30), 5: F(4, 3) - F(1, 10 ** 30)}
    return special.get(i % 50, F(i % 37, 19))


def range_of(found: Fraction) -> str:
    return "below" if found < F(2, 3) else "above" if found > F(4, 3) else "middle"


def expected(results: list) -> tuple:
    """({key: (mean, lower, upper, pairs, of) or value}, {key: ratio}) as the tables must hold them."""
    eligible = [r for r in results if r.eligible]
    entries, ratios = {}, {}

    def entry(key, x):
        entries[key] = (mean(x), *interval(x), len(x), len(x))

    def ratio(key, x, y):
        ratios[key] = sum(x, Fraction(0)) / sum(y, Fraction(0)) if sum(y, Fraction(0)) > 0 else None

    for version in ("on", "off"):
        of = [getattr(r, version) for r in eligible]
        for arm in ARMS:
            for name in ("G", "M", "Delta", "auc_or", "auc_d"):
                entry(f"{version}_{name}_{arm}", [value(v, arm, name) for v in of])
        for other in CONTRASTS:
            for name in ("G", "Delta"):
                entry(f"{version}_{name}_s16f_minus_{other}",
                      [value(v, "s16f", name) - value(v, other, name) for v in of])
        for arm in RATIO_ARMS:
            for name in ("G", "Delta"):
                ratio(f"{version}_{name}_{arm}", [value(v, arm, name) for v in of],
                      [value(v, "rho", name) for v in of])
    on = [r.on for r in eligible]
    for name in ("G", "Delta"):
        entry(f"on_minus_off_{name}_s16f",
              [value(r.on, "s16f", name) - value(r.off, "s16f", name) for r in eligible])
    agreeing = [p for v in on for p in v.source_pairs if p.h >= 1]
    for key, copier in (("copier", True), ("other", False)):
        weights = [p.weight for p in agreeing if p.copier is copier]
        entries[f"weight_{key}_number"] = len(weights)
        entries[f"weight_{key}_mean"] = mean(weights)
        entries[f"weight_{key}_below_one"] = F(len([w for w in weights if w < 1]), len(weights)) if weights else None
    for arm in ("s16f", "s14rf"):
        steps = sorted(v.steps[arm] for v in on)
        middle = len(steps) // 2
        median = None if not steps else F(steps[middle] + steps[-1 - middle], 2)
        entries[f"{arm}_steps_median"] = median
        entries[f"{arm}_steps_max"] = steps[-1] if steps else None
        entries[f"{arm}_at_limit"] = len([v for v in on if v.at_limit[arm]])
    entries["below_half"] = len([v for v in on if min(v.arms["s16f"].degrees.values()) < F(1, 2)])
    entries["below_low"] = sum(v.below_low for v in on)
    flags = [v.second_differs for v in on]
    entries["second_differs"] = None if None in flags else flags.count(True)
    for key in RANGE_KEYS:
        of = [v for v in on if range_of(v.copy_sum) == key]
        entries[f"range_{key}_pairs"] = len(of)
        for arm in RATIO_ARMS:
            for name in ("G", "Delta"):
                ratio(f"range_{key}_{name}_{arm}", [value(v, arm, name) for v in of],
                      [value(v, "rho", name) for v in of])
    return entries, ratios


def found(built: dict) -> tuple:
    entries = {}
    for _, listed in built["sections"]:
        for e in listed:
            assert e["key"] not in entries, e["key"]
            entries[e["key"]] = (e["value"] if "value" in e
                                 else (e["mean"], e["lower"], e["upper"], e["pairs"], e["of"]))
    ratios = {r["key"]: r["ratio"] for r in built["ratios"]}
    assert len(ratios) == len(built["ratios"])
    return entries, ratios


class Made(unittest.TestCase):
    maxDiff = 2000

    @classmethod
    def setUpClass(cls):
        cls.results = made_results(990, dropped=7, copy_sum=copy_sum)
        cls.built = tables.build(cls.results)
        cls.entries, cls.ratios = found(cls.built)

    def test_every_entry_and_every_ratio(self):
        entries, ratios = expected(self.results)
        self.assertEqual(set(self.entries), set(entries))
        for key, wanted in entries.items():
            self.assertEqual(self.entries[key], wanted, key)
        self.assertEqual(self.ratios, ratios)
        self.assertEqual((self.built["pairs"], self.built["dropped"]), (990, 7))

    def test_the_borders_of_the_ranges(self):
        sums = [r.on.copy_sum for r in self.results if r.eligible]
        self.assertIn(F(2, 3), sums)
        self.assertIn(F(4, 3), sums)
        counts = {key: self.entries[f"range_{key}_pairs"] for key in RANGE_KEYS}
        self.assertEqual(counts, {"below": sum(s < F(2, 3) for s in sums), "above": sum(s > F(4, 3) for s in sums),
                                  "middle": sum(F(2, 3) <= s <= F(4, 3) for s in sums)})
        self.assertEqual(sum(counts.values()), 990)
        self.assertEqual([tables._range(s) for s in (F(2, 3), F(4, 3), F(2, 3) - F(1, 10 ** 30),
                                                     F(4, 3) + F(1, 10 ** 30))],
                         ["middle", "middle", "below", "above"])

    def test_a_source_pair_without_an_agreement_has_no_part(self):
        pairs = [p for r in self.results if r.eligible for p in r.on.source_pairs]
        self.assertTrue(any(p.h == 0 for p in pairs))
        self.assertEqual(self.entries["weight_copier_number"] + self.entries["weight_other_number"],
                         sum(p.h >= 1 for p in pairs))

    def test_intervals_only_with_a_tabled_number_of_pairs(self):
        self.assertIsNotNone(self.entries["on_G_s16f"][1])
        small = found(tables.build(made_results(20, dropped=0)))[0]
        self.assertEqual(small["on_G_s16f"][1:], (None, None, 20, 20))

    def test_the_rendered_text(self):
        text = tables.render(self.built)
        self.assertTrue(text.startswith(tables.HEADING + "\nUygun çift sayısı: 990. "
                                        "Uygun olmadığı için atılan çift sayısı: 7.\n"))
        lines = text.split("\n")
        for title, listed in self.built["sections"]:
            self.assertIn(title, lines)
            for e in listed:
                self.assertEqual(sum(x.startswith(f"  {e['label']}: ") for x in lines
                                     [lines.index(title) + 1:lines.index(title) + 1 + len(listed)]), 1, e["key"])
        for r in self.built["ratios"]:
            self.assertEqual(sum(x.startswith(f"  {r['label']}: ") for x in lines), 1, r["key"])
        counted = dict(x.strip().rsplit(": ", 1) for x in lines if "kaynak çiftleri: sayı" in x)
        self.assertEqual(sorted(counted.values()),
                         sorted(str(self.entries[f"weight_{k}_number"]) for k in ("copier", "other")))
        median = self.entries["s16f_steps_median"]
        shown = str(int(median)) if median == int(median) else f"{int(median)},5"
        self.assertIn(f"  S-16F: adım sayısının ortancası: {shown}", lines)
        mean_line = next(x for x in lines if x.startswith("  kopyalayanı olan kaynak çiftleri: ortalama ağırlık"))
        self.assertRegex(mean_line, r": \d,\d{6}$")

    def test_as_json(self):
        out = tables.as_json(self.built)
        self.assertEqual(json.loads(json.dumps(out)), out)
        self.assertEqual((out["pairs"], out["dropped"]), (990, 7))
        entry = out["sections"][0]["entries"][0]
        self.assertEqual((entry["key"], Fraction(entry["mean"])), ("on_G_s16f", self.entries["on_G_s16f"][0]))
        of = {r["key"]: r["ratio"] for r in out["ratios"]}
        self.assertEqual(Fraction(of["on_G_s16f"]), self.ratios["on_G_s16f"])

    def test_as_json_with_very_long_fractions(self):
        limit = sys.get_int_max_str_digits()
        long = F(1, 7 ** 8000)
        built = {"pairs": 1, "dropped": 0, "sections": [("x", [{"key": "k", "label": "l", "value": long}])],
                 "ratios": []}
        out = tables.as_json(built)
        self.assertGreater(len(out["sections"][0]["entries"][0]["value"]), 6000)
        self.assertEqual(sys.get_int_max_str_digits(), limit)


class Edges(unittest.TestCase):
    def test_a_ratio_without_a_positive_reference_is_undefined(self):
        for sign in (0, -1):
            def change(i, version, sign=sign):
                version.arms["rho"].G = sign * F(1, 10)

            results = made_results(30, dropped=0, overrides=change)
            built = tables.build(results)
            ratios = found(built)[1]
            self.assertIsNone(ratios["on_G_s16f"])
            self.assertIsNotNone(ratios["on_Delta_s16f"])
            self.assertIsNotNone(ratios["off_G_s16f"])
            self.assertIn("(S-16F / gerçek), kopyalı: tanımsız", tables.render(built))
            self.assertEqual(ratios, expected(results)[1])

    def test_an_empty_range_and_flags_that_are_not_known(self):
        results = made_results(30, dropped=1, copy_sum=lambda i: F(1, 7), flags=False)
        built = tables.build(results)
        entries, ratios = found(built)
        self.assertEqual((entries["range_below_pairs"], entries["range_middle_pairs"]), (30, 0))
        self.assertIsNone(ratios["range_middle_G_s16f"])
        self.assertIsNone(entries["second_differs"])
        self.assertEqual((entries, ratios), expected(results))
        self.assertIn("  S-16F: ikinci yolun dereceleri farklı sıraladığı çift sayısı: tanımsız", tables.render(built))

    def test_no_eligible_pair(self):
        built = tables.build(made_results(0, dropped=4))
        entries, ratios = found(built)
        self.assertEqual((built["pairs"], built["dropped"]), (0, 4))
        self.assertEqual(entries["on_G_s16f"], (None, None, None, 0, 0))
        self.assertEqual((entries["weight_copier_mean"], entries["s16f_steps_median"], entries["s16f_steps_max"]),
                         (None, None, None))
        self.assertEqual(set(ratios.values()), {None})
        tables.render(built)

    def test_the_results_of_evaluate(self):
        results = [values.evaluate(as_spec3_pair(pair, active=(0,), shares=(1 << 63,)), ways=ways, direct_mean=False)
                   for pair, ways in ((example_pair(), "both"), (ineligible_pair(), "fast"))]
        built = tables.build(results)
        entries, ratios = found(built)
        self.assertEqual((entries, ratios), expected(results))
        self.assertEqual((built["pairs"], built["dropped"], entries["second_differs"], entries["range_below_pairs"]),
                         (1, 1, 0, 1))
        self.assertEqual((entries["weight_copier_number"], entries["weight_other_number"]), (1, 1))
        tables.render(built)
        tables.as_json(built)

    def test_results_without_the_description_of_the_learning_are_refused(self):
        results = made_results(3, dropped=0)
        results[1].on.steps = None
        with self.assertRaisesRegex(ValueError, "take the results of `evaluate`"):
            tables.build(results)

    def test_the_names(self):
        self.assertEqual((tables.ARMS, tables.RATIO_ARMS, tables.CONTRASTS), (ARMS, RATIO_ARMS, CONTRASTS))


if __name__ == "__main__":
    unittest.main()
