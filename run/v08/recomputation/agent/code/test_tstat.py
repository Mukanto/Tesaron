"""Checks of tstat.py on invented numbers and on the pinned critical values; no record is read."""
import math
import random
from decimal import Decimal
from fractions import Fraction as F

import tstat as S

# small df with closed forms
t = Decimal("1.3")
assert abs(float(S.upper_tail(t, 1)) - (0.5 - math.atan(1.3) / math.pi)) < 1e-15
assert abs(float(S.upper_tail(t, 2)) - (0.5 - 1.3 / (2 * math.sqrt(2 + 1.69)))) < 1e-15
x = 1.3 / math.sqrt(3)
assert abs(float(S.upper_tail(t, 3)) - (0.5 - (x / (1 + x * x) + math.atan(x)) / math.pi)) < 1e-15


def by_integration(t, nu, upper=60.0, n=200000):
    """Simpson on the density"""
    k = math.lgamma((nu + 1) / 2) - math.lgamma(nu / 2) - 0.5 * math.log(nu * math.pi)
    f = lambda x: math.exp(k - (nu + 1) / 2 * math.log1p(x * x / nu))
    h = (upper - t) / n
    return h / 3 * math.fsum(f(t + i * h) * (1 if i in (0, n) else 4 if i % 2 else 2) for i in range(n + 1))


for nu in (989, 996, 999):
    for t in (0.3, 1.75, 4.2, 9.3):
        a, b = float(S.upper_tail(Decimal(t), nu)), by_integration(t, nu)
        assert abs(a / b - 1) < 1e-10, (nu, t, a, b)
crit = S.critical_values()
assert set(crit) == {(a, d) for a in (F(1, 100), F(1, 40), F(4, 100), F(5, 100)) for d in range(989, 1000)}
worst = max(abs(float(S.upper_tail(Decimal(c), d)) / float(a) - 1) for (a, d), c in crit.items())
assert worst < 1e-12, worst
print("tail function against closed forms, integration and the 44 pinned critical values: agrees; worst", worst)

rnd = random.Random(1)
import statistics
for shift in (-3, 0, 3, 60):
    v = [F(rnd.randint(-1000, 1000) + shift, 997) for _ in range(1000)]
    r = S.one_test(v, F(1, 25), crit)
    assert F(r["mean"]) == statistics.mean(v) and F(r["variance"]) == statistics.variance(v)
    assert r["passes"] == (r["t"] > r["critical"]) == (r["p"] < 0.04)
z = S.one_test([F(1, 3)] * 1000, F(1, 25), crit)
assert z["passes"] is False and z["p"] is None
print("one_test on invented values: agrees")
