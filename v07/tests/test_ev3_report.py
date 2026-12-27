"""`verdict.report` (task test 6): one snapshot for each outcome, the numbers, the wording."""

from __future__ import annotations

import unittest
from fractions import Fraction

from evaluation import verdict
from tests.test_ev3_common import with_t
from tests.test_ev3_texts import FORBIDDEN, sentences

N = 995
HALF = Fraction(1, 2)


def pattern(mean: Fraction, t, at: int, n: int = N) -> list:
    """n values with the given positive mean and t statistic `t`; `at` moves the one odd value."""
    return [v * mean / t for v in with_t(t, n, at)]


def inputs(t2=3, t4=3, tk=3, n: int = N) -> dict:
    """The arguments of `report`, consistent with each other: C2, C4, K have the given t statistics."""
    g_r = pattern(Fraction(1, 2), 50, 1, n)
    delta_r = pattern(Fraction(1, 5), 40, 2, n)
    c2 = pattern(Fraction(3, 100), t2, 0, n)
    c4 = pattern(Fraction(2, 100), t4, 3, n)
    k = pattern(Fraction(1, 100), tk, 4, n)
    g_l = [a + HALF * b for a, b in zip(c2, g_r)]
    delta_l = [a + HALF * b for a, b in zip(c4, delta_r)]
    e = Fraction(1, 50)
    return dict(c2=c2, c4=c4, k=k, g_l=g_l, g_r=g_r, delta_l=delta_l, delta_r=delta_r,
                delta_or_l=[v + e for v in delta_l], delta_d_l=[v - e for v in delta_l],
                delta_or_r=[v + e for v in delta_r], delta_d_r=[v - e for v in delta_r],
                auc_or_pos_l=[Fraction(3, 4)] * n, auc_or_neg_l=[Fraction(5, 8)] * n, auc_d_l=[Fraction(7, 10)] * n,
                dropped=5)


def line(text: str, start: str) -> str:
    found = [row for row in text.split("\n") if row.startswith(start)]
    assert len(found) == 1, (start, found)
    return found[0]


