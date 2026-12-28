"""The printed report of v0.8 in Turkish, in the manner of the frozen `evaluation.verdict.report`.

Pure arithmetic on the values of the eligible pairs. The sentences are in `texts.json`; the status "approved" marks the
four sentences of the verdict, "label" all others. Tests, intervals, ratio bounds and the formatting of numbers are the
frozen ones.
"""

from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path

from claims import verdict  # sets up the path to the frozen repository, so it comes before the import below

from evaluation import verdict as frozen  # noqa: E402

__all__ = ["TEXTS", "report", "report_arguments"]

TEXTS = Path(__file__).with_name("texts.json")
ARMS = ("s13", "s14", "r")


def _sentences() -> dict:
    return {key: entry["text"] for key, entry in json.loads(TEXTS.read_text(encoding="utf-8")).items()}


def _failed(texts: dict, key: str, outcomes: tuple) -> list:
    """The line that names the tests of `outcomes` that did not pass; no line if all passed."""
    names = [name for name, outcome in outcomes if not outcome.passed]
    return [texts[key].format(tests=texts["and"].join(names))] if names else []


def report_arguments(results) -> dict:
    """The arguments of `report` from the results of all pairs (`values.Result`); the ineligible ones are counted."""
    results = list(results)
    eligible = [r for r in results if r.eligible]
    out = {name.lower(): [getattr(r, name) for r in eligible] for name in ("C2", "C4", "D2", "D4")}
    for arm in ARMS:
        out[f"g_{arm}"] = [r.arms[arm].G for r in eligible]
        for key, name in (("delta", "Delta"), ("delta_or", "delta_or"), ("delta_d", "delta_d")):
            out[f"{key}_{arm}"] = [r.arms[arm].delta[name] for r in eligible]
    return {**out, "dropped": len(results) - len(eligible)}


def report(c2, c4, d2, d4, *, g_s13, g_s14, g_r, delta_s13, delta_s14, delta_r, delta_or_s13, delta_d_s13,
           delta_or_s14, delta_d_s14, delta_or_r, delta_d_r, dropped: int) -> str:
    """The printed text, from the exact values of the eligible pairs.

    `c2` ... `d4`: the pair values of the four tests; `g_*` and `delta_*`: G and Delta of S-13, S-14 and r;
    `delta_or_*`, `delta_d_*`: the two parts of Delta (Delta = their mean); `dropped`: the ineligible pairs. The lists
    are checked against each other. A number of pairs outside the pinned table gives the "no verdict" text alone.
    """
    given = {"c2": c2, "c4": c4, "d2": d2, "d4": d4, "g_s13": g_s13, "g_s14": g_s14, "g_r": g_r,
             "delta_s13": delta_s13, "delta_s14": delta_s14, "delta_r": delta_r,
             "delta_or_s13": delta_or_s13, "delta_d_s13": delta_d_s13, "delta_or_s14": delta_or_s14,
             "delta_d_s14": delta_d_s14, "delta_or_r": delta_or_r, "delta_d_r": delta_d_r}
    v = {name: frozen._exact(values) for name, values in given.items()}
    n = len(v["c2"])
    if any(len(values) != n for values in v.values()):
        raise ValueError("all lists belong to the same pairs: their lengths differ")
    if isinstance(dropped, bool) or not isinstance(dropped, int) or dropped < 0:
        raise ValueError("dropped must be a count")
    half = Fraction(1, 2)
    frozen._same("C2", v["c2"], [a - half * b for a, b in zip(v["g_s13"], v["g_r"])])
    frozen._same("C4", v["c4"], [a - half * b for a, b in zip(v["delta_s13"], v["delta_r"])])
    frozen._same("D2", v["d2"], [a - b for a, b in zip(v["g_s14"], v["g_s13"])])
    frozen._same("D4", v["d4"], [a - b for a, b in zip(v["delta_s14"], v["delta_s13"])])
    for arm in ARMS:
        frozen._same(f"Delta of {arm}", v[f"delta_{arm}"],
                     [half * (a + b) for a, b in zip(v[f"delta_or_{arm}"], v[f"delta_d_{arm}"])])
    texts = _sentences()
    try:
        found = verdict.decide(v["c2"], v["c4"], v["d2"], v["d4"])
    except verdict.NoVerdict:
        return texts["no_verdict"] + texts["no_verdict_pairs"].format(n=n)

    mean = {name: sum(values, Fraction(0)) / n for name, values in v.items()}
    lines = [texts["main_supported" if found.main else "main_not_supported"],
             texts["second_supported" if found.second else "second_not_supported"]]
    lines += _failed(texts, "failed", (("C2", found.c2), ("C4", found.c4)))
    lines += _failed(texts, "failed_second", (("D2", found.d2), ("D4", found.d4)))
    lines.append(texts["p_values"].format(**{name: frozen._p_text(getattr(found, name), texts)
                                             for name in ("c2", "c4", "d2", "d4")}))
    lines.append(texts["levels"].format(main=str(verdict.MAIN_ALPHA).replace(".", ","),
                                        second=str(found.second_alpha).replace(".", ",")))
    lines.append(frozen._pairs_line(texts, n, dropped))
    for label in ("g_s13", "g_s14", "g_r", "delta_s13", "delta_s14", "delta_r", "c2", "c4", "d2", "d4"):
        lines.append(frozen._interval_line(texts, f"label_{label}", v[label]))
    lines.append(texts["c4_shares"].format(**{
        f"part_{part}": frozen._number((mean[f"delta_{part}_s13"] - half * mean[f"delta_{part}_r"]) / 2)
        for part in ("or", "d")}))
    lines.append(texts["d4_shares"].format(**{
        f"part_{part}": frozen._number((mean[f"delta_{part}_s14"] - mean[f"delta_{part}_s13"]) / 2)
        for part in ("or", "d")}))
    for key, x, y in (("bound_g", "g_s13", "g_r"), ("bound_delta", "delta_s13", "delta_r")):
        lines.append(texts[key].format(bound=frozen._bound_text(texts, frozen.ratio_bound(v[x], v[y],
                                                                                         verdict.MAIN_ALPHA))))
    return "\n".join(lines)
