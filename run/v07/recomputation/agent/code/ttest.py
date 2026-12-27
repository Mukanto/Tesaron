"""The one-sided test of PREREG 4 in exact fractions, and t and p with many digits. Standard library only."""
import json
from decimal import Decimal, getcontext
from fractions import Fraction

getcontext().prec = 700


def dec(q):
    return Decimal(q.numerator) / Decimal(q.denominator)


def atan_small(x):
    """arctan by halving the argument and the power series."""
    k = 0
    while abs(x) > Decimal("0.01"):
        x = x / (1 + (1 + x * x).sqrt())
        k += 1
    s, term, n = Decimal(0), x, 1
    while abs(term) > Decimal(10) ** (-getcontext().prec - 5):
        s += term / n
        term = -term * x * x
        n += 2
    return s * 2 ** k


PI = 4 * atan_small(Decimal(1))


def upper_tail(t2, sign, df):
    """P(T >= sign*sqrt(t2)) for Student's t, by the finite series for a whole number of degrees of freedom."""
    if t2 == 0:
        return Decimal(1) / 2
    t2 = dec(Fraction(t2))
    cos2 = df / (df + t2)
    sin = (t2 / (df + t2)).sqrt()
    if df % 2:
        s, term = Decimal(0), cos2.sqrt()
        k = 1                      # term belongs to cos^k
        while k <= df - 2:
            s += term
            term = term * cos2 * (k + 1) / (k + 2)
            k += 2
        a = 2 / PI * (atan_small((t2 / df).sqrt()) + sin * s)
    else:
        s, term = Decimal(0), Decimal(1)
        k = 0
        while k <= df - 2:
            s += term
            term = term * cos2 * (k + 1) / (k + 2)
            k += 2
        a = sin * s
    p = (1 - a) / 2
    return p if sign > 0 else 1 - p


def upper_tail_series(t2, df):
    """The same for t > 0 by the series of the incomplete beta function with positive terms (check)."""
    t2 = dec(Fraction(t2))
    x = df / (df + t2)
    a = Decimal(df) / 2
    # 1/B(a, 1/2) = Gamma(a+1/2) / (Gamma(a) sqrt(pi))
    if df % 2:
        ratio, k = 1 / PI.sqrt(), 1       # Gamma(1)/Gamma(1/2)
    else:
        ratio, k = PI.sqrt() / 2, 2       # Gamma(3/2)/Gamma(1)
    while k < df:
        ratio = ratio * (k + 1) / k       # from Gamma((k+1)/2)/Gamma(k/2) to k+2
        k += 2
    s, c, j = Decimal(0), Decimal(1), 0
    while True:
        add = c / (a + j)
        s += add
        if add < s * Decimal(10) ** -60:
            break
        c = c * x * (2 * j + 1) / (2 * j + 2)
        j += 1
    return x ** a * s * ratio / PI.sqrt() / 2


def number(d):
    """A Decimal as a JSON number: binary64 where it is a normal number, else the decimal digits."""
    f = float(d)
    if d == 0 or abs(f) > 1e-300:
        return json.loads(json.dumps(f))
    return "@@%.17E@@" % d


def test(values, alpha, critical):
    n = len(values)
    m = sum(values, Fraction(0)) / n
    v = sum(((x - m) ** 2 for x in values), Fraction(0)) / (n - 1)
    c = critical
    passes = bool(v > 0 and m > 0 and n * m * m >= c * c * v)
    if v > 0:
        t2 = n * m * m / v
        sg = 1 if m >= 0 else -1
        t = sg * dec(t2).sqrt()
        p = upper_tail(t2, sg, n - 1)
        t, p = number(t), number(p)
    else:
        t = p = None
    return {"alpha": alpha, "mean": str(m), "variance": str(v), "t": t, "p": p, "critical": float(c),
            "passes": passes}


def dump(obj):
    return json.dumps(obj, indent=1).replace('"@@', "").replace('@@"', "") + "\n"


def load_critical(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for r in json.load(f):
            c = float.fromhex(r["hex"])
            assert c == float(r["value"])
            out[(r["alpha"], r["df"])] = Fraction(c)
    return out


if __name__ == "__main__":
    import os
    crit = load_critical(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "inputs",
                                      "critical_values.json"))
    worst = 0
    for (al, df), c in crit.items():
        p = upper_tail(c * c, 1, df)
        worst = max(worst, abs(p / Decimal(repr(al)) - 1))
        if df in (989, 994, 999):
            assert abs(p / upper_tail_series(c * c, df) - 1) < Decimal(10) ** -50
    print("largest relative distance of P(T >= c) from alpha over the 44 values: %.2e" % worst)
    # known closed forms: df 1 is Cauchy, df 2 has p = (1 - t/sqrt(2+t^2))/2
    t = Fraction(3)
    assert abs(upper_tail(t * t, 1, 1) - (Decimal(1) / 2 - atan_small(Decimal(3)) / PI)) < Decimal(10) ** -600
    assert abs(upper_tail(t * t, 1, 2) - (1 - 3 / Decimal(11).sqrt()) / 2) < Decimal(10) ** -600
    for t2 in (Fraction(1, 7), Fraction(100), Fraction(900), Fraction(3600)):
        for df in (999, 998):
            assert abs(upper_tail(t2, 1, df) / upper_tail_series(t2, df) - 1) < Decimal(10) ** -50
    print("two ways of computing p agree")
    # the exact test on a small list, by hand: values 1,2,3 -> mean 2, variance 1, t^2 = 12
    r = test([Fraction(1), Fraction(2), Fraction(3)], 0.05, Fraction(3))
    assert (r["mean"], r["variance"], r["passes"]) == ("2", "1", True) and abs(r["t"] - 12 ** .5) < 1e-15
    assert not test([Fraction(1), Fraction(2), Fraction(3)], 0.05, Fraction(7, 2))["passes"]
    assert not test([Fraction(-1), Fraction(-2), Fraction(-3)], 0.05, Fraction(1))["passes"]
    assert test([Fraction(1)] * 3, 0.05, Fraction(1))["p"] is None
    print("small examples agree")
