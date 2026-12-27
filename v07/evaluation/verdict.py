"""Tests, verdict, ratio bound, intervals and the printed text of the pre-registered analysis (design sections 3 and 8).

Pure arithmetic on the values of the eligible pairs: no world is generated or read. Every value is an exact `Fraction`
(or an int) and every decision is exact; floats are made only for display. The critical values come from
`evaluation.critical`, so `NoVerdict` is raised when the number of pairs lies outside its table. The sentences are in
`texts.json`.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from audit.v06.ttest import t_cdf
from evaluation.critical import NoVerdict, critical_value

__all__ = ["Decision", "Interval", "NoVerdict", "Outcome", "RatioBound", "decide", "interval", "ratio_bound", "report",
           "test"]

MAIN_ALPHA = 0.04
K_ALPHA_IF_MAIN = 0.05
K_ALPHA_ALONE = 0.01
INTERVAL_ALPHA = 0.025  # each side of the two-sided 95% interval
STEPS = 10_000  # the grid of theta is 1/STEPS
LIMIT = 10  # theta is searched in [-LIMIT, LIMIT]
DIGITS = 6  # decimals of the printed means and interval ends
TEXTS = Path(__file__).with_name("texts.json")


@dataclass(frozen=True)
class Outcome:
    n: int
    alpha: float
    mean: Fraction
    variance: Fraction  # sample variance (n - 1)
    t: float  # for display; nan when the variance is zero
    p: float  # for display, upper tail; nan when the variance is zero
    passed: bool


@dataclass(frozen=True)
class Decision:
    c2: Outcome
    c4: Outcome
    k: Outcome
    main: bool
    k_alpha: float
    k_supported: bool


@dataclass(frozen=True)
class RatioBound:
    status: str  # "value", "below -10", "above 10" or "not available"
    value: Fraction | None = None
    reason: str | None = None  # why there is no bound: a key of texts.json


@dataclass(frozen=True)
class Interval:
    n: int
    mean: Fraction
    lower: Fraction  # rounded down to DIGITS decimals
    upper: Fraction  # rounded up to DIGITS decimals


# ------------------------------------------------------------------------------------------------ the test
def _exact(values) -> list:
    out = list(values)
    for value in out:
        if isinstance(value, bool) or not isinstance(value, (Fraction, int)):
            raise TypeError(f"the values must be Fraction or int, got {type(value).__name__}")
    return out


def _variance(spread: int, n: int, common: int) -> Fraction:
    return Fraction(spread, n * (n - 1) * common * common)


def _mean_and_variance(values: list) -> tuple:
    """Exact mean and sample variance, summed over one common denominator."""
    n = len(values)
    common = math.lcm(*{v.denominator for v in values})
    numerators = [v.numerator * (common // v.denominator) for v in values]
    total = sum(numerators)
    spread = n * sum(a * a for a in numerators) - total * total
    return Fraction(total, n * common), _variance(spread, n, common)


def _df(n: int) -> int:
    return n - 1


def _passes(mean: Fraction, variance: Fraction, n: int, crit: Fraction) -> bool:
    """t >= crit with mean > 0, without a square root; zero variance never passes."""
    return variance != 0 and mean > 0 and n * mean * mean >= crit * crit * variance


def test(values, alpha: float) -> Outcome:
    """One-sided one-sample t-test of mean > 0 at level alpha; t equal to the critical value passes."""
    values = _exact(values)
    n = len(values)
    crit = critical_value(alpha, _df(n))
    mean, variance = _mean_and_variance(values)
    t = p = math.nan
    if variance:
        try:
            t = math.sqrt(n * mean * mean / variance)
        except OverflowError:
            t = math.inf
        t = t if mean >= 0 else -t
        p = t_cdf(-t, _df(n))  # P(T >= t) by symmetry: nothing is subtracted from 1 in the tail
    return Outcome(n, alpha, mean, variance, t, p, _passes(mean, variance, n, crit))


# ------------------------------------------------------------------------------------------------ the verdict
def _main_holds(c2: Outcome, c4: Outcome) -> bool:
    return c2.passed and c4.passed


def decide(c2, c4, k) -> Decision:
    """The main claim holds iff C2 and C4 both pass; K's level depends on it and K never changes it."""
    c2, c4, k = list(c2), list(c4), list(k)
    if not len(c2) == len(c4) == len(k):
        raise ValueError("C2, C4 and K belong to the same pairs: their lengths differ")
    two, four = test(c2, MAIN_ALPHA), test(c4, MAIN_ALPHA)
    main = _main_holds(two, four)
    level = K_ALPHA_IF_MAIN if main else K_ALPHA_ALONE
    third = test(k, level)
    return Decision(two, four, third, main, level, third.passed)


# ------------------------------------------------------------------------------------------------ the ratio bound
def _constant_difference(x: list, y: list) -> bool:
    """Whether x_i - theta y_i is one number in all pairs for some theta; y is not constant."""
    j = next(i for i, value in enumerate(y) if value != y[0])
    theta = Fraction(x[j] - x[0]) / (y[j] - y[0])
    return all(a - x[0] == theta * (b - y[0]) for a, b in zip(x, y))


