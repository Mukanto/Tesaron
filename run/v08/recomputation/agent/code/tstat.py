"""Exact one-sided t tests (PREREG section 4) and the upper tail of Student's t for integer df."""
import json
from decimal import Decimal, getcontext
from fractions import Fraction
from pathlib import Path

getcontext().prec = 120
ROOT = Path(__file__).resolve().parents[2]


def dec(fr):
    return Decimal(fr.numerator) / Decimal(fr.denominator)


def pi():
    """Machin's formula"""
    def arctan_inv(k):
        x = Decimal(1) / k
        s, term, n = Decimal(0), x, 1
        while abs(term) > Decimal(10) ** -130:
            s += term / n
            term = -term / (k * k)
            n += 2
        return s
    return 4 * (4 * arctan_inv(Decimal(5)) - arctan_inv(Decimal(239)))


def arctan(x):
    """halve the argument until it is small, then the series"""
    k = 0
    while abs(x) > Decimal("0.05"):
        x = x / (1 + (1 + x * x).sqrt())
        k += 1
    s, term, n = Decimal(0), x, 1
    while abs(term) > Decimal(10) ** -130:
        s += term / n
        term = -term * x * x
        n += 2
    return s * 2 ** k


def upper_tail(t, nu):
    """P(T_nu > t), t a Decimal, by the finite sums for integer nu (Abramowitz/Stegun 26.7.3-4)."""
    if t < 0:
        return 1 - upper_tail(-t, nu)
    nu_d = Decimal(nu)
    c2 = 1 / (1 + t * t / nu_d)                       # cos^2 theta, tan theta = t / sqrt(nu)
    tan = t / nu_d.sqrt()
    cos = c2.sqrt()
    sin = tan * cos
    if nu % 2:
        s, term = Decimal(0), cos
        for j in range(1, nu - 1, 2):                 # cos + 2/3 cos^3 + 2*4/(3*5) cos^5 + ... up to cos^(nu-2)
            s += term
            term = term * c2 * (j + 1) / (j + 2)
        inner = (2 / pi()) * (arctan(tan) + sin * s)
    else:
        s, term = Decimal(0), Decimal(1)
        for j in range(0, nu - 1, 2):                 # 1 + 1/2 cos^2 + 1*3/(2*4) cos^4 + ... up to cos^(nu-2)
            s += term
            term = term * c2 * (j + 1) / (j + 2)
        inner = sin * s
    return (1 - inner) / 2


def critical_values():
    out = {}
    for e in json.loads((ROOT / "inputs" / "critical_values.json").read_text(encoding="utf-8")):
        c = float.fromhex(e["hex"])
        assert float(e["value"]) == c
        out[(Fraction(str(e["alpha"])), e["df"])] = c
    return out


def one_test(values, alpha, crit):
    """values: Fractions. Decision in exact fractions."""
    n = len(values)
    m = sum(values, Fraction(0)) / n
    s2 = sum(((v - m) ** 2 for v in values), Fraction(0)) / (n - 1)
    c = crit[(alpha, n - 1)]
    passes = s2 > 0 and m > 0 and n * m * m >= Fraction(c) ** 2 * s2
    if s2 > 0:
        t = dec(m) * Decimal(n).sqrt() / dec(s2).sqrt()
        p = float(upper_tail(t, n - 1))
        t = float(t)
    else:
        t = p = None
    return {"alpha": float(alpha), "mean": str(m), "variance": str(s2), "t": t, "p": p,
            "critical": c, "passes": bool(passes)}


def decide(cols, dropped, crit):
    """cols: {'C2': [...], 'C4': [...], 'D2': [...], 'D4': [...]} of the eligible pairs"""
    n = len(cols["C2"])
    assert all(len(v) == n for v in cols.values()) and dropped <= 10, "no verdict: too many dropped pairs"
    res = {"n": n, "dropped": dropped}
    for k in ("C2", "C4"):
        res[k] = one_test(cols[k], Fraction(4, 100), crit)
    main = res["C2"]["passes"] and res["C4"]["passes"]
    level = Fraction(5, 100) if main else Fraction(1, 100)
    for k in ("D2", "D4"):
        res[k] = one_test(cols[k], level, crit)
    res["main_claim"] = main
    res["second_claim"] = res["D2"]["passes"] and res["D4"]["passes"]
    return res