CASES = {  # name: (t of C2, t of C4, t of K)
    "both_supported": (3, 3, 3),
    "main_only": (3, 3, 1),
    "c2_fails_k_supported": (1, 3, 3),
    "c4_fails_k_not": (3, 1, 2),
    "both_fail": (1, 1, 1),
}
MAIN_YES, MAIN_NO, K_YES, K_NO = sentences().values()
SNAPSHOTS = {
    "both_supported": [
        MAIN_YES,
        "C4 ortalamasına katkılar: OR 0,015000, D 0,005000. Her katkı, o bileşende öğrenilen derecelerin "
            "iyileştirmesi ile gerçek güvenilirliklerin iyileştirmesinin yarısı arasındaki farkın yarısıdır.",
        "Bileşen AUC'sinin, aynı derecelerin bütün dağıtımlarındaki ortalamasından farkı (uygun çiftler üzerinden "
            "ortalama): öğrenilen derecelerde OR 0,140000, D 0,100000; gerçek güvenilirliklerde OR 0,220000, D "
            "0,180000.",
        "Öğrenilen derecelerle, AUC'nin tanımlı olduğu uygun çiftler üzerinden ortalama AUC: OR'un olumlu ifadeleri "
            "0,750000 (995 çift), OR'un olumsuz ifadeleri 0,625000 (995 çift), D 0,700000. Rastgele sıralamada "
            "beklenen AUC 0,50'dir.",
        K_YES,
        "Ham p değerleri (tek yönlü): C2 0,001384, C4 0,001384, K 0,001384.",
        "Test düzeyleri (toplam nominal 0,05): C2 ve C4 için 0,04, K için 0,05.",
        "Uygun çift sayısı: 995. Uygun olmadığı için atılan çift sayısı: 5.",
        "G, öğrenilen dereceler: ortalama 0,280000, iki yönlü %95 güven aralığı [0,258069; 0,301931].",
        "G, gerçek güvenilirlikler: ortalama 0,500000, iki yönlü %95 güven aralığı [0,480376; 0,519624].",
        "G, kuralsız öğrenilen dereceler: ortalama 0,270000, iki yönlü %95 güven aralığı [0,247105; 0,292895].",
        "Δ, öğrenilen dereceler: ortalama 0,120000, iki yönlü %95 güven aralığı [0,106032; 0,133968].",
        "Δ, gerçek güvenilirlikler: ortalama 0,200000, iki yönlü %95 güven aralığı [0,190188; 0,209812].",
        "C2 çift değeri: ortalama 0,030000, iki yönlü %95 güven aralığı [0,010376; 0,049624].",
        "C4 çift değeri: ortalama 0,020000, iki yönlü %95 güven aralığı [0,006917; 0,033083].",
        "K çift değeri: ortalama 0,010000, iki yönlü %95 güven aralığı [0,003458; 0,016542].",
        "G için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama aralığı "
            "−10 ile 10, adım 0,0001, aşağı yuvarlanmış): 0,5249.",
        "Δ için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama aralığı "
            "−10 ile 10, adım 0,0001, aşağı yuvarlanmış): 0,5415.",
    ],
    "main_only": [
        MAIN_YES,
        "C4 ortalamasına katkılar: OR 0,015000, D 0,005000. Her katkı, o bileşende öğrenilen derecelerin "
            "iyileştirmesi ile gerçek güvenilirliklerin iyileştirmesinin yarısı arasındaki farkın yarısıdır.",
        "Bileşen AUC'sinin, aynı derecelerin bütün dağıtımlarındaki ortalamasından farkı (uygun çiftler üzerinden "
            "ortalama): öğrenilen derecelerde OR 0,140000, D 0,100000; gerçek güvenilirliklerde OR 0,220000, D "
            "0,180000.",
        "Öğrenilen derecelerle, AUC'nin tanımlı olduğu uygun çiftler üzerinden ortalama AUC: OR'un olumlu ifadeleri "
            "0,750000 (995 çift), OR'un olumsuz ifadeleri 0,625000 (995 çift), D 0,700000. Rastgele sıralamada "
            "beklenen AUC 0,50'dir.",
        K_NO,
        "Ham p değerleri (tek yönlü): C2 0,001384, C4 0,001384, K 0,1588.",
        "Test düzeyleri (toplam nominal 0,05): C2 ve C4 için 0,04, K için 0,05.",
        "Uygun çift sayısı: 995. Uygun olmadığı için atılan çift sayısı: 5.",
        "G, öğrenilen dereceler: ortalama 0,280000, iki yönlü %95 güven aralığı [0,258069; 0,301931].",
        "G, gerçek güvenilirlikler: ortalama 0,500000, iki yönlü %95 güven aralığı [0,480376; 0,519624].",
        "G, kuralsız öğrenilen dereceler: ortalama 0,270000, iki yönlü %95 güven aralığı [0,240551; 0,299449].",
        "Δ, öğrenilen dereceler: ortalama 0,120000, iki yönlü %95 güven aralığı [0,106032; 0,133968].",
        "Δ, gerçek güvenilirlikler: ortalama 0,200000, iki yönlü %95 güven aralığı [0,190188; 0,209812].",
        "C2 çift değeri: ortalama 0,030000, iki yönlü %95 güven aralığı [0,010376; 0,049624].",
        "C4 çift değeri: ortalama 0,020000, iki yönlü %95 güven aralığı [0,006917; 0,033083].",
        "K çift değeri: ortalama 0,010000, iki yönlü %95 güven aralığı [-0,009624; 0,029624].",
        "G için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama aralığı "
            "−10 ile 10, adım 0,0001, aşağı yuvarlanmış): 0,5249.",
        "Δ için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama aralığı "
            "−10 ile 10, adım 0,0001, aşağı yuvarlanmış): 0,5415.",
    ],
    "c2_fails_k_supported": [
        MAIN_NO,
        "Geçmeyen ana test: C2.",
        "C4 ortalamasına katkılar: OR 0,015000, D 0,005000. Her katkı, o bileşende öğrenilen derecelerin "
            "iyileştirmesi ile gerçek güvenilirliklerin iyileştirmesinin yarısı arasındaki farkın yarısıdır.",
        "Bileşen AUC'sinin, aynı derecelerin bütün dağıtımlarındaki ortalamasından farkı (uygun çiftler üzerinden "
            "ortalama): öğrenilen derecelerde OR 0,140000, D 0,100000; gerçek güvenilirliklerde OR 0,220000, D "
            "0,180000.",
        "Öğrenilen derecelerle, AUC'nin tanımlı olduğu uygun çiftler üzerinden ortalama AUC: OR'un olumlu ifadeleri "
            "0,750000 (995 çift), OR'un olumsuz ifadeleri 0,625000 (995 çift), D 0,700000. Rastgele sıralamada "
            "beklenen AUC 0,50'dir.",
        K_YES,
        "Ham p değerleri (tek yönlü): C2 0,1588, C4 0,001384, K 0,001384.",
        "Test düzeyleri (toplam nominal 0,05): C2 ve C4 için 0,04, K için 0,01.",
        "Uygun çift sayısı: 995. Uygun olmadığı için atılan çift sayısı: 5.",
        "G, öğrenilen dereceler: ortalama 0,280000, iki yönlü %95 güven aralığı [0,220327; 0,339673].",
        "G, gerçek güvenilirlikler: ortalama 0,500000, iki yönlü %95 güven aralığı [0,480376; 0,519624].",
        "G, kuralsız öğrenilen dereceler: ortalama 0,270000, iki yönlü %95 güven aralığı [0,209962; 0,330038].",
        "Δ, öğrenilen dereceler: ortalama 0,120000, iki yönlü %95 güven aralığı [0,106032; 0,133968].",
        "Δ, gerçek güvenilirlikler: ortalama 0,200000, iki yönlü %95 güven aralığı [0,190188; 0,209812].",
        "C2 çift değeri: ortalama 0,030000, iki yönlü %95 güven aralığı [-0,028871; 0,088871].",
        "C4 çift değeri: ortalama 0,020000, iki yönlü %95 güven aralığı [0,006917; 0,033083].",
        "K çift değeri: ortalama 0,010000, iki yönlü %95 güven aralığı [0,003458; 0,016542].",
        "G için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama aralığı "
            "−10 ile 10, adım 0,0001, aşağı yuvarlanmış): 0,4548.",
        "Δ için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama aralığı "
            "−10 ile 10, adım 0,0001, aşağı yuvarlanmış): 0,5415.",
    ],
    "c4_fails_k_not": [
        MAIN_NO,
        "Geçmeyen ana test: C4.",
        "C4 ortalamasına katkılar: OR 0,015000, D 0,005000. Her katkı, o bileşende öğrenilen derecelerin "
            "iyileştirmesi ile gerçek güvenilirliklerin iyileştirmesinin yarısı arasındaki farkın yarısıdır.",
        "Bileşen AUC'sinin, aynı derecelerin bütün dağıtımlarındaki ortalamasından farkı (uygun çiftler üzerinden "
            "ortalama): öğrenilen derecelerde OR 0,140000, D 0,100000; gerçek güvenilirliklerde OR 0,220000, D "
            "0,180000.",
        "Öğrenilen derecelerle, AUC'nin tanımlı olduğu uygun çiftler üzerinden ortalama AUC: OR'un olumlu ifadeleri "
            "0,750000 (995 çift), OR'un olumsuz ifadeleri 0,625000 (995 çift), D 0,700000. Rastgele sıralamada "
            "beklenen AUC 0,50'dir.",
        K_NO,
        "Ham p değerleri (tek yönlü): C2 0,001384, C4 0,1588, K 0,02289.",
        "Test düzeyleri (toplam nominal 0,05): C2 ve C4 için 0,04, K için 0,01.",
        "Uygun çift sayısı: 995. Uygun olmadığı için atılan çift sayısı: 5.",
        "G, öğrenilen dereceler: ortalama 0,280000, iki yönlü %95 güven aralığı [0,258069; 0,301931].",
        "G, gerçek güvenilirlikler: ortalama 0,500000, iki yönlü %95 güven aralığı [0,480376; 0,519624].",
        "G, kuralsız öğrenilen dereceler: ortalama 0,270000, iki yönlü %95 güven aralığı [0,245962; 0,294038].",
        "Δ, öğrenilen dereceler: ortalama 0,120000, iki yönlü %95 güven aralığı [0,080452; 0,159548].",
        "Δ, gerçek güvenilirlikler: ortalama 0,200000, iki yönlü %95 güven aralığı [0,190188; 0,209812].",
        "C2 çift değeri: ortalama 0,030000, iki yönlü %95 güven aralığı [0,010376; 0,049624].",
        "C4 çift değeri: ortalama 0,020000, iki yönlü %95 güven aralığı [-0,019248; 0,059248].",
        "K çift değeri: ortalama 0,010000, iki yönlü %95 güven aralığı [0,000188; 0,019812].",
        "G için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama aralığı "
            "−10 ile 10, adım 0,0001, aşağı yuvarlanmış): 0,5249.",
        "Δ için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama aralığı "
            "−10 ile 10, adım 0,0001, aşağı yuvarlanmış): 0,4247.",
    ],
    "both_fail": [
        MAIN_NO,
        "Geçmeyen ana test: C2 ve C4.",
        "C4 ortalamasına katkılar: OR 0,015000, D 0,005000. Her katkı, o bileşende öğrenilen derecelerin "
            "iyileştirmesi ile gerçek güvenilirliklerin iyileştirmesinin yarısı arasındaki farkın yarısıdır.",
        "Bileşen AUC'sinin, aynı derecelerin bütün dağıtımlarındaki ortalamasından farkı (uygun çiftler üzerinden "
            "ortalama): öğrenilen derecelerde OR 0,140000, D 0,100000; gerçek güvenilirliklerde OR 0,220000, D "
            "0,180000.",
        "Öğrenilen derecelerle, AUC'nin tanımlı olduğu uygun çiftler üzerinden ortalama AUC: OR'un olumlu ifadeleri "
            "0,750000 (995 çift), OR'un olumsuz ifadeleri 0,625000 (995 çift), D 0,700000. Rastgele sıralamada "
            "beklenen AUC 0,50'dir.",
        K_NO,
        "Ham p değerleri (tek yönlü): C2 0,1588, C4 0,1588, K 0,1588.",
        "Test düzeyleri (toplam nominal 0,05): C2 ve C4 için 0,04, K için 0,01.",
        "Uygun çift sayısı: 995. Uygun olmadığı için atılan çift sayısı: 5.",
        "G, öğrenilen dereceler: ortalama 0,280000, iki yönlü %95 güven aralığı [0,220327; 0,339673].",
        "G, gerçek güvenilirlikler: ortalama 0,500000, iki yönlü %95 güven aralığı [0,480376; 0,519624].",
        "G, kuralsız öğrenilen dereceler: ortalama 0,270000, iki yönlü %95 güven aralığı [0,207161; 0,332839].",
        "Δ, öğrenilen dereceler: ortalama 0,120000, iki yönlü %95 güven aralığı [0,080452; 0,159548].",
        "Δ, gerçek güvenilirlikler: ortalama 0,200000, iki yönlü %95 güven aralığı [0,190188; 0,209812].",
        "C2 çift değeri: ortalama 0,030000, iki yönlü %95 güven aralığı [-0,028871; 0,088871].",
        "C4 çift değeri: ortalama 0,020000, iki yönlü %95 güven aralığı [-0,019248; 0,059248].",
        "K çift değeri: ortalama 0,010000, iki yönlü %95 güven aralığı [-0,009624; 0,029624].",
        "G için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama aralığı "
            "−10 ile 10, adım 0,0001, aşağı yuvarlanmış): 0,4548.",
        "Δ için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama aralığı "
            "−10 ile 10, adım 0,0001, aşağı yuvarlanmış): 0,4247.",
    ],
}


