"""The verdict and the printed report on made-up pair values. The whole report is compared with a text that this module
builds by itself: means, intervals, p values, shares and ratio bounds are computed here again."""

from __future__ import annotations

import json
import math
import unittest
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_EVEN, Decimal, localcontext
from fractions import Fraction
from functools import lru_cache

from finding_common import ROOT, F, as_spec3_pair, example_pair, ineligible_pair, made_pairs

from evaluation import critical
from evaluation import verdict as frozen

from finding import report as report_module
from finding import values, verdict

TEXT_FILE = json.loads((ROOT / "finding" / "texts.json").read_text(encoding="utf-8"))
T = {key: entry["text"] for key, entry in TEXT_FILE.items()}
APPROVED = json.loads((ROOT / "tests" / "data" / "METINLER_v09.json").read_text(encoding="utf-8"))
N1 = (F(-3, 7000), 0.00012345678, 997)
SIX = Decimal("0.000001")


def mean(x: list) -> Fraction:
    return sum(x, Fraction(0)) / len(x)


def variance(x: list) -> Fraction:
    m = mean(x)
    return sum(((a - m) ** 2 for a in x), Fraction(0)) / (len(x) - 1)


def crit(alpha: float, n: int) -> Fraction:
    return Fraction(float.fromhex(critical.TABLE[alpha, n - 1]))


def passes(x: list, alpha: float = 0.04) -> bool:
    n, m, s2 = len(x), mean(x), variance(x)
    return s2 > 0 and m > 0 and n * m * m >= crit(alpha, n) ** 2 * s2


def decimal(value: Fraction, rounding=ROUND_HALF_EVEN, step=SIX) -> str:
    with localcontext() as context:
        context.prec = 80
        out = (Decimal(value.numerator) / Decimal(value.denominator)).quantize(step, rounding=rounding)
        return str(abs(out) if out == 0 else out).replace(".", ",")


def interval(x: list) -> tuple:
    with localcontext() as context:
        context.prec = 80
        m, c = mean(x), crit(0.025, len(x))
        square = c * c * variance(x) / len(x)
        half = (Decimal(square.numerator) / Decimal(square.denominator)).sqrt()
        centre = Decimal(m.numerator) / Decimal(m.denominator)
        low = (centre - half).quantize(SIX, rounding=ROUND_FLOOR)
        high = (centre + half).quantize(SIX, rounding=ROUND_CEILING)
        return tuple(str(abs(v) if v == 0 else v).replace(".", ",") for v in (low, high))


def p_value(x: list) -> str:
    """The upper tail of Student's t by Simpson's rule on u = t + s / (1 - s)."""
    s2 = variance(x)
    if s2 == 0:
        return T["p_undefined"]
    n, df = len(x), len(x) - 1
    t = math.copysign(math.sqrt(n * mean(x) ** 2 / s2), mean(x))
    log_norm = math.lgamma((df + 1) / 2) - math.lgamma(df / 2) - 0.5 * math.log(df * math.pi)
    steps = 20_000

    def at(s):
        if s >= 1:
            return 0.0
        u = t + s / (1 - s)
        return math.exp(log_norm - (df + 1) / 2 * math.log1p(u * u / df)) / (1 - s) ** 2

    total = sum((1 if k in (0, steps) else 4 if k % 2 else 2) * at(k / steps) for k in range(steps + 1))
    return f"{total / steps / 3:.4g}".replace(".", ",")


def bound(x: list, y: list) -> str:
    """The largest theta of the grid with a passing test of x - theta y (the made-up values satisfy the guards)."""
    low, high = -100_000, 100_001
    while high - low > 1:
        middle = (low + high) // 2
        if passes([a - F(middle, 10_000) * b for a, b in zip(x, y)]):
            low = middle
        else:
            high = middle
    assert -100_000 < low < 100_000
    return decimal(F(low, 10_000), step=Decimal("0.0001"))


