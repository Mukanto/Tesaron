"""Task test 3: the path from 1,000 records written by hand to `SONUC.json` and `RAPOR.txt`, against a calculation of its
own (means, variances, intervals and t values written here; the t quantiles by the Cornish-Fisher expansion)."""

from __future__ import annotations

import json
import math
import random
import unittest
from decimal import Decimal, localcontext
from fractions import Fraction
from statistics import NormalDist

from araclar import kosu
from evaluation import study, tables, verdict
from tests import test_ev5_common as common

F = Fraction
ELIGIBLE = tuple(i for i in range(1000) if i not in common.DROPPED)
N = len(ELIGIBLE)  # 998


def quantile(p: float, df: int) -> float:
    """Student's t by the expansion in 1/df (error far below 1e-9 for df near 1,000)."""
    z = NormalDist().inv_cdf(p)
    return (z + (z**3 + z) / (4 * df) + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * df**2)
            + (3 * z**7 + 19 * z**5 + 17 * z**3 - 15 * z) / (384 * df**3))


def mean_of(values: list) -> Fraction:
    return sum(values, F(0)) / len(values)


def ends(values: list) -> tuple:
    """The 95% interval of the mean, rounded outward to six places."""
    mean, n = mean_of(values), len(values)
    variance = sum((v - mean) ** 2 for v in values) / (n - 1)
    with localcontext() as context:
        context.prec = 50
        half = Decimal(repr(quantile(0.975, n - 1))) * (Decimal(variance.numerator) / variance.denominator / n).sqrt()
        centre = Decimal(mean.numerator) / mean.denominator
        lower, upper = math.floor((centre - half) * 10**6), math.ceil((centre + half) * 10**6)
    return F(lower, 10**6), F(upper, 10**6)


def number(value) -> str:
    if value is None:
        return "tanımsız"
    whole, part = divmod(abs(round(value * 10**6)), 10**6)
    return f"{'-' if round(value * 10**6) < 0 else ''}{whole},{part:06d}"


def column(function) -> list:
    return [function(i, common.values_of(i)) for i in ELIGIBLE]


def expected_columns() -> dict:
    """{entry key: (label, values with None)} of every entry of the tables, in their order of sections."""
    g = {arm: column(lambda i, v: v["G"][arm]) for arm in common.ARMS_G}
    delta = {arm: column(lambda i, v: v["Delta"][arm]) for arm in ("rules", "r")}
    m = {arm: column(lambda i, v: v["M"][arm]) for arm in common.ARMS_M}
    counted = "yalnız rapor sayısına dayalı dereceler"
    out = {"G_rules": ("G, öğrenilen", g["rules"]), "G_r": ("G, gerçek güvenilirlikler", g["r"]),
           "Delta_rules": ("Δ, öğrenilen", delta["rules"]), "Delta_r": ("Δ, gerçek güvenilirlikler", delta["r"]),
           "M_rules": ("M, öğrenilen", m["rules"]),
           "M_rules_minus_half": ("M, öğrenilen - 0,50", [x - F(1, 2) for x in m["rules"]]),
           "M_equal": ("M, eşit", m["equal"]),
           "M_rules_minus_equal": ("M, öğrenilen - eşit", [a - b for a, b in zip(m["rules"], m["equal"])]),
           "M_count": (f"M, {counted}", m["count"]), "M_no_rules": ("M, kuralsız", m["no_rules"]),
           "M_no_class": ("M, sınıf olgusuz", m["no_class"]),
           "G_no_class": ("G, sınıf olgusuz", g["no_class"]), "G_no_rules": ("G, kuralsız", g["no_rules"]),
           "G_rules_minus_no_class": ("G(öğrenilen) - G(sınıf olgusuz)",
                                      [a - b for a, b in zip(g["rules"], g["no_class"])]),
           "G_no_class_minus_no_rules": ("G(sınıf olgusuz) - G(kuralsız)",
                                         [a - b for a, b in zip(g["no_class"], g["no_rules"])]),
           "G_count": (f"G, {counted}", g["count"])}
    arms = {"rules": "öğrenilen", "equal": "eşit", "r": "gerçek güvenilirlikler"}
    parts = {"OC": "OC", "OR": "OR", "D": "D", "OR_POS": "OR olumlu", "OR_NEG": "OR olumsuz",
             "OR_SINGLE": "OR, aynı işaretle yalnız bir kaynağın bildirdiği ifadeler",
             "D_WEAK": "D, her türetiminde en az bir zayıf sınıf olgusu kullanılan ifadeler",
             "D_REST": "D, zayıf sınıf olgusu kullanılmadan da türetilebilen ifadeler",
             "ALL": "OC, OR ve D birlikte, her çift içinde toplu AUC"}
    for arm in common.AUC_ARMS:
        for part in common.PARTS:
            out[f"AUC_{arm}_{part}"] = (f"{parts[part]}, {arms[arm]}",
                                        [common.auc_of(i, arm, part) for i in ELIGIBLE])
    return out