def _guard(x: list, y: list, alpha: float) -> str | None:
    """The reason why there is no bound, or None."""
    outcome = test(y, alpha)
    if outcome.variance == 0:
        return "bound_y_constant"
    if not outcome.passed:
        return "bound_y_not_significant"
    crit = critical_value(alpha, _df(outcome.n))
    if outcome.n * outcome.mean * outcome.mean == crit * crit * outcome.variance:
        return "bound_y_at_threshold"
    if _constant_difference(x, y):
        return "bound_constant_difference"
    return None


def ratio_bound(x, y, alpha: float) -> RatioBound:
    """The largest theta on the grid of 1/10,000 for which `test([x_i - theta y_i], alpha)` passes.

    It exists only if (i) mean(y) > 0 and n mean(y)^2 > t_crit^2 s^2(y), strictly, and (ii) for no theta is
    x_i - theta y_i the same number in all pairs; otherwise "not available" with the reason. Proof of the bisection:
    let g(v) = mean(v) - (t_crit / sqrt n) s(v). s is a seminorm, so g is concave and positively homogeneous, hence
    g(u + d y) >= g(u) + d g(y) for d >= 0, and g(y) > 0 by (i). So g(x - theta y) strictly decreases in theta and tends
    to +infinity as theta -> -infinity. By (ii) the variance is never zero, so the test passes exactly when g >= 0 (the
    mean is then positive): the passing theta are one interval (-infinity, theta*]. Under these conditions, and only
    then, "the test passes at theta = 1/2" and "bound >= 1/2" are the same statement.
    """
    x, y = _exact(x), _exact(y)
    if len(x) != len(y):
        raise ValueError("x and y belong to the same pairs: their lengths differ")
    reason = _guard(x, y, alpha)
    if reason is not None:
        return RatioBound("not available", reason=reason)

    def passes(step: int) -> bool:
        theta = Fraction(step, STEPS)
        return test([a - theta * b for a, b in zip(x, y)], alpha).passed

    low, high = -LIMIT * STEPS, LIMIT * STEPS + 1
    if not passes(low):
        return RatioBound("below -10")
    if passes(high):
        return RatioBound("above 10")
    while high - low > 1:  # passes(low) and not passes(high)
        middle = (low + high) // 2
        if passes(middle):
            low = middle
        else:
            high = middle
    return RatioBound("value", Fraction(low, STEPS))


# ------------------------------------------------------------------------------------------------ the interval
def _ceil_plus_root(a: Fraction, b: Fraction) -> int:
    """The smallest integer >= a + sqrt(b), b >= 0."""
    k = math.ceil(a) + math.isqrt(math.floor(b))  # never above the answer
    while (k - a) ** 2 < b:
        k += 1
    return k


def interval(values) -> Interval:
    """The mean and its two-sided 95% t interval; the ends are rounded outward."""
    values = _exact(values)
    n = len(values)
    crit = critical_value(INTERVAL_ALPHA, _df(n))
    mean, variance = _mean_and_variance(values)
    scale = 10 ** DIGITS
    centre, square = mean * scale, crit * crit * variance / n * scale * scale
    return Interval(n, mean, Fraction(-_ceil_plus_root(-centre, square), scale),
                    Fraction(_ceil_plus_root(centre, square), scale))


# ------------------------------------------------------------------------------------------------ the printed text
def _number(value: Fraction, digits: int = DIGITS) -> str:
    """A decimal with a comma, rounded from the exact value."""
    scaled = round(value * 10 ** digits)
    whole, part = divmod(abs(scaled), 10 ** digits)
    return f"{'-' if scaled < 0 else ''}{whole},{part:0{digits}d}"


def _sentences() -> dict:
    return {key: entry["text"] for key, entry in json.loads(TEXTS.read_text(encoding="utf-8")).items()}


def _p_text(outcome: Outcome, texts: dict) -> str:
    return texts["p_undefined"] if math.isnan(outcome.p) else f"{outcome.p:.4g}".replace(".", ",")


def _pairs_line(texts: dict, n: int, dropped: int) -> str:
    return texts["pairs"].format(n=n, dropped=dropped)


def _interval_line(texts: dict, label: str, values: list) -> str:
    found = interval(values)
    return texts["interval"].format(label=texts[label], mean=_number(found.mean), lower=_number(found.lower),
                                    upper=_number(found.upper))


def _bound_text(texts: dict, bound: RatioBound) -> str:
    if bound.status == "value":
        return _number(bound.value, 4)
    if bound.status == "not available":
        return texts["bound_none"].format(reason=texts[bound.reason])
    return texts["bound_below" if bound.status == "below -10" else "bound_above"]


def _defined(values: list) -> list:
    return [v for v in values if v is not None]


def _auc_line(texts: dict, or_pos: list, or_neg: list, d: list) -> str:
    """The mean AUCs of the learned degrees, each over the pairs where that part is defined."""
    shown, counts = [], []
    for values in (or_pos, or_neg, d):
        found = _defined(values)
        counts.append(len(found))
        shown.append(_number(sum(found, Fraction(0)) / len(found)) if found else texts["auc_undefined"])
    return texts["aucs"].format(or_pos=shown[0], n_pos=counts[0], or_neg=shown[1], n_neg=counts[1], d=shown[2])


