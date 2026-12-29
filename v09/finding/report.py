"""The printed report of v0.9 in Turkish, in the manner of the frozen `evaluation.verdict.report`.

Pure arithmetic on the values of the eligible pairs. The sentences are in `texts.json`; the status "approved" marks the
three sentences of the verdict (byte for byte those of Appendix A of the pre-registration), "label" all others. Tests,
intervals, ratio bounds and the formatting of numbers are the frozen ones.
"""

from __future__ import annotations

import json
import math
from fractions import Fraction
from pathlib import Path

from finding import verdict  # sets up the path to the frozen repository, so it comes before the import below

from evaluation import verdict as frozen  # noqa: E402

__all__ = ["TEXTS", "report", "report_arguments", "stopped"]

TEXTS = Path(__file__).with_name("texts.json")
MAIN_ARMS = ("s16f", "rho")  # the arms of the claim, with the two parts of Delta
PARTS_OF_CLAIM = ("s14rf", "s14f")  # the two parts of S-16F, printed as differences next to the verdict
HALF = Fraction(1, 2)


def _sentences() -> dict:
    return {key: entry["text"] for key, entry in json.loads(TEXTS.read_text(encoding="utf-8")).items()}


def report_arguments(results) -> dict:
    """The arguments of `report` but `n1_delta`, from the results of all pairs (`values.Result`); the ineligible ones
    are counted. Only the version with copying enters."""
    results = list(results)
    eligible = [r.on for r in results if r.eligible]
    out = {"c2": [v.C2 for v in eligible], "c4": [v.C4 for v in eligible], "c4_p": [v.C4_P for v in eligible]}
    for arm in (*MAIN_ARMS, *PARTS_OF_CLAIM):
        out[f"g_{arm}"] = [v.arms[arm].G for v in eligible]
        out[f"delta_{arm}"] = [v.arms[arm].delta["Delta"] for v in eligible]
    for arm in MAIN_ARMS:
        for part in ("or", "d"):
            out[f"delta_{part}_{arm}"] = [v.arms[arm].delta[f"delta_{part}"] for v in eligible]
        out[f"delta_p_{arm}"] = [v.delta_p[arm]["Delta"] for v in eligible]
    return {**out, "dropped": len(results) - len(eligible)}


# ------------------------------------------------------------------------------------------------ the lines
def _mean(values: list):
    return sum(values, Fraction(0)) / len(values) if values else None


def _shown(texts: dict, value) -> str:
    return texts["mean_undefined"] if value is None else frozen._number(value)


def _mean_line(texts: dict, label: str, values: list) -> str:
    return texts["mean"].format(label=texts[label], mean=_shown(texts, _mean(values)))


def _quantities(texts: dict, v: dict, line, n1_delta: tuple) -> list:
    """The finished computations next to the verdict: `line` prints one quantity, with its interval or as a mean."""
    out = [line(texts, f"label_{name}", v[name])
           for name in ("g_s16f", "g_rho", "delta_s16f", "delta_rho", "c2", "c4")]
    shares = {}
    for part in ("or", "d"):
        of = [_mean(v[f"delta_{part}_{arm}"]) for arm in MAIN_ARMS]
        shares[f"part_{part}"] = _shown(texts, None if None in of else (of[0] - HALF * of[1]) / 2)
    out.append(texts["c4_shares"].format(**shares))
    out.append(texts["contrasts"])
    for other in PARTS_OF_CLAIM:
        for quantity in ("g", "delta"):
            difference = [a - b for a, b in zip(v[f"{quantity}_s16f"], v[f"{quantity}_{other}"])]
            out.append(line(texts, f"label_{quantity}_s16f_{other}", difference))
    out.append(texts["delta_p"].format(**{arm: _shown(texts, _mean(v[f"delta_p_{arm}"])) for arm in MAIN_ARMS}))
    out.append(line(texts, "label_c4_p", v["c4_p"]))
    mean, error, count = n1_delta
    out.append(texts["n1"].format(mean=frozen._number(mean), se=frozen._number(Fraction(error)), pairs=count))
    return out


def _check_n1(n1_delta) -> tuple:
    mean, error, count = n1_delta
    frozen._exact([mean])
    if isinstance(error, bool) or not isinstance(error, (float, int, Fraction)) or not 0 <= error < math.inf:
        raise ValueError("the standard error of n1_delta must be a finite number that is not negative")
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        raise ValueError("the number of pairs of n1_delta must be a count")
    return mean, error, count