def expected_entry(values: list) -> dict:
    found = [v for v in values if v is not None]
    out = {"pairs": len(found), "of": len(values), "mean": mean_of(found) if found else None, "lower": None,
           "upper": None}
    if found and len(found) == len(values):
        out["lower"], out["upper"] = ends(found)
    return out


def arguments() -> dict:
    """The arguments of `verdict.report`, made here."""
    part = lambda arm, side: column(lambda i, v: v["parts"][arm][side])  # noqa: E731
    return {"c2": column(lambda i, v: v["C2"]), "c4": column(lambda i, v: v["C4"]), "k": column(lambda i, v: v["K"]),
            "g_l": column(lambda i, v: v["G"]["rules"]), "g_r": column(lambda i, v: v["G"]["r"]),
            "delta_l": column(lambda i, v: v["Delta"]["rules"]), "delta_r": column(lambda i, v: v["Delta"]["r"]),
            "delta_or_l": part("rules", 0), "delta_d_l": part("rules", 1), "delta_or_r": part("r", 0),
            "delta_d_r": part("r", 1),
            **{name: [common.auc_of(i, "rules", p) for i in ELIGIBLE]
               for name, p in (("auc_or_pos_l", "OR_POS"), ("auc_or_neg_l", "OR_NEG"), ("auc_d_l", "D"))},
            "dropped": len(common.DROPPED)}