class Snapshots(unittest.TestCase):
    def test_every_outcome(self):
        self.assertEqual(set(SNAPSHOTS), set(CASES))
        for name, ts in CASES.items():
            with self.subTest(outcome=name):
                self.assertEqual(verdict.report(**inputs(*ts)).split("\n"), SNAPSHOTS[name])

    def test_no_verdict(self):
        self.assertEqual(verdict.report(**inputs(n=100)),
                         "Hüküm yok: uygun çift sayısı 100, sabitlenmiş kritik değer tablosunun dışında.")

    def test_zero_variance(self):
        given = inputs()
        given["c4"] = [Fraction(1, 50)] * N
        given["delta_l"] = [a + HALF * b for a, b in zip(given["c4"], given["delta_r"])]
        given["delta_or_l"] = given["delta_d_l"] = given["delta_l"]
        text = verdict.report(**given)
        self.assertEqual(text.split("\n")[:2], [MAIN_NO, "Geçmeyen ana test: C4."])
        self.assertEqual(line(text, "Ham p"),
                         "Ham p değerleri (tek yönlü): C2 0,001384, C4 tanımsız (sıfır varyans), K 0,001384.")
        self.assertEqual(line(text, "Δ için ortalamaların"),
                         "Δ için ortalamaların oranının betimsel alt sınırı (öğrenilen / gerçek, α = 0,04, arama "
                         "aralığı −10 ile 10, adım 0,0001, aşağı yuvarlanmış): basılmadı (bir θ için çift farkları "
                         "bütün çiftlerde aynı sayı).")