def quantity_lines(v: dict, n1: tuple, as_interval: bool) -> list:
    def line(key, x):
        if as_interval:
            low, high = interval(x)
            return T["interval"].format(label=T[key], mean=decimal(mean(x)), lower=low, upper=high)
        return T["mean"].format(label=T[key], mean=decimal(mean(x)))

    out = [line(f"label_{k}", v[k]) for k in ("g_s16f", "g_rho", "delta_s16f", "delta_rho", "c2", "c4")]
    out.append(T["c4_shares"].format(
        part_or=decimal((mean(v["delta_or_s16f"]) - mean(v["delta_or_rho"]) / 2) / 2),
        part_d=decimal((mean(v["delta_d_s16f"]) - mean(v["delta_d_rho"]) / 2) / 2)))
    out.append(T["contrasts"])
    for key, one, other in (("label_g_s16f_s14rf", "g_s16f", "g_s14rf"),
                            ("label_delta_s16f_s14rf", "delta_s16f", "delta_s14rf"),
                            ("label_g_s16f_s14f", "g_s16f", "g_s14f"),
                            ("label_delta_s16f_s14f", "delta_s16f", "delta_s14f")):
        out.append(line(key, [a - b for a, b in zip(v[one], v[other])]))
    out.append(T["delta_p"].format(s16f=decimal(mean(v["delta_p_s16f"])), rho=decimal(mean(v["delta_p_rho"]))))
    out.append(line("label_c4_p", v["c4_p"]))
    out.append(T["n1"].format(mean=decimal(F(n1[0])), se=decimal(Fraction(n1[1])), pairs=n1[2]))
    return out


def expected_report(v: dict, n1: tuple = N1) -> str:
    n, dropped = len(v["c2"]), v["dropped"]
    pairs_line = T["pairs"].format(n=n, dropped=dropped)
    if not 990 <= n <= 1000:
        reason = T["reason"].format(reason=T["no_verdict_pairs"].format(n=n))
        return "\n".join([T["no_verdict"], reason, pairs_line, *quantity_lines(v, n1, False)])
    failed = [name for name in ("C2", "C4") if not passes(v[name.lower()])]
    lines = [T["not_supported" if failed else "supported"]]
    if failed:
        lines.append(T["failed"].format(tests=T["and"].join(failed)))
    lines.append(T["p_values"].format(c2=p_value(v["c2"]), c4=p_value(v["c4"])))
    lines.append(T["levels"].format(level="0,04"))
    lines.append(pairs_line)
    lines += quantity_lines(v, n1, True)
    lines.append(T["bound_g"].format(bound=bound(v["g_s16f"], v["g_rho"])))
    lines.append(T["bound_delta"].format(bound=bound(v["delta_s16f"], v["delta_rho"])))
    return "\n".join(lines)


def printed(v: dict, n1: tuple = N1) -> str:
    return report_module.report(**v, n1_delta=n1)


PASS, FAIL = F(3, 10_000), F(-1, 10_000)  # parts of C2 and C4 that pass with t near 3 and 4, or fail


@lru_cache(maxsize=None)
def made(c2=PASS, c4=PASS, n: int = 990, dropped: int = 10):
    return made_pairs(n, c2, c4, dropped)


class Verdict(unittest.TestCase):
    @staticmethod
    def at(m: Fraction, n: int = 990) -> list:
        """n values with mean m and sample variance n: at m = c the statistic n m^2 is exactly c^2 s^2."""
        return [m + (n - 1)] + [m - 1] * (n - 1)

    def test_every_combination(self):
        good, bad = self.at(F(2)), self.at(F(1))
        for c2, c4 in ((good, good), (good, bad), (bad, good), (bad, bad)):
            got = verdict.decide(c2, c4)
            self.assertEqual((got.c2.passed, got.c4.passed, got.holds), (c2 is good, c4 is good, c2 is c4 is good))

    def test_the_level_is_004(self):
        self.assertEqual(verdict.ALPHA, 0.04)
        for n in (990, 1000):
            c = crit(0.04, n)
            for m, holds in ((c, True), (c - F(1, 10 ** 30), False), (c + F(1, 10 ** 30), True)):
                got = verdict.decide(self.at(m, n), self.at(m, n))
                self.assertEqual((got.holds, got.c2.alpha, got.c4.alpha), (holds, 0.04, 0.04))

    def test_zero_variance_and_negative_mean(self):
        constant = [F(1, 3)] * 990
        got = verdict.decide(constant, self.at(F(2)))
        self.assertEqual((got.c2.passed, got.holds), (False, False))
        self.assertFalse(verdict.decide(self.at(-crit(0.04, 990)), self.at(F(2))).holds)

    def test_lengths_and_the_table(self):
        with self.assertRaisesRegex(ValueError, "lengths differ"):
            verdict.decide(self.at(F(2)), self.at(F(2), 991))
        for n in (989, 1001):
            with self.assertRaises(verdict.NoVerdict):
                verdict.decide(self.at(F(2), n), self.at(F(2), n))
        self.assertIs(verdict.NoVerdict, frozen.NoVerdict)

    def test_no_value_in_repr(self):
        self.assertEqual(repr(verdict.decide(self.at(F(2)), self.at(F(2)))), "Decision()")