class Synthetic(common.Guarded):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.out = common.write_records(common.rehearsal_folder(cls.base))
        cls.code, cls.printed = common.run("birlestir", "--cikti", cls.out)
        cls.result = json.loads((cls.out / kosu.RESULT_JSON).read_text(encoding="utf-8"))
        cls.report = (cls.out / kosu.REPORT).read_text(encoding="utf-8")
        cls.entries = {e["key"]: e for s in cls.result["tables"]["sections"] for e in s["entries"]}
        cls.columns = expected_columns()

    def test_it_merged(self):
        self.assertEqual(self.code, kosu.OK, self.printed)
        self.assertRegex(self.printed, r"\A[^\n]*MANIFEST\.json [0-9a-f]{64}\n\Z")
        listing = json.loads((self.out / kosu.LISTING).read_text(encoding="utf-8"))["files"]
        self.assertEqual(sorted(listing), sorted(p.relative_to(self.out).as_posix() for p in common.all_files(self.out)
                                                 if p.name != kosu.LISTING))
        self.assertEqual(len(listing), 1003)

    def test_every_entry_of_the_tables(self):
        self.assertEqual(sorted(self.entries), sorted(self.columns))
        self.assertEqual(len(self.entries), 16 + 3 * 9)
        for key, (label, values) in self.columns.items():
            with self.subTest(entry=key):
                entry, expected = self.entries[key], expected_entry(values)
                self.assertEqual(entry["label"], label)
                self.assertEqual((entry["pairs"], entry["of"]), (expected["pairs"], expected["of"]))
                for name in ("mean", "lower", "upper"):
                    self.assertEqual(None if entry[name] is None else F(entry[name]), expected[name], name)

    def test_a_part_undefined_in_some_pairs_and_in_all(self):
        some = self.entries["AUC_rules_OR_SINGLE"]
        defined = [v for v in self.columns["AUC_rules_OR_SINGLE"][1] if v is not None]
        self.assertLess(len(defined), N)
        self.assertEqual((some["pairs"], some["of"], F(some["mean"]), some["lower"]),
                         (len(defined), N, mean_of(defined), None))
        none = self.entries["AUC_r_D_WEAK"]
        self.assertEqual((none["pairs"], none["of"], none["mean"], none["lower"], none["upper"]),
                         (0, N, None, None, None))

    def test_the_ratios_of_means(self):
        found = {r["key"]: F(r["ratio"]) for r in self.result["tables"]["ratios"]}
        v = arguments()
        self.assertEqual(found, {"G": mean_of(v["g_l"]) / mean_of(v["g_r"]),
                                 "Delta": mean_of(v["delta_l"]) / mean_of(v["delta_r"])})

    def test_the_verdict_values(self):
        found, v = self.result["verdict"], arguments()
        for name, key, alpha in (("C2", "c2", 0.04), ("C4", "c4", 0.04), ("K", "k", 0.05)):
            values = v[key]
            mean = mean_of(values)
            variance = sum((x - mean) ** 2 for x in values) / (N - 1)
            passed = float(mean) / math.sqrt(variance / N) >= quantile(1 - found[name]["alpha"], N - 1)
            self.assertEqual((found[name]["n"], F(found[name]["mean"]), F(found[name]["variance"])),
                             (N, mean, variance), name)
            self.assertEqual(found[name]["passed"], passed, name)
            if name != "K":
                self.assertEqual(found[name]["alpha"], alpha)
        self.assertEqual(found["main"], found["C2"]["passed"] and found["C4"]["passed"])
        self.assertEqual(found["k_alpha"], 0.05 if found["main"] else 0.01)
        g_0 = [a - b for a, b in zip(v["g_l"], v["k"])]
        for name, values in (("g_l", v["g_l"]), ("g_r", v["g_r"]), ("g_0", g_0), ("c4", v["c4"])):
            interval = found["intervals"][name]
            self.assertEqual((F(interval["mean"]), F(interval["lower"]), F(interval["upper"])),
                             (mean_of(values), *ends(values)), name)

    def test_the_report_text(self):
        lines = self.report.rstrip("\n").split("\n")
        self.assertIn("PROVA", lines[0])
        self.assertIn("PROVA", lines[-1])
        self.assertIn(verdict.report(**arguments()), self.report)
        self.assertIn(tables.HEADING, lines)
        self.assertIn(tables.CHECKER, lines)
        self.assertIn(f"Uygun çift sayısı: {N}. Uygun olmadığı için atılan çift sayısı: 2.", lines)
        for key, (label, values) in self.columns.items():
            e = expected_entry(values)
            interval = ("aralık yok" if e["lower"] is None
                        else f"%95 aralık [{number(e['lower'])}; {number(e['upper'])}]")
            self.assertIn(f"  {label}: ortalama {number(e['mean'])}, {interval}; tanımlı çift {e['pairs']} / {N}",
                          lines, key)
        v = arguments()
        self.assertIn("  G: ortalamaların oranı (öğrenilen / gerçek): "
                      f"{number(mean_of(v['g_l']) / mean_of(v['g_r']))}", lines)

    def test_every_file_of_a_rehearsal_says_so(self):
        for path in common.all_files(self.out):
            self.assertIn(b"PROVA", path.read_bytes(), path.name)

    def test_the_order_of_the_records_does_not_matter(self):
        plan = json.loads((self.out / kosu.PLAN).read_text(encoding="utf-8"))
        found = [common.record(self.out, i) for i in range(1000)]
        shuffled = list(found)
        random.Random(1).shuffle(shuffled)
        self.assertNotEqual(shuffled, found)
        expected = ((self.out / kosu.RESULT_JSON).read_bytes(), (self.out / kosu.REPORT).read_bytes())
        for records in (found, shuffled, found[::-1]):
            self.assertTrue(kosu.outputs(plan, records) == expected, "other bytes from another order")

    def test_birlestir_again_gives_the_same_files(self):
        before = {p: p.read_bytes() for p in common.all_files(self.out)}
        code, printed = common.run("birlestir", "--cikti", self.out)
        self.assertEqual(code, kosu.OK, printed)
        self.assertEqual({p: p.read_bytes() for p in common.all_files(self.out)}, before)


class Few(unittest.TestCase):
    def test_no_pair_and_no_table_of_critical_values(self):
        dropped = [{"index": 0, "eligible": False}, {"index": 1, "eligible": False}]
        built = tables.build(dropped)
        self.assertEqual((built["pairs"], built["dropped"]), (0, 2))
        entries = [e for _, section in built["sections"] for e in section]
        self.assertTrue(all(e["mean"] is None and e["pairs"] == 0 for e in entries))
        self.assertEqual([r["ratio"] for r in built["ratios"]], [None, None])
        few = [{"index": i, **common.content_of(i)} for i in range(3)]
        entry = tables.build(few)["sections"][0][1][0]
        self.assertEqual((entry["mean"], entry["lower"]), (mean_of([common.values_of(i)["G"]["rules"]
                                                                    for i in range(3)]), None))


if __name__ == "__main__":
    unittest.main()
