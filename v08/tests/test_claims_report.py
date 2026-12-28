"""The printed report: each case against a text built here from independently computed numbers."""

from __future__ import annotations

import json
import re
import unittest
from fractions import Fraction
from types import SimpleNamespace

from tests import claims_stats as S
from tests.claims_common import made_values

import paths

from claims import report

F = Fraction
TEXTS = {key: entry for key, entry in json.loads(report.TEXTS.read_text(encoding="utf-8")).items()}
T = {key: entry["text"] for key, entry in TEXTS.items()}
UP, DOWN = F(1, 50), F(-1, 50)
USED: set = set()  # the sentences the expected texts have used
HEADINGS = {"**If the main claim holds:**": "main_supported",  # the four headings of Appendix A
            "**If the main claim does not hold:**": "main_not_supported",
            "**If the second claim holds:**": "second_supported",
            "**If the second claim does not hold:**": "second_not_supported"}


def appendix_a() -> dict:
    """{key: sentence} of Appendix A of the pre-registration: the line that begins with "> " under each heading."""
    lines = (paths.REPOSITORY / "prereg" / "PREREG_v0.8.md").read_text(encoding="utf-8").split("\n")
    appendix = lines[lines.index("## Appendix A. Printed texts") + 1:]
    quoted = [i for i, line in enumerate(appendix) if line.startswith(">")]
    assert len(quoted) == len(HEADINGS), "Appendix A does not hold four quoted lines"
    return {HEADINGS[appendix[i - 1]]: appendix[i].removeprefix("> ") for i in quoted}


def text(key: str, **values) -> str:
    USED.add(key)
    return T[key].format(**values)


def p_text(values: list) -> str:
    p = S.p_value(values)
    return text("p_undefined") if p is None else f"{p:.4g}".replace(".", ",")


def bound_text(x: list, y: list) -> str:
    """As the report prints it, for the cases of these tests: a value or the first reason that holds."""
    n = len(y)
    mean, variance = S.moments(y)
    if not variance:
        return text("bound_none", reason=text("bound_y_constant"))
    if not S.passes(y, 0.04):
        return text("bound_none", reason=text("bound_y_not_significant"))
    j = next(i for i in range(n) if y[i] != y[0])
    theta = (x[j] - x[0]) / (y[j] - y[0])
    if len({a - theta * b for a, b in zip(x, y)}) == 1:
        return text("bound_none", reason=text("bound_constant_difference"))
    if S.passes([a - 10 * b for a, b in zip(x, y)], 0.04):
        return text("bound_above")
    if not S.passes([a + 10 * b for a, b in zip(x, y)], 0.04):
        return text("bound_below")
    return S.ratio_bound(x, y)


def expected(v: dict) -> str:
    n = len(v["c2"])
    mean = {name: sum(values, F(0)) / n for name, values in v.items() if name != "dropped"}
    main = S.passes(v["c2"], 0.04) and S.passes(v["c4"], 0.04)
    level = 0.05 if main else 0.01
    second = S.passes(v["d2"], level) and S.passes(v["d4"], level)
    lines = [text("main_supported" if main else "main_not_supported"),
             text("second_supported" if second else "second_not_supported")]
    for key, names, alpha in (("failed", ("c2", "c4"), 0.04), ("failed_second", ("d2", "d4"), level)):
        failed = [name.upper() for name in names if not S.passes(v[name], alpha)]
        if len(failed) == 2:
            USED.add("and")
        if failed:
            lines.append(text(key, tests=T["and"].join(failed)))
    lines.append(text("p_values", **{name: p_text(v[name]) for name in ("c2", "c4", "d2", "d4")}))
    lines.append(text("levels", main="0,04", second=str(level).replace(".", ",")))
    lines.append(text("pairs", n=n, dropped=v["dropped"]))
    for name in ("g_s13", "g_s14", "g_r", "delta_s13", "delta_s14", "delta_r", "c2", "c4", "d2", "d4"):
        m, lower, upper = S.interval(v[name])
        lines.append(text("interval", label=text(f"label_{name}"), mean=m, lower=lower, upper=upper))
    lines.append(text("c4_shares", part_or=S.number((mean["delta_or_s13"] - mean["delta_or_r"] / 2) / 2),
                      part_d=S.number((mean["delta_d_s13"] - mean["delta_d_r"] / 2) / 2)))
    lines.append(text("d4_shares", part_or=S.number((mean["delta_or_s14"] - mean["delta_or_s13"]) / 2),
                      part_d=S.number((mean["delta_d_s14"] - mean["delta_d_s13"]) / 2)))
    lines.append(text("bound_g", bound=bound_text(v["g_s13"], v["g_r"])))
    lines.append(text("bound_delta", bound=bound_text(v["delta_s13"], v["delta_r"])))
    return "\n".join(lines)