class Texts(unittest.TestCase):
    def test_the_approved_sentences_are_those_of_the_file(self):
        approved = {k: e for k, e in TEXT_FILE.items() if e["status"] == "approved"}
        self.assertEqual(set(approved), {"supported", "not_supported", "no_verdict"})
        self.assertEqual(approved, APPROVED)
        for key, entry in approved.items():
            self.assertEqual(entry["text"].encode("utf-8"), APPROVED[key]["text"].encode("utf-8"), key)
        self.assertEqual({e["status"] for k, e in TEXT_FILE.items() if k not in approved}, {"label"})

    def test_labels_taken_over_from_v08_are_word_for_word(self):
        path = values.locate.REPOSITORY / "v08" / "claims" / "texts.json"
        old = json.loads(path.read_text(encoding="utf-8"))
        renamed = {"label_g_rho": "label_g_r", "label_delta_rho": "label_delta_r"}
        for key in ("no_verdict_pairs", "and", "p_undefined", "pairs", "interval", "label_g_rho", "label_delta_rho",
                    "label_c2", "label_c4", "c4_shares", "bound_g", "bound_delta", "bound_below", "bound_above",
                    "bound_none", "bound_y_constant", "bound_y_not_significant", "bound_y_at_threshold",
                    "bound_constant_difference"):
            self.assertEqual(T[key], old[renamed.get(key, key)]["text"], key)