def stopped(reason: str) -> str:
    """The text of a run that stopped without a verdict."""
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("a stopped run needs a reason")
    texts = _sentences()
    return "\n".join((texts["no_verdict"], texts["reason"].format(reason=reason)))


def report(c2, c4, *, g_s16f, g_rho, delta_s16f, delta_rho, delta_or_s16f, delta_d_s16f, delta_or_rho, delta_d_rho,
           g_s14rf, delta_s14rf, g_s14f, delta_s14f, delta_p_s16f, delta_p_rho, c4_p, n1_delta, dropped: int) -> str:
    """The printed text, from the exact values of the eligible pairs.

    `c2`, `c4`: the pair values of the two tests; `g_*` and `delta_*`: G and Delta of S-16F, rho, S-14RF and S-14F;
    `delta_or_*`, `delta_d_*`: the two parts of Delta (Delta = their mean); `delta_p_*` and `c4_p`: Delta_P and C4_P;
    `n1_delta`: (mean of Delta of S-16F in the gate condition N1, its standard error, the number of pairs); `dropped`:
    the ineligible pairs. The lists are checked against each other. A number of pairs outside the pinned table gives the
    "no verdict" sentence, the reason and the means without tests and intervals.
    """
    given = {"c2": c2, "c4": c4, "g_s16f": g_s16f, "g_rho": g_rho, "delta_s16f": delta_s16f, "delta_rho": delta_rho,
             "delta_or_s16f": delta_or_s16f, "delta_d_s16f": delta_d_s16f, "delta_or_rho": delta_or_rho,
             "delta_d_rho": delta_d_rho, "g_s14rf": g_s14rf, "delta_s14rf": delta_s14rf, "g_s14f": g_s14f,
             "delta_s14f": delta_s14f, "delta_p_s16f": delta_p_s16f, "delta_p_rho": delta_p_rho, "c4_p": c4_p}
    v = {name: frozen._exact(values) for name, values in given.items()}
    n = len(v["c2"])
    if any(len(values) != n for values in v.values()):
        raise ValueError("all lists belong to the same pairs: their lengths differ")
    if isinstance(dropped, bool) or not isinstance(dropped, int) or dropped < 0:
        raise ValueError("dropped must be a count")
    n1_delta = _check_n1(n1_delta)
    frozen._same("C2", v["c2"], [a - HALF * b for a, b in zip(v["g_s16f"], v["g_rho"])])
    frozen._same("C4", v["c4"], [a - HALF * b for a, b in zip(v["delta_s16f"], v["delta_rho"])])
    frozen._same("C4_P", v["c4_p"], [a - HALF * b for a, b in zip(v["delta_p_s16f"], v["delta_p_rho"])])
    for arm in MAIN_ARMS:
        frozen._same(f"Delta of {arm}", v[f"delta_{arm}"],
                     [HALF * (a + b) for a, b in zip(v[f"delta_or_{arm}"], v[f"delta_d_{arm}"])])
    texts = _sentences()
    pairs_line = frozen._pairs_line(texts, n, dropped)
    try:
        found = verdict.decide(v["c2"], v["c4"])
    except verdict.NoVerdict:
        reason = texts["reason"].format(reason=texts["no_verdict_pairs"].format(n=n))
        return "\n".join([texts["no_verdict"], reason, pairs_line, *_quantities(texts, v, _mean_line, n1_delta)])

    tests = (("C2", found.c2), ("C4", found.c4))
    lines = [texts["supported" if found.holds else "not_supported"]]
    failed = [name for name, outcome in tests if not outcome.passed]
    if failed:
        lines.append(texts["failed"].format(tests=texts["and"].join(failed)))
    lines.append(texts["p_values"].format(c2=frozen._p_text(found.c2, texts), c4=frozen._p_text(found.c4, texts)))
    lines.append(texts["levels"].format(level=str(verdict.ALPHA).replace(".", ",")))
    lines.append(pairs_line)
    lines += _quantities(texts, v, frozen._interval_line, n1_delta)
    for key, x, y in (("bound_g", "g_s16f", "g_rho"), ("bound_delta", "delta_s16f", "delta_rho")):
        lines.append(texts[key].format(bound=frozen._bound_text(texts, frozen.ratio_bound(v[x], v[y], verdict.ALPHA))))
    return "\n".join(lines)