class Aucs(unittest.TestCase):
    def test_undefined_pairs_are_left_out_of_the_mean(self):
        given = inputs()
        given["auc_or_pos_l"] = [None] * 95 + [Fraction(4, 5)] * 450 + [Fraction(3, 5)] * 450
        given["auc_or_neg_l"] = [Fraction(1, 3)] * 990 + [None] * 5
        self.assertEqual(line(verdict.report(**given), "Öğrenilen derecelerle, "),
                         "Öğrenilen derecelerle, AUC'nin tanımlı olduğu uygun çiftler üzerinden ortalama AUC: OR'un "
                         "olumlu ifadeleri 0,700000 (900 çift), OR'un olumsuz ifadeleri 0,333333 (990 çift), D "
                         "0,700000. Rastgele sıralamada beklenen AUC 0,50'dir.")

    def test_no_defined_pair(self):
        given = inputs()
        given["auc_or_pos_l"] = given["auc_or_neg_l"] = [None] * N
        self.assertEqual(line(verdict.report(**given), "Öğrenilen derecelerle, "),
                         "Öğrenilen derecelerle, AUC'nin tanımlı olduğu uygun çiftler üzerinden ortalama AUC: OR'un "
                         "olumlu ifadeleri tanımsız (0 çift), OR'un olumsuz ifadeleri tanımsız (0 çift), D 0,700000. "
                         "Rastgele sıralamada beklenen AUC 0,50'dir.")

    def test_the_line_stands_below_the_parts_of_delta(self):
        for name, ts in CASES.items():
            rows = verdict.report(**inputs(*ts)).split("\n")
            parts = next(i for i, row in enumerate(rows) if row.startswith("Bileşen AUC'sinin"))
            self.assertTrue(rows[parts + 1].startswith("Öğrenilen derecelerle, "), name)

    def test_a_pair_without_an_auc_of_d_is_refused(self):
        given = inputs()
        given["auc_d_l"] = [None] + given["auc_d_l"][1:]
        with self.assertRaisesRegex(ValueError, "auc_d_l"):
            verdict.report(**given)

    def test_the_lengths_are_those_of_the_other_lists(self):
        for name in ("auc_or_pos_l", "auc_or_neg_l", "auc_d_l"):
            for values in (inputs()[name][1:], inputs()[name] + [Fraction(1, 2)]):
                given = inputs()
                given[name] = values
                with self.subTest(name=name, length=len(values)), self.assertRaisesRegex(ValueError, "lengths"):
                    verdict.report(**given)

    def test_only_exact_values_or_none(self):
        given = inputs()
        given["auc_or_pos_l"] = [0.5] + given["auc_or_pos_l"][1:]
        with self.assertRaises(TypeError):
            verdict.report(**given)