class Report(unittest.TestCase):
    maxDiff = 4000

    def only(self, text: str, key: str | None):
        for name in ("supported", "not_supported", "no_verdict"):
            self.assertEqual(text.count(APPROVED[name]["text"]), int(name == key), name)

    def test_every_line_and_number_of_a_supported_claim(self):
        v = made()
        text = printed(v)
        self.assertTrue(passes(v["c2"]) and passes(v["c4"]))
        self.assertEqual(text, expected_report(v))
        self.only(text, "supported")
        self.assertNotIn("Geçmeyen", text)
        self.assertEqual(text.split("\n")[0], APPROVED["supported"]["text"])

    def test_each_way_of_not_passing(self):
        for c2, c4, named in ((FAIL, PASS, "C2"), (PASS, FAIL, "C4"), (FAIL, FAIL, "C2 ve C4")):
            v = made(c2, c4, 1000, 0)
            text = printed(v)
            self.assertEqual(text, expected_report(v), named)
            self.only(text, "not_supported")
            self.assertIn(f"Geçmeyen test: {named}.", text)

    def test_989_and_990_eligible_pairs(self):
        v = made(PASS, PASS, 989, 11)
        text = printed(v)
        self.assertEqual(text, expected_report(v))
        self.only(text, "no_verdict")
        for absent in ("p değerleri", "güven aralığı", "alt sınırı", "Geçmeyen"):
            self.assertNotIn(absent, text)
        self.only(printed(made()), "supported")

    def test_without_an_eligible_pair(self):
        empty = {key: [] for key in made() if key != "dropped"}
        text = report_module.report(**empty, dropped=1000, n1_delta=N1)
        self.only(text, "no_verdict")
        self.assertIn("G, gerçek güvenilirlikler: ortalama tanımsız.", text)

    def test_zero_variance(self):
        flat = made_pairs(990, F(1, 100), F(1, 100), flat=True)
        text = printed(flat)
        self.only(text, "not_supported")
        self.assertIn(T["p_values"].format(c2=T["p_undefined"], c4=T["p_undefined"]), text)
        self.assertIn(T["bound_none"].format(reason=T["bound_y_constant"]), text)

    def test_t_exactly_at_the_critical_value(self):
        n = 990
        c = crit(0.04, n)
        zero = [F(0)] * n
        at = Verdict.at(c, n)
        v = {key: list(zero) for key in made() if key != "dropped"}
        for key in ("c2", "g_s16f", "c4", "delta_s16f", "delta_or_s16f", "delta_d_s16f"):
            v[key] = list(at)
        v["dropped"] = 10
        self.assertEqual(printed(v).split("\n")[0], APPROVED["supported"]["text"])

    def test_the_shares_add_up_to_c4(self):
        v = made()
        parts = [(mean(v[f"delta_{p}_s16f"]) - mean(v[f"delta_{p}_rho"]) / 2) / 2 for p in ("or", "d")]
        self.assertEqual(sum(parts), mean(v["c4"]))
        line = next(x for x in printed(v).split("\n") if x.startswith("C4 ortalamasına"))
        self.assertIn(f"OR {decimal(parts[0])}, D {decimal(parts[1])}.", line)

    def test_every_list_is_checked_against_the_others(self):
        v = made()
        for key, name in (("c2", "C2"), ("g_rho", "C2"), ("c4", "C4"), ("delta_rho", "C4"), ("c4_p", "C4_P"),
                          ("delta_p_s16f", "C4_P"), ("delta_or_s16f", "Delta of s16f"),
                          ("delta_d_rho", "Delta of rho")):
            changed = {**v, key: [v[key][0] + F(1, 10 ** 9), *v[key][1:]]}
            with self.assertRaisesRegex(ValueError, f"^{name} does not agree with the values it is made of$"):
                printed(changed)

    def test_refused_arguments_show_no_value(self):
        v = made()
        with self.assertRaisesRegex(ValueError, "lengths differ"):
            printed({**v, "g_s14f": v["g_s14f"][:-1]})
        with self.assertRaisesRegex(TypeError, "^the values must be Fraction or int, got float$"):
            printed({**v, "c4_p": [0.125, *v["c4_p"][1:]]})
        for bad in (-1, True, 2.0):
            with self.assertRaisesRegex(ValueError, "^dropped must be a count$"):
                printed({**v, "dropped": bad})
        for n1, message in (((0.5, 0.1, 3), "Fraction or int"), ((F(0), -0.1, 3), "standard error"),
                            ((F(0), float("nan"), 3), "standard error"), ((F(0), float("inf"), 3), "standard error"),
                            ((F(0), 0.1, -3), "number of pairs"), ((F(0), 0.1, 2.5), "number of pairs")):
            with self.assertRaisesRegex((TypeError, ValueError), message):
                printed(v, n1)

    def test_a_stopped_run(self):
        text = report_module.stopped("iki hesap yolu uyuşmadı")
        self.assertEqual(text, T["no_verdict"] + "\nNeden: iki hesap yolu uyuşmadı")
        self.only(text, "no_verdict")
        for bad in ("", "  ", None):
            with self.assertRaises(ValueError):
                report_module.stopped(bad)


class Arguments(unittest.TestCase):
    def test_from_the_results_of_pairs(self):
        results = [values.evaluate(as_spec3_pair(pair), ways="fast", direct_mean=False)
                   for pair in (example_pair(), ineligible_pair(), example_pair())]
        got = report_module.report_arguments(results)
        self.assertEqual(got["dropped"], 1)
        on = results[0].on
        for key, expected in (("c2", on.C2), ("c4", on.C4), ("c4_p", on.C4_P),
                              ("g_s14rf", on.arms["s14rf"].G), ("delta_s14f", on.arms["s14f"].delta["Delta"]),
                              ("g_rho", on.arms["rho"].G), ("delta_or_s16f", on.arms["s16f"].delta["delta_or"]),
                              ("delta_d_rho", on.arms["rho"].delta["delta_d"]),
                              ("delta_p_s16f", on.delta_p["s16f"]["Delta"]),
                              ("delta_p_rho", on.delta_p["rho"]["Delta"])):
            self.assertEqual(got[key], [expected, expected], key)
        text = printed(got)
        self.assertEqual(text, expected_report(got))
        self.assertIn("uygun çift sayısı 2,", text)


if __name__ == "__main__":
    unittest.main()
