"""The designer's recount of v0.8 from the raw records (kosu1). Imports nothing of the project.
G from degrees and accuracies, C2, C4, D2, D4, exact means and variances, t, p (own integration), decisions, facts for the report."""
import json, math
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
A = Path("E:/Claude Projects/Tesaron_arsiv/2026-12-28_v08_kosu/kosu1")
R = [json.loads((A / f"kayit/cift_{i:04d}.json").read_bytes()) for i in range(1000)]
assert [r["index"] for r in R] == list(range(1000)) and len({r["seed"] for r in R}) == 1000
fr = lambda x: F(x) if isinstance(x, str) else F(x)
sgn = lambda x: (x > 0) - (x < 0)
def G(d, a):
    return sum(sgn(fr(d[s]) - fr(d[t])) * (fr(a[s]) - fr(a[t])) for s, t in combinations(sorted(a), 2)) / F(28)
def tail(t, v):  # upper tail of Student's t: x = t + u/(1-u), Simpson
    c = math.exp(math.lgamma((v + 1) / 2) - math.lgamma(v / 2)) / math.sqrt(v * math.pi); n = 40000; s = 0.0
    f = lambda u: 0.0 if u >= 1 else c * (1 + (t + u / (1 - u)) ** 2 / v) ** (-(v + 1) / 2) / (1 - u) ** 2
    return sum((1 if i in (0, n) else 4 if i % 2 else 2) * f(i / n) for i in range(n + 1)) / (3 * n)
el = [r for r in R if r["eligible"]]; n = len(el); print("eligible", n)
val = {k: [] for k in ("C2", "C4", "D2", "D4")}; g = {k: [] for k in ("s13", "s14", "r")}; de = {k: [] for k in g}
for r in el:
    x = {k: G(r["degrees"][k], r["accuracies"]) for k in g}; y = {k: fr(r["delta"][k]["Delta"]) for k in g}
    for k in g: g[k].append(x[k]); de[k].append(y[k])
    for k, v in (("C2", x["s13"] - x["r"] / 2), ("C4", y["s13"] - y["r"] / 2), ("D2", x["s14"] - x["s13"]), ("D4", y["s14"] - y["s13"])):
        assert v == fr(r[k]); val[k].append(v)
crit = {"0.04": 1.7525, "0.05": 1.6464, "0.01": 2.3301}; res = {}
v = json.loads((A / "RESULT.json").read_bytes())["verdict"]
for k, al in (("C2", "0.04"), ("C4", "0.04"), ("D2", "0.05"), ("D4", "0.05")):
    m = sum(val[k]) / n; s2 = sum((x - m) ** 2 for x in val[k]) / (n - 1); t = float(m) / math.sqrt(float(s2) / n)
    p = tail(t, n - 1); res[k] = m > 0 and t >= crit[al]
    print(k, f"mean {float(m):.6f} t {t:.3f} p {p:.3g} passes {res[k]} | equal to the run: mean {m == F(v[k]['mean'])} variance {s2 == F(v[k]['variance'])} t {abs(t / v[k]['t'] - 1) < 1e-10} p {abs(p / v[k]['p'] - 1) < 1e-5}")
print("main", res["C2"] and res["C4"], "second", res["D2"] and res["D4"])
for q, name in ((g, "G"), (de, "Delta")):
    M = {k: float(sum(q[k]) / n) for k in q}; print(name, {k: round(x, 6) for k, x in M.items()}, "ratios", round(M["s13"] / M["r"], 4), round(M["s14"] / M["r"], 4))
for k in g:
    d = [float(fr(x)) for r in R for x in r["degrees"][k].values()]; print("degrees", k, round(min(d), 4), round(max(d), 4), "pairs with one below 1/2:", sum(any(fr(x) < F(1, 2) for x in r["degrees"][k].values()) for r in R))
print("at_limit", sum(bool(r["at_limit"]) for r in R), "steps max", max(r["steps"] for r in R), "| fields of delta:", sorted(R[0]["delta"]["s13"]), "| counts:", sorted(R[0]["counts"]))
import statistics as st
print("sd of a pair value:", {k: round(st.pstdev(map(float, val[k])), 4) for k in val})