class Numbers(unittest.TestCase):
    def test_the_numbers_are_those_of_the_result(self):
        for name, ts in CASES.items():
            given = inputs(*ts)
            text = verdict.report(**given)
            found = verdict.decide(given["c2"], given["c4"], given["k"])
            with self.subTest(outcome=name):
                p = [f"{o.p:.4g}".replace(".", ",") for o in (found.c2, found.c4, found.k)]
                self.assertEqual(line(text, "Ham p"),
                                 f"Ham p değerleri (tek yönlü): C2 {p[0]}, C4 {p[1]}, K {p[2]}.")
                self.assertIn(f"C2 ve C4 için 0,04, K için {str(found.k_alpha).replace('.', ',')}.",
                              line(text, "Test düzeyleri"))
                g_0 = [a - b for a, b in zip(given["g_l"], given["k"])]
                for start, values in (("G, öğrenilen", given["g_l"]), ("G, gerçek", given["g_r"]),
                                      ("G, kuralsız", g_0), ("Δ, öğrenilen", given["delta_l"]),
                                      ("Δ, gerçek", given["delta_r"]), ("C2 çift", given["c2"]),
                                      ("C4 çift", given["c4"]), ("K çift", given["k"])):
                    interval = verdict.interval(values)
                    row = line(text, start)
                    for value in (interval.mean, interval.lower, interval.upper):
                        self.assertIn(f"{float(value):.6f}".replace(".", ","), row)
                for start, x, y in (("G için ortalamaların", "g_l", "g_r"),
                                    ("Δ için ortalamaların", "delta_l", "delta_r")):
                    bound = verdict.ratio_bound(given[x], given[y], 0.04)
                    self.assertEqual(bound.status, "value")
                    self.assertTrue(line(text, start).endswith(f": {float(bound.value):.4f}.".replace(".", ",", 1)))

    def test_the_dropped_pairs_are_reported(self):
        for dropped in (0, 5):
            given = inputs()
            given["dropped"] = dropped
            self.assertEqual(line(verdict.report(**given), "Uygun çift"),
                             f"Uygun çift sayısı: 995. Uygun olmadığı için atılan çift sayısı: {dropped}.")

    def test_the_parts_of_delta_stand_beside_the_verdict(self):
        for name, ts in CASES.items():
            rows = verdict.report(**inputs(*ts)).split("\n")
            first = 1 if rows[0] == MAIN_YES else 2
            self.assertTrue(rows[first].startswith("C4 ortalamasına katkılar"), name)
            self.assertTrue(rows[first + 1].startswith("Bileşen AUC'sinin"), name)

    def test_the_other_bound_statements(self):
        for factor, expected in ((20, "10'un üstünde."), (-20, "-10'un altında.")):
            given = inputs()
            noise = pattern(Fraction(1, 1000), 3, 6)
            given["g_l"] = [factor * a + b for a, b in zip(given["g_r"], noise)]
            given["c2"] = [a - HALF * b for a, b in zip(given["g_l"], given["g_r"])]
            self.assertTrue(line(verdict.report(**given), "G için ortalamaların").endswith(": " + expected))


class Wording(unittest.TestCase):
    def test_no_forbidden_wording_in_any_outcome(self):
        texts = [verdict.report(**inputs(*ts)) for ts in CASES.values()] + [verdict.report(**inputs(n=100))]
        for text in texts:
            for wording in FORBIDDEN:
                self.assertNotIn(wording, text.lower())


class Inputs(unittest.TestCase):
    def test_lists_that_do_not_agree_are_refused(self):
        for name in ("c2", "c4", "g_l", "g_r", "delta_l", "delta_r", "delta_or_l", "delta_d_r"):
            given = inputs()
            given[name] = [given[name][0] + Fraction(1, 10 ** 30)] + given[name][1:]
            with self.subTest(name=name), self.assertRaises(ValueError):
                verdict.report(**given)

    def test_lengths_and_the_dropped_count(self):
        for name, value in (("k", inputs()["k"][1:]), ("dropped", -1), ("dropped", 1.0), ("dropped", True)):
            given = inputs()
            given[name] = value
            with self.subTest(name=name, value=type(value).__name__), self.assertRaises(ValueError):
                verdict.report(**given)


if __name__ == "__main__":
    unittest.main()