def printed(v: dict) -> str:
    lists = [v[name] for name in ("c2", "c4", "d2", "d4")]
    return report.report(*lists, **{k: x for k, x in v.items() if k not in ("c2", "c4", "d2", "d4")})


def with_g(v: dict, g_s13=None, g_r=None) -> dict:
    """The values with other G of S-13 or of r, C2 and D2 recomputed."""
    out = dict(v)
    out["g_r"] = v["g_r"] if g_r is None else g_r
    out["g_s13"] = v["g_s13"] if g_s13 is None else g_s13
    out["c2"] = [a - b / 2 for a, b in zip(out["g_s13"], out["g_r"])]
    out["d2"] = [a - b for a, b in zip(out["g_s14"], out["g_s13"])]
    return out


class Report(unittest.TestCase):
    maxDiff = None

    def check(self, v: dict) -> str:
        got = printed(v)
        self.assertEqual(got.split("\n"), expected(v).split("\n"))
        return got

    def sentences_in(self, got: str) -> set:
        lines = got.split("\n")
        return {key for key in ("main_supported", "main_not_supported", "second_supported", "second_not_supported")
                if T[key] in lines}

    def test_the_four_verdicts(self):
        for c, d in ((UP, UP), (UP, DOWN), (DOWN, UP), (DOWN, DOWN)):
            got = self.check(made_values(shift=(c, c, d, d)))
            with self.subTest(c=c, d=d):
                self.assertEqual(self.sentences_in(got),
                                 {"main_supported" if c == UP else "main_not_supported",
                                  "second_supported" if d == UP else "second_not_supported"})
                self.assertEqual("Geçmeyen ana test" in got, c == DOWN)
                self.assertEqual("Geçmeyen ikinci iddia testi" in got, d == DOWN)

    def test_each_failing_test_is_named(self):
        for position, name in enumerate(("C2", "C4", "D2", "D4")):
            shift = [UP] * 4
            shift[position] = DOWN
            got = self.check(made_values(n=1000, shift=shift, dropped=0))
            key = "failed" if position < 2 else "failed_second"
            with self.subTest(name):
                self.assertIn(T[key].format(tests=name), got.split("\n"))
                self.assertEqual(sum(line.startswith("Geçmeyen") for line in got.split("\n")), 1)

    def test_the_levels_in_the_text(self):
        for c, level in ((UP, "0,05"), (DOWN, "0,01")):
            got = printed(made_values(shift=(c, UP, UP, UP)))
            self.assertIn(f"C2 ve C4 için 0,04, D2 ve D4 için {level}.", got)

    def test_zero_variance(self):
        v = made_values()
        v["g_s14"] = [a + F(1, 40) for a in v["g_s13"]]
        v["d2"] = [F(1, 40)] * len(v["d2"])
        got = self.check(v)
        self.assertIn("D2 " + T["p_undefined"], got)
        self.assertIn(T["failed_second"].format(tests="D2"), got)

    def test_every_case_of_the_ratio_bound(self):
        v = made_values()
        n = len(v["g_r"])
        cases = {
            "bound_y_constant": with_g(v, g_r=[F(1, 10)] * n),
            "bound_y_not_significant": with_g(v, g_r=[-a for a in v["g_r"]]),
            "bound_constant_difference": with_g(v, g_s13=[a / 2 + F(1, 100) for a in v["g_r"]]),
            "bound_above": with_g(v, g_s13=[20 * a + b / 100 for a, b in zip(v["g_r"], v["c2"])]),
            "bound_below": with_g(v, g_s13=[-20 * a + b / 100 for a, b in zip(v["g_r"], v["c2"])]),
        }
        for key, values in cases.items():
            with self.subTest(key):
                got = self.check(values)
                self.assertIn(T[key], got)

    def test_y_exactly_at_the_critical_value(self):
        from tests.test_claims_verdict import at_critical

        v = made_values()
        values = with_g(v, g_r=[a / 1000 for a in at_critical(0.04)])
        got = printed(values)
        USED.update({"bound_y_at_threshold"})
        self.assertIn(T["bound_g"].format(bound=T["bound_none"].format(reason=T["bound_y_at_threshold"])), got)

    def test_no_verdict(self):
        for n in (5, 989, 1001):
            got = printed(made_values(n=n))
            USED.update({"no_verdict", "no_verdict_pairs"})
            self.assertEqual(got, T["no_verdict"] + T["no_verdict_pairs"].format(n=n), n)

    def test_the_contributions_add_up(self):
        v = made_values(shift=(UP, UP / 2, UP, UP / 3))
        got = printed(v)
        for name in ("c4", "d4"):
            line = next(l for l in got.split("\n") if l.startswith(f"{name.upper()} ortalamasına katkılar"))
            parts = [F(x.replace(",", ".")) for x in re.findall(r"(?:OR|D) (-?\d+,\d{6})", line)]
            self.assertEqual(len(parts), 2)
            self.assertLessEqual(abs(sum(parts) - sum(v[name]) / len(v[name])), F(1, 10 ** 6), name)

    def test_the_lists_are_checked_against_each_other(self):
        for name in ("c2", "c4", "d2", "d4", "delta_s13", "delta_s14", "delta_r", "delta_or_s14"):
            v = made_values()
            v[name] = [v[name][0] + F(1, 3125), *v[name][1:]]
            with self.subTest(name), self.assertRaisesRegex(ValueError, "does not agree") as caught:
                printed(v)
            self.assertIsNone(re.search(r"\d[./,]\d", str(caught.exception)))
        v = made_values()
        v["g_r"] = v["g_r"][1:]
        with self.assertRaisesRegex(ValueError, "lengths"):
            printed(v)
        v = made_values()
        v["g_r"] = [0.125, *v["g_r"][1:]]
        with self.assertRaises(TypeError) as caught:
            printed(v)
        self.assertNotIn("0.125", str(caught.exception))
        for dropped in (-1, True):
            with self.assertRaisesRegex(ValueError, "count"):
                printed({**made_values(), "dropped": dropped})

    def test_the_arguments_from_results(self):
        v = made_values(n=4)

        def result(i):
            arms = {arm: SimpleNamespace(G=v[f"g_{arm}"][i], delta={
                "Delta": v[f"delta_{arm}"][i], "delta_or": v[f"delta_or_{arm}"][i],
                "delta_d": v[f"delta_d_{arm}"][i]}) for arm in ("s13", "s14", "r")}
            return SimpleNamespace(eligible=True, arms=arms, C2=v["c2"][i], C4=v["c4"][i], D2=v["d2"][i],
                                   D4=v["d4"][i])

        results = [result(0), SimpleNamespace(eligible=False), result(1), result(2), result(3)]
        self.assertEqual(report.report_arguments(results), {**v, "dropped": 1})


class Sentences(unittest.TestCase):
    """Runs after the class above (the names sort that way)."""

    def test_statuses(self):
        approved = {key for key, entry in TEXTS.items() if entry["status"] == "approved"}
        self.assertEqual(approved, {"main_supported", "main_not_supported", "second_supported",
                                    "second_not_supported"})
        self.assertEqual({entry["status"] for entry in TEXTS.values()}, {"approved", "label"})

    def test_the_sentences_of_the_pre_registration(self):
        printed = appendix_a()
        self.assertEqual(sorted(printed), sorted(HEADINGS.values()))
        self.assertEqual({key: entry["text"] for key, entry in TEXTS.items() if entry["status"] == "approved"}, printed)
        self.assertEqual({entry["status"] for key, entry in TEXTS.items() if key not in printed}, {"label"})

    def test_every_sentence_has_a_tested_case(self):
        if not USED:
            self.skipTest("the cases of the report did not run")
        self.assertEqual(set(TEXTS) - USED, set())