def _same(name: str, given: list, expected: list) -> None:
    if len(given) != len(expected) or any(a != b for a, b in zip(given, expected)):
        raise ValueError(f"{name} does not agree with the values it is made of")


def report(c2, c4, k, *, g_l, g_r, delta_l, delta_r, delta_or_l, delta_d_l, delta_or_r, delta_d_r, auc_or_pos_l,
           auc_or_neg_l, auc_d_l, dropped: int) -> str:
    """The printed text, from the exact values of the eligible pairs.

    `c2`, `c4`, `k`: the pair values of the three tests; `g_*` and `delta_*`: G and Delta of the learned degrees (l) and
    of r; `delta_or_*`, `delta_d_*`: the two parts of Delta (Delta = their mean); `auc_or_pos_l`, `auc_or_neg_l`,
    `auc_d_l`: AUC of the positive OR statements, of the negative OR statements and of D with the learned degrees, None
    where a pair has no correct or no wrong statement of that part (never for D: the pair is eligible); `dropped`: the
    ineligible pairs. The lists are checked against each other. A number of pairs outside the pinned table gives the
    "no verdict" text alone.
    """
    given = {"c2": c2, "c4": c4, "k": k, "g_l": g_l, "g_r": g_r, "delta_l": delta_l, "delta_r": delta_r,
             "delta_or_l": delta_or_l, "delta_d_l": delta_d_l, "delta_or_r": delta_or_r, "delta_d_r": delta_d_r}
    v = {name: _exact(values) for name, values in given.items()}
    n = len(v["c2"])
    aucs = [list(values) for values in (auc_or_pos_l, auc_or_neg_l, auc_d_l)]
    for values in aucs:
        _exact(_defined(values))
    if any(v is None for v in aucs[2]):
        raise ValueError("auc_d_l has no AUC for an eligible pair")
    if any(len(values) != n for values in [*v.values(), *aucs]):
        raise ValueError("all lists belong to the same pairs: their lengths differ")
    if isinstance(dropped, bool) or not isinstance(dropped, int) or dropped < 0:
        raise ValueError("dropped must be a count")
    half = Fraction(1, 2)
    _same("C2", v["c2"], [a - half * b for a, b in zip(v["g_l"], v["g_r"])])
    _same("C4", v["c4"], [a - half * b for a, b in zip(v["delta_l"], v["delta_r"])])
    for arm in ("l", "r"):
        _same(f"Delta of {arm}", v[f"delta_{arm}"],
              [half * (a + b) for a, b in zip(v[f"delta_or_{arm}"], v[f"delta_d_{arm}"])])
    texts = _sentences()
    try:
        found = decide(v["c2"], v["c4"], v["k"])
    except NoVerdict:
        return texts["no_verdict"] + texts["no_verdict_pairs"].format(n=n)

    mean = {name: sum(values, Fraction(0)) / n for name, values in v.items()}
    lines = []
    if found.main:
        lines.append(texts["main_supported"])
    else:
        failed = [name for name, outcome in (("C2", found.c2), ("C4", found.c4)) if not outcome.passed]
        lines.append(texts["main_not_supported"])
        lines.append(texts["failed"].format(tests=texts["and"].join(failed)))
    lines.append(texts["c4_shares"].format(part_or=_number((mean["delta_or_l"] - half * mean["delta_or_r"]) / 2),
                                           part_d=_number((mean["delta_d_l"] - half * mean["delta_d_r"]) / 2)))
    lines.append(texts["delta_parts"].format(or_l=_number(mean["delta_or_l"]), d_l=_number(mean["delta_d_l"]),
                                             or_r=_number(mean["delta_or_r"]), d_r=_number(mean["delta_d_r"])))
    lines.append(_auc_line(texts, *aucs))
    lines.append(texts["k_supported" if found.k_supported else "k_not_supported"])
    lines.append(texts["p_values"].format(c2=_p_text(found.c2, texts), c4=_p_text(found.c4, texts),
                                          k=_p_text(found.k, texts)))
    lines.append(texts["levels"].format(main=str(MAIN_ALPHA).replace(".", ","),
                                        k=str(found.k_alpha).replace(".", ",")))
    lines.append(_pairs_line(texts, n, dropped))
    g_0 = [a - b for a, b in zip(v["g_l"], v["k"])]  # K = G(L) - G(0)
    for label, values in (("label_g_l", v["g_l"]), ("label_g_r", v["g_r"]), ("label_g_0", g_0),
                          ("label_delta_l", v["delta_l"]), ("label_delta_r", v["delta_r"]),
                          ("label_c2", v["c2"]), ("label_c4", v["c4"]), ("label_k", v["k"])):
        lines.append(_interval_line(texts, label, values))
    for key, x, y in (("bound_g", "g_l", "g_r"), ("bound_delta", "delta_l", "delta_r")):
        lines.append(texts[key].format(bound=_bound_text(texts, ratio_bound(v[x], v[y], MAIN_ALPHA))))
    return "\n".join(lines)
